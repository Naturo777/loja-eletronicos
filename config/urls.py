from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("painel/", include("painel.urls")),
    path("", include("aplicativo.urls")),
    path("", include("assistente.urls")),
    path("", include("loja.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
