from datetime import timedelta
from logging import getLogger
from typing import Optional

from celery import shared_task
from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.core.signing import dumps
from django.db.models import Q
from django.utils import timezone
from django.utils.module_loading import import_string
from django.utils.timezone import localtime
from rest_framework_tracking.models import APIRequestLog

import bitrixapp.services
from bitrixapp.bitrix24 import get_api
from bitrixapp.exceptions import Bitrix24InitError
from bitrixapp.models import IntegrationSubscription, Logging, \
    NewsletterMessage
from bitrixapp.services import sync_bitrix_fields, \
    ensure_newsletter_unsubscribe_token, add_unsubscribe_link, \
    get_bitrix_users_for_newsletter, get_entity_id_from_webhook, \
    get_entity_type_id_from_webhook
from bitrixapp.sync import sync_from_integration, sync_from_webhook
from oauth_client.models import Integration

logger = getLogger(__name__)


@shared_task
def setup_integration_task(integration_id: int, retry: Optional[int] = None
                           ) -> None:
    integration = Integration.objects.get(id=integration_id)
    Installer = import_string(settings.BITRIXAPP_CONFIG.installer)
    Installer().install(integration=integration, retry=retry)


@shared_task
def sync_from_integration_task(entity: str, integration_id: int,
                               **kwargs) -> None:
    integration = Integration.objects.get(id=integration_id)
    sync_from_integration(entity=entity, integration=integration, **kwargs)


@shared_task
def sync_from_all_integrations_task(entity: str, **kwargs) -> None:
    for integration in Integration.objects.filter(is_enabled=True):
        sync_from_integration_task.delay(
            entity=entity, integration_id=integration.id, **kwargs)


@shared_task
def process_webhook_task(integration_id: int, event: str, entity_id: str,
                         entity_type_id: Optional[int], **kwargs) -> None:
    integration = Integration.objects.get(id=integration_id)
    # TODO подумать, надо ли это, по идее синхронизаторы должны и строку переварить
    if entity_id.isdigit():
        entity_id = int(entity_id)

    # {'oncrmdynamicitemupdate': {None: WebhookConfig(), 31: WebhookConfig()}}
    matrix = {}
    for wcfg in settings.BITRIXAPP_CONFIG.webhooks:
        matrix.setdefault(wcfg.event.casefold(), {})
        matrix[wcfg.event.casefold()][wcfg.entity_type_id] = wcfg

    wcfg = matrix.get(event.casefold(), {}).get(entity_type_id)
    if not wcfg:
        wcfg = matrix.get(event.casefold(), {}).get(None)
        if not wcfg:
            return

    if entity_type_id:
        kwargs['entity_type_id'] = entity_type_id

    try:
        if wcfg.handler:
            api = get_api(integration)
            handler = import_string(wcfg.handler)
            handler(api, integration, event, entity_id, **kwargs)
        elif wcfg.sync_entity:
            sync_from_webhook(
                entity=wcfg.sync_entity, integration=integration, event=event,
                external_id=entity_id, **kwargs)
    except Bitrix24InitError as e:
        # не спамим в сентри, если вебхук убился из-за нерабочей интеграции
        logger.debug(e, exc_info=True)
        return


@shared_task
def get_integration_offline_webhook(integration_id: int):
    lock = cache.lock(f'offline_webhook_{integration_id}', timeout=600)
    if not lock.acquire(blocking=False):
        return

    # TODO При использовании event.offline.get события удаляются сразу после просмотра.
    # Подумать над переходом на усложнённую схему
    # https://dev.1c-bitrix.ru/learning/course/?COURSE_ID=99&LESSON_ID=4462&LESSON_PATH=8771.5380.2461.4462
    integration = Integration.objects.get(id=integration_id)

    try:
        api = get_api(integration)
    except Bitrix24InitError as e:
        # не спамим в сентри, если вебхук убился из-за нерабочей интеграции
        logger.debug(e, exc_info=True)
        return

    response = api.call('event.offline.get')
    result = response.get('result')
    if result:
        for webhook_data in result['events']:
            # TODO по идее лучше всё-таки лочить каждый вебхук и отстреливать
            #  задачу на него, а не делать всё в одном потоке как сейчас, но
            #  тогда интеграция будет слишком быстро разлочиваться и пинать апи
            try:
                event = webhook_data['EVENT_NAME'].upper()
                entity_id = get_entity_id_from_webhook(webhook_data)
                entity_type_id = get_entity_type_id_from_webhook(webhook_data)
                process_webhook_task(integration.id, event, entity_id,
                                     entity_type_id)
            except Exception as e:
                logger.exception('webhook error', extra=webhook_data)
        lock.release()
    elif response.get('error'):
        logger.warning(f'failed to get offline webhooks for integration '
                       f'{integration_id}: {response}')
        # в случае ошибки лочим ещё на час, чтоб не валило репортами
        lock.extend(3600)


@shared_task
def start_sync_offline_webhooks():
    """
    Запуск синхронизации по крону, раз в 2 сек.
    """
    integration_ids = Integration.objects \
        .filter(is_enabled=True) \
        .values_list('id', flat=True)
    for integration_id in integration_ids:
        lock = cache.lock(f'offline_webhook_{integration_id}', timeout=600)
        if not lock.locked():
            get_integration_offline_webhook.delay(integration_id)


@shared_task
def start_bizproc_task(integration_id: int, template_bx_id: int,
                       entity_type: str, entity_bx_id: int, **kwargs):
    """
    Запускает шаблон бизнес-процесса на сущности Битрикс24, параметры которой
    переданы в аргументах. Внимание, ``entity_type`` это не числовой
    идентификатор типа сущности, а строка вида 'crm_deal'.
    """
    entity_type = entity_type.replace('crm_', '')
    params = kwargs.get('params', {})
    entity_types = {
        'deal': 'CCrmDocumentDeal',
        'lead': 'CCrmDocumentLead',
        'contact': 'CCrmDocumentContact',
        'company': 'CCrmDocumentCompany',
    }
    if entity_type not in entity_types:
        raise NotImplementedError(f'entity_type {entity_type} is not supported')

    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    params['TEMPLATE_ID'] = template_bx_id
    params['DOCUMENT_ID'] = ['crm', entity_types[entity_type], entity_bx_id]
    response = api.call('bizproc.workflow.start', params=params)
    if not response.get('result'):
        logger.warning('Failed to start bizproc', extra={'params': params,
                                                         'response': response})


@shared_task
def renew_integration_subscription_task(integration_id: int):
    # TODO подумать что делать в случае обновления цен
    integration = Integration.objects.get(id=integration_id)
    tariff = integration.subscription.auto_renewal_tariff
    data = {
        'receiver_endpoint': settings.SUBSCRIPTION_RECEIVER_ENDPOINT,
        'application_name': settings.APPLICATION_NAME,
        'application_uuid': settings.APPLICATION_UUID,
        'payer_endpoint': integration.endpoint,
        'tariff_name': tariff.name,
        'tariff_uuid': tariff.uuid,
        'tariff_validity': tariff.validity,
        'tariff_amount': tariff.amount,
        # см. WebhookSubscriptionSuccessView
        'success_webhook_base_url': integration.app_url,
        'success_webhook_token': dumps({
            'application_uuid': str(settings.APPLICATION_UUID),
            'payer_endpoint': str(integration.endpoint),
            'tariff_uuid': str(tariff.uuid),
        }),
    }
    response = bitrixapp.services.kassa_api_request(
        'api/v2/subscription/renew/', data)
    # если оплата прошла, придёт хук от кассы


@shared_task
def renew_all_integrations_subscription_task():
    """
    Ежедневный запуск, продление подписок и сброс тарифов для триала.
    Выбираются все подписки с датой окончания в день запуска и ранее.
    """
    basic_tariff = bitrixapp.services.ensure_basic_tariff()

    integrations = Integration.objects.filter(is_enabled=True)
    today = localtime(timezone.now()).date()
    subscriptions = IntegrationSubscription.objects \
        .filter(Q(auto_renewal=True) | Q(is_trial=True),
                integration__in=integrations,
                subscription_end__date__lte=today)

    for subscription in subscriptions:
        if subscription.is_trial:
            bitrixapp.services.apply_tariff(
                integration=subscription.integration, tariff=basic_tariff)
        else:
            renew_integration_subscription_task.delay(
                integration_id=subscription.integration.id)


@shared_task
def clean_logs(threshold=7):
    """
    Стирает логи и сессии старше threshold дней
    """
    threshold_datetime = timezone.now() - timedelta(days=threshold)

    Logging.objects.filter(datetime__lt=threshold_datetime).delete()
    APIRequestLog.objects.filter(requested_at__lt=threshold_datetime).delete()
    Session.objects.filter(expire_date__lt=threshold_datetime).delete()


@shared_task
def sync_bitrix_fields_task(integration_id: Optional[int] = None):
    """
    Синхронизирует поля из битрикса для использования в привязках. Работает
    только для тех типов сущностей, которые уже имеют синхронизированные поля.
    """
    if integration_id is None:
        for integration_id in Integration.objects \
                .filter(is_enabled=True, bitrix_fields__isnull=False) \
                .values_list('id', flat=True) \
                .distinct():
            sync_bitrix_fields_task.delay(integration_id=integration_id)
        return

    integration = Integration.objects.get(id=integration_id)
    for bitrix_type in integration.bitrix_types \
            .filter(bitrix_fields__isnull=False) \
            .distinct():
        sync_bitrix_fields(integration, bitrix_type, out=False)


@shared_task
def send_newsletter_message_task(message_id: int,
                                 integration_id: Optional[int] = None):
    """
    Рассылает новостные/рекламные сообщения. Рассылка делается только для
    пользователей, являющихся админами в битриксе и уже находящихся в базе
    """
    if integration_id is None:
        for integration_id in Integration.objects \
                .filter(is_enabled=True) \
                .values_list('id', flat=True):
            send_newsletter_message_task.delay(message_id=message_id,
                                               integration_id=integration_id)
        return

    support_chat_code = getattr(settings, 'SUPPORT_CHAT_CODE', '')
    message = NewsletterMessage.objects.get(id=message_id)
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    bitrix_users = get_bitrix_users_for_newsletter(integration)
    for bitrix_user in bitrix_users:
        ensure_newsletter_unsubscribe_token(bitrix_user)
        message_text = add_unsubscribe_link(message.text, bitrix_user)
        chat_used = False

        if support_chat_code:
            try:
                response = api.call('imopenlines.network.message.add', {
                    'CODE': support_chat_code,
                    'USER_ID': bitrix_user.bx_id,
                    'MESSAGE': message_text,
                })
                chat_used = response.get('result', False)
            # может упасть обновление токена, если прав не будет
            # TODO уточнить класс исключения
            except Exception as e:
                pass

        if not chat_used:
            try:
                response = api.call('im.notify.system.add', {
                    'USER_ID': bitrix_user.bx_id,
                    'MESSAGE': message_text,
                })
            # может упасть обновление токена, если прав не будет
            # TODO уточнить класс исключения
            except Exception as e:
                pass


@shared_task
def update_crm_item(integration_id, entity_type_id, bx_id, fields):
    """
    Обновляет элемент смарт процесса по заданным полям
    """
    integration = Integration.objects.get(id=integration_id)
    response = get_api(integration).call(
        'crm.item.update',
        params={'entityTypeId': entity_type_id,
                'id': bx_id,
                'fields': fields})
    if 'error' in response:
        msg = f'Не удалось обновить элемент смарт процесса ' \
              f'{entity_type_id}_{bx_id}: {response["error"]}'
        raise Exception(msg)


@shared_task
def delete_crm_item(integration_id, entity_type_id, bx_id):
    """
    Удаляет элемент смарт процесса
    """
    integration = Integration.objects.get(id=integration_id)
    response = get_api(integration).call(
        'crm.item.delete',
        params={'entityTypeId': entity_type_id,
                'id': bx_id})

    if 'error' in response:
        msg = f'Не удалось удалить элемент смарт процесса ' \
              f'{entity_type_id}_{bx_id}: {response["error"]}'
        raise Exception(msg)
