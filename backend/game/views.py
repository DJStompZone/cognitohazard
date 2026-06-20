"""API views for the Cognitohazard MVP."""
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import cache_page
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import Player
from .serializers import BootstrapSerializer, CosmeticSerializer, MutationSerializer, PlayerActionSerializer, RenameSerializer, UpgradeSerializer
from .services import apply_tick, bootstrap_player, buy_cosmetic, mutate_player, serialize_state, upgrade_generator


def _player_from_serializer(serializer: PlayerActionSerializer) -> Player:
    """Look up a player from a validated action serializer."""
    return get_object_or_404(Player, public_id=serializer.validated_data["player_id"])


@api_view(["GET"])
def health(_request):
    """Return a lightweight health check."""
    return Response({"ok": True, "service": "Cognitohazard 😈 API"})


@api_view(["POST"])
def bootstrap(request):
    """Create or resume a pseudonymous player install."""
    serializer = BootstrapSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    player, created = bootstrap_player(
        install_id=data["install_id"],
        referral_code=data.get("referral_code") or None,
        handle=data.get("handle") or None,
    )
    tick = apply_tick(player)
    payload = serialize_state(player, tick)
    payload["created"] = created
    return Response(payload, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


@api_view(["POST"])
def state(request):
    """Return the current player state after applying elapsed production."""
    serializer = PlayerActionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    player = _player_from_serializer(serializer)
    tick = apply_tick(player)
    return Response(serialize_state(player, tick))


@api_view(["POST"])
def upgrade(request):
    """Buy one generator level."""
    serializer = UpgradeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    player = _player_from_serializer(serializer)
    try:
        upgrade_generator(player, serializer.validated_data["code"])
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(serialize_state(player))


@api_view(["POST"])
def mutate(request):
    """Purchase and apply a virality mutation."""
    serializer = MutationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    player = _player_from_serializer(serializer)
    try:
        mutate_player(player, serializer.validated_data["mutation"])
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(serialize_state(player))


@api_view(["POST"])
def buy(request):
    """Purchase a cosmetic-only upgrade with Gems."""
    serializer = CosmeticSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    player = _player_from_serializer(serializer)
    try:
        buy_cosmetic(player, serializer.validated_data["sku"])
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(serialize_state(player))


@api_view(["POST"])
def rename(request):
    """Update player-facing names."""
    serializer = RenameSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    player = _player_from_serializer(serializer)
    handle = serializer.validated_data.get("handle")
    strain_name = serializer.validated_data.get("strain_name")
    changed = []
    if handle:
        player.handle = handle[:48]
        changed.append("handle")
    if strain_name:
        player.strain_name = strain_name[:48]
        changed.append("strain_name")
    if changed:
        changed.append("updated_at")
        player.save(update_fields=changed)
    return Response(serialize_state(player))


@api_view(["GET"])
@cache_page(10)
def leaderboard(_request):
    """Return top strains by hosts."""
    players = Player.objects.order_by("-hosts", "-belief")[:20]
    return Response(
        [
            {
                "handle": player.handle,
                "strain_name": player.strain_name,
                "hosts": player.hosts,
                "belief": player.belief,
                "virality": float(player.virality),
            }
            for player in players
        ]
    )
