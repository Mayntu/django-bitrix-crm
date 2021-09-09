from django.apps import AppConfig


class BitrixappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'bitrixapp'

    def ready(self):
        super().ready()
        from .checks import import_paths_check  # noqa
