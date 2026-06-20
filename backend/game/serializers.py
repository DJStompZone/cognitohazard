"""DRF serializers for request validation."""
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import serializers


class RegisterSerializer(serializers.Serializer):
    """Validate account registration requests."""

    username = serializers.CharField(min_length=3, max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(min_length=8, max_length=128, write_only=True)
    referral_code = serializers.CharField(required=False, allow_blank=True, max_length=16)
    handle = serializers.CharField(required=False, allow_blank=True, max_length=48)

    def validate_username(self, value):
        username = value.strip()
        if User.objects.filter(username__iexact=username).exists():
            raise serializers.ValidationError("That username is already propagating.")
        return username


class LoginSerializer(serializers.Serializer):
    """Validate login credentials."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if not user:
            raise serializers.ValidationError("Invalid credentials.")
        attrs["user"] = user
        return attrs


class UpgradeSerializer(serializers.Serializer):
    """Validate generator upgrade requests."""

    code = serializers.SlugField(max_length=64, required=False)


class MutationSerializer(serializers.Serializer):
    """Validate mutation requests."""

    mutation = serializers.SlugField(max_length=64)


class CosmeticSerializer(serializers.Serializer):
    """Validate cosmetic purchase requests."""

    sku = serializers.SlugField(max_length=64)


class RenameSerializer(serializers.Serializer):
    """Validate handle/strain rename requests."""

    handle = serializers.CharField(required=False, allow_blank=True, max_length=48)
    strain_name = serializers.CharField(required=False, allow_blank=True, max_length=48)
