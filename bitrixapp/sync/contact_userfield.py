from rest_framework import serializers

from .api_mixins import CrmSimpleApiMixin
from .base import BaseSync
from .fields import CharField
from ..models import ContactUserField


class SyncContactUserFieldSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    FIELD_NAME = CharField(source='field_name')
    USER_TYPE_ID = CharField(source='user_type_id')
    LIST = serializers.JSONField(source='list', required=False)

    class Meta:
        model = ContactUserField
        fields = ['ID', 'FIELD_NAME', 'USER_TYPE_ID', 'LIST']


class SyncContactUserField(CrmSimpleApiMixin, BaseSync):
    model = ContactUserField
    serializer = SyncContactUserFieldSerializer
    api_method_list = 'crm.contact.userfield.list'
    api_method_get = 'crm.contact.userfield.get'
