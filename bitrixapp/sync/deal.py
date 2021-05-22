from typing import Dict, Tuple

from django.db import models
from oauth_client.models import Integration
from rest_framework import serializers

from .base import BaseSync
from .fields import CharField
from ..bitrix24 import get_api
from ..models import Deal, Company, Contact, DealContact


class SyncDealSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(source='bx_id')
    TITLE = CharField(source='title', allow_blank=True)
    ASSIGNED_BY_ID = serializers.IntegerField(
        source='assigned_by_id', allow_null=True)
    COMPANY_ID = serializers.IntegerField(
        source='company.bx_id', allow_null=True)

    class Meta:
        model = Deal
        fields = ['ID', 'TITLE', 'ASSIGNED_BY_ID', 'COMPANY_ID']


class SyncDeal(BaseSync):
    model = Deal
    serializer = SyncDealSerializer
    api_method_list = 'crm.deal.list'
    api_method_get = 'crm.deal.get'

    def from_valid_data(self, integration: Integration, valid_data: Dict
                        ) -> Tuple[models.Model, bool]:
        company_bx_id = valid_data.pop('company', {}).get('bx_id')
        try:
            company = Company.objects \
                .get(integration=integration, bx_id=company_bx_id)
        except Company.DoesNotExist:
            company = None
        valid_data['company'] = company
        deal, deal_created = super().from_valid_data(integration, valid_data)
        self.attach_contacts(integration, deal)
        return deal, deal_created

    def attach_contacts(self, integration: Integration, deal: Deal) -> None:
        # TODO оптмизировать производительность, лишние запросы
        api = get_api(integration=integration)
        contacts_response = api.call(
            'crm.deal.contact.items.get', params={'id': deal.bx_id})
        for contact_raw in contacts_response['result']:
            # TODO прогонять через сериализатор
            contact_bx_id = contact_raw['CONTACT_ID']
            try:
                contact = Contact.objects \
                    .get(integration=integration, bx_id=contact_bx_id)
                DealContact.objects.get_or_create(deal=deal, contact=contact)
            except Contact.DoesNotExist:
                continue


def sync_deals(api, integration):
    SyncDeal().from_integration(integration=integration)


def webhook_deal_create_update(api, integration, webhook_data):
    SyncDeal().from_webhook(integration=integration, webhook_data=webhook_data)
