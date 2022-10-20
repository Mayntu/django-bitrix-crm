from django.db import models

from bitrixapp.models.base import BaseBitrixModel, BaseUserField


class BaseLead(BaseBitrixModel):
    title = models.CharField(max_length=255, blank=True)

    name = models.CharField(max_length=255, blank=True)
    second_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)

    phone = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)

    status_semantic_id = models.CharField(max_length=10, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class Lead(BaseLead):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='+', blank=True, null=True)
    status = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL, blank=True, null=True)


class BaseLeadUserField(BaseUserField):
    class Meta(BaseBitrixModel.Meta):
        abstract = True


class LeadUserField(BaseLeadUserField):
    pass
