from typing import Optional

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import AbstractUser
from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import UserDepartmentApiMixin as UserDepartmentBaseSync
from .base import BitrixModel
from .fields import BooleanField, CharField, PhoneField, DateTimeField
from .. import services
from ..models import BitrixUser, BaseBitrixUser

User = get_user_model()


class SyncBitrixUserSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(
        source='bx_id')

    ACTIVE = BooleanField(
        source='active', required=False)

    NAME = CharField(
        source='name', allow_blank=True, required=False)
    LAST_NAME = CharField(
        source='last_name', allow_blank=True, required=False)
    SECOND_NAME = CharField(
        source='second_name', allow_blank=True, required=False)

    EMAIL = CharField(
        source='email', allow_blank=True, required=False)

    TIME_ZONE = CharField(
        source='time_zone', allow_blank=True, required=False)
    # TODO моделька требует уточнения, поэтому синхронизацию пока отключаю;
    #  возможно, понадобится кастомное поле, т.к. None в качестве значения не
    #  хотелось бы иметь
    # TIME_ZONE_OFFSET = serializers.IntegerField(
    #     source='time_zone_offset', allow_null=True, required=False)

    PERSONAL_BIRTHDAY = DateTimeField(
        source='personal_birthday', allow_null=True, required=False)
    PERSONAL_PHONE = PhoneField(
        source='personal_phone', allow_blank=True, required=False)
    PERSONAL_MOBILE = PhoneField(
        source='personal_mobile', allow_blank=True, required=False)
    PERSONAL_CITY = CharField(
        source='personal_city', allow_blank=True, required=False)
    PERSONAL_STATE = CharField(
        source='personal_state', allow_blank=True, required=False)
    PERSONAL_COUNTRY = CharField(
        source='personal_country', allow_blank=True, required=False)

    WORK_COMPANY = CharField(
        source='work_company', allow_blank=True, required=False)
    WORK_DEPARTMENT = CharField(
        source='work_department', allow_blank=True, required=False)
    WORK_POSITION = CharField(
        source='work_position', allow_blank=True, required=False)
    WORK_PHONE = PhoneField(
        source='work_phone', allow_blank=True, required=False)
    WORK_CITY = CharField(
        source='work_city', allow_blank=True, required=False)
    WORK_STATE = CharField(
        source='work_state', allow_blank=True, required=False)
    WORK_COUNTRY = CharField(
        source='work_country', allow_blank=True, required=False)

    UF_DEPARTMENT = serializers.ListField(
        child=serializers.IntegerField(), source='departments',
        required=False)

    class Meta:
        model = BitrixUser
        fields = [
            'ID',
            'ACTIVE',
            'NAME',
            'LAST_NAME',
            'SECOND_NAME',
            'EMAIL',
            'TIME_ZONE',
            # 'TIME_ZONE_OFFSET',
            'PERSONAL_BIRTHDAY',
            'PERSONAL_PHONE',
            'PERSONAL_MOBILE',
            'PERSONAL_CITY',
            'PERSONAL_STATE',
            'PERSONAL_COUNTRY',
            'WORK_COMPANY',
            'WORK_DEPARTMENT',
            'WORK_POSITION',
            'WORK_PHONE',
            'WORK_CITY',
            'WORK_STATE',
            'WORK_COUNTRY',
            'UF_DEPARTMENT',
        ]


class SyncBitrixUser(UserDepartmentBaseSync):
    model = BitrixUser
    serializer = SyncBitrixUserSerializer
    api_method_list = 'user.get'
    api_method_get = 'user.get'

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BaseBitrixUser, bool]:
        """
        :param fast: Не заполняются опциональные FK и M2M поля, не проверяется
                     наличие админских полномочий, не создаётся пользователь
        """
        department_bx_ids = valid_data.pop('departments', [])

        bitrix_user, bitrix_user_created = super().from_valid_data(
            integration, valid_data, fast=fast, **kwargs)

        if not fast:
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
                    ) -> tuple[Optional[User], Optional[bool]]:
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
