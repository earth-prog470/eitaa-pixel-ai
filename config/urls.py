from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from django.urls import path
from django.views.generic import TemplateView

from apps.studio.views import home


def health_check(request):
    return JsonResponse({"status": "ok"})

urlpatterns = [
    path("", home, name="home"),
    path("health/", health_check, name="health"),
    path(
        "studio/",
        TemplateView.as_view(template_name="studio/coming_soon.html"),
        name="studio",
    ),
    path("admin/", admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "config.views.custom_404"
