from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseCrmCategory(BaseBitrixModel):
    entityTypeId = models.PositiveSmallIntegerField(db_index=True)
    name = models.CharField(max_length=255, blank=True)
    sort = models.IntegerField(blank=True, null=True)
    isDefault = models.BooleanField(default=False)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = ['integration', 'bx_id', 'entityTypeId']

    def __str__(self):
        return f'{self.entityTypeId} - {self.name}'


class CrmCategory(BaseCrmCategory):
    pass
