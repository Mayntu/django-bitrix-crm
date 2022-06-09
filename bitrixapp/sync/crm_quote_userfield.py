from typing import Tuple

from django.db.models import Model
from django.utils import timezone
from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmSimpleApiMixin
from .base import BaseSync
from .fields import CharField
from ..models import CrmQuoteUserField


class SyncCrmQuoteUserFieldSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    FIELD_NAME = CharField(source='field_name')
    USER_TYPE_ID = CharField(source='user_type_id')
    LIST = serializers.JSONField(source='list', required=False)

    class Meta:
        model = CrmQuoteUserField
        fields = ['ID', 'FIELD_NAME', 'USER_TYPE_ID', 'LIST']


class SyncCrmQuoteUserField(CrmSimpleApiMixin, BaseSync):
    model = CrmQuoteUserField
    serializer = SyncCrmQuoteUserFieldSerializer
    api_method_list = 'crm.quote.userfield.list'
    api_method_get = 'crm.quote.userfield.get'

    def from_valid_data(self, integration: Integration, valid_data: dict,
                        **kwargs) -> Tuple[Model, bool]:
        valid_data.setdefault('sync_datetime', timezone.now())
        return super().from_valid_data(integration, valid_data, **kwargs)
