from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseMeasure(BaseBitrixModel):
    code = models.IntegerField()
    is_default = models.BooleanField()
    title = models.CharField(max_length=257)
    symbol_intl = models.CharField(max_length=257, blank=True)
    symbol_letter_intl = models.CharField(max_length=257, blank=True)
    symbol_rus = models.CharField(max_length=257, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True
        unique_together = BaseBitrixModel.Meta.unique_together + [
            ['integration', 'code'],
        ]

    def __str__(self):
        return f'{self.integration} {self.title}'


class Measure(BaseMeasure):
    pass
