from oauth_client.models import Integration
from rest_framework import serializers

from .api_mixins import CrmApiMixin
from .base import BaseSync, BitrixModel
from .fields import CharField, DateTimeField
from ..models import Requisite


class SyncRequisiteSerializer(serializers.ModelSerializer):
    ID = serializers.IntegerField(
        source='bx_id')
    NAME = CharField(
        source='name', allow_blank=True)
    ENTITY_TYPE_ID = serializers.IntegerField(
        source='entity_type', allow_null=True)
    ENTITY_ID = serializers.IntegerField(
        source='entity_id', allow_null=True)

    RQ_COMPANY_NAME = CharField(
        source='company_name', allow_blank=True)
    RQ_COMPANY_FULL_NAME = CharField(
        source='company_full_name', allow_blank=True)
    RQ_INN = CharField(
        source='inn', allow_blank=True)
    RQ_KPP = CharField(
        source='kpp', allow_blank=True)
    RQ_COMPANY_REG_DATE = DateTimeField(
        source='company_reg_date', required=False)
    RQ_OKPO = CharField(
        source='okpo', allow_blank=True)
    RQ_OKTMO = CharField(
        source='oktmo', allow_blank=True)
    RQ_OKVED = CharField(
        source='okved', allow_blank=True)
    RQ_FIRST_NAME = CharField(
        source='first_name', allow_blank=True)
    RQ_LAST_NAME = CharField(
        source='last_name', allow_blank=True)
    # В документации нет такого поля
    # https://dev.1c-bitrix.ru/rest_help/crm/requisite/requisite_fields.php
    RQ_SECOND_NAME = CharField(
        source='second_name', allow_blank=True)
    RQ_DIRECTOR = CharField(
        source='director', allow_blank=True)
    RQ_OGRN = CharField(
        source='ogrn', allow_blank=True)
    RQ_OGRNIP = CharField(
        source='ogrnip', allow_blank=True)

    # CODE = serializers.IntegerField(source='code', allow_blank=True)
    # FIELD_TITLE = CharField(source='field_title', allow_blank=True)
    # PRESET_ID = serializers.IntegerField(source='preset_id', allow_null=True)
    # DATE_CREATE = DateTimeField(source='date_create', allow_null=True)
    # DATE_MODIFY = DateTimeField(source='date_modify', allow_null=True)

    # RQ_NAME = CharField(source='rq_name', allow_blank=True)
    # RQ_ACCOUNTANT = CharField(source='rq_accountant', allow_blank=True)
    # RQ_CEO_NAME = CharField(source='rq_ceo_name', allow_blank=True)
    # RQ_CEO_WORK_POS = CharField(source='rq_ceo_work_pos', allow_blank=True)
    # RQ_CONTACT = CharField(source='rq_contact', allow_blank=True)
    # RQ_EMAIL = serializers.EmailField(source='rq_email', allow_blank=True)
    # RQ_PHONE = PhoneField(source='rq_phone', allow_blank=True)
    # RQ_FAX = CharField(source='rq_fax', allow_blank=True)
    # RQ_IDENT_DOC = CharField(source='rq_ident_doc', allow_blank=True)
    # RQ_IDENT_DOC_SER = CharField(source='rq_ident_doc_ser', allow_blank=True)
    # RQ_IDENT_DOC_NUM = serializers.IntegerField(source='rq_ident_doc_num', allow_blank=True)
    # RQ_IDENT_DOC_DATE = DateTimeField(source='rq_ident_doc_date', allow_blank=True)
    # RQ_IDENT_DOC_ISSUED_BY = CharField(source='rq_ident_doc_issued_by', allow_blank=True)
    # RQ_IDENT_DOC_DEP_CODE = CharField(source='rq_ident_doc_dep_code', allow_blank=True)
    #
    # RQ_USRLE = serializers.IntegerField(source='rq_usrle', allow_blank=True)
    # RQ_IFNS = serializers.IntegerField(source='rq_ifns', allow_blank=True)
    #
    # RQ_EDRPOU = serializers.IntegerField(source='rq_edrpou', allow_blank=True)
    # RQ_DRFO = serializers.IntegerField(source='rq_drfo', allow_blank=True)
    # RQ_KBE = serializers.IntegerField(source='rq_kbe', allow_blank=True)
    # RQ_IIN = serializers.IntegerField(source='rq_iin', allow_blank=True)
    # RQ_BIN = serializers.IntegerField(source='rq_bin', allow_blank=True)
    #
    # RQ_VAT_ID = serializers.IntegerField(source='rq_vat_id', allow_blank=True)
    # RQ_VAT_PAYER = CharField(source='rq_vat_payer', allow_blank=True)
    # RQ_VAT_CERT_SER = CharField(source='rq_vat_cert_ser', allow_blank=True)
    # RQ_VAT_CERT_NUM = serializers.IntegerField(source='rq_vat_cert_num', allow_blank=True)
    # RQ_VAT_CERT_DATE = DateTimeField(source='rq_vat_cert_date', allow_blank=True)
    #
    # RQ_RESIDENCE_COUNTRY = CharField(source='rq_residence_country', allow_blank=True)

    class Meta:
        model = Requisite
        fields = [
            'ID', 'NAME', 'ENTITY_TYPE_ID', 'ENTITY_ID', 'RQ_COMPANY_NAME',
            'RQ_COMPANY_FULL_NAME', 'RQ_INN', 'RQ_KPP',
            'RQ_COMPANY_REG_DATE', 'RQ_OKPO', 'RQ_OKTMO', 'RQ_OKVED',
            'RQ_FIRST_NAME',
            'RQ_LAST_NAME', 'RQ_SECOND_NAME', 'RQ_DIRECTOR', 'RQ_OGRN',
            'RQ_OGRNIP',
        ]


class SyncRequisite(CrmApiMixin, BaseSync):
    model = Requisite
    serializer = SyncRequisiteSerializer
    api_method_list = 'crm.requisite.list'
    api_method_get = 'crm.requisite.get'

    def from_valid_data(self, integration: Integration, valid_data: dict, *,
                        fast: bool = False, **kwargs
                        ) -> tuple[BitrixModel, bool]:
        requisite, requisite_created = super().from_valid_data(
            integration, valid_data, fast=fast, **kwargs)

        if not fast:

            if requisite.entity_type == requisite.EntityType.CONTACT:
                self.attach_contact(integration, requisite, requisite.entity_id)

            if requisite.entity_type == requisite.EntityType.COMPANY:
                self.attach_company(integration, requisite, requisite.entity_id)

        return requisite, requisite_created

    def attach_contact(self, integration: Integration, requisite: BitrixModel,
                       contact_external_id: int) -> None:
        contact_field_name = 'contact'
        company_field_name = 'company'

        self.attach_related(
            integration=integration, instance=requisite,
            field_name=contact_field_name, entity='crm.contact',
            external_id=contact_external_id)

        if getattr(requisite, contact_field_name, None) and \
                getattr(requisite, company_field_name, None):
            setattr(requisite, company_field_name, None)
            requisite.save(update_fields=[company_field_name])

    def attach_company(self, integration: Integration, requisite: BitrixModel,
                       company_external_id: int) -> None:
        company_field_name = 'company'
        contact_field_name = 'contact'

        self.attach_related(
            integration=integration, instance=requisite,
            field_name=company_field_name, entity='crm.company',
            external_id=company_external_id)

        if getattr(requisite, company_field_name, None) and \
                getattr(requisite, contact_field_name, None):
            setattr(requisite, contact_field_name, None)
            requisite.save(update_fields=[contact_field_name])
