from typing import Tuple, Optional

from django.db.models import Model
from oauth_client.models import Integration
from rest_framework import serializers

from .base import BaseSync
from ..bitrix24 import get_api
from ..models import CrmType


class SyncCrmTypeSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='bx_id')

    class Meta:
        model = CrmType
        fields = ['id', 'entityTypeId', 'title']


class SyncCrmType(BaseSync):
    model = CrmType
    serializer = SyncCrmTypeSerializer
    api_method_list = 'crm.type.list'
    api_method_get = 'crm.type.get'

    def from_integration(self, integration: Integration, **kwargs) -> None:
        api = get_api(integration=integration)
        params = {
            'order': {'id': 'ASC'},
        }
        response = api.call(self.api_method_list, params=params)
        result = (response.get('result', {}) or {}).get('types', [])
        for raw_data in result:
            self.from_raw_data(integration, raw_data, **kwargs)

    def from_external_id(self, integration: Integration, external_id: int,
                         **kwargs) -> Tuple[Optional[Model], Optional[bool]]:
        api = get_api(integration=integration)
        params = {
            'id': external_id,
        }
        response = api.call(self.api_method_get, params=params)
        raw_data = (response.get('result', {}) or {}).get('type')
        if not raw_data:
            return None, None

        instance, created = self.from_raw_data(integration, raw_data, **kwargs)
        return instance, created
