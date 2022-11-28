from django.db import models

from bitrixapp.models import BaseBitrixType, BaseBitrixField, BaseLocalField, \
    BaseFieldBinding, BaseValueBinding


class BitrixType(BaseBitrixType):
    pass


class BitrixField(BaseBitrixField):
    bitrix_type = models.ForeignKey(
        'example_app.BitrixType', on_delete=models.CASCADE,
        related_name='bitrix_fields')


class LocalField(BaseLocalField):
    pass


class FieldBinding(BaseFieldBinding):
    bitrix_field = models.ForeignKey(
        'example_app.BitrixField', on_delete=models.CASCADE,
        related_name='field_bindings')
    local_field = models.ForeignKey(
        'example_app.LocalField', on_delete=models.CASCADE,
        related_name='field_bindings')


class ValueBinding(BaseValueBinding):
    field_binding = models.ForeignKey(
        'example_app.FieldBinding', on_delete=models.CASCADE,
        related_name='value_bindings')
