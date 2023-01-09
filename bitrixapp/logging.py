def setup_bitrixapp_logging(config: dict) -> dict:
    """
    Ожидается передача django.utils.log.DEFAULT_LOGGING или аналога
    """
    config.setdefault('handlers', {})
    config['handlers'].update({
        'debug_console': {
            'level': 'DEBUG',
            'filters': ['require_debug_true'],
            'class': 'logging.StreamHandler',
        },
        'production_console': {
            'level': 'DEBUG',
            'filters': ['require_debug_false'],
            'class': 'logging.StreamHandler',
        },
    })
    config.setdefault('loggers', {})
    config['loggers'].update({
        'bitrixapp': {
            'handlers': ['debug_console', 'production_console'],
            'level': 'DEBUG',
        },
        'drf': {
            'handlers': ['debug_console', 'production_console'],
            'level': 'DEBUG',
        },
        'pybitrix': {
            'handlers': ['debug_console', 'production_console'],
            'level': 'DEBUG',
        },
    })
    return config
