"""API routes for Cognitohazard."""
from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health, name="health"),
    path("bootstrap/", views.bootstrap, name="bootstrap"),
    path("state/", views.state, name="state"),
    path("upgrade/", views.upgrade, name="upgrade"),
    path("mutate/", views.mutate, name="mutate"),
    path("buy/", views.buy, name="buy"),
    path("rename/", views.rename, name="rename"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
]
