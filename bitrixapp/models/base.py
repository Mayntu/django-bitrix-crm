from typing import TypeVar

from django.contrib.postgres.indexes import GinIndex
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class BaseBitrixModel(models.Model):
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='+')
    bx_id = models.IntegerField(blank=True, null=True)
    raw_data = models.JSONField(
        blank=True, default=dict, encoder=DjangoJSONEncoder)

    class Meta:
        abstract = True
        unique_together = [
            ['integration', 'bx_id'],
        ]
        indexes = [GinIndex(fields=['raw_data'])]


BitrixModel = TypeVar('BitrixModel', bound=BaseBitrixModel)


class BaseUserField(BaseBitrixModel):
    bx_id = models.IntegerField(blank=True, null=True, db_index=True)
    sync_datetime = models.DateTimeField(blank=True, null=True)

    list = models.JSONField(blank=True, default=list)
    user_type_id = models.CharField(max_length=64)
    field_name = models.CharField(max_length=64)

    edit_form_label = models.JSONField(blank=True, default=dict)
    list_column_label = models.JSONField(blank=True, default=dict)
    list_filter_label = models.JSONField(blank=True, default=dict)

    class Meta(BaseBitrixModel.Meta):
        abstract = True

    def __str__(self):
        return f'{self.integration} {self.bx_id} {self.field_name}'

    @property
    def list_sorted(self):
        return sorted(self.list, key=lambda i: int(i['SORT']))

    def get_label(self, label_type='edit_form_label', lang='ru'):
        """
        Лейблы не синхронизируются при использовании метода .list, поэтому
        при их полном отсутствии запускаем синхронизацию по .get
        Вообще это адовый костыль, но есть надежда, что лейблы будут
        запрашиваться редко, а для большинства полей .get уже будет вызван при
        обработке вебхуков
        """
        if not self.edit_form_label and \
                not self.list_column_label and \
                not self.list_filter_label:
            from bitrixapp.sync import sync_from_external_id

            # HARDCODE
            entity = self.__class__.__name__.lower()
            entity = entity.replace('crm', '').replace('userfield', '')
            entity = 'crm_' + entity + '_userfield'

            uf, _ = sync_from_external_id(entity, self.integration, self.bx_id)
            self.edit_form_label = uf.edit_form_label
            self.list_column_label = uf.list_column_label
            self.list_filter_label = uf.list_filter_label

        return getattr(self, label_type, {}).get(lang, '')
