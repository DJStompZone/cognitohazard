"""Persistence models for the Cognitohazard idle/referral loop."""
from __future__ import annotations

from decimal import Decimal
import hashlib
import secrets
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Player(models.Model):
    """A player-owned strain and persistent game state.

    New MVP accounts are attached to Django users. ``user`` stays nullable as a
    transitional migration path so legacy anonymous browser-install rows are not
    destroyed; active gameplay now derives Player from request.user.
    """

    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="player")
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    handle = models.CharField(max_length=48, default="Fresh Host")
    strain_name = models.CharField(max_length=48, default="Unlicensed Thought")
    referral_code = models.CharField(max_length=16, unique=True, db_index=True)
    referred_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="direct_hosts")
    attention = models.BigIntegerField(default=0)
    belief = models.BigIntegerField(default=0)
    hosts = models.BigIntegerField(default=1)
    reach = models.BigIntegerField(default=5)
    gems = models.IntegerField(default=0)
    total_gems_earned = models.IntegerField(default=0)
    lifetime_attention = models.BigIntegerField(default=0)
    lifetime_belief = models.BigIntegerField(default=0)
    lifetime_hosts = models.BigIntegerField(default=1)
    host_conversion_level = models.PositiveIntegerField(default=0)
    host_efficiency = models.DecimalField(max_digits=5, decimal_places=3, default=Decimal("0.250"))
    virality = models.DecimalField(max_digits=8, decimal_places=3, default=Decimal("1.000"))
    resistance = models.IntegerField(default=0)
    last_tick_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-hosts", "-belief", "handle"]

    def save(self, *args, **kwargs):
        """Assign a referral code before first save."""
        if not self.referral_code:
            self.referral_code = self.make_referral_code()
        super().save(*args, **kwargs)

    @staticmethod
    def make_referral_code() -> str:
        """Create a compact, human-shareable referral code."""
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        return "".join(secrets.choice(alphabet) for _ in range(8))

    @property
    def total_generator_level(self) -> int:
        """Return the player's combined generator levels."""
        return sum(instance.level for instance in self.generators.select_related("generator"))

    def grant_gems(self, amount: int, source: str, description: str, metadata: dict | None = None) -> bool:
        """Grant gems once per source key.

        Args:
            amount: Positive number of cosmetic Gems to grant.
            source: Unique source key for idempotency.
            description: Human-readable reason shown in the client feed.
            metadata: Optional structured context.

        Returns:
            True when a new grant was created, otherwise False.
        """
        if amount <= 0:
            return False
        grant, created = GemLedger.objects.get_or_create(
            player=self,
            source=source,
            defaults={"amount": amount, "description": description, "metadata": metadata or {}},
        )
        if created:
            self.gems += amount
            self.total_gems_earned += amount
            self.save(update_fields=["gems", "total_gems_earned", "updated_at"])
        return created


class DeviceInstall(models.Model):
    """Deprecated browser-install identity retained only for safe legacy data migration."""

    fingerprint_hash = models.CharField(max_length=64, unique=True, db_index=True)
    player = models.OneToOneField(Player, on_delete=models.CASCADE, related_name="device")
    created_at = models.DateTimeField(auto_now_add=True)

    @staticmethod
    def hash_install_id(install_id: str) -> str:
        """Hash a frontend-generated install ID before persistence."""
        normalized = install_id.strip().encode("utf-8")
        return hashlib.sha256(normalized).hexdigest()


class Generator(models.Model):
    """A purchasable infection vector that fills bars and emits Attention."""

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=64)
    description = models.CharField(max_length=240)
    base_output = models.PositiveIntegerField(default=1)
    base_seconds = models.PositiveIntegerField(default=5)
    base_cost = models.PositiveIntegerField(default=10)
    output_resource = models.CharField(max_length=16, choices=[("attention", "Attention"), ("belief", "Belief")], default="attention")
    unlock_hosts = models.PositiveIntegerField(default=0)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "base_cost"]

    def cost_for_level(self, level: int) -> int:
        """Calculate the Attention cost for the next upgrade."""
        if level <= 0:
            return self.base_cost
        return int(Decimal(self.base_cost) * (Decimal("1.42") ** level))

    def output_for_level(self, level: int, virality: Decimal) -> int:
        """Calculate resource emitted on each completed bar."""
        if level <= 0:
            return 0
        multiplier = virality if self.output_resource == "attention" else Decimal("1.000")
        scaled = Decimal(self.base_output) * Decimal(level) * (Decimal("1.11") ** max(level - 1, 0)) * multiplier
        return max(1, int(scaled))


class PlayerGenerator(models.Model):
    """A player's owned level for a generator."""

    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="generators")
    generator = models.ForeignKey(Generator, on_delete=models.CASCADE, related_name="owners")
    level = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("player", "generator")]
        ordering = ["generator__sort_order"]


class Referral(models.Model):
    """A referral edge between a referrer and a new host."""

    ACCEPTED = "accepted"
    STABILIZED = "stabilized"
    ACTIVE = "active"
    STATUS_CHOICES = [
        (ACCEPTED, "Accepted"),
        (STABILIZED, "Stabilized"),
        (ACTIVE, "Active Carrier"),
    ]

    referrer = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="outgoing_referrals")
    referred_player = models.OneToOneField(Player, on_delete=models.CASCADE, related_name="incoming_referral")
    fingerprint_hash = models.CharField(max_length=64, db_index=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=ACCEPTED)
    created_at = models.DateTimeField(auto_now_add=True)
    stabilized_at = models.DateTimeField(null=True, blank=True)
    active_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [("referrer", "fingerprint_hash")]
        ordering = ["-created_at"]


class Cosmetic(models.Model):
    """A cosmetic-only reward purchasable with Gems."""

    sku = models.SlugField(unique=True)
    name = models.CharField(max_length=64)
    description = models.CharField(max_length=220)
    cost = models.PositiveIntegerField(default=1)
    category = models.CharField(max_length=32, default="strain")
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "cost", "name"]


class PlayerCosmetic(models.Model):
    """A cosmetic owned by a player."""

    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="owned_cosmetics")
    cosmetic = models.ForeignKey(Cosmetic, on_delete=models.CASCADE, related_name="owners")
    equipped = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("player", "cosmetic")]


class GemLedger(models.Model):
    """Idempotent record of Gem awards."""

    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="gem_ledger")
    source = models.CharField(max_length=128)
    amount = models.IntegerField()
    description = models.CharField(max_length=240)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("player", "source")]
        ordering = ["-created_at"]
