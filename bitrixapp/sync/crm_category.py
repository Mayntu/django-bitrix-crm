from contextlib import suppress
from typing import List

from oauth_client.models import Integration
from rest_framework import serializers

from . import get_synchronizer
from .api_mixins import CrmItemApiMixin
from .base import BaseSync
from ..bitrix24 import get_api
from ..choices import EntityType
from ..models import CrmCategory


class SyncCrmCategorySerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='bx_id')

    class Meta:
        model = CrmCategory
        fields = ['id', 'entityTypeId', 'name', 'sort', 'isDefault']


class SyncCrmCategory(CrmItemApiMixin, BaseSync):
    model = CrmCategory
    serializer = SyncCrmCategorySerializer
    api_method_list = 'crm.category.list'
    api_method_get = 'crm.category.get'
    result_key_list = 'categories'
    result_key_get = 'category'

    def from_integration(self, integration: Integration,
                         **kwargs) -> List[int]:
        # если не указано, какой именно тип используется, синхронизируем все,
        # причём берем не только динамические, но и предустановленные значения
        if 'entity_type_id' not in kwargs:
            crm_type_model = get_synchronizer('crm_type').model
            entity_type_id_qs = crm_type_model.objects \
                .filter(integration=integration) \
                .values_list('entityTypeId', flat=True)
            entity_types = set(entity_type_id_qs) | \
                           set(v for v in EntityType.values if v > 0)
            for entity_type_id in entity_types:
                self.from_integration(
                    integration, entity_type_id=entity_type_id, **kwargs)
            return []

        return_synced_ids = kwargs.pop('return_synced_ids', False)
        if return_synced_ids:
            id_list = []
        else:
            id_list = list(self.model.objects
                           .filter(integration=integration,
                                   entityTypeId=kwargs['entity_type_id'])
                           .values_list('id', flat=True))

        # фильтрация и пагинация не предусмотрены
        api = get_api(integration=integration)
        params = {
            'entityTypeId': kwargs['entity_type_id'],
        }
        response = api.call(self.api_method_list, params=params)
        result = response.get('result', {}) or {}
        raw_data_list = result.get(self.result_key_list, [])
        for raw_data in raw_data_list:
            instance, created = self.from_raw_data(integration, raw_data, **kwargs)
            with suppress(ValueError, AttributeError):
                if return_synced_ids:
                    id_list.append(instance.id)
                else:
                    id_list.remove(instance.id)

        return id_list
