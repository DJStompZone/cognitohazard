"""API routes for Cognitohazard."""
from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health, name="health"),
    path("auth/register/", views.register, name="register"),
    path("auth/login/", views.login, name="login"),
    path("auth/logout/", views.logout, name="logout"),
    path("auth/me/", views.me, name="me"),
    path("game/state/", views.state, name="state"),
    path("game/tick/", views.state, name="tick"),
    path("game/generators/<slug:unused>/upgrade/", views.upgrade, name="upgrade-restful"),
    path("upgrade/", views.upgrade, name="upgrade"),
    path("mutate/", views.mutate, name="mutate"),
    path("buy/", views.buy, name="buy"),
    path("rename/", views.rename, name="rename"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
]
