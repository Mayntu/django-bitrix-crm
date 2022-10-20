from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseRequisite(BaseBitrixModel):
    class EntityType(models.IntegerChoices):
        CONTACT = 3,
        COMPANY = 4,

    name = models.CharField(max_length=1000, blank=True)
    entity_type = models.IntegerField(
        choices=EntityType.choices,
        blank=True, null=True)
    entity_id = models.IntegerField(blank=True, null=True)
    company_full_name = models.CharField(max_length=255, blank=True)
    company_name = models.CharField(max_length=255, blank=True)
    company_reg_date = models.DateTimeField(blank=True, null=True)
    inn = models.CharField(max_length=12, blank=True)
    kpp = models.CharField(max_length=9, blank=True)
    ogrn = models.CharField(max_length=15, blank=True)
    ogrnip = models.CharField(max_length=15, blank=True)
    okpo = models.CharField(max_length=30, blank=True)
    oktmo = models.CharField(max_length=30, blank=True)
    okved = models.CharField(max_length=30, blank=True)
    first_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)
    second_name = models.CharField(max_length=255, blank=True)
    director = models.CharField(max_length=255, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name}'


class Requisite(BaseRequisite):
    company = models.ForeignKey(
        'bitrixapp.Company', related_name='requisites',
        on_delete=models.CASCADE, blank=True, null=True)
    contact = models.ForeignKey(
        'bitrixapp.Contact', related_name='requisites',
        on_delete=models.CASCADE, blank=True, null=True)
