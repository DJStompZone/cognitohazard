"""Domain services for Cognitohazard mechanics."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from math import floor

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from .models import Cosmetic, DeviceInstall, Generator, Player, PlayerCosmetic, PlayerGenerator, Referral

MAX_OFFLINE_SECONDS = 60 * 60 * 8


@dataclass(frozen=True)
class TickResult:
    """Summary of resource changes applied during a tick."""

    elapsed_seconds: int
    attention_gained: int
    belief_gained: int
    hosts_gained: int
    gems_granted: int


def get_or_create_player_for_user(user: User) -> Player:
    """Return a user's Player, creating missing game state for authenticated users."""
    player, created = Player.objects.get_or_create(
        user=user,
        defaults={"handle": (user.username or "Fresh Host")[:48]},
    )
    ensure_player_generators(player)
    if created:
        player.grant_gems(3, "welcome", "Welcome package: three suspiciously shiny starter Gems.")
    return player


def register_account(*, username: str, password: str, email: str = "", referral_code: str = "", handle: str = "") -> tuple[User, Player]:
    """Create a Django user and owned Player atomically, including referral rewards."""
    with transaction.atomic():
        normalized_referral = (referral_code or "").strip().upper()
        referrer = None
        if normalized_referral:
            referrer = Player.objects.select_for_update().filter(referral_code=normalized_referral).first()
            if not referrer:
                raise ValueError("Invalid referral code. The payload appears inert.")

        user = User.objects.create_user(username=username.strip(), email=(email or "").strip(), password=password)
        player = Player.objects.create(user=user, handle=(handle or username or "Fresh Host")[:48], referred_by=referrer)
        ensure_player_generators(player)
        player.grant_gems(3, "welcome", "Welcome package: three suspiciously shiny starter Gems.")

        if referrer:
            if referrer.user_id == user.id:
                raise ValueError("Self-referral rejected. Nice try, ouroboros.")
            referral_key = f"user:{user.id}"
            Referral.objects.get_or_create(referrer=referrer, referred_player=player, defaults={"fingerprint_hash": referral_key})
            player.grant_gems(1, f"referral:accepted:referred:{referrer.referral_code}", "Accepted a contaminated invitation.")
            referrer.grant_gems(1, f"referral:accepted:referrer:{player.public_id}", f"{player.handle} accepted your cognitive payload.")

    return user, player


def bootstrap_player(*, install_id: str, referral_code: str | None = None, handle: str | None = None) -> tuple[Player, bool]:
    """Get or create a player for a browser install.

    Args:
        install_id: Stable frontend-generated browser install ID.
        referral_code: Optional referrer code from a shared link.
        handle: Optional player display handle.

    Returns:
        A tuple of player and whether the player was freshly created.
    """
    fingerprint_hash = DeviceInstall.hash_install_id(install_id)
    existing = DeviceInstall.objects.select_related("player").filter(fingerprint_hash=fingerprint_hash).first()
    if existing:
        return existing.player, False

    with transaction.atomic():
        referrer = None
        if referral_code:
            referrer = Player.objects.filter(referral_code=referral_code.strip().upper()).first()

        player = Player.objects.create(handle=(handle or "Fresh Host")[:48], referred_by=referrer)
        DeviceInstall.objects.create(fingerprint_hash=fingerprint_hash, player=player)
        ensure_player_generators(player)
        player.grant_gems(3, "welcome", "Welcome package: three suspiciously shiny starter Gems.")

        if referrer and referrer.id != player.id:
            Referral.objects.create(referrer=referrer, referred_player=player, fingerprint_hash=fingerprint_hash)
            player.grant_gems(1, f"referral:accepted:referred:{referrer.referral_code}", "Accepted a contaminated invitation.")
            referrer.grant_gems(1, f"referral:accepted:referrer:{player.public_id}", f"{player.handle} accepted your cognitive payload.")

    return player, True


def ensure_player_generators(player: Player) -> None:
    """Create missing PlayerGenerator rows and grant the starter vector."""
    generators = list(Generator.objects.all())
    for generator in generators:
        instance, created = PlayerGenerator.objects.get_or_create(player=player, generator=generator)
        if created and generator.code == "whisper":
            instance.level = 1
            instance.save(update_fields=["level"])


def apply_tick(player: Player) -> TickResult:
    """Apply offline/elapsed generator production to a player."""
    now = timezone.now()
    elapsed = max(0, int((now - player.last_tick_at).total_seconds()))
    capped_elapsed = min(elapsed, MAX_OFFLINE_SECONDS)
    if capped_elapsed <= 0:
        return TickResult(0, 0, 0, 0, 0)

    ensure_player_generators(player)
    attention = 0
    for owned in player.generators.select_related("generator"):
        if owned.level <= 0:
            continue
        completions = capped_elapsed // owned.generator.base_seconds
        attention += completions * owned.generator.output_for_level(owned.level, player.virality)

    belief = floor(attention / 80)
    hosts = max(0, floor((attention * float(player.virality)) / 240))
    player.attention += attention
    player.belief += belief
    player.hosts += hosts
    player.reach += max(hosts * 4, floor(attention / 50))
    player.resistance = min(98, floor(player.hosts / 250))
    player.last_tick_at = now
    player.save(update_fields=["attention", "belief", "hosts", "reach", "resistance", "last_tick_at", "updated_at"])

    gems_before = player.gems
    grant_gameplay_milestones(player)
    update_referral_milestones(player)
    player.refresh_from_db()
    return TickResult(capped_elapsed, attention, belief, hosts, max(0, player.gems - gems_before))


def grant_gameplay_milestones(player: Player) -> None:
    """Award cosmetic Gems for normal play milestones."""
    thresholds = [25, 100, 500, 2_500, 10_000, 50_000, 250_000, 1_000_000]
    for threshold in thresholds:
        if player.hosts >= threshold:
            player.grant_gems(
                1,
                f"milestone:hosts:{threshold}",
                f"Gameplay milestone: infected {threshold:,} hosts without getting banned from reality.",
            )

    level_thresholds = [10, 25, 50, 100, 200]
    total_level = player.total_generator_level
    for threshold in level_thresholds:
        if total_level >= threshold:
            player.grant_gems(
                1,
                f"milestone:generator-levels:{threshold}",
                f"Gameplay milestone: upgraded infection vectors to level {threshold}.",
            )


def update_referral_milestones(player: Player) -> None:
    """Promote referral status and grant cosmetic-only rewards."""
    if hasattr(player, "incoming_referral"):
        referral = player.incoming_referral
        if referral.status == Referral.ACCEPTED and player.hosts >= 25:
            referral.status = Referral.STABILIZED
            referral.stabilized_at = timezone.now()
            referral.save(update_fields=["status", "stabilized_at"])
            player.grant_gems(1, f"referral:stabilized:referred:{referral.referrer.public_id}", "Your infection stabilized. Horrible news for humanity.")
            referral.referrer.grant_gems(2, f"referral:stabilized:referrer:{player.public_id}", f"{player.handle} stabilized as an active host.")
        if referral.status == Referral.STABILIZED and player.hosts >= 100:
            referral.status = Referral.ACTIVE
            referral.active_at = timezone.now()
            referral.save(update_fields=["status", "active_at"])
            player.grant_gems(2, f"referral:active:referred:{referral.referrer.public_id}", "You became an active carrier. Please cough responsibly.")
            referral.referrer.grant_gems(3, f"referral:active:referrer:{player.public_id}", f"{player.handle} became an active carrier.")

    direct_count = player.outgoing_referrals.count()
    for threshold in [1, 3, 5, 10, 25, 50]:
        if direct_count >= threshold:
            player.grant_gems(
                threshold,
                f"network:direct:{threshold}",
                f"Network milestone: {threshold} direct hosts joined your highly questionable thought family.",
            )


def upgrade_generator(player: Player, code: str) -> PlayerGenerator:
    """Buy one generator level with Attention."""
    apply_tick(player)
    generator = Generator.objects.get(code=code)
    owned, _ = PlayerGenerator.objects.get_or_create(player=player, generator=generator)
    if player.hosts < generator.unlock_hosts:
        raise ValueError("This infection vector has not been unlocked yet.")
    cost = generator.cost_for_level(owned.level)
    if player.attention < cost:
        raise ValueError("Not enough Attention. Go be interesting at people.")

    player.attention -= cost
    owned.level += 1
    with transaction.atomic():
        player.save(update_fields=["attention", "updated_at"])
        owned.save(update_fields=["level"])
    grant_gameplay_milestones(player)
    return owned


def mutate_player(player: Player, mutation: str) -> None:
    """Apply a simple permanent mutation purchased with Belief."""
    mutations = {
        "irony_shield": (25, Decimal("0.030"), "Irony Shield"),
        "cute_mascot": (60, Decimal("0.055"), "Cute Mascot"),
        "plausible_deniability": (140, Decimal("0.090"), "Plausible Deniability"),
        "corporate_adoption": (300, Decimal("0.150"), "Corporate Adoption"),
    }
    if mutation not in mutations:
        raise ValueError("Unknown mutation.")
    cost, bump, label = mutations[mutation]
    apply_tick(player)
    if player.belief < cost:
        raise ValueError("Not enough Belief. The hosts remain tragically unconvinced.")
    player.belief -= cost
    player.virality += bump
    player.grant_gems(1, f"mutation:{mutation}", f"Unlocked mutation: {label}.")
    player.save(update_fields=["belief", "virality", "updated_at"])


def buy_cosmetic(player: Player, sku: str) -> PlayerCosmetic:
    """Purchase a cosmetic with Gems."""
    cosmetic = Cosmetic.objects.get(sku=sku)
    if PlayerCosmetic.objects.filter(player=player, cosmetic=cosmetic).exists():
        raise ValueError("Already owned. Congratulations, your drip is persistent.")
    if player.gems < cosmetic.cost:
        raise ValueError("Not enough Gems. Either play more or contaminate more friendships.")
    player.gems -= cosmetic.cost
    with transaction.atomic():
        player.save(update_fields=["gems", "updated_at"])
        owned = PlayerCosmetic.objects.create(player=player, cosmetic=cosmetic)
    return owned


def serialize_state(player: Player, tick: TickResult | None = None) -> dict:
    """Build the frontend state payload."""
    ensure_player_generators(player)
    player.refresh_from_db()
    owned_by_code = {owned.generator.code: owned for owned in player.generators.select_related("generator")}
    generators = []
    for generator in Generator.objects.all():
        owned = owned_by_code.get(generator.code)
        level = owned.level if owned else 0
        generators.append(
            {
                "code": generator.code,
                "name": generator.name,
                "description": generator.description,
                "level": level,
                "base_seconds": generator.base_seconds,
                "output": generator.output_for_level(level, player.virality),
                "next_cost": generator.cost_for_level(level),
                "unlocked": player.hosts >= generator.unlock_hosts,
                "unlock_hosts": generator.unlock_hosts,
            }
        )

    owned_cosmetics = set(player.owned_cosmetics.values_list("cosmetic__sku", flat=True))
    cosmetics = [
        {
            "sku": cosmetic.sku,
            "name": cosmetic.name,
            "description": cosmetic.description,
            "cost": cosmetic.cost,
            "category": cosmetic.category,
            "owned": cosmetic.sku in owned_cosmetics,
        }
        for cosmetic in Cosmetic.objects.all()
    ]

    referrals = [
        {
            "handle": referral.referred_player.handle,
            "status": referral.status,
            "hosts": referral.referred_player.hosts,
            "created_at": referral.created_at.isoformat(),
        }
        for referral in player.outgoing_referrals.select_related("referred_player")[:25]
    ]

    feed = [
        {
            "amount": grant.amount,
            "description": grant.description,
            "created_at": grant.created_at.isoformat(),
        }
        for grant in player.gem_ledger.all()[:10]
    ]

    return {
        "player": {
            "id": str(player.public_id),
            "handle": player.handle,
            "strain_name": player.strain_name,
            "referral_code": player.referral_code,
            "resources": {
                "attention": player.attention,
                "belief": player.belief,
                "hosts": player.hosts,
                "reach": player.reach,
                "gems": player.gems,
                "total_gems_earned": player.total_gems_earned,
                "virality": float(player.virality),
                "resistance": player.resistance,
            },
        },
        "generators": generators,
        "cosmetics": cosmetics,
        "referrals": referrals,
        "feed": feed,
        "tick": tick.__dict__ if tick else None,
    }
