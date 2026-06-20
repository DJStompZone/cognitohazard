"""Domain services for Cognitohazard mechanics."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from math import floor, log10

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from .models import Cosmetic, DeviceInstall, Generator, Player, PlayerCosmetic, PlayerGenerator, Referral

MAX_OFFLINE_SECONDS = 60 * 60 * 8
BASE_ATTENTION_HOST_COST = 100
BASE_BELIEF_HOST_COST = 10
HOST_ATTENTION_COST_GROWTH = Decimal("1.18")
HOST_BELIEF_COST_GROWTH = Decimal("1.15")
BASE_HOSTS_PER_CONVERSION = 1


@dataclass(frozen=True)
class TickResult:
    """Summary of resource changes applied during a tick."""

    elapsed_seconds: int
    attention_gained: int
    belief_gained: int
    hosts_gained: int
    gems_granted: int
    speed_multiplier: float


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


def host_speed_multiplier(player: Player) -> Decimal:
    """Return the server-side simulated production speed from Hosts."""
    return Decimal("1.000") + (Decimal(str(log10(player.hosts + 1))) * player.host_efficiency)


def host_conversion_cost(player: Player) -> dict:
    """Return current Attention+Belief cost and Hosts gained for manual conversion."""
    level = player.host_conversion_level
    return {
        "attention": int(Decimal(BASE_ATTENTION_HOST_COST) * (HOST_ATTENTION_COST_GROWTH ** level)),
        "belief": int(Decimal(BASE_BELIEF_HOST_COST) * (HOST_BELIEF_COST_GROWTH ** level)),
        "hosts": BASE_HOSTS_PER_CONVERSION + level,
    }


def convert_hosts(player: Player) -> int:
    """Spend Attention and Belief together to create Hosts."""
    apply_tick(player)
    cost = host_conversion_cost(player)
    if player.attention < cost["attention"] or player.belief < cost["belief"]:
        raise ValueError("Need more Attention and Belief to stabilize new Hosts.")
    player.attention -= cost["attention"]
    player.belief -= cost["belief"]
    player.hosts += cost["hosts"]
    player.lifetime_hosts += cost["hosts"]
    player.reach += cost["hosts"] * 4
    player.resistance = min(98, floor(player.hosts / 250))
    player.save(update_fields=["attention", "belief", "hosts", "lifetime_hosts", "reach", "resistance", "updated_at"])
    grant_gameplay_milestones(player)
    update_referral_milestones(player)
    return cost["hosts"]


def upgrade_host_conversion(player: Player) -> None:
    """Improve Hosts gained per conversion with Attention+Belief."""
    apply_tick(player)
    next_level = player.host_conversion_level + 1
    attention_cost = int(250 * (Decimal("1.55") ** player.host_conversion_level))
    belief_cost = int(35 * (Decimal("1.45") ** player.host_conversion_level))
    if player.attention < attention_cost or player.belief < belief_cost:
        raise ValueError("Need more Attention and Belief to improve conversion.")
    player.attention -= attention_cost
    player.belief -= belief_cost
    player.host_conversion_level = next_level
    player.save(update_fields=["attention", "belief", "host_conversion_level", "updated_at"])
    grant_gameplay_milestones(player)


def upgrade_host_efficiency(player: Player) -> None:
    """Increase how strongly Hosts speed up simulated production."""
    apply_tick(player)
    step = int((player.host_efficiency - Decimal("0.250")) / Decimal("0.050"))
    attention_cost = int(500 * (Decimal("1.7") ** max(step, 0)))
    belief_cost = int(80 * (Decimal("1.55") ** max(step, 0)))
    if player.attention < attention_cost or player.belief < belief_cost:
        raise ValueError("Need more Attention and Belief to improve host efficiency.")
    player.attention -= attention_cost
    player.belief -= belief_cost
    player.host_efficiency += Decimal("0.050")
    player.save(update_fields=["attention", "belief", "host_efficiency", "updated_at"])
    grant_gameplay_milestones(player)


def apply_tick(player: Player) -> TickResult:
    """Apply offline/elapsed generator production to a player."""
    now = timezone.now()
    elapsed = max(0, int((now - player.last_tick_at).total_seconds()))
    capped_elapsed = min(elapsed, MAX_OFFLINE_SECONDS)
    if capped_elapsed <= 0:
        return TickResult(0, 0, 0, 0, 0, float(host_speed_multiplier(player)))

    ensure_player_generators(player)
    speed = host_speed_multiplier(player)
    effective_elapsed = int(capped_elapsed * speed)
    attention = 0
    belief = 0
    for owned in player.generators.select_related("generator"):
        if owned.level <= 0:
            continue
        completions = effective_elapsed // owned.generator.base_seconds
        output = completions * owned.generator.output_for_level(owned.level, player.virality)
        if owned.generator.output_resource == "belief":
            belief += output
        else:
            attention += output

    player.attention += attention
    player.belief += belief
    player.lifetime_attention += attention
    player.lifetime_belief += belief
    player.reach += floor(attention / 50)
    player.resistance = min(98, floor(player.hosts / 250))
    player.last_tick_at = now
    player.save(update_fields=["attention", "belief", "lifetime_attention", "lifetime_belief", "reach", "resistance", "last_tick_at", "updated_at"])

    gems_before = player.gems
    if elapsed >= 60 * 60 * 20:
        today = timezone.now().date().isoformat()
        player.grant_gems(1, f"daily-return:{today}", "Daily return bonus: humanity forgot to uninstall you.")
    grant_gameplay_milestones(player)
    update_referral_milestones(player)
    player.refresh_from_db()
    return TickResult(capped_elapsed, attention, belief, 0, max(0, player.gems - gems_before), float(speed))


def grant_gameplay_milestones(player: Player) -> None:
    """Award one-time cosmetic Gems for normal play milestones."""
    for threshold, amount in [(1_000, 1), (10_000, 2)]:
        if player.lifetime_attention >= threshold:
            player.grant_gems(amount, f"milestone:attention:{threshold}", f"Milestone: {threshold:,} lifetime Attention harvested.")

    for threshold, amount in [(100, 1), (1_000, 3)]:
        if player.lifetime_belief >= threshold:
            player.grant_gems(amount, f"milestone:belief:{threshold}", f"Milestone: {threshold:,} lifetime Belief condensed.")

    for threshold, amount in [(10, 1), (100, 2), (1_000, 5)]:
        if player.lifetime_hosts >= threshold or player.hosts >= threshold:
            player.grant_gems(amount, f"milestone:hosts:{threshold}", f"Milestone: infected {threshold:,} Hosts without getting banned from reality.")

    total_level = player.total_generator_level + player.host_conversion_level
    for threshold, amount in [(5, 1), (10, 1), (25, 2), (50, 3), (100, 5)]:
        if total_level >= threshold:
            player.grant_gems(amount, f"milestone:upgrades:{threshold}", f"Milestone: completed {threshold} highly questionable upgrades.")



def update_referral_milestones(player: Player) -> None:
    """Promote referral status and grant cosmetic-only rewards."""
    if hasattr(player, "incoming_referral"):
        referral = player.incoming_referral
        if referral.status == Referral.ACCEPTED and player.lifetime_attention >= 100:
            referral.status = Referral.STABILIZED
            referral.stabilized_at = timezone.now()
            referral.save(update_fields=["status", "stabilized_at"])
            referral.referrer.grant_gems(2, f"referral:attention100:referrer:{player.public_id}", f"{player.handle} reached 100 Attention.")
        if referral.status == Referral.STABILIZED and player.hosts >= 10:
            referral.status = Referral.ACTIVE
            referral.active_at = timezone.now()
            referral.save(update_fields=["status", "active_at"])
            referral.referrer.grant_gems(3, f"referral:hosts10:referrer:{player.public_id}", f"{player.handle} reached 10 Hosts.")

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
                "output_resource": generator.output_resource,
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
                "lifetime_attention": player.lifetime_attention,
                "lifetime_belief": player.lifetime_belief,
                "lifetime_hosts": player.lifetime_hosts,
                "virality": float(player.virality),
                "resistance": player.resistance,
            },
        },
        "generators": generators,
        "cosmetics": cosmetics,
        "referrals": referrals,
        "feed": feed,
        "economy": {
            "host_speed_multiplier": float(host_speed_multiplier(player)),
            "host_efficiency": float(player.host_efficiency),
            "host_conversion_level": player.host_conversion_level,
            "host_conversion_cost": host_conversion_cost(player),
            "copy": {
                "attention": "Humans have noticed the thought.",
                "belief": "Humans are now repeating the thought unprompted.",
                "hosts": "Humans carrying the infection.",
                "gems": "Condensed friendship residue. Cosmetic only. Legally useless.",
            },
        },
        "tick": tick.__dict__ if tick else None,
    }
