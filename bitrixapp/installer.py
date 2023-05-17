import logging
from typing import Optional

from django.conf import settings
from oauth_client.models import Integration
from oauth_client.utils import lock_integration, unlock_integration

from bitrixapp.bitrix24 import get_api, Bitrix24
from bitrixapp.services import get_bitrix_users_for_newsletter
from bitrixapp.sync import sync_from_integration
from bitrixapp.tasks import setup_integration_task

logger = logging.getLogger(__name__)


class Installer:
    """
    Порядок установки:

    - блокировка интеграции
    - конфигурация битрикс:
        - регистрация чата поддержки
        - добавление или обновление полей
        - добавление или обновление встроек
        - добавление или обновление вебхуков
        - рассылка сообщений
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

        # для отправки нужны синхронизированные юзеры, чтобы не делать
        # синхронизацию два раза запускаем после sync_entities
        self.send_welcome_message(integration)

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
            self.register_support_chat(integration)
        except Exception as e:
            logger.error(f'Не удалось подключить чат поддержки для {integration}',
                         extra={'e': e, 'integration': integration})

        try:
            api.ensure_field_types()
        except Exception as e:
            logger.error(f'Не удалось настроить типы полей для {integration}',
                         extra={'e': e, 'integration': integration})

        try:
            api.ensure_field_set()
        except Exception as e:
            logger.error(f'Не удалось настроить поля для {integration}',
                         extra={'e': e, 'integration': integration})

        try:
            api.ensure_placement_set()
        except Exception as e:
            logger.error(f'Не удалось настроить встройки для {integration}',
                         extra={'e': e, 'integration': integration})

        try:
            api.ensure_webhook_set()
        except Exception as e:
            logger.error(f'Не удалось настроить вебхуки для {integration}',
                         extra={'e': e, 'integration': integration})

    def register_support_chat(self, integration: Integration) -> None:
        code = getattr(settings, 'SUPPORT_CHAT_CODE', '')
        if not code:
            return

        api = get_api(integration)
        params = {'CODE': code}
        response = api.call('imopenlines.network.join', params)

    def sync_entities(self, integration: Integration) -> None:
        # sync - это SyncMapping, словарь вида {'entity': SyncConfig(order=0)}
        sync = settings.BITRIXAPP_CONFIG.sync
        entities = sorted(sync.keys(), key=lambda entity: sync[entity].order)
        for entity in entities:
            if entity in self.sync_on_install:
                sync_from_integration(entity=entity, integration=integration)

    def send_welcome_message(self, integration: Integration) -> None:
        support_chat_code = getattr(settings, 'SUPPORT_CHAT_CODE', '')
        support_chat_welcome = getattr(settings, 'SUPPORT_CHAT_WELCOME', '')
        system_notify_welcome = getattr(settings, 'SYSTEM_NOTIFY_WELCOME', '')

        api = get_api(integration)
        bitrix_users = get_bitrix_users_for_newsletter(integration)
        for bitrix_user in bitrix_users:
            chat_used = False

            if support_chat_code and support_chat_welcome:
                try:
                    response = api.call('imopenlines.network.message.add', {
                        'CODE': support_chat_code,
                        'USER_ID': bitrix_user.bx_id,
                        'MESSAGE': support_chat_welcome,
                    })
                    chat_used = response.get('result', False)
                # может упасть обновление токена, если прав не будет
                # TODO уточнить класс исключения
                except Exception as e:
                    pass

            if not chat_used and system_notify_welcome:
                try:
                    response = api.call('im.notify.system.add', {
                        'USER_ID': bitrix_user.bx_id,
                        'MESSAGE': system_notify_welcome,
                    })
                # может упасть обновление токена, если прав не будет
                # TODO уточнить класс исключения
                except Exception as e:
                    pass
