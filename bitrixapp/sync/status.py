from contextlib import suppress
from typing import Optional

from rest_framework import serializers

from oauth_client.models import Integration
from .api_mixins import CrmApiMixin as CrmBaseSync
from .fields import BooleanField, CharField
from ..bitrix24 import get_api
from ..models import Status


class SyncStatusSerializer(serializers.ModelSerializer):
    # сортировка по выдаче crm.status.fields кроме name
    ID = serializers.IntegerField(source='bx_id')
    NAME = CharField(source='name', allow_blank=True)
    ENTITY_ID = CharField(source='entity_id', allow_blank=True)
    STATUS_ID = CharField(source='status_id', allow_blank=True)
    SORT = serializers.IntegerField(source='sort', allow_null=True)
    SYSTEM = BooleanField(source='system', allow_null=True)
    CATEGORY_ID = serializers.IntegerField(
        source='category_id', allow_null=True)
    COLOR = CharField(source='color', allow_blank=True)
    SEMANTICS = CharField(source='semantics', allow_blank=True)

    class Meta:
        model = Status
        fields = [
            'ID',
            'NAME',
            'ENTITY_ID',
            'STATUS_ID',
            'SORT',
            'SYSTEM',
            'CATEGORY_ID',
            'COLOR',
            'SEMANTICS',
        ]


class SyncStatus(CrmBaseSync):
    model = Status
    serializer = SyncStatusSerializer
    api_method_list = 'crm.status.list'
    api_method_get = 'crm.status.get'

    def from_integration(self, integration: Integration, *,
                         extra_filter: Optional[dict] = None,
                         return_synced_ids: bool = False,
                         fast: bool = False,
                         **kwargs) -> list[int]:
        """Пагинация и выбор полей не поддерживается"""
        if return_synced_ids:
            id_list = []
        else:
            id_list = list(self.model.objects
                           .filter(integration=integration)
                           .values_list('id', flat=True))

        api = get_api(integration=integration)
        params = {
            'order': {'SORT': 'ASC'},
            'filter': extra_filter or {},
        }
        response = api.call(self.api_method_list, params=params)
        result = response.get('result', [])
        for raw_data in result:
            instance, created = self.from_raw_data(
                integration, raw_data, fast=fast, **kwargs)
            with suppress(ValueError, AttributeError):
                if return_synced_ids:
                    id_list.append(instance.id)
                else:
                    id_list.remove(instance.id)

        return id_list
