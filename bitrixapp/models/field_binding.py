from django.db import models


class BaseFieldBinding(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='field_bindings')

    entity = models.CharField(max_length=64)
    entity_type_id = models.CharField(max_length=16, blank=True)

    bitrix_field = models.CharField(max_length=64)
    local_field = models.CharField(max_length=64)

    class Meta:
        abstract = True

    def __str__(self):
        return f'{self.entity}' \
               f'{f"_{self.entity_type_id}" if self.entity_type_id else ""}: ' \
               f'{self.bitrix_field} -> {self.local_field}'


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

    def __str__(self):
        return f'{self.field_binding}: ' \
               f'{self.bitrix_value} -> {self.local_value}'
