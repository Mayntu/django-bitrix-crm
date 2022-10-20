from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseStatus(BaseBitrixModel):
    name = models.CharField(max_length=1000, blank=True)
    entity_id = models.CharField(max_length=1000, blank=True)
    status_id = models.CharField(max_length=1000, blank=True)
    sort = models.IntegerField(blank=True, null=True)
    system = models.BooleanField(blank=True, null=True)
    category_id = models.IntegerField(blank=True, null=True)
    color = models.CharField(max_length=32, blank=True)
    semantics = models.CharField(max_length=8, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name}'


class Status(BaseStatus):
    pass
