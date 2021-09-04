from rest_framework import serializers

from .base import BaseSync
from .fields import BooleanField, CharField
from ..models import DealCategory


class SyncDealCategorySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    NAME = CharField(source='name', allow_blank=True)
    IS_LOCKED = BooleanField(source='is_locked', allow_null=True)

    class Meta:
        model = DealCategory
        fields = ['ID', 'NAME', 'IS_LOCKED']


class SyncDealCategory(BaseSync):
    model = DealCategory
    serializer = SyncDealCategorySerializer
    api_method_list = 'crm.dealcategory.list'
    api_method_get = 'crm.dealcategory.get'
