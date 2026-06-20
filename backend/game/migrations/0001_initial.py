# Generated for Cognitohazard MVP.
from decimal import Decimal
import uuid

from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Cosmetic",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sku", models.SlugField(unique=True)),
                ("name", models.CharField(max_length=64)),
                ("description", models.CharField(max_length=220)),
                ("cost", models.PositiveIntegerField(default=1)),
                ("category", models.CharField(default="strain", max_length=32)),
                ("sort_order", models.PositiveIntegerField(default=0)),
            ],
            options={"ordering": ["sort_order", "cost", "name"]},
        ),
        migrations.CreateModel(
            name="Generator",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.SlugField(unique=True)),
                ("name", models.CharField(max_length=64)),
                ("description", models.CharField(max_length=240)),
                ("base_output", models.PositiveIntegerField(default=1)),
                ("base_seconds", models.PositiveIntegerField(default=5)),
                ("base_cost", models.PositiveIntegerField(default=10)),
                ("unlock_hosts", models.PositiveIntegerField(default=0)),
                ("sort_order", models.PositiveIntegerField(default=0)),
            ],
            options={"ordering": ["sort_order", "base_cost"]},
        ),
        migrations.CreateModel(
            name="Player",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("handle", models.CharField(default="Fresh Host", max_length=48)),
                ("strain_name", models.CharField(default="Unlicensed Thought", max_length=48)),
                ("referral_code", models.CharField(db_index=True, max_length=16, unique=True)),
                ("attention", models.BigIntegerField(default=0)),
                ("belief", models.BigIntegerField(default=0)),
                ("hosts", models.BigIntegerField(default=1)),
                ("reach", models.BigIntegerField(default=5)),
                ("gems", models.IntegerField(default=0)),
                ("total_gems_earned", models.IntegerField(default=0)),
                ("virality", models.DecimalField(decimal_places=3, default=Decimal("1.000"), max_digits=8)),
                ("resistance", models.IntegerField(default=0)),
                ("last_tick_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("referred_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="direct_hosts", to="game.player")),
            ],
            options={"ordering": ["-hosts", "-belief", "handle"]},
        ),
        migrations.CreateModel(
            name="DeviceInstall",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("fingerprint_hash", models.CharField(db_index=True, max_length=64, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("player", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="device", to="game.player")),
            ],
        ),
        migrations.CreateModel(
            name="GemLedger",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("source", models.CharField(max_length=128)),
                ("amount", models.IntegerField()),
                ("description", models.CharField(max_length=240)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("player", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="gem_ledger", to="game.player")),
            ],
            options={"ordering": ["-created_at"], "unique_together": {("player", "source")}},
        ),
        migrations.CreateModel(
            name="PlayerCosmetic",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("equipped", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("cosmetic", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="owners", to="game.cosmetic")),
                ("player", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="owned_cosmetics", to="game.player")),
            ],
            options={"unique_together": {("player", "cosmetic")}},
        ),
        migrations.CreateModel(
            name="PlayerGenerator",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("level", models.PositiveIntegerField(default=0)),
                ("generator", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="owners", to="game.generator")),
                ("player", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="generators", to="game.player")),
            ],
            options={"ordering": ["generator__sort_order"], "unique_together": {("player", "generator")}},
        ),
        migrations.CreateModel(
            name="Referral",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("fingerprint_hash", models.CharField(db_index=True, max_length=64)),
                ("status", models.CharField(choices=[("accepted", "Accepted"), ("stabilized", "Stabilized"), ("active", "Active Carrier")], default="accepted", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("stabilized_at", models.DateTimeField(blank=True, null=True)),
                ("active_at", models.DateTimeField(blank=True, null=True)),
                ("referred_player", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="incoming_referral", to="game.player")),
                ("referrer", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="outgoing_referrals", to="game.player")),
            ],
            options={"ordering": ["-created_at"], "unique_together": {("referrer", "fingerprint_hash")}},
        ),
    ]
