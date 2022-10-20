from django.db import models

from bitrixapp.models.base import BaseBitrixModel


class BaseCrmSmartInvoice(BaseBitrixModel):
    title = models.CharField(max_length=255, blank=True)
    xmlId = models.CharField(max_length=255, blank=True)
    opened = models.BooleanField(blank=True, null=True, default=False)
    comments = models.TextField(blank=True)
    sourceId = models.CharField(max_length=100, blank=True)
    taxValue = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    begindate = models.DateTimeField(blank=True, null=True)
    closedate = models.DateTimeField(blank=True, null=True)
    movedTime = models.DateTimeField(blank=True, null=True)
    parentId2 = models.IntegerField(blank=True, null=True)
    parentId7 = models.IntegerField(blank=True, null=True)
    webformId = models.IntegerField(blank=True, null=True)
    # Обязательное, если используется режим налога на документ
    locationId = models.CharField(max_length=255, blank=True)
    createdTime = models.DateTimeField(blank=True, null=True)
    opportunity = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    updatedTime = models.DateTimeField(blank=True, null=True)
    entityTypeId = models.PositiveSmallIntegerField(
        blank=True, null=True, db_index=True)
    accountNumber = models.CharField(max_length=255, blank=True)
    sourceDescription = models.CharField(max_length=255, blank=True)
    isManualOpportunity = models.BooleanField(
        blank=True, null=True, default=False)
    # utmSource = None
    # utmMedium = None
    # utmCampaign = None
    # utmContent = None
    # utmTerm = None

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} - {self.bx_id} - {self.title}'


class CrmSmartInvoice(BaseCrmSmartInvoice):
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE,
        related_name='invoices', blank=True, null=True)
    movedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_moved_by', blank=True, null=True)
    mycompany = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL,
        related_name='invoices_mycompany', blank=True, null=True)
    stage = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL,
        related_name='invoices_stage', blank=True, null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL,
        related_name='invoices_company', blank=True, null=True)
    contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.SET_NULL,
        related_name='invoices', blank=True, null=True)
    createdBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_created_by', blank=True, null=True)
    updatedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_updated_by', blank=True, null=True)
    category = models.ForeignKey(
        'bitrixapp.CrmCategory', on_delete=models.SET_NULL,
        related_name='invoices', blank=True, null=True)
    currency = models.ForeignKey(
        'bitrixapp.Currency', on_delete=models.SET_NULL,
        related_name='invoices', blank=True, null=True)
    assignedBy = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='invoices_assigned_by', blank=True, null=True)
    previousStage = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL,
        related_name='invoices_previous_stage', blank=True, null=True)
