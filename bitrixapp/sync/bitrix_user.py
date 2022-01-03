from typing import Tuple

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.db.models import Model
from oauth_client.models import Integration
from rest_framework import serializers

from .base import BaseSync, BaseWebhookFieldsSerializer, BaseWebhookSerializer
from .fields import BooleanField, CharField, PhoneField
from ..models import BitrixUser

User = get_user_model()


class SyncBitrixUserSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(
        source='bx_id')
    ACTIVE = BooleanField(
        source='active', required=False)
    EMAIL = CharField(
        source='email', allow_blank=True, required=False)
    NAME = CharField(
        source='name', allow_blank=True, required=False)
    LAST_NAME = CharField(
        source='last_name', allow_blank=True, required=False)
    SECOND_NAME = CharField(
        source='second_name', allow_blank=True, required=False)
    PERSONAL_PHONE = PhoneField(
        source='personal_phone', allow_blank=True, required=False)
    PERSONAL_MOBILE = CharField(
        source='personal_mobile', allow_blank=True, required=False)
    # TODO моделька требует уточнения, поэтому синхронизацию пока отключаю;
    #  возможно, понадобится кастомное поле, т.к. None в качестве значения не
    #  хотелось бы иметь
    # TIME_ZONE_OFFSET = serializers.IntegerField(
    #     source='time_zone_offset', allow_null=True, required=False)
    WORK_POSITION = CharField(
        source='work_position', allow_blank=True, required=False)
    UF_DEPARTMENT = serializers.ListField(
        child=serializers.IntegerField(), source='departments',
        required=False)

    class Meta:
        model = BitrixUser
        fields = [
            'ID',
            'ACTIVE',
            'EMAIL',
            'NAME',
            'LAST_NAME',
            'SECOND_NAME',
            'PERSONAL_PHONE',
            'PERSONAL_MOBILE',
            # 'TIME_ZONE_OFFSET',
            'WORK_POSITION',
            'UF_DEPARTMENT',
        ]


class BitrixUserWebhookSerializer(BaseWebhookSerializer):
    """
    Внимание, структура отличается от вебхуков CRM:
    ``{'event': 'onSomethingAdd', 'data': {'ID': 1}}``
    """
    data = BaseWebhookFieldsSerializer()

    def get_entity_id(self) -> int:
        return self.validated_data['data']['ID']


class SyncBitrixUser(BaseSync):
    model = BitrixUser
    serializer = SyncBitrixUserSerializer
    webhook_serializer = BitrixUserWebhookSerializer
    api_method_list = 'user.get'
    api_method_get = 'user.get'

    def from_valid_data(self, integration: Integration, valid_data: dict,
                        **kwargs) -> Tuple[Model, bool]:
        department_bx_ids = valid_data.pop('departments', [])
        bitrix_user, bitrix_user_created = \
            super().from_valid_data(integration, valid_data, **kwargs)
        self.attach_departments(integration, bitrix_user, department_bx_ids)
        user, user_created = self.ensure_user(integration, bitrix_user)
        return bitrix_user, bitrix_user_created

    def attach_departments(self, integration: Integration,
                           bitrix_user: BitrixUser,
                           external_ids: list) -> None:
        self.attach_related_many(
            integration=integration, instance=bitrix_user,
            field_name='departments', entity='department',
            external_ids=external_ids)

    def ensure_user(self, integration: Integration,
                    bitrix_user: BitrixUser) -> Tuple[User, bool]:
        if bitrix_user.user:
            return bitrix_user.user, False

        username = self.get_username(integration, bitrix_user)
        password = make_password(password=None)
        user, created = User.objects.get_or_create(
            username=username, defaults={'password': password})
        bitrix_user.user = user
        bitrix_user.save(update_fields=['user'])
        return bitrix_user.user, created

    def get_username(self, integration: Integration,
                     bitrix_user: BitrixUser) -> str:
        username = f'{bitrix_user.bx_id}@{integration.endpoint}'
        return username
