from django.db import models


class BaseBitrixModel(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE)
    bx_id = models.IntegerField(blank=True, null=True)

    class Meta:
        abstract = True
        unique_together = ['integration', 'bx_id']


class Company(BaseBitrixModel):
    title = models.CharField(max_length=1000, blank=True)

    class Meta(BaseBitrixModel.Meta):
        pass

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class Contact(BaseBitrixModel):
    name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=255, blank=True)

    class Meta(BaseBitrixModel.Meta):
        pass

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.name} {self.last_name}'


class Deal(BaseBitrixModel):
    title = models.CharField(max_length=1000, blank=True)
    assigned_by_id = models.IntegerField(blank=True, null=True)
    company = models.ForeignKey(
        'bitrixapp.Company', on_delete=models.SET_NULL, blank=True, null=True)
    contacts = models.ManyToManyField(
        'bitrixapp.Contact', related_name='deals',
        through='bitrixapp.DealContact', blank=True)

    class Meta(BaseBitrixModel.Meta):
        pass

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.title}'


class DealContact(models.Model):
    deal = models.ForeignKey(
        'bitrixapp.Deal', on_delete=models.CASCADE,
        related_name='deal_contacts')
    contact = models.ForeignKey(
        'bitrixapp.Contact', on_delete=models.CASCADE,
        related_name='deal_contacts')

    class Meta:
        unique_together = ['deal', 'contact']

    def __str__(self):
        return f'{self.deal} - {self.contact}'
