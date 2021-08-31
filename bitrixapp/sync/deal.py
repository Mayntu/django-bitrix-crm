from typing import Dict, Tuple, Optional

from django.core.exceptions import FieldDoesNotExist
from django.db import models
from django.utils.functional import cached_property
from oauth_client.models import Integration
from rest_framework import serializers

from .base import BaseSync
from .fields import CharField, BooleanField
from ..bitrix24 import get_api
from ..models import Deal


class SyncDealSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = CharField(source='title', allow_blank=True)
    ASSIGNED_BY_ID = serializers.IntegerField(
        source='assigned_by_id', allow_null=True)
    BEGINDATE = serializers.DateField(source='begindate', allow_null=True)
    CLOSEDATE = serializers.DateField(source='closedate', allow_null=True)
    CLOSED = BooleanField(source='closed', allow_null=True)
    COMPANY_ID = serializers.IntegerField(
        source='company.bx_id', allow_null=True)

    class Meta:
        model = Deal
        fields = [
            'ID', 'TITLE', 'ASSIGNED_BY_ID', 'BEGINDATE', 'CLOSEDATE',
            'CLOSED', 'COMPANY_ID',
        ]


class SyncDeal(BaseSync):
    model = Deal
    serializer = SyncDealSerializer
    api_method_list = 'crm.deal.list'
    api_method_get = 'crm.deal.get'

    def from_valid_data(self, integration: Integration, valid_data: Dict
                        ) -> Tuple[models.Model, bool]:
        company_bx_id = valid_data.pop('company', {}).get('bx_id')
        company = None
        if self.company_model:
            company = self.company_model.objects \
                .filter(integration=integration, bx_id=company_bx_id) \
                .first()
        valid_data['company'] = company
        deal, deal_created = super().from_valid_data(integration, valid_data)
        self.attach_contacts(integration, deal)
        return deal, deal_created

    def attach_contacts(self, integration: Integration, deal: Deal) -> None:
        if not self.contact_model or not self.deal_contact_model:
            return
        # TODO оптмизировать производительность, лишние запросы
        api = get_api(integration=integration)
        contacts_response = api.call(
            'crm.deal.contact.items.get', params={'id': deal.bx_id})
        for contact_raw in contacts_response['result']:
            # TODO прогонять через сериализатор
            contact_bx_id = contact_raw['CONTACT_ID']
            try:
                contact = self.contact_model.objects \
                    .get(integration=integration, bx_id=contact_bx_id)
                self.deal_contact_model.objects \
                    .get_or_create(deal=deal, contact=contact)
            except self.contact_model.DoesNotExist:
                continue

    @cached_property
    def company_model(self) -> Optional[models.Model]:
        try:
            field = self.model._meta.get_field('company')
            return field.related_model
        except FieldDoesNotExist:
            return None

    @cached_property
    def contact_model(self) -> Optional[models.Model]:
        try:
            field = self.model._meta.get_field('contacts')
            return field.related_model
        except FieldDoesNotExist:
            return None

    @cached_property
    def deal_contact_model(self) -> Optional[models.Model]:
        try:
            field = self.model._meta.get_field('contacts')
            return field.remote_field.through
        except FieldDoesNotExist:
            return None
