from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseDepartment(BaseBitrixModel):
    name = models.CharField(
        max_length=200, blank=True, null=True, db_index=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.name}'


class Department(BaseDepartment):
    parent = models.ForeignKey(
        'self', on_delete=models.SET_NULL,
        related_name='child_departments', blank=True, null=True)
    head = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='subordinate_departments', blank=True, null=True)
