from typing import Optional

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.utils.module_loading import import_string


def get_email_connection(integration_settings: 'IntegrationSettings'
                         ) -> Optional[BaseEmailBackend]:
    if integration_settings.email_support:
        klass = import_string(settings.EMAIL_BACKEND)
        connection = klass(**integration_settings.email_support_config)
        return connection
    return None


def get_from_email(integration_settings: 'IntegrationSettings') -> str:
    config = integration_settings.email_support_config
    site = getattr(integration_settings, 'site', None)
    if site:
        domain = site.domain
    else:
        domain = integration_settings.integration.app_url.split('://')[-1]
    default = f'no-reply@{domain}'
    from_email = config.get('from_email', default)
    return from_email
