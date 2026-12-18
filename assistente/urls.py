from django.urls import path

from . import views

app_name = "assistente"
urlpatterns = [
    path("assistente/mensagem/", views.chat, name="chat"),
    path("assistente/historico/", views.historico, name="historico"),
    path("assistente/reiniciar/", views.reiniciar, name="reiniciar"),
    path("whatsapp/webhook/", views.whatsapp_webhook, name="whatsapp_webhook"),
    path("oficina/", views.oficina, name="oficina"),
    path("oficina/carrinho/", views.oficina_carrinho, name="oficina_carrinho"),
    path("oficina/rastreio/", views.oficina_rastreio, name="oficina_rastreio"),
]
