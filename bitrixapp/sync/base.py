from typing import Optional

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.module_loading import import_string
from oauth_client.models import Integration
from rest_framework import serializers

from bitrixapp.bitrix24 import get_api


class BaseSync:
    """
    Суть ниженаписанного в разделении процесса синхронизации на этапы.
    Когда необходимо подтянуть все данные с нового портала, запускается метод
    `from_integration`, который подтягивает данные, передаёт их в цикле в
    `from_raw_data` где каждый кусок прогоняется через сериализатор. Валидные
    данные из сериализатора передаются в `from_valid_data`, где происходит
    создание или обновление записи в базе.
    `from_webhook` принимает сингал с хука, получает данные и передаёт в
    `from_raw_data`, дальше всё то же самое.
    """
    model: models.Model
    serializer: serializers.ModelSerializer
    api_method_list: str  # 'crm.contact.list', 'crm.deal.list', etc.
    api_method_get: str  # 'crm.contact.get', 'crm.deal.get', etc.

    def from_valid_data(self, integration: Integration, valid_data: dict
                        ) -> tuple[models.Model, bool]:
        bx_id = valid_data.pop('bx_id')
        instance, created = self.model.objects.update_or_create(
            integration=integration, bx_id=bx_id, defaults=valid_data)
        return instance, created

    def from_raw_data(self, integration: Integration, raw_data: dict
                      ) -> tuple[models.Model, bool]:
        serializer = self.serializer(data=raw_data)
        if not serializer.is_valid():
            raise ValidationError(str(serializer.errors))

        instance, created = self.from_valid_data(
            integration=integration, valid_data=serializer.validated_data)
        return instance, created

    def from_integration(self, integration: Integration) -> None:
        api = get_api(integration=integration)
        last_id = '0'
        while True:
            response = api.call(self.api_method_list, params={
                'order': {'ID': 'ASC'},
                'filter': {'>ID': last_id},
                'select': self.serializer.Meta.fields,
                'start': -1,
            })
            if not response['result']:
                break

            for raw_data in response['result']:
                last_id = raw_data['ID']
                self.from_raw_data(integration=integration, raw_data=raw_data)

    def from_webhook(self, integration: Integration, webhook_data: dict
                     ) -> None:
        api = get_api(integration=integration)
        # TODO прогонять через сериализатор
        bx_id = int(webhook_data['data']['FIELDS']['ID'])
        response = api.call_with_retry(self.api_method_get, params={
            'id': bx_id,
        })
        self.from_raw_data(integration=integration,
                           raw_data=response['result'])


def get_syncronizer(entity: str) -> Optional[BaseSync]:
    entity = entity.replace('.', '_').lower()
    sync_config = settings.BITRIXAPP_CONFIG.sync[entity]
    return import_string(sync_config.synchronizer)


def sync_from_integration(entity: str, integration: Integration) -> None:
    Syncronizer = get_syncronizer(entity)
    Syncronizer().from_integration(integration=integration)


def sync_from_webhook(entity: str, integration: Integration,
                      webhook_data: dict) -> None:
    Syncronizer = get_syncronizer(entity)
    Syncronizer().from_webhook(integration=integration,
                               webhook_data=webhook_data)
