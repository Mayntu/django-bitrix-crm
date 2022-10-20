from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseCrmType(BaseBitrixModel):
    entityTypeId = models.PositiveSmallIntegerField(db_index=True)
    title = models.CharField(max_length=255, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = ['integration', 'bx_id', 'entityTypeId']

    def __str__(self):
        return f'{self.entityTypeId} - {self.title}'


class CrmType(BaseCrmType):
    pass
