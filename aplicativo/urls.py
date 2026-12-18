from django.urls import path

from . import views

app_name = "aplicativo"
urlpatterns = [
    path("manifest.webmanifest", views.manifest, name="manifest"),
    path("sw.js", views.service_worker, name="sw"),
    path("app/offline/", views.offline, name="offline"),
    path("app/pedidos/", views.meus_pedidos, name="meus_pedidos"),
    path("app/push/chave/", views.push_chave, name="push_chave"),
    path("app/push/inscrever/", views.push_inscrever, name="push_inscrever"),
    path("app/push/cancelar/", views.push_cancelar, name="push_cancelar"),
]
