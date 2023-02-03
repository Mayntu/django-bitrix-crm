from typing import List, Tuple, Optional, TYPE_CHECKING

from django.conf import settings
from django.utils.module_loading import import_string

from bitrixapp.services import get_entity_id_from_webhook
from bitrixapp.exceptions import SynchronizerNotConfigured
from bitrixapp.utils import report

if TYPE_CHECKING:
    from bitrixapp.sync.base import BaseSync
    from bitrixapp.config import SyncConfig
    from bitrixapp.models import BitrixModel
    from oauth_client.models import Integration

__all__ = [
    'get_synchronizer_config', 'get_synchronizer', 'sync_from_integration',
    'sync_from_webhook', 'sync_from_external_id', 'sync_from_local',
    'get_or_sync', 'get_or_sync_measure', 'get_or_sync_status',
    'sync_offline_webhooks',
]


def get_synchronizer_config(entity: str) -> 'SyncConfig':
    entity = entity.replace('.', '_').lower()
    try:
        syncronizer_config = settings.BITRIXAPP_CONFIG.sync[entity]
    except KeyError as e:
        raise SynchronizerNotConfigured from e
    return syncronizer_config


def get_synchronizer(entity: str) -> 'BaseSync':
    syncronizer_config = get_synchronizer_config(entity)
    syncronizer_class = import_string(syncronizer_config.synchronizer)
    return syncronizer_class(config=syncronizer_config)


def sync_from_integration(entity: str, integration: 'Integration',
                          **kwargs) -> List[int]:
    syncronizer = get_synchronizer(entity)
    return syncronizer.from_integration(integration=integration, **kwargs)


def sync_from_webhook(entity: str, integration: 'Integration', event: str,
                      external_id: int, **kwargs) -> None:
    syncronizer = get_synchronizer(entity)
    syncronizer.from_webhook(integration=integration, event=event,
                             external_id=external_id, **kwargs)


def sync_from_external_id(entity: str, integration: 'Integration',
                          external_id: int, **kwargs
                          ) -> Tuple[Optional['BitrixModel'], Optional[bool]]:
    syncronizer = get_synchronizer(entity)
    instance, created = syncronizer.from_external_id(integration=integration,
                                                     external_id=external_id,
                                                     **kwargs)
    return instance, created


def sync_from_local(entity: str, integration: 'Integration', external_id: int
                    ) -> Optional['BitrixModel']:
    syncronizer = get_synchronizer(entity)
    instance = syncronizer.from_local(integration=integration,
                                      external_id=external_id)
    return instance


def get_or_sync(entity: str, integration: 'Integration', *args, **kwargs
                ) -> Tuple[Optional['BitrixModel'], Optional[bool]]:
    """
    :param entity: тип сущности (ключ SyncMapping из BitrixappConfig)
    :param integration: интеграция

    args принимаются для совместимости, лучше явно указывать имя параметра.

    В kwargs должны содержаться параметры, позволяющие отфильтровать нужный
    объект.

    Для сущностей crm_* типа сделок это bx_id или его синоним external_id
    (для совместимости bx_id автоматически переименовывается в external_id).

    Для crm_category, смарт-процессов и подобных им сущностей кроме
    bx_id/external_id должен передаваться ещё entity_type_id.

    Для crm_status вместо bx_id/external_id, необходимо использовать параметры
    entity_id (например DEAL_STAGE) и status_id (например NEW).

    Для crm_measure вместо bx_id/external_id используется параметр code.
    """
    entity = entity.replace('.', '_').lower()

    if entity == 'crm_measure':
        return get_or_sync_measure(entity, integration, *args, **kwargs)

    if entity == 'crm_status':
        return get_or_sync_status(entity, integration, *args, **kwargs)

    # раньше после интеграции передавался параметр external_id
    if args:
        external_id, *args = args
        if args:
            raise TypeError('Unexpected positional argument')
    elif 'bx_id' in kwargs:
        external_id = kwargs.pop('bx_id')
    else:
        external_id = kwargs.pop('external_id')

    if external_id is None:
        return None, None

    syncronizer = get_synchronizer(entity)
    instance, created = syncronizer.from_local(
        integration=integration, external_id=external_id, **kwargs), False
    if instance is None:
        instance, created = syncronizer.from_external_id(
            integration=integration, external_id=external_id, **kwargs)
    return instance, created


def get_or_sync_measure(entity: str, integration: 'Integration', code: int,
                        **kwargs) -> Tuple[Optional['BitrixModel'], Optional[bool]]:
    if code is None:
        return None, None

    syncronizer = get_synchronizer(entity)
    measure_model = syncronizer.model
    filter_kwargs = {
        'integration': integration,
        'code': code,
    }

    measure_object = measure_model.objects.filter(**filter_kwargs).first()
    if measure_object:
        return measure_object, False

    return None, None


def get_or_sync_status(entity: str, integration: 'Integration',
                       entity_id: str, status_id: str,
                       **kwargs) -> Tuple[Optional['BitrixModel'], Optional[bool]]:
    """
    :param entity: синхронизируемая сущность, всегда "crm_status"
                   (оставлено для совместимости)
    :param integration: интеграция
    :param entity_id: "DEAL_STAGE", "DEAL_STAGE_5", "COMPANY_TYPE" и т.п.
    :param status_id: "APOLOGY", "C5:APOLOGY" и т.п., это значение приходит в
                      полях типа CRM_STATUS, например для этапа сделки это
                      будет {'STAGE_ID': 'NEW'}
    """
    if (entity_id == '') or (status_id == ''):
        return None, None

    if (':' in status_id) and (entity_id in ['STATUS', 'DEAL_STAGE']):
        return None, None

    if (':' in status_id) and entity_id.startswith('DEAL_STAGE'):
        status_category = status_id.split(':')[0].strip('C')
        entity_category = entity_id.split('DEAL_STAGE_')[-1]
        if status_category != entity_category:
            return None, None  # категория не совпадает

    syncronizer = get_synchronizer(entity)
    status_model = syncronizer.model
    filter_kwargs = {
        'integration': integration,
        'entity_id': entity_id,
        'status_id': status_id,
    }

    status_qs = status_model.objects.filter(**filter_kwargs).order_by('id')

    if len(status_qs) != 1:
        # TODO дергать статусы только для текущего entity_id
        syncronizer.from_integration(integration, **kwargs)
        status_qs = status_model.objects.filter(**filter_kwargs).order_by('id')

    if len(status_qs) != 1:
        report('Cannot attach status', level='warning', extra={
            'status_id': status_id,
            'entity_id': entity_id,
            'statuses': list(
                status_qs.values_list('id', flat=True)),
        })
        return None, None

    return status_qs.first(), False


def sync_offline_webhooks(integration: 'Integration', data):
    webhooks = {}
    for webhook_data in data['events']:
        entity_id = get_entity_id_from_webhook(webhook_data)
        webhook_ids = webhooks.setdefault(webhook_data['EVENT_NAME'], [])
        webhook_ids.append(entity_id)
    for webhook_config in settings.BITRIXAPP_CONFIG.webhooks:
        external_ids = webhooks.get(webhook_config.event.upper())
        if external_ids:
            extra_filter = {'ID': external_ids}
            sync_from_integration(
                entity=webhook_config.sync_entity,
                integration=integration,
                extra_filter=extra_filter
            )
