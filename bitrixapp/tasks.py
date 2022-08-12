from datetime import timedelta
from json.decoder import JSONDecodeError
from typing import Optional
from urllib.parse import urljoin

import requests
from celery import shared_task
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import transaction
from django.db.models import Q
from django.utils import dateparse, timezone
from django.utils.module_loading import import_string
from oauth_client.models import Integration
from rest_framework_tracking.models import APIRequestLog

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import IntegrationSubscription, Tariff, \
    WebhookLockOffline, Logging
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
def process_webhook_task(integration_id: int, event: str, entity_id: str
                         ) -> None:
    integration = Integration.objects.get(id=integration_id)
    if entity_id.isdigit():
        entity_id = int(entity_id)

    for webhook_config in settings.BITRIXAPP_CONFIG.webhooks:
        if webhook_config.event.casefold() == event.casefold():
            if webhook_config.handler:
                api = get_api(integration)
                handler = import_string(webhook_config.handler)
                handler(api, integration, event, entity_id)
            elif webhook_config.sync_entity:
                sync_from_webhook(
                    entity=webhook_config.sync_entity, integration=integration,
                    event=event, external_id=entity_id)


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
def kassa_webhook_online_payment_task(endpoint: str, tariff_uuid: str):
    """
    При продлении подписки в течение действия тарифа,
    увеличиваем subscription_end дату на кол-во месяцев validity
    Если подписка просрочена, то subscription_start дата - это текущая дата,
    а дата окочания рассчитывается как:
    текущая дата увеличенная на кол-во месяцев validity
    """
    integration = Integration.objects.get(endpoint=endpoint)
    subscription = integration.subscription
    tariff = Tariff.objects.get(uuid=tariff_uuid)
    tariff_validity = relativedelta(months=tariff.validity)

    # первая оплата или продление после окончания подписки
    if not subscription.subscription_start or \
        subscription.subscription_end.date() < timezone.now().date():
        subscription.subscription_start = timezone.now()
        subscription.subscription_end = \
            subscription.subscription_start + tariff_validity
    # продление подписки в течение срока действия тарифа
    else:
        subscription.subscription_end += tariff_validity
    subscription.tariff = tariff
    subscription.auto_renewal = True

    update_fields = [
        'tariff', 'auto_renewal', 'subscription_start', 'subscription_end'
    ]
    subscription.save(update_fields=update_fields)


@shared_task
def renew_integration_subscription_task(integration_id: int):
    integration = Integration.objects.get(id=integration_id)
    subscription = integration.subscription
    tariff = subscription.tariff
    data = {
        'receiver': settings.PORTAL_BASE_URL,
        'payer': integration.endpoint,
        'uuid': tariff.uuid,
        'name': tariff.name
    }
    kassa_method = 'api/v1/subscription/renew/'
    kassa_url = urljoin(settings.KASSA_BASE_URL, kassa_method)
    headers = {'Auth': f'Token { settings.KASSA_AUTH_TOKEN }'}
    try:
        response = requests.post(kassa_url, data=data, headers=headers).json()
    except JSONDecodeError:
        extra = {
            'data': data,
            'headers': headers
        }
        report('Error: renew integration subscription kassa error',
               level='error', extra=extra)
    # если оплата прошла, придёт хук от кассы


@shared_task
def renew_all_integrations_subscription_task():
    """
    Ежедневный запуск, продление подписок
    В выборку попадут подписки с днем окончания
    равным текущей дате и подписки, просроченные на 1 день
    """
    IntegrationSubscription.objects \
        .filter(tariff__isnull=True) \
        .update(auto_renewal=False)

    today = timezone.now().date()
    day_before = today - relativedelta(days=1)
    subscriptions = IntegrationSubscription.objects \
        .filter(
            Q(subscription_end__date__gte=day_before) &
            Q(subscription_end__date__lte=today),
            auto_renewal=True)

    for subscription in subscriptions:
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
