from typing import Union, Optional

from django.core.exceptions import FieldDoesNotExist
from django.db import models
from django.db.models import UniqueConstraint, Q

from bitrixapp.utils import non_blocking_update_or_create


class BaseBitrixType(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='bitrix_types')
    entity = models.CharField(max_length=64, help_text='crm_deal')
    entity_type_id = models.PositiveSmallIntegerField(blank=True, null=True)
    title = models.CharField(max_length=255)

    class Meta:
        abstract = True
        constraints = [
            UniqueConstraint(
                fields=['integration', 'entity', 'entity_type_id'],
                name='unique_with_entity_type_id',
                condition=Q(entity_type_id__isnull=False),
            ),
            UniqueConstraint(
                fields=['integration', 'entity'],
                name='unique_without_entity_type_id',
                condition=Q(entity_type_id__isnull=True),
            ),
        ]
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
    is_multiple = models.BooleanField(default=False)
    label = models.CharField(max_length=255, help_text='Моё поле')
    status_entity_id = models.CharField(
        max_length=255, blank=True, help_text='DEAL_STAGE')
    items = models.JSONField(blank=True, default=list)
    settings = models.JSONField(blank=True, default=dict)

    class Meta:
        abstract = True
        unique_together = ['integration', 'bitrix_type', 'name']

    def __str__(self):
        return f'{self.label} - {self.name}'


class BaseLocalField(models.Model):
    """
    Поле в локальной модели. В большинстве случаев должно соответствовать
    реальному полю, однако может быть и виртуальным. В этом случае
    content_type всё равно указывает на нужную модель, а name задаётся
    произвольно. При этом в синхронизаторе должна быть явно прописана
    обработка для такого поля. Важно понимать, что виртуальные поля - это не
    страховка от опечаток, а вынужденная мера для случаев, когда, например,
    поле в Битриксе имеет тип "crm" и может содержать в себе компании,
    контакты и прочие сущности одновременно.
    """
    content_type = models.ForeignKey(
        'contenttypes.ContentType', on_delete=models.CASCADE,
        related_name='local_fields')
    name = models.CharField(max_length=255, help_text='my_field')
    label = models.CharField(max_length=255, help_text='Моё поле')
    required = models.BooleanField(default=False)
    allow_value_binding = models.BooleanField(default='False')
    allow_value_autogeneration = models.BooleanField(default='False')

    class Meta:
        abstract = True
        unique_together = ['content_type', 'name']

    def __str__(self):
        return f'{self.label}'

    @property
    def instance(self) -> Optional[models.Field]:
        """
        Возвращает инстанс поля модели, на который указывает это BaseLocalField
        """
        try:
            return self.content_type.model_class()._meta.get_field(self.name)
        except FieldDoesNotExist:
            return None  # только для виртуальных полей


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
    type = models.CharField(max_length=64, default='common')

    class Meta:
        abstract = True
        unique_together = ['integration', 'bitrix_field', 'local_field']

    def __str__(self):
        return f'{self.bitrix_field} -> {self.local_field}'

    def clean(self):
        self.validate_unique()

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        # см. описание get_or_create_local_value
        if self.local_field.allow_value_autogeneration:
            for item in self.bitrix_field.items:
                try:
                    self.get_or_create_local_value(item['ID'])
                except NotImplementedError:
                    continue


    def transform_local_value(self, local_value: str
                              ) -> Union[models.Model, None, str]:
        """
        Преобразовывает строковое значение из BaseValueBinding.local_value в
        объект, используемый для привязки. Например, если BaseValueBinding
        используется для привязки значений списочного поля к департаментам,
        то этот метод будет принимать id департамента (в виде строки), а
        возвращать инстанс Department-а. Если поле не является ForeignKey,
        то значение возвращается как есть.
        """
        model = getattr(self.local_field.instance, 'related_model', None)
        if model:
            return model.objects \
                .filter(integration=self.integration, id=local_value) \
                .first()
        return local_value

    def get_or_create_local_value(self, raw_value: Union[str, int]
                                  ) -> models.Model:
        """
        Автогенерацию значений имеет смысл использовать, например, если надо
        скопировать списочное поле со статусами или чем-то подобным.
        Использовать простое поле с choices мы не можем, т.к. нет возможности
        предусмотеть и забить в код все значения, зато можно использовать
        ForeignKey на простую модель, которая и будет их содержать.
        Код метода написан больше в качестве иллюстрации и подразумевает
        переопределение и адаптацию.
        """
        model = getattr(self.local_field.instance, 'related_model', None)
        if model:
            for item in self.bitrix_field.items:
                if str(raw_value) == str(item['ID']):
                    local_value, created = non_blocking_update_or_create(
                        model.objects, defaults={'bx_value': item['VALUE']},
                        integration=self.integration,
                        bitrix_field=self.bitrix_field,
                        bx_id=item['ID'])
                    return local_value

        raise NotImplementedError()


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
