"""Django admin registrations."""
from django.contrib import admin

from .models import Cosmetic, DeviceInstall, GemLedger, Generator, Player, PlayerCosmetic, PlayerGenerator, Referral


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    """Admin view for players."""

    list_display = ("handle", "strain_name", "referral_code", "hosts", "gems", "created_at")
    search_fields = ("handle", "strain_name", "referral_code", "public_id")
    readonly_fields = ("public_id", "created_at", "updated_at")


admin.site.register(DeviceInstall)
admin.site.register(Generator)
admin.site.register(PlayerGenerator)
admin.site.register(Referral)
admin.site.register(Cosmetic)
admin.site.register(PlayerCosmetic)
admin.site.register(GemLedger)
