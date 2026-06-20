"""Root URL configuration for Cognitohazard."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("game.urls")),
]
