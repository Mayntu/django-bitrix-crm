from django.db import models


class BaseBitrixType(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='bitrix_types')
    entity = models.CharField(max_length=64, help_text='crm_deal')
    entity_type_id = models.PositiveSmallIntegerField(blank=True, null=True)
    title = models.CharField(max_length=255)

    class Meta:
        abstract = True
        unique_together = ['integration', 'entity', 'entity_type_id']

    def __str__(self):
        return f'{self.title}'


class BaseBitrixField(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='bitrix_fields')
    bitrix_type = models.ForeignKey(
        'bitrixapp.BaseBitrixType', on_delete=models.CASCADE,
        related_name='bitrix_fields')
    name = models.CharField(max_length=255, help_text='UF_CRM_...')
    type = models.CharField(max_length=255, help_text='string')
    label = models.CharField(max_length=255, help_text='Моё поле')
    items = models.JSONField(blank=True, default=list)

    class Meta:
        abstract = True
        unique_together = ['integration', 'bitrix_type', 'name']

    def __str__(self):
        return f'{self.label}'


class BaseLocalField(models.Model):
    content_type = models.ForeignKey(
        'contenttypes.ContentType', on_delete=models.CASCADE,
        related_name='local_fields')
    name = models.CharField(max_length=255, help_text='my_field')
    label = models.CharField(max_length=255, help_text='Моё поле')

    class Meta:
        abstract = True
        unique_together = ['content_type', 'name']

    def __str__(self):
        return f'{self.label}'

    @property
    def instance(self) -> models.Field:
        return self.content_type.model_class()._meta.get_field(self.name)


class BaseFieldBinding(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='field_bindings')
    bitrix_field = models.ForeignKey(
        'bitrixapp.BaseBitrixField', on_delete=models.CASCADE,
        related_name='field_bindings')
    local_field = models.ForeignKey(
        'bitrixapp.BaseLocalField', on_delete=models.CASCADE,
        related_name='field_bindings')

    class Meta:
        abstract = True
        unique_together = ['integration', 'bitrix_field', 'local_field']

    def __str__(self):
        return f'{self.bitrix_field} -> {self.local_field}'

    def clean(self):
        self.validate_unique()


class BaseValueBinding(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='value_bindings')
    field_binding = models.ForeignKey(
        'bitrixapp.BaseFieldBinding', on_delete=models.CASCADE,
        related_name='value_bindings')
    bitrix_value = models.CharField(max_length=64)
    local_value = models.CharField(max_length=64)

    class Meta:
        abstract = True
        unique_together = ['integration', 'field_binding', 'bitrix_value',
                           'local_value']

    def __str__(self):
        return f'{self.field_binding}: ' \
               f'{self.bitrix_value} -> {self.local_value}'

    def clean(self):
        self.validate_unique()
