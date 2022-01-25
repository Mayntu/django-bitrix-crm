from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync
from .fields import BooleanField, CharField
from ..models import Product


class SyncProductSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    NAME = CharField(source='name', allow_blank=True)
    DESCRIPTION = CharField(source='description', allow_blank=True)
    ACTIVE = BooleanField(source='active', allow_null=True)
    PRICE = serializers.DecimalField(
        source='price', max_digits=32, decimal_places=2, allow_null=True)
    CATALOG_ID = serializers.IntegerField(source='catalog_id', allow_null=True)
    MEASURE = serializers.IntegerField(
        source='measure', allow_null=True)

    class Meta:
        model = Product
        fields = [
            'ID', 'NAME', 'DESCRIPTION', 'ACTIVE',
            'PRICE', 'CATALOG_ID', 'MEASURE'
        ]


class SyncProduct(CrmApiMixin, BaseSync):
    model = Product
    serializer = SyncProductSerializer
    api_method_list = 'crm.product.list'
    api_method_get = 'crm.product.get'
