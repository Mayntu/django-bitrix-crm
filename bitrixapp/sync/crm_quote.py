from typing import Dict, Tuple, TYPE_CHECKING

from django.db import models
from django.utils import timezone
from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync
from .fields import BooleanField, CharField, DateTimeField
from ..models import CrmQuote, BaseCrmQuote


class SyncCrmQuoteSerializer(serializers.ModelSerializer):
    ASSIGNED_BY_ID = serializers.IntegerField(
        source='assigned_by_bx_id', allow_null=True, required=False)
    BEGINDATE = DateTimeField(
        source='begindate', allow_null=True, required=False)
    # CLIENT_ADDR = CharField(
    #     source='client_addr', allow_blank=True, required=False)
    # CLIENT_CONTACT = CharField(
    #     source='client_contact', allow_blank=True, required=False)
    # CLIENT_EMAIL = CharField(
    #     source='client_email', allow_blank=True, required=False)
    # CLIENT_PHONE = CharField(
    #     source='client_phone', allow_blank=True, required=False)
    # CLIENT_TITLE = CharField(
    #     source='client_title', allow_blank=True, required=False)
    # CLIENT_TPA_ID = CharField(
    #     source='client_tpa_bx_id', allow_blank=True, required=False)
    # CLIENT_TP_ID = CharField(
    #     source='client_tp_bx_id', allow_blank=True, required=False)
    CLOSED = BooleanField(
        source='closed', allow_null=True, required=False)
    CLOSEDATE = DateTimeField(
        source='closedate', allow_null=True, required=False)
    COMMENTS = CharField(
        source='comments', allow_blank=True, required=False)
    COMPANY_ID = serializers.IntegerField(
        source='company_bx_id', allow_null=True, required=False)
    CONTACT_ID = serializers.IntegerField(
        source='contact_bx_id', allow_null=True, required=False)
    CONTENT = CharField(
        source='content', allow_blank=True, required=False)
    CREATED_DY_ID = serializers.IntegerField(
        source='created_dy_bx_id', allow_null=True, required=False)
    CURRENCY_ID = serializers.IntegerField(
        source='currency_bx_id', allow_null=True, required=False)
    DATE_CREATE = DateTimeField(
        source='date_create', allow_null=True, required=False)
    DATE_MODIFY = DateTimeField(
        source='date_modify', allow_null=True, required=False)
    DEAL_ID = serializers.IntegerField(
        source='deal_bx_id', allow_null=True, required=False)
    ID = serializers.IntegerField(
        source='bx_id', allow_null=True, required=False)
    LEAD_ID = serializers.IntegerField(
        source='lead_bx_id', allow_null=True, required=False)
    LOCATION_ID = serializers.IntegerField(
        source='location_bx_id', allow_null=True, required=False)
    MODIFY_BY_ID = serializers.IntegerField(
        source='modify_by_bx_id', allow_null=True, required=False)
    MYCOMPANY_ID = serializers.IntegerField(
        source='mycompany_bx_id', allow_null=True, required=False)
    OPENED = BooleanField(
        source='opened', allow_null=True, required=False)
    OPPORTUNITY = serializers.DecimalField(
        source='opportunity', allow_null=True, required=False,
        max_digits=32, decimal_places=2)
    PERSON_TYPE_ID = serializers.IntegerField(
        source='person_type_bx_id', allow_null=True, required=False)
    QUOTE_NUMBER = CharField(
        source='quote_number', allow_blank=True, required=False)
    STATUS_ID = CharField(
        source='status_bx_id', allow_blank=True, required=False)
    TAX_VALUE = serializers.DecimalField(
        source='tax_value', allow_null=True, required=False,
        max_digits=32, decimal_places=2)
    TERMS = CharField(
        source='terms', allow_blank=True, required=False)
    TITLE = CharField(
        source='title', allow_blank=True, required=False)
    UTM_CAMPAIGN = CharField(
        source='utm_campaign', allow_blank=True, required=False)
    UTM_CONTENT = CharField(
        source='utm_content', allow_blank=True, required=False)
    UTM_MEDIUM = CharField(
        source='utm_medium', allow_blank=True, required=False)
    UTM_SOURSE = CharField(
        source='utm_sourse', allow_blank=True, required=False)
    UTM_TERM = CharField(
        source='utm_term', allow_blank=True, required=False)

    class Meta:
        model = CrmQuote
        fields = [
            'ASSIGNED_BY_ID',
            'BEGINDATE',
            'CLOSED',
            'CLOSEDATE',
            'COMMENTS',
            'COMPANY_ID',
            'CONTACT_ID',
            'CONTENT',
            'CREATED_DY_ID',
            'CURRENCY_ID',
            'DATE_CREATE',
            'DATE_MODIFY',
            'DEAL_ID',
            'ID',
            'LEAD_ID',
            'LOCATION_ID',
            'MODIFY_BY_ID',
            'MYCOMPANY_ID',
            'OPENED',
            'OPPORTUNITY',
            'PERSON_TYPE_ID',
            'QUOTE_NUMBER',
            'STATUS_ID',
            'TAX_VALUE',
            'TERMS',
            'TITLE',
            'UTM_CAMPAIGN',
            'UTM_CONTENT',
            'UTM_MEDIUM',
            'UTM_SOURSE',
            'UTM_TERM',
        ]


class SyncCrmQuote(CrmApiMixin, BaseSync):
    model = CrmQuote
    serializer = SyncCrmQuoteSerializer
    api_method_list = 'crm.quote.list'
    api_method_get = 'crm.quote.get'
    deletion_webhook = 'onCrmQuoteDelete'

    def from_valid_data(self, integration: Integration, valid_data: Dict,
                        **kwargs) -> Tuple[models.Model, bool]:
        valid_data.setdefault('sync_datetime', timezone.now())

        quote, quote_created = super().from_valid_data(
            integration, valid_data, **kwargs)

        if TYPE_CHECKING:
            assert isinstance(quote, BaseCrmQuote)

        update_fields = []

        update_fields += self.attach_assigned_by(
            integration, quote, quote.assigned_by_bx_id, save=False)
        update_fields += self.attach_company(
            integration, quote, quote.company_bx_id, save=False)
        update_fields += self.attach_contact(
            integration, quote, quote.contact_bx_id, save=False)
        update_fields += self.attach_created_by(
            integration, quote, quote.created_by_bx_id, save=False)
        update_fields += self.attach_currency(
            integration, quote, quote.currency_bx_id, save=False)
        update_fields += self.attach_deal(
            integration, quote, quote.deal_bx_id, save=False)
        update_fields += self.attach_lead(
            integration, quote, quote.lead_bx_id, save=False)
        update_fields += self.attach_modify_by(
            integration, quote, quote.modify_by_bx_id, save=False)
        update_fields += self.attach_mycompany(
            integration, quote, quote.mycompany_bx_id, save=False)
        update_fields += self.attach_status(
            integration, quote, quote.status_bx_id, save=False)

        if update_fields:
            quote.save(update_fields=update_fields)

        return quote, quote_created

    def attach_assigned_by(self, integration, quote, assigned_by_bx_id, save):
        return self.attach_related(integration, quote, 'assigned_by',
                                   'user', assigned_by_bx_id, save)

    def attach_company(self, integration, quote, company_bx_id, save):
        return self.attach_related(integration, quote, 'company',
                                   'crm.company', company_bx_id, save)

    def attach_contact(self, integration, quote, contact_bx_id, save):
        return self.attach_related(integration, quote, 'contact',
                                   'crm.contact', contact_bx_id, save)

    def attach_created_by(self, integration, quote, created_by_bx_id, save):
        return self.attach_related(integration, quote, 'created_by',
                                   'user', created_by_bx_id, save)

    def attach_currency(self, integration, quote, currency_bx_id, save):
        return self.attach_related(integration, quote, 'currency',
                                   'crm.currency', currency_bx_id, save)

    def attach_deal(self, integration, quote, deal_bx_id, save):
        return self.attach_related(integration, quote, 'deal',
                                   'crm.deal', deal_bx_id, save)

    def attach_lead(self, integration, quote, lead_bx_id, save):
        return self.attach_related(integration, quote, 'lead',
                                   'crm.lead', lead_bx_id, save)

    def attach_modify_by(self, integration, quote, modify_by_bx_id, save):
        return self.attach_related(integration, quote, 'modify_by',
                                   'user', modify_by_bx_id, save)

    def attach_mycompany(self, integration, quote, mycompany_bx_id, save):
        return self.attach_related(integration, quote, 'mycompany',
                                   'crm.company', mycompany_bx_id, save)

    def attach_status(self, integration, quote, status_bx_id, save):
        return self.attach_related_status(
            integration, quote, 'status', 'crm.status', 'QUOTE_STATUS',
            status_bx_id, save)
