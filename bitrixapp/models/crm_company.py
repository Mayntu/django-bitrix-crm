from django.db import models

from bitrixapp.models.base import BaseBitrixModel, BaseUserField


class BaseCompany(BaseBitrixModel):
    title = models.CharField(max_length=1000, blank=True)
    comments = models.TextField(blank=True)

    phone = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class Company(BaseCompany):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='+', blank=True, null=True)


class BaseCompanyUserField(BaseUserField):
    class Meta(BaseBitrixModel.Meta):
        abstract = True


class CompanyUserField(BaseCompanyUserField):
    pass
