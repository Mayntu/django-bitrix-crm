from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseProduct(BaseBitrixModel):
    name = models.CharField(max_length=257, blank=True)
    description = models.TextField(blank=True)
    active = models.BooleanField(blank=True, null=True)
    price = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name}'


class Product(BaseProduct):
    catalog_id = models.IntegerField(blank=True, null=True)
    measure = models.ForeignKey(
        'bitrixapp.Measure', on_delete=models.SET_NULL,
        blank=True, null=True,
        related_name='products')
