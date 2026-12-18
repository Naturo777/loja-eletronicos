from django.core.management.base import BaseCommand

from loja import correios
from loja.models import Pedido
from loja.servicos import sincronizar_correios, usa_correios


class Command(BaseCommand):
    help = "Consulta a API Rastro dos Correios para os pedidos enviados e ainda não entregues."

    def handle(self, *args, **opts):
        if not correios.ativo():
            self.stderr.write("Correios não configurados: preencha CORREIOS_USUARIO, "
                              "CORREIOS_CODIGO_ACESSO e CORREIOS_CARTAO_POSTAGEM no .env.")
            return
        abertos = Pedido.objects.filter(status__in=["enviado", "transito"], transportadora__icontains="correios")
        ok = falhas = novos = 0
        for pedido in abertos:
            if not usa_correios(pedido):
                continue
            try:
                novos += sincronizar_correios(pedido, forcar=True)
                ok += 1
            except correios.CorreiosErro as e:
                falhas += 1
                self.stderr.write(f"{pedido.codigo} ({pedido.codigo_rastreio}): {e}")
        self.stdout.write(self.style.SUCCESS(
            f"{ok} pedido(s) consultado(s), {novos} evento(s) novo(s), {falhas} falha(s)."))
