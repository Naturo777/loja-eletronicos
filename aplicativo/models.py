from django.db import models

from loja.models import Pedido


class InscricaoPush(models.Model):
    """Um aparelho (navegador ou app instalado) que pediu avisos de um ou mais pedidos."""
    endpoint = models.URLField(max_length=600, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=60)
    pedidos = models.ManyToManyField(Pedido, related_name="inscricoes_push", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    ultimo_envio = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "inscrição de notificação"
        verbose_name_plural = "inscrições de notificação"

    def __str__(self):
        return self.endpoint[:60]

    def como_dict(self):
        return {"endpoint": self.endpoint, "keys": {"p256dh": self.p256dh, "auth": self.auth}}
