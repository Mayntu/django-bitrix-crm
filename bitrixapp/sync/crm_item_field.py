from contextlib import suppress
from typing import Optional

from oauth_client.models import Integration
from rest_framework import serializers

from . import get_synchronizer
from .base import BaseSync, BitrixModel
from ..bitrix24 import get_api
from ..models import CrmItemField


class SyncCrmItemFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = CrmItemField
        fields = ['bx_id', 'entityTypeId', 'name', 'type', 'isMultiple',
                  'title', 'upperName', 'settings', 'items']


class SyncCrmItemField(BaseSync):
    model = CrmItemField
    serializer = SyncCrmItemFieldSerializer
    api_method_list = 'crm.item.fields'
    api_method_get = 'crm.item.fields'

    def from_integration(self, integration: Integration, *,
                         extra_filter: Optional[dict] = None,
                         return_synced_ids: bool = False,
                         fast: bool = False,
                         **kwargs) -> list[int]:
        if extra_filter:
            raise NotImplementedError()

        if return_synced_ids:
            id_list = []
        else:
            id_list = list(self.model.objects
                           .filter(integration=integration)
                           .values_list('id', flat=True))

        api = get_api(integration=integration)
        crm_type_syncronizer = get_synchronizer('crm_type')
        crm_type_model = crm_type_syncronizer.model
        entity_type_id_qs = crm_type_model.objects \
            .filter(integration=integration) \
            .values_list('entityTypeId', flat=True)
        for entity_type_id in entity_type_id_qs:
            params = {
                'entityTypeId': entity_type_id
            }
            response = api.call(self.api_method_list, params=params)
            result = (response.get('result', {}) or {}).get('fields', {})
            for name, values in result.items():
                raw_data = values.copy()
                raw_data.update({
                    'bx_id': f'{entity_type_id}_{name}',
                    'entityTypeId': entity_type_id,
                    'name': name
                })
                instance, created = self.from_raw_data(
                    integration, raw_data, fast=fast, **kwargs)
                with suppress(ValueError, AttributeError):
                    if return_synced_ids:
                        id_list.append(instance.id)
                    else:
                        id_list.remove(instance.id)

        return id_list

    def from_external_id(self, integration: Integration, external_id: int, *,
                         fast: bool = False, **kwargs
                         ) -> tuple[Optional[BitrixModel], Optional[bool]]:
        raise NotImplementedError()
