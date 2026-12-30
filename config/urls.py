from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.http import JsonResponse
from django.urls import include, path

from apps.studio.views import (
    generate_image,
    generated_image,
    home,
    studio_dashboard,
)


def health_check(request):
    return JsonResponse({"status": "ok"})

urlpatterns = [
    path("", home, name="home"),
    path("health/", health_check, name="health"),
    path("studio/", studio_dashboard, name="studio"),
    path(
        "v1/images/generations",
        generate_image,
        {"operation": "text-to-image"},
        name="image-generation",
    ),
    path(
        "v1/images/edits",
        generate_image,
        {"operation": "image-to-image"},
        name="image-edit",
    ),
    path(
        "generated/<uuid:image_id>/",
        generated_image,
        name="generated-image",
    ),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("admin/", admin.site.urls),

    path("accounts/", include("apps.accounts.urls")),
]

handler404 = "config.views.custom_404"
