from rest_framework import serializers

from .api_mixins import CrmDynamicApiMixin
from .base import BaseSync
from ..models import CrmCategory


class SyncCrmCategorySerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='bx_id')

    class Meta:
        model = CrmCategory
        fields = ['id', 'entityTypeId', 'name', 'sort', 'isDefault']


class SyncCrmCategory(CrmDynamicApiMixin, BaseSync):
    model = CrmCategory
    serializer = SyncCrmCategorySerializer
    api_method_list = 'crm.category.list'
    api_method_get = 'crm.category.get'
    result_key_list = 'categories'
    result_key_get = 'category'
