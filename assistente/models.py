from django.db import models


class MensagemAtendimento(models.Model):
    """Histórico das conversas do assistente (chat do site e WhatsApp)."""

    canal = models.CharField(max_length=10, choices=[("site", "Site"), ("whatsapp", "WhatsApp")])
    contato = models.CharField(max_length=60, help_text="Sessão do site ou número do WhatsApp")
    papel = models.CharField(max_length=10, choices=[("cliente", "Cliente"), ("assistente", "Assistente")])
    texto = models.TextField()
    modo = models.CharField(max_length=10, blank=True, help_text="ia, demo ou erro")
    enviado = models.BooleanField(default=True, help_text="WhatsApp: a resposta saiu pela API?")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["criado_em", "id"]
