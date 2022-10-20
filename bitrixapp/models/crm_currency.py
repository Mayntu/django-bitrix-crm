from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseCurrency(BaseBitrixModel):
    bx_id = models.CharField(
        verbose_name='Код валюты', max_length=16)
    amount_cnt = models.IntegerField(
        verbose_name='Номинал', blank=True, null=True)
    amount = models.DecimalField(
        verbose_name='Курс обмена', max_digits=32, decimal_places=4,
        blank=True, null=True, default=None)
    full_name = models.CharField(
        verbose_name='Название', max_length=257, blank=True)
    format_string = models.CharField(
        verbose_name='Строка формата для вывода валюты', max_length=16,
        blank=True)
    base = models.BooleanField(blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.full_name}'


class Currency(BaseCurrency):
    pass
