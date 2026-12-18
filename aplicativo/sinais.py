"""Dispara o aviso push quando o status de um pedido muda (painel, Correios ou admin)."""
from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from loja.models import Pedido

from . import push


@receiver(pre_save, sender=Pedido)
def guardar_status_anterior(sender, instance, **kwargs):
    if instance.pk:
        instance._status_anterior = (Pedido.objects.filter(pk=instance.pk)
                                     .values_list("status", flat=True).first())


@receiver(post_save, sender=Pedido)
def avisar_mudanca(sender, instance, created, **kwargs):
    anterior = getattr(instance, "_status_anterior", None)
    if created or anterior is None or anterior == instance.status or not push.ativo():
        return
    transaction.on_commit(lambda: push.avisar_pedido(instance))
