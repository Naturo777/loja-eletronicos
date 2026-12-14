from django.core.management.base import BaseCommand

from painel.planilha import gerar


class Command(BaseCommand):
    help = "Gera a planilha de estoque, vendas e lucros/déficits do dia (agende para rodar diariamente)."

    def handle(self, *args, **opts):
        self.stdout.write(self.style.SUCCESS(f"Planilha gerada: {gerar()}"))
