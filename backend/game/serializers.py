"""DRF serializers for request validation."""
from rest_framework import serializers


class BootstrapSerializer(serializers.Serializer):
    """Validate player bootstrap requests."""

    install_id = serializers.CharField(min_length=12, max_length=256)
    referral_code = serializers.CharField(required=False, allow_blank=True, max_length=16)
    handle = serializers.CharField(required=False, allow_blank=True, max_length=48)


class PlayerActionSerializer(serializers.Serializer):
    """Validate requests that only need a player ID."""

    player_id = serializers.UUIDField()


class UpgradeSerializer(PlayerActionSerializer):
    """Validate generator upgrade requests."""

    code = serializers.SlugField(max_length=64)


class MutationSerializer(PlayerActionSerializer):
    """Validate mutation requests."""

    mutation = serializers.SlugField(max_length=64)


class CosmeticSerializer(PlayerActionSerializer):
    """Validate cosmetic purchase requests."""

    sku = serializers.SlugField(max_length=64)


class RenameSerializer(PlayerActionSerializer):
    """Validate handle/strain rename requests."""

    handle = serializers.CharField(required=False, allow_blank=True, max_length=48)
    strain_name = serializers.CharField(required=False, allow_blank=True, max_length=48)
