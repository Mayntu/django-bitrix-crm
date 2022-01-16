from rest_framework import serializers

from .api_mixins import CrmUserfieldApiMixin
from .base import BaseSync
from .fields import CharField
from ..models import LeadUserField


class SyncLeadUserFieldSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    FIELD_NAME = CharField(source='field_name')
    USER_TYPE_ID = CharField(source='user_type_id')
    LIST = serializers.JSONField(source='list', required=False)

    class Meta:
        model = LeadUserField
        fields = ['ID', 'FIELD_NAME', 'USER_TYPE_ID', 'LIST']


class SyncLeadUserField(CrmUserfieldApiMixin, BaseSync):
    model = LeadUserField
    serializer = SyncLeadUserFieldSerializer
    api_method_list = 'crm.lead.userfield.list'
    api_method_get = 'crm.lead.userfield.get'
