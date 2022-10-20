from django.db import models

from bitrixapp.choices import EntityTypeAbbr
from bitrixapp.models.base import BaseBitrixModel


class BaseCrmItemProductRow(BaseBitrixModel):
    ownerId = models.IntegerField(blank=True, null=True)
    ownerType = models.CharField(
        choices=EntityTypeAbbr.choices, max_length=3, blank=True, null=True)
    productName = models.CharField(
        max_length=255, blank=True, null=True)
    price = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    priceAccount = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    priceExclusive = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    priceNetto = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    priceBrutto = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    quantity = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    discountTypeId = models.PositiveSmallIntegerField(default=2)
    discountRate = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    discountSum = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    taxRate = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    taxIncluded = models.BooleanField(blank=True, null=True, default=False)
    customized = models.BooleanField(blank=True, null=True, default=True)
    measureName = models.CharField(max_length=100, blank=True, null=True)
    sort = models.IntegerField(blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} - {self.bx_id} - {self.productName}'


class CrmItemProductRow(BaseCrmItemProductRow):
    measure = models.ForeignKey(
        'bitrixapp.Measure', on_delete=models.SET_NULL,
        related_name='item_productrows', blank=True, null=True)
    owner_smart_invoice = models.ForeignKey(
        'bitrixapp.CrmSmartInvoice', on_delete=models.SET_NULL,
        related_name='invoice_productrows', blank=True, null=True)
    product = models.ForeignKey(
        'bitrixapp.Product', on_delete=models.SET_NULL,
        related_name='item_productrows', blank=True, null=True)
