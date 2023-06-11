from django.db import models

from bitrixapp.models.base import BaseBitrixModel, BaseUserField


class BaseDeal(BaseBitrixModel):
    title = models.CharField(max_length=1000, blank=True, db_index=True)
    assigned_by_bx_id = models.IntegerField(blank=True, null=True)
    begindate = models.DateTimeField(blank=True, null=True, db_index=True)
    closedate = models.DateTimeField(blank=True, null=True, db_index=True)
    closed = models.BooleanField(blank=True, null=True, db_index=True)
    comments = models.TextField(blank=True)
    opportunity = models.DecimalField(
        max_digits=32, decimal_places=2, blank=True, null=True)
    stage_semantic_id = models.CharField(
        max_length=20, blank=True, db_index=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class Deal(BaseDeal):
    assigned_by = models.ForeignKey(
        'bitrixapp.BitrixUser', on_delete=models.SET_NULL,
        related_name='+', blank=True, null=True)
    # для новых проектов использовать
    # category = models.ForeignKey(
    #     'bitrixapp.CrmCategory', on_delete=models.SET_NULL, related_name='+',
    #     blank=True, null=True)
    category = models.ForeignKey(
        'bitrixapp.DealCategory', on_delete=models.SET_NULL, blank=True,
        null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL, blank=True, null=True)
    contacts = models.ManyToManyField(
        'bitrixapp.Contact', related_name='deals',
        through='bitrixapp.DealContact', blank=True)
    products = models.ManyToManyField(
        'bitrixapp.Product', related_name='deals',
        through='bitrixapp.DealProductRows', blank=True)
    # для новых проектов использовать вместо status:
    # stage = models.ForeignKey(
    #     'bitrixapp.Status', on_delete=models.SET_NULL, related_name='+',
    #     limit_choices_to={'entity_id__startswith': 'DEAL_STAGE'},
    #     blank=True, null=True)
    status = models.ForeignKey(
        'bitrixapp.Status', on_delete=models.SET_NULL, blank=True, null=True)
    currency = models.ForeignKey(
        'bitrixapp.Currency', on_delete=models.SET_NULL, blank=True, null=True)


class DealContact(models.Model):
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE,
        related_name='deal_contacts')
    contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.CASCADE,
        related_name='deal_contacts')
    is_primary = models.BooleanField()

    class Meta:
        unique_together = ['deal', 'contact']

    def __str__(self):
        return f'{self.deal} - {self.contact}'


class BaseDealUserField(BaseUserField):
    class Meta(BaseBitrixModel.Meta):
        abstract = True


class DealUserField(BaseDealUserField):
    pass


class BaseDealCategory(BaseBitrixModel):
    name = models.CharField(max_length=1000, blank=True)
    is_locked = models.BooleanField(blank=True, null=True)
    status_entity_id = models.CharField(max_length=32, blank=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name}'


class DealCategory(BaseDealCategory):
    pass


class BaseDealProductRows(BaseBitrixModel):
    price = models.DecimalField(
        max_digits=32, decimal_places=2,
        blank=True, null=True)
    quantity = models.DecimalField(
        max_digits=32, decimal_places=4,
        blank=True, null=True)
    tax_rate = models.IntegerField(blank=True, null=True)
    tax_included = models.BooleanField(blank=True, null=True)

    class Meta(BaseBitrixModel.Meta):
        abstract = True


class DealProductRows(BaseDealProductRows):
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE,
        related_name='deal_productrows',)
    product = models.ForeignKey(
        'bitrixapp.Product', on_delete=models.CASCADE,
        related_name='productrows')
