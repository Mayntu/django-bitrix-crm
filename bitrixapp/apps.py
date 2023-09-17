from django.apps import AppConfig
from django.conf import settings
from django.utils.module_loading import import_string


class BitrixappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'bitrixapp'

    def ready(self):
        super().ready()

        from .checks import import_paths_check  # noqa
        from .signals import bizproc_signals_receiver

        for signal_config in settings.BITRIXAPP_CONFIG.signals:
            signal = import_string(signal_config.signal)
            signal.connect(bizproc_signals_receiver)
