from rest_framework import serializers

from .api_mixins import CrmUserfieldApiMixin
from .base import BaseSync
from .fields import CharField
from ..models import DealUserField


class SyncDealUserFieldSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    FIELD_NAME = CharField(source='field_name')
    USER_TYPE_ID = CharField(source='user_type_id')
    LIST = serializers.JSONField(source='list', required=False)

    class Meta:
        model = DealUserField
        fields = ['ID', 'FIELD_NAME', 'USER_TYPE_ID', 'LIST']


class SyncDealUserField(CrmUserfieldApiMixin, BaseSync):
    model = DealUserField
    serializer = SyncDealUserFieldSerializer
    api_method_list = 'crm.deal.userfield.list'
    api_method_get = 'crm.deal.userfield.get'
