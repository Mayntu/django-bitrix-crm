from rest_framework import serializers

from .api_mixins import CrmSimpleApiMixin
from .base import BaseSync
from .fields import CharField
from ..models import CompanyUserField


class SyncCompanyUserFieldSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    FIELD_NAME = CharField(source='field_name')
    USER_TYPE_ID = CharField(source='user_type_id')
    LIST = serializers.JSONField(source='list', required=False)
    EDIT_FORM_LABEL = serializers.JSONField(
        source='edit_form_label', required=False)
    LIST_COLUMN_LABEL = serializers.JSONField(
        source='list_column_label', required=False)
    LIST_FILTER_LABEL = serializers.JSONField(
        source='list_filter_label', required=False)

    class Meta:
        model = CompanyUserField
        fields = ['ID', 'FIELD_NAME', 'USER_TYPE_ID', 'LIST',
                  'EDIT_FORM_LABEL', 'LIST_COLUMN_LABEL', 'LIST_FILTER_LABEL']


class SyncCompanyUserField(CrmSimpleApiMixin, BaseSync):
    model = CompanyUserField
    serializer = SyncCompanyUserFieldSerializer
    api_method_list = 'crm.company.userfield.list'
    api_method_get = 'crm.company.userfield.get'
