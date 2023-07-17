from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseCrmItem(BaseBitrixModel):
    entityTypeId = models.PositiveSmallIntegerField(db_index=True)
    title = models.CharField(max_length=255, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = ['integration', 'bx_id', 'entityTypeId']

    def __str__(self):
        return f'{self.entityTypeId} - {self.title}'


class CrmItem(BaseCrmItem):
    category = models.ForeignKey(
        'bitrixapp.CrmCategory', on_delete=models.SET_NULL,
        related_name='crm_items', blank=True, null=True)
    stage = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL,
        related_name='crm_items', blank=True, null=True)
    assignedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='crm_items', blank=True, null=True)
    parent_deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.SET_NULL,
        related_name='crm_items', blank=True, null=True)


class BaseCrmItemField(BaseBitrixModel):
    bx_id = models.CharField(max_length=128)  # f'{entityTypeId}_{name}'
    entityTypeId = models.PositiveSmallIntegerField(db_index=True)
    name = models.CharField(max_length=128)
    type = models.CharField(max_length=64)
    isMultiple = models.BooleanField(default=False)
    title = models.CharField(max_length=255)
    upperName = models.CharField(max_length=64)
    settings = models.JSONField(
        blank=True, default=dict, encoder=DjangoJSONEncoder)
    items = models.JSONField(
        blank=True, default=list, encoder=DjangoJSONEncoder)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = ['integration', 'bx_id', 'entityTypeId']

    def __str__(self):
        return f'{self.bx_id} - {self.title}'


class CrmItemField(BaseCrmItemField):
    pass
