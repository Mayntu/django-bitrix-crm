from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync, BitrixModel
from .fields import CharField, PhoneMultiField, EmailMultiField
from ..models import Company


class SyncCompanySerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = CharField(source='title', allow_blank=True)
    COMMENTS = CharField(source='comments', allow_blank=True)

    PHONE = PhoneMultiField(source='phone', required=False)
    EMAIL = EmailMultiField(source='email', required=False)

    ASSIGNED_BY_ID = serializers.IntegerField(
        source='assigned_by.bx_id', allow_null=True, required=False)

    class Meta:
        model = Company
        fields = [
            'ID', 'TITLE', 'COMMENTS', 'PHONE', 'EMAIL', 'ASSIGNED_BY_ID'
        ]


class SyncCompany(CrmApiMixin, BaseSync):
    model = Company
    serializer = SyncCompanySerializer
    api_method_list = 'crm.company.list'
    api_method_get = 'crm.company.get'
    multifields = ['PHONE', 'EMAIL', 'WEB', 'IM']

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        """
        :param fast: Не заполняются опциональные FK и M2M поля. Внимание,
                     потомки базового синхронизатора могут добавлять другие
                     ограничения.
        """
        assigned_by_external_id = valid_data.pop('assigned_by', {}).get('bx_id')

        company, company_created = super().from_valid_data(
            integration, valid_data, fast=fast, **kwargs)

        if not fast:
            update_fields = []
            update_fields += self.attach_assigned_by(
                integration, company, assigned_by_external_id, save=False)
            if update_fields:
                company.save(update_fields=update_fields)

        return company, company_created

    def attach_assigned_by(self, integration: Integration, company: Company,
                           assigned_by_external_id: int,
                           save: bool = True) -> list[str]:
        return self.attach_related(
            integration=integration, instance=company,
            field_name='assigned_by', entity='user',
            external_id=assigned_by_external_id, save=save)
