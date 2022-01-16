from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync
from .fields import BooleanField, CharField
from ..models import Measure


class SyncMeasureSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    MEASURE_TITLE = CharField(source='title', allow_blank=True)
    CODE = CharField(source='code')
    IS_DEFAULT = BooleanField(source='is_default', allow_null=True)
    SYMBOL_INTL = CharField(source='symbol_intl', allow_blank=True)
    SYMBOL_LETTER_INTL = CharField(
        source='symbol_letter_intl', allow_blank=True)
    SYMBOL_RUS = CharField(source='symbol_rus', allow_blank=True)

    class Meta:
        model = Measure
        fields = [
            'ID', 'MEASURE_TITLE', 'CODE', 'IS_DEFAULT',
            'SYMBOL_INTL', 'SYMBOL_LETTER_INTL', 'SYMBOL_RUS'
        ]


class SyncMeasure(CrmApiMixin, BaseSync):
    model = Measure
    serializer = SyncMeasureSerializer
    api_method_list = 'crm.measure.list'
    api_method_get = 'crm.measure.get'
