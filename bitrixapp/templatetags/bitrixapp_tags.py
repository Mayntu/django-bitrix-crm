from django import template
from django.conf import settings

register = template.Library()

@register.filter
def get_signal_label(signal_name):
    for signal_config in settings.BITRIXAPP_CONFIG.signals:
        if signal_config.name == signal_name:
            return signal_config.label
    return signal_name
