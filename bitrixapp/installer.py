from typing import Optional

from django.conf import settings
from oauth_client.models import Integration
from oauth_client.utils import lock_integration, unlock_integration

from bitrixapp.bitrix24 import get_api, Bitrix24
from bitrixapp.sync import sync_from_integration
from bitrixapp.tasks import setup_integration_task
from bitrixapp.utils import report


class Installer:
    """
    Порядок установки:

    - блокировка интеграции
    - установка или обновление полей, встроек и вебхуков
    - разблокировка интеграции
    - синхронизация всех сущностей, прописанных в ``BITRIXAPP_CONFIG.sync`` и
      параметре ``sync_on_install``. Не рекомендуется добавлять сущности,
      могущие вызвать сильную нагрузку

    При неудачной блокировке задача установки перезапускается в соответствии с
    настройками из ``BITRIXAPP_CONFIG``
    """
    sync_on_install = [
        'crm_lead_userfield', 'crm_company_userfield', 'crm_contact_userfield',
        'crm_currency', 'crm_deal_userfield', 'crm_dealcategory',
        'crm_measure', 'crm_status', 'user', 'department', 'crm_category',
        'crm_type', 'crm_item_field'
    ]

    def install(self, integration: Integration, retry: Optional[int] = None
                ) -> None:
        if not lock_integration(integration):
            self.retry_later(integration, retry)
            return

        api = get_api(integration)
        self.configure_bitrix(integration, api)

        unlock_integration(integration)

        self.sync_entities(integration)

    def retry_later(self, integration: Integration, retry: Optional[int]
                    ) -> None:
        CONFIG = settings.BITRIXAPP_CONFIG
        if retry is None:  # default
            retry = CONFIG.setup_integration_retry_attempts
        if retry > 0:
            setup_integration_task.apply_async(
                kwargs={'integration_id': integration.id,
                        'retry': retry - 1},
                countdown=CONFIG.setup_integration_retry_countdown)

    def configure_bitrix(self, integration: Integration, api: Bitrix24
                         ) -> None:
        try:
            api.ensure_field_set()
        except Exception as e:
            report(f'Не удалось настроить поля для {integration}',
                   level='error', extra={'e': e})
        try:
            api.ensure_placement_set()
        except Exception as e:
            report(f'Не удалось настроить встройки для {integration}',
                   level='error', extra={'e': e})
        try:
            api.ensure_webhook_set()
        except Exception as e:
            report(f'Не удалось настроить вебхуки для {integration}',
                   level='error', extra={'e': e})

    def sync_entities(self, integration: Integration) -> None:
        # sync - это SyncMapping, словарь вида {'entity': SyncConfig(order=0)}
        sync = settings.BITRIXAPP_CONFIG.sync
        entities = sorted(sync.keys(), key=lambda entity: sync[entity].order)
        for entity in entities:
            if entity in self.sync_on_install:
                sync_from_integration(entity=entity, integration=integration)
