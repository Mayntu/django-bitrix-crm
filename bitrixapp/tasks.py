from datetime import timedelta
from decimal import Decimal
from typing import Optional

from celery import shared_task
from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.module_loading import import_string
from django.utils.timezone import localtime
from oauth_client.models import Integration
from rest_framework_tracking.models import APIRequestLog

import bitrixapp.services
from bitrixapp.bitrix24 import get_api
from bitrixapp.models import IntegrationSubscription, WebhookLockOffline, \
    Logging, Tariff
from bitrixapp.sync import (sync_from_integration, sync_from_webhook,
                            sync_offline_webhooks)
from bitrixapp.utils import report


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
    for integration in Integration.objects.filter(is_installed=True):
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

    if wcfg.handler:
        api = get_api(integration)
        handler = import_string(wcfg.handler)
        handler(api, integration, event, entity_id, **kwargs)
    elif wcfg.sync_entity:
        sync_from_webhook(
            entity=wcfg.sync_entity, integration=integration, event=event,
            external_id=entity_id, **kwargs)


@shared_task
def get_integration_offline_webhook(integration_id: int):
    # TODO При использовании event.offline.get события удаляются сразу после просмотра.
    # Подумать над переходом на усложнённую схему
    # https://dev.1c-bitrix.ru/learning/course/?COURSE_ID=99&LESSON_ID=4462&LESSON_PATH=8771.5380.2461.4462
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    response = api.call('event.offline.get')
    result = response.get('result')
    if result:
        sync_offline_webhooks(integration, result)
    elif response.get('error'):
        extra = {
            'integration': integration,
            'response': response
        }
        report('Get offline webhook list', 'error', extra)
    WebhookLockOffline.objects \
        .filter(integration=integration) \
        .update(datetime_lock=None)


@shared_task
def start_sync_offline_webhooks():
    """
    Запуск синхронизации по крону, раз в 2 сек.
    """
    integrations = Integration.objects.filter(is_installed=True)
    for integration in integrations.iterator(chunk_size=50):
        with transaction.atomic():
            lock, _ = WebhookLockOffline.objects \
                .get_or_create(integration=integration)
            if lock.datetime_lock:
                if timezone.now() - lock.datetime_lock > timedelta(minutes=1):
                    # на случай если упадет синк и лок не вернется
                    report('Lock offline webhook more then 1 min',
                           extra={'lock': lock})
                    lock.datetime_lock = None
                    lock.save(update_fields=['datetime_lock'])
                continue
            lock.datetime_lock = timezone.now()
            lock.save(update_fields=['datetime_lock'])
            transaction.on_commit(
                lambda: get_integration_offline_webhook.delay(integration.id))


@shared_task
def start_bizproc_task(integration_id: int, template_bx_id: int,
                       entity_type: str, entity_bx_id: int, **kwargs):
    params = kwargs.get('params', {})
    entity_types = {
        'deal': 'CCrmDocumentDeal',
        'lead': 'CCrmDocumentLead',
        'contact': 'CCrmDocumentContact',
        'company': 'CCrmDocumentCompany',
    }
    if entity_type not in entity_types:
        return
    integration = Integration.objects.get(id=integration_id)
    api = get_api(integration)
    params['TEMPLATE_ID'] = template_bx_id
    params['DOCUMENT_ID'] = [
        'crm', entity_types.get(entity_type), entity_bx_id]
    response = api.call('bizproc.workflow.start', params=params)
    if not response.get('result'):
        msg = 'Failed to start bizproc'
        extra = {
            'params': params,
            'response': response
        }
        report(message=msg, level='warning', extra=extra)


@shared_task
def renew_integration_subscription_task(integration_id: int):
    integration = Integration.objects.get(id=integration_id)
    subscription = integration.subscription
    tariff = subscription.tariff
    # TODO подумать что делать в случае обновления цен
    kassa_method = 'api/v1/subscription/renew/'
    data = {
        'receiver_endpoint': settings.SUBSCRIPTION_RECEIVER_ENDPOINT,
        'payer_endpoint': integration.endpoint,
        'tariff_uuid': tariff.uuid,
    }
    response = bitrixapp.services.kassa_api_request(kassa_method, data)
    # если оплата прошла, придёт хук от кассы


@shared_task
def renew_all_integrations_subscription_task():
    """
    Ежедневный запуск, продление подписок и сброс тарифов для триала.
    Выбираются все подписки с датой окончания в день запуска и ранее.
    """
    installed_integrations = Integration.objects.filter(is_installed=True)
    today = localtime(timezone.now()).date()
    subscriptions = IntegrationSubscription.objects \
        .filter(Q(auto_renewal=True) | Q(is_trial=True),
                integration__in=installed_integrations,
                subscription_end__date__lte=today)

    for subscription in subscriptions:
        basic_tariff, _ = Tariff.objects.get_or_create(
            is_basic=True, defaults={'name': 'Базовый', 'validity': 1200,
                                     'amount': Decimal(0), 'scopes': {}})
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
