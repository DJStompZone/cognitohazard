"""API views for the Cognitohazard MVP."""
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .models import Player
from .serializers import CosmeticSerializer, LoginSerializer, MutationSerializer, RegisterSerializer, RenameSerializer, UpgradeSerializer
from .services import apply_tick, buy_cosmetic, convert_hosts, get_or_create_player_for_user, mutate_player, register_account, serialize_state, upgrade_generator, upgrade_host_conversion, upgrade_host_efficiency


def _auth_payload(user, player, token=None):
    payload = {"user": {"id": user.id, "username": user.username, "email": user.email}, "player": serialize_state(player)["player"]}
    if token:
        payload["token"] = token.key
    return payload


@api_view(["GET"])
@permission_classes([AllowAny])
def health(_request):
    """Return a lightweight health check."""
    return Response({"ok": True, "service": "Cognitohazard 😈 API"})


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    """Create a user account and owned player state."""
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    try:
        user, player = register_account(
            username=data["username"],
            email=data.get("email") or "",
            password=data["password"],
            referral_code=data.get("referral_code") or "",
            handle=data.get("handle") or "",
        )
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    token, _ = Token.objects.get_or_create(user=user)
    return Response(_auth_payload(user, player, token), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    """Exchange credentials for a DRF token."""
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.validated_data["user"]
    player = get_or_create_player_for_user(user)
    token, _ = Token.objects.get_or_create(user=user)
    return Response(_auth_payload(user, player, token))


@api_view(["POST"])
def logout(request):
    """Invalidate the current token."""
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
def me(request):
    """Return the current authenticated user and player summary."""
    player = get_or_create_player_for_user(request.user)
    return Response(_auth_payload(request.user, player))


@api_view(["GET", "POST"])
def state(request):
    """Return authenticated player's current state after elapsed production."""
    player = get_or_create_player_for_user(request.user)
    tick = apply_tick(player)
    return Response(serialize_state(player, tick))


@api_view(["POST"])
def upgrade(request, unused=None):
    """Buy one generator level for the authenticated player."""
    serializer = UpgradeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    player = get_or_create_player_for_user(request.user)
    try:
        upgrade_generator(player, serializer.validated_data.get("code") or unused)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(serialize_state(player))


@api_view(["POST"])
def convert(request):
    """Spend Attention and Belief to create Hosts for the authenticated player."""
    player = get_or_create_player_for_user(request.user)
    try:
        gained = convert_hosts(player)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    payload = serialize_state(player)
    payload["converted_hosts"] = gained
    return Response(payload)


@api_view(["POST"])
def host_conversion_upgrade(request):
    """Improve Hosts gained per conversion."""
    player = get_or_create_player_for_user(request.user)
    try:
        upgrade_host_conversion(player)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(serialize_state(player))


@api_view(["POST"])
def host_efficiency_upgrade(request):
    """Improve server-side simulated speed from Hosts."""
    player = get_or_create_player_for_user(request.user)
    try:
        upgrade_host_efficiency(player)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(serialize_state(player))


@api_view(["POST"])
def mutate(request):
    """Purchase and apply a virality mutation."""
    serializer = MutationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    player = get_or_create_player_for_user(request.user)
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
    player = get_or_create_player_for_user(request.user)
    try:
        buy_cosmetic(player, serializer.validated_data["sku"])
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(serialize_state(player))


@api_view(["POST"])
def rename(request):
    """Update authenticated player's public names."""
    serializer = RenameSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    player = get_or_create_player_for_user(request.user)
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
@permission_classes([AllowAny])
def leaderboard(_request):
    """Return top strains by hosts. Public by design."""
    players = Player.objects.order_by("-hosts", "-belief")[:20]
    return Response([
        {"handle": p.handle, "strain_name": p.strain_name, "hosts": p.hosts, "belief": p.belief, "virality": float(p.virality)}
        for p in players
    ])
