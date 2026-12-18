from django.contrib import admin

from .models import InscricaoPush


@admin.register(InscricaoPush)
class InscricaoPushAdmin(admin.ModelAdmin):
    list_display = ("__str__", "criado_em", "ultimo_envio")
    filter_horizontal = ("pedidos",)
