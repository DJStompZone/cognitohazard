"""Regression tests for authenticated Cognitohazard mechanics."""
from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import Generator, Player, Referral
from .services import apply_tick, get_or_create_player_for_user, upgrade_generator


class AuthGameTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        Generator.objects.create(code="whisper", name="Whisper", description="Starter vector", base_output=2, base_seconds=1, base_cost=4)

    def register(self, username="alice", referral_code=""):
        return self.client.post("/api/auth/register/", {"username": username, "password": "correct-horse", "email": f"{username}@x.test", "referral_code": referral_code}, format="json")

    def auth(self, username="alice"):
        response = self.register(username)
        token = response.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return response

    def test_successful_registration_creates_user_player_and_starter(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertIn("token", response.data)
        user = User.objects.get(username="alice")
        self.assertEqual(user.player.generators.get(generator__code="whisper").level, 1)
        self.assertGreaterEqual(user.player.gems, 3)

    def test_duplicate_username_rejected(self):
        self.register()
        response = self.register()
        self.assertEqual(response.status_code, 400)

    def test_login_valid_invalid_and_me(self):
        self.register()
        bad = self.client.post("/api/auth/login/", {"username": "alice", "password": "wrong"}, format="json")
        self.assertEqual(bad.status_code, 400)
        good = self.client.post("/api/auth/login/", {"username": "alice", "password": "correct-horse"}, format="json")
        self.assertEqual(good.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {good.data['token']}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["user"]["username"], "alice")

    def test_logout_invalidates_token(self):
        response = self.auth()
        token = response.data["token"]
        logout = self.client.post("/api/auth/logout/")
        self.assertEqual(logout.status_code, 204)
        self.assertFalse(Token.objects.filter(key=token).exists())
        self.assertEqual(self.client.get("/api/game/state/").status_code, 401)

    def test_automatic_player_creation_for_existing_user(self):
        user = User.objects.create_user(username="orphan", password="correct-horse")
        self.assertFalse(hasattr(user, "player"))
        player = get_or_create_player_for_user(user)
        self.assertEqual(player.user, user)
        self.assertEqual(player.generators.get(generator__code="whisper").level, 1)

    def test_authenticated_state_and_unauthenticated_rejection(self):
        self.assertEqual(self.client.get("/api/game/state/").status_code, 401)
        self.auth()
        response = self.client.get("/api/game/state/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("generators", response.data)

    def test_actions_use_authenticated_user_not_player_id(self):
        alice = self.auth("alice")
        alice_player = Player.objects.get(public_id=alice.data["player"]["id"])
        alice_player.attention = 100
        alice_player.save(update_fields=["attention"])
        bob = self.register("bob")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {bob.data['token']}")
        response = self.client.post("/api/upgrade/", {"player_id": str(alice_player.public_id), "code": "whisper"}, format="json")
        self.assertEqual(response.status_code, 400)
        alice_player.refresh_from_db()
        self.assertEqual(alice_player.generators.get(generator__code="whisper").level, 1)

    def test_tick_and_upgrade_for_authenticated_player(self):
        self.auth()
        player = User.objects.get(username="alice").player
        player.last_tick_at = timezone.now() - timezone.timedelta(seconds=10)
        player.save(update_fields=["last_tick_at"])
        tick = apply_tick(player)
        self.assertGreater(tick.attention_gained, 0)
        player.attention = 100
        player.save(update_fields=["attention"])
        owned = upgrade_generator(player, "whisper")
        self.assertEqual(owned.level, 2)

    def test_valid_and_invalid_referral_registration(self):
        ref = self.register("ref")
        code = ref.data["player"]["referral_code"]
        bad = self.register("bad", referral_code="NOPEBAD")
        self.assertEqual(bad.status_code, 400)
        invited = self.register("invited", referral_code=code)
        self.assertEqual(invited.status_code, 201)
        self.assertEqual(Referral.objects.count(), 1)
        referrer = User.objects.get(username="ref").player
        invited_player = User.objects.get(username="invited").player
        self.assertGreaterEqual(referrer.gems, 4)
        self.assertGreaterEqual(invited_player.gems, 4)

    def test_referral_rewards_are_idempotent(self):
        ref = self.register("ref")
        code = ref.data["player"]["referral_code"]
        self.register("invited", referral_code=code)
        referrer = User.objects.get(username="ref").player
        before = referrer.gems
        duplicate = referrer.grant_gems(1, f"referral:accepted:referrer:{User.objects.get(username='invited').player.public_id}", "dup")
        referrer.refresh_from_db()
        self.assertFalse(duplicate)
        self.assertEqual(referrer.gems, before)

    def test_self_referral_prevention_by_duplicate_username(self):
        ref = self.register("ref")
        response = self.register("ref", referral_code=ref.data["player"]["referral_code"])
        self.assertEqual(response.status_code, 400)

    def test_public_leaderboard_access(self):
        self.auth()
        self.client.credentials()
        response = self.client.get("/api/leaderboard/")
        self.assertEqual(response.status_code, 200)
