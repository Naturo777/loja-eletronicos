from django.conf import settings
from django.core.management.base import BaseCommand

from aplicativo.icones import gerar


class Command(BaseCommand):
    help = "Gera os ícones PNG do app da Lumi em static/aplicativo/icones/."

    def handle(self, *args, **opts):
        nomes = gerar(settings.BASE_DIR / "static" / "aplicativo" / "icones")
        self.stdout.write(self.style.SUCCESS("Ícones: " + ", ".join(nomes)))
