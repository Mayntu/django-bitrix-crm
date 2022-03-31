from rest_framework import serializers

from .api_mixins import CrmSimpleApiMixin
from .base import BaseSync
from .fields import BooleanField, CharField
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


class SyncStatus(CrmSimpleApiMixin, BaseSync):
    model = Status
    serializer = SyncStatusSerializer
    api_method_list = 'crm.status.list'
    api_method_get = 'crm.status.get'
