from django.urls import path

from . import views

app_name = "assistente"
urlpatterns = [
    path("assistente/mensagem/", views.chat, name="chat"),
    path("whatsapp/webhook/", views.whatsapp_webhook, name="whatsapp_webhook"),
]
