import logging
from contextlib import suppress
from typing import Optional

from django.core.exceptions import ValidationError

from bitrixapp.sync.base import BaseSync
from oauth_client.models import Integration

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import BitrixModel
from bitrixapp.sync.base.utils import get_synchronizer

logger = logging.getLogger(__name__)


class CrmItemApiMixin(BaseSync):
    result_key_list: str
    result_key_get: str

    def from_integration(self, integration: Integration, *,
                         extra_filter: Optional[dict] = None,
                         return_synced_ids: bool = False,
                         fast: bool = False,
                         **kwargs) -> list[int]:
        # если не указано, какой именно тип используется, синхронизируем все
        if 'entity_type_id' not in kwargs:
            crm_type_model = get_synchronizer('crm_type').model
            entity_type_id_qs = crm_type_model.objects \
                .filter(integration=integration) \
                .values_list('entityTypeId', flat=True)
            for entity_type_id in entity_type_id_qs:
                self.from_integration(
                    integration, extra_filter=extra_filter,
                    return_synced_ids=return_synced_ids, fast=fast,
                    entity_type_id=entity_type_id, **kwargs)
            return []

        if return_synced_ids:
            id_list = []
        else:
            id_list = list(self.model.objects
                           .filter(integration=integration,
                                   entityTypeId=kwargs['entity_type_id'])
                           .values_list('id', flat=True))

        api = get_api(integration=integration)
        filter_ = {'>id': 0}
        filter_.update(extra_filter or {})
        params = {
            'entityTypeId': kwargs['entity_type_id'],
            'select': self.get_fields_to_select(integration),
            'order': {'id': 'ASC'},
            'filter': filter_,
            'start': -1,
        }
        while True:
            response = api.call(self.api_method_list, params=params)
            result = response.get('result', {}) or {}
            raw_data_list = result.get(self.result_key_list, [])
            for raw_data in raw_data_list:
                raw_data.setdefault('entityTypeId', kwargs['entity_type_id'])
                instance, created = self.from_raw_data(
                    integration, raw_data, fast=fast, **kwargs)
                with suppress(ValueError, AttributeError):
                    if return_synced_ids:
                        id_list.append(instance.id)
                    else:
                        id_list.remove(instance.id)
            if raw_data_list:
                if params['filter']['>id'] != raw_data_list[-1]['id']:
                    params['filter']['>id'] = raw_data_list[-1]['id']
                else:
                    logger.debug('Infinity loop', extra={
                        'integration': integration,
                        'params': params,
                        'result': result,
                    })
                    break
            else:
                break

        return id_list

    def from_external_id(self, integration: Integration, external_id: int, *,
                         fast: bool = False, **kwargs
                         ) -> tuple[Optional[BitrixModel], Optional[bool]]:
        # забираем из kwargs, чтобы не ломать совместимость с остальными
        # синхронизаторами
        if 'entity_type_id' not in kwargs:
            raise TypeError('entity_type_id is required')

        if external_id in [0, '0']:
            return None, None

        api = get_api(integration=integration)
        params = {
            'entityTypeId': kwargs['entity_type_id'],
            'id': external_id,
        }
        response = api.call(self.api_method_get, params=params)
        result = response.get('result', {}) or {}
        raw_data = result.get(self.result_key_get, {})
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(
            integration, raw_data, fast=fast, **kwargs)
        return instance, created

    def from_local(self, integration: Integration, external_id: int,
                   **kwargs) -> Optional[BitrixModel]:
        # забираем из kwargs, чтобы не ломать совместимость с остальными
        # синхронизаторами
        if 'entity_type_id' not in kwargs:
            raise TypeError('entity_type_id is required')

        try:
            instance = self.model.objects.get(
                integration=integration, bx_id=external_id,
                entityTypeId=kwargs['entity_type_id'])
        except self.model.DoesNotExist:
            instance = None
        return instance

    def handle_deletion(self, integration: Integration,
                        filter_kwargs: dict, **kwargs) -> None:
        # забираем из kwargs, чтобы не ломать совместимость с остальными
        # синхронизаторами
        if 'entity_type_id' not in kwargs:
            raise TypeError('entity_type_id is required')

        if not filter_kwargs:
            raise ValidationError('filter_kwargs can not be empty')

        filter_kwargs['entityTypeId'] = kwargs['entity_type_id']
        return super().handle_deletion(integration, filter_kwargs, **kwargs)
