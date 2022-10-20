from django.db import models

from bitrixapp.models.base import BaseBitrixModel, BaseUserField


class BaseCrmQuote(BaseBitrixModel):
    bx_id = models.IntegerField(
        blank=True, null=True, db_index=True)
    sync_datetime = models.DateTimeField(
        blank=True, null=True)

    begindate = models.DateTimeField(
        blank=True, null=True)
    closedate = models.DateTimeField(
        blank=True, null=True)
    closed = models.BooleanField(
        blank=True, null=True)
    comments = models.TextField(
        blank=True)
    content = models.TextField(
        blank=True)
    date_create = models.DateTimeField(
        blank=True, null=True)
    date_modify = models.DateTimeField(
        blank=True, null=True)
    opened = models.BooleanField(
        blank=True, null=True)
    opportunity = models.DecimalField(
        blank=True, null=True, max_digits=32, decimal_places=2)
    quote_number = models.CharField(
        blank=True, max_length=255)
    tax_value = models.DecimalField(
        blank=True, null=True, max_digits=32, decimal_places=2)
    terms = models.TextField(
        blank=True)
    title = models.CharField(
        blank=True, max_length=1000)
    utm_campaign = models.CharField(
        blank=True, max_length=1000)
    utm_content = models.CharField(
        blank=True, max_length=1000)
    utm_medium = models.CharField(
        blank=True, max_length=1000)
    utm_sourse = models.CharField(
        blank=True, max_length=1000)
    utm_term = models.CharField(
        blank=True, max_length=1000)

    assigned_by_bx_id = models.IntegerField(
        blank=True, null=True)
    company_bx_id = models.IntegerField(
        blank=True, null=True)
    contact_bx_id = models.IntegerField(
        blank=True, null=True)
    created_by_bx_id = models.IntegerField(
        blank=True, null=True)
    currency_bx_id = models.IntegerField(
        blank=True, null=True)
    deal_bx_id = models.IntegerField(
        blank=True, null=True)
    lead_bx_id = models.IntegerField(
        blank=True, null=True)
    location_bx_id = models.IntegerField(
        blank=True, null=True)
    modify_by_bx_id = models.IntegerField(
        blank=True, null=True)
    mycompany_bx_id = models.IntegerField(
        blank=True, null=True)
    person_type_bx_id = models.IntegerField(
        blank=True, null=True)
    # здесь будет Status.status_id, а не Status.bx_id
    status_bx_id = models.CharField(
        blank=True, max_length=64)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class CrmQuote(BaseCrmQuote):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    created_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    currency = models.ForeignKey(
        'bitrixapp.Currency', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    lead = models.ForeignKey(
        'bitrixapp.Lead', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    # location = models.ForeignKey(
    #     'bitrixapp.', on_delete=models.CASCADE, related_name='+',
    #     blank=True, null=True)
    modify_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    mycompany = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)
    # person_type = models.ForeignKey(
    #     'bitrixapp.', on_delete=models.CASCADE, related_name='+',
    #     blank=True, null=True)
    status = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.CASCADE, related_name='+',
        blank=True, null=True)


class BaseCrmQuoteUserField(BaseUserField):
    bx_id = models.IntegerField(
        blank=True, null=True, db_index=True)
    sync_datetime = models.DateTimeField(
        blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True


class CrmQuoteUserField(BaseCrmQuoteUserField):
    pass
