"""Regression tests for the Cognitohazard MVP mechanics."""
from django.test import TestCase
from django.utils import timezone

from .models import Generator, Player
from .services import apply_tick, bootstrap_player, upgrade_generator


class GameLoopTests(TestCase):
    """Verify the core idle and referral loops."""

    def setUp(self):
        """Create seed generators without relying on management commands."""
        Generator.objects.create(
            code="whisper",
            name="Whisper",
            description="Starter vector",
            base_output=2,
            base_seconds=1,
            base_cost=4,
            unlock_hosts=0,
            sort_order=1,
        )

    def test_bootstrap_creates_starter_player(self):
        """A new browser install receives a player and starter vector."""
        player, created = bootstrap_player(install_id="install-one-123456", handle="DJ")

        self.assertTrue(created)
        self.assertEqual(player.handle, "DJ")
        self.assertEqual(player.generators.get(generator__code="whisper").level, 1)
        self.assertGreaterEqual(player.gems, 3)

    def test_tick_grants_attention(self):
        """Elapsed time turns generator completions into Attention."""
        player, _ = bootstrap_player(install_id="install-two-123456")
        player.last_tick_at = timezone.now() - timezone.timedelta(seconds=10)
        player.save(update_fields=["last_tick_at"])

        tick = apply_tick(player)
        player.refresh_from_db()

        self.assertEqual(tick.elapsed_seconds, 10)
        self.assertGreater(player.attention, 0)

    def test_upgrade_spends_attention_and_increases_level(self):
        """Generator upgrades cost Attention and raise level."""
        player, _ = bootstrap_player(install_id="install-three-123456")
        player.attention = 100
        player.save(update_fields=["attention"])

        owned = upgrade_generator(player, "whisper")
        player.refresh_from_db()

        self.assertEqual(owned.level, 2)
        self.assertLess(player.attention, 100)

    def test_referral_awards_both_players(self):
        """A valid referral creates a referral edge and grants cosmetic Gems."""
        referrer, _ = bootstrap_player(install_id="install-four-123456", handle="Referrer")
        referred, created = bootstrap_player(
            install_id="install-five-123456",
            referral_code=referrer.referral_code,
            handle="Referred",
        )

        referrer.refresh_from_db()
        referred.refresh_from_db()

        self.assertTrue(created)
        self.assertEqual(referred.referred_by, referrer)
        self.assertEqual(referrer.outgoing_referrals.count(), 1)
        self.assertGreaterEqual(referrer.gems, 4)
        self.assertGreaterEqual(referred.gems, 4)

    def test_bootstrap_is_idempotent_per_install(self):
        """Reusing an install ID resumes the same player."""
        first, created_first = bootstrap_player(install_id="install-six-123456", handle="Original")
        second, created_second = bootstrap_player(install_id="install-six-123456", handle="Copycat")

        self.assertTrue(created_first)
        self.assertFalse(created_second)
        self.assertEqual(first.id, second.id)
        self.assertEqual(Player.objects.count(), 1)
