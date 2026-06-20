"""Game app configuration."""
from django.apps import AppConfig


class GameConfig(AppConfig):
    """Configure the Cognitohazard game app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "game"
