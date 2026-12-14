from django.conf import settings
from django.core.management.base import BaseCommand

from loja.ilustracoes import desenho
from loja.models import Produto


class Command(BaseCommand):
    help = "Gera as ilustrações SVG dos produtos em static/img/produtos/"

    def handle(self, *args, **opts):
        pasta = settings.BASE_DIR / "static" / "img" / "produtos"
        pasta.mkdir(parents=True, exist_ok=True)
        n = 0
        for p in Produto.objects.select_related("categoria"):
            (pasta / f"{p.slug}.svg").write_text(desenho(p), encoding="utf-8")
            n += 1
        self.stdout.write(self.style.SUCCESS(f"{n} ilustrações geradas em {pasta}"))
