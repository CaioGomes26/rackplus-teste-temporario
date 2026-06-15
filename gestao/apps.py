from django.apps import AppConfig


class GestaoConfig(AppConfig):
    name = 'gestao'

    def ready(self):
        from . import signals  # noqa: F401
