from rest_framework import serializers

from .base import BaseSync
from .fields import BooleanField, CharField
from ..models import DealProductRows, Product



class SyncProductSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    NAME = CharField(source='name', allow_blank=True)
    DESCRIPTION = CharField(source='description',
        allow_blank=True, allow_null=True)
    ACTIVE = BooleanField(source='active', allow_null=True)
    PRICE = serializers.DecimalField(
        source='price', max_digits=32, decimal_places=2, allow_null=True)
    CATALOG_ID = serializers.IntegerField(source='catalog_id')
    MEASURE = serializers.IntegerField(source='measure', allow_null=True)

    class Meta:
        model = Product
        fields = [
            'ID', 'NAME', 'DESCRIPTION', 'ACTIVE', 
            'PRICE','CATALOG_ID', 'MEASURE'
        ]


class SyncProduct(BaseSync):
    model = Product
    serializer = SyncProductSerializer
    api_method_list = 'crm.product.list'
    api_method_get = 'crm.product.get'


class SyncDealProductRowsSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    QUANTITY = serializers.FloatField(source='quantity')
    TAX_RATE = serializers.IntegerField(source='tax_rate', allow_null=True)
    TAX_INCLUDED = BooleanField(source='tax_included', allow_null=True)

    class Meta:
        model = DealProductRows
        fields = ['ID', 'QUANTITY', 'TAX_RATE', 'TAX_INCLUDED']
