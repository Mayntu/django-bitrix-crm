
from rest_framework import serializers

from .api_mixins import CrmCurrencyApiMixin
from .base import BaseSync
from .fields import CharField, BooleanField
from ..models import Currency


class SyncCurrencySerializer(serializers.ModelSerializer):
    CURRENCY = CharField(source='bx_id')
    AMOUNT_CNT = serializers.IntegerField(source='amount_cnt', allow_null=True)
    AMOUNT = serializers.DecimalField(
        source='amount', max_digits=32, decimal_places=4, allow_null=True)
    FULL_NAME = CharField(source='full_name', allow_blank=True)
    FORMAT_STRING = CharField(source='format_string', allow_blank=True)
    BASE = BooleanField(source='base', allow_null=True)

    class Meta:
        model = Currency
        fields = ['CURRENCY', 'AMOUNT_CNT', 'AMOUNT',
                  'FULL_NAME', 'FORMAT_STRING', 'BASE']


class SyncCurrency(CrmCurrencyApiMixin, BaseSync):
    model = Currency
    serializer = SyncCurrencySerializer
    api_method_list = 'crm.currency.list'
    api_method_get = 'crm.currency.get'
