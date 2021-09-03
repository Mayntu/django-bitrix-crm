from typing import Optional

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.module_loading import import_string
from oauth_client.models import Integration
from rest_framework import serializers

from bitrixapp.bitrix24 import get_api
from bitrixapp.config import SyncConfig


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

    def __init__(self, config: SyncConfig) -> None:
        super().__init__()
        self.config = config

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

        if self.config.save_raw:
            instance.raw_data = raw_data
            instance.save()

        return instance, created

    def from_integration(self, integration: Integration) -> None:
        api = get_api(integration=integration)
        params = {
            'order': {'ID': 'ASC'},
            'filter': {'>ID': 0},
            'start': -1,
        }
        if self.config.save_raw:
            params['select'] = ['*', 'UF_*']
        else:
            params['select'] = self.serializer.Meta.fields
        while True:
            response = api.call(self.api_method_list, params=params)
            if not response['result']:
                break

            for raw_data in response['result']:
                params['filter']['>ID'] = raw_data['ID']
                self.from_raw_data(integration=integration, raw_data=raw_data)

            # при получении пользовательских полей не работает фильтр >ID,
            # но в ответе появляется ненулевой total, используем его для выхода
            if response['total']:
                break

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


def get_syncronizer_config(entity: str) -> SyncConfig:
    entity = entity.replace('.', '_').lower()
    syncronizer_config = settings.BITRIXAPP_CONFIG.sync[entity]
    return syncronizer_config


def get_syncronizer(entity: str) -> BaseSync:
    syncronizer_config = get_syncronizer_config(entity)
    syncronizer_class = import_string(syncronizer_config.synchronizer)
    return syncronizer_class(config=syncronizer_config)


def sync_from_integration(entity: str, integration: Integration) -> None:
    syncronizer = get_syncronizer(entity)
    syncronizer.from_integration(integration=integration)


def sync_from_webhook(entity: str, integration: Integration,
                      webhook_data: dict) -> None:
    syncronizer = get_syncronizer(entity)
    syncronizer.from_webhook(integration=integration,
                             webhook_data=webhook_data)
