from typing import Tuple, Optional

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import AbstractUser
from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import UserDepartmentApiMixin
from .base import BaseSync, BitrixModel
from .fields import BooleanField, CharField, PhoneField
from .. import services
from ..models import BitrixUser, BaseBitrixUser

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
    TIME_ZONE = CharField(
        source='time_zone', allow_blank=True, required=False)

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
            'TIME_ZONE',
        ]


class SyncBitrixUser(UserDepartmentApiMixin, BaseSync):
    model = BitrixUser
    serializer = SyncBitrixUserSerializer
    api_method_list = 'user.get'
    api_method_get = 'user.get'

    def from_valid_data(self, integration: Integration, valid_data: dict,
                        **kwargs) -> Tuple[BaseBitrixUser, bool]:
        department_bx_ids = valid_data.pop('departments', [])
        bitrix_user, bitrix_user_created = \
            super().from_valid_data(integration, valid_data, **kwargs)
        self.attach_departments(integration, bitrix_user, department_bx_ids)
        user, user_created = self.ensure_user(integration, bitrix_user)
        self.check_admin_status(integration, user, bitrix_user)
        return bitrix_user, bitrix_user_created

    def attach_departments(self, integration: Integration,
                           bitrix_user: BaseBitrixUser,
                           external_ids: list) -> None:
        self.attach_related_many(
            integration=integration, instance=bitrix_user,
            field_name='departments', entity='department',
            external_ids=external_ids)

    def ensure_user(self, integration: Integration, bitrix_user: BaseBitrixUser
                    ) -> Tuple[Optional[User], Optional[bool]]:
        # проверяем наличие поля
        User: AbstractUser = self.get_related_model('user')
        if not User:
            return None, None

        user, created = bitrix_user.user, False
        if not user:
            username = self.get_username(integration, bitrix_user)
            password = make_password(password=None)
            user, created = User.objects.get_or_create(
                username=username, defaults={'password': password})
            bitrix_user.user = user
            bitrix_user.save(update_fields=['user'])

        pairs = [
            ['first_name', 'name'],
            ['last_name', 'last_name'],
            ['is_active', 'active'],
        ]
        update_fields = []
        for user_field, bitrix_user_field in pairs:
            user_value = getattr(user, user_field)
            bitrix_user_value = getattr(bitrix_user, bitrix_user_field)
            if user_value != bitrix_user_value:
                setattr(user, user_field, bitrix_user_value)
                update_fields.append(user_field)
        if update_fields:
            user.save(update_fields=update_fields)

        return user, created

    def get_username(self, integration: Integration,
                     bitrix_user: BitrixModel) -> str:
        username = f'{bitrix_user.bx_id}@{integration.endpoint}'
        return username

    def check_admin_status(self, integration: Integration,
                           user: User, bitrix_user: BitrixUser):
        is_admin = bitrix_user.active and services.is_admin(user, integration)
        if bitrix_user.is_admin != is_admin:
            bitrix_user.is_admin = is_admin
            bitrix_user.save(update_fields=['is_admin'])
