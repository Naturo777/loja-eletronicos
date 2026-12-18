from django.apps import AppConfig


class AplicativoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "aplicativo"
    verbose_name = "App da Lumi"

    def ready(self):
        from . import sinais  # noqa: F401
