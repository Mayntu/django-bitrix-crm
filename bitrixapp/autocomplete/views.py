import json
from typing import Optional, final

from dal_select2.views import Select2QuerySetView
from django.http import HttpResponse, HttpResponseBadRequest

from bitrixapp.autocomplete.utils import label_from_instance
from bitrixapp.models import BitrixModel
from bitrixapp.sync import get_synchronizer
from bitrixapp.views import AuthMixinBase


class AutocompleteMixin(AuthMixinBase, Select2QuerySetView):
    entity = None
    search_fields = ['bx_id']
    ordering = ['id']
    filter_by_integration = True

    @property
    def model(self) -> Optional[BitrixModel]:
        if self.entity:
            return get_synchronizer(self.entity).model
        return None

    def initialize(self, request, *args, **kwargs) -> Optional[HttpResponse]:
        """
        В django autocomplete light заполнение ``forwarded`` происходит в
        ``dispatch``, поэтому при указании кастомного ``queryset`` в методе
        ``initialize`` (см. комментарий к ``get_queryset``), параметр будет
        недоступен. Чтобы это предотвратить заполняем его заранее. Оверхед
        вроде терпимый.
        """
        response = super().initialize(request, *args, **kwargs)

        try:
            self.forwarded = json.loads(
                getattr(request, request.method).get('forward', '{}')
            )
        except ValueError:
            return HttpResponseBadRequest('Invalid JSON data')

        if not isinstance(self.forwarded, dict):
            return HttpResponseBadRequest('Not a JSON object')

        return response

    def test_func(self):
        return self.bitrix_user is not None

    @final
    def get_queryset(self):
        """
        Внимание, переопределять этот метод нельзя!
        Авторы django autocomplete light упростили себе жизнь, добавив в
        ``dal.views.BaseQuerySetView.get_queryset`` не только получение
        ``queryset``, но и его фильтрацию через вызов ``get_search_results``.
        Поэтому, если при переопределении ``get_queryset`` не будет вызван
        ``super().get_queryset()``, то и фильтрации не будет. Такое случается
        довольно часто, поэтому отныне переопределять ``queryset`` нужно в
        методе ``initialize``:

        >>> def initialize(self, request, *args, **kwargs) -> Optional[HttpResponse]:
        ...     response = super().initialize(request, *args, **kwargs)
        ...     if response is None:
        ...         self.queryset = get_objects(request)
        ...     return response

        """
        qs = super().get_queryset()
        if self.filter_by_integration:
            qs = qs.filter(integration=self.integration)
        return qs

    def get_search_fields(self):
        if self.search_fields and self.model:
            model_fields = [mf.name for mf in self.model._meta.get_fields()]
            search_fields = [sf for sf in self.search_fields
                             if sf.split('__')[0] in model_fields]
            return search_fields
        return super().get_search_fields()

    def get_result_label(self, result: BitrixModel) -> str:
        return label_from_instance(result)


class BitrixUserAutocompleteView(AutocompleteMixin):
    entity = 'user'
    search_fields = ['bx_id', 'name', 'last_name', 'second_name']


class CrmActivityAutocompleteView(AutocompleteMixin):
    entity = 'crm_activity'
    search_fields = ['bx_id', 'type_id']


class CrmCategoryAutocompleteView(AutocompleteMixin):
    entity = 'crm_category'
    search_fields = ['bx_id', 'name']


class CrmCompanyAutocompleteView(AutocompleteMixin):
    entity = 'crm_company'
    search_fields = ['bx_id', 'title']


class CrmCompanyUserFieldAutocompleteView(AutocompleteMixin):
    entity = 'crm_company_user_field'
    search_fields = ['bx_id', 'field_name']


class CrmContactAutocompleteView(AutocompleteMixin):
    entity = 'crm_contact'
    search_fields = ['bx_id', 'name', 'last_name']


class CrmContactUserFieldAutocompleteView(AutocompleteMixin):
    entity = 'crm_contact_user_field'
    search_fields = ['bx_id', 'field_name']


class CrmCurrencyAutocompleteView(AutocompleteMixin):
    entity = 'crm_currency'
    search_fields = ['bx_id', 'full_name']


class CrmDealAutocompleteView(AutocompleteMixin):
    entity = 'crm_deal'
    search_fields = ['bx_id', 'title', 'contacts__name', 'contacts__last_name',
                     'company__title']


class CrmDealUserFieldAutocompleteView(AutocompleteMixin):
    entity = 'crm_deal_user_field'
    search_fields = ['bx_id', 'field_name']


class CrmDealCategoryAutocompleteView(AutocompleteMixin):
    entity = 'crm_dealcategory'
    search_fields = ['bx_id', 'name']


class CrmDealProductRowAutocompleteView(AutocompleteMixin):
    entity = 'crm_deal_product_row'
    search_fields = ['bx_id']


class CrmItemAutocompleteView(AutocompleteMixin):
    entity = 'crm_item'
    search_fields = ['bx_id', 'title']


class CrmItemFieldAutocompleteView(AutocompleteMixin):
    entity = 'crm_item_field'
    search_fields = ['bx_id', 'field_name']


class CrmItemProductRowAutocompleteView(AutocompleteMixin):
    entity = 'crm_item_product_row'
    search_fields = ['bx_id', 'productName']


class CrmLeadAutocompleteView(AutocompleteMixin):
    entity = 'crm_lead'
    search_fields = ['bx_id', 'name', 'title']


class CrmLeadUserFieldAutocompleteView(AutocompleteMixin):
    entity = 'crm_lead_user_field'
    search_fields = ['bx_id', 'field_name']


class CrmMeasureAutocompleteView(AutocompleteMixin):
    entity = 'crm_measure'
    search_fields = ['bx_id', 'title']


class CrmProductAutocompleteView(AutocompleteMixin):
    entity = 'crm_product'
    search_fields = ['bx_id', 'name']


class CrmQuoteAutocompleteView(AutocompleteMixin):
    entity = 'crm_quote'
    search_fields = ['bx_id', 'title']


class CrmQuoteUserFieldAutocompleteView(AutocompleteMixin):
    entity = 'crm_quote_user_field'
    search_fields = ['bx_id', 'field_name']


class CrmRequisiteAutocompleteView(AutocompleteMixin):
    entity = 'crm_requisite'
    search_fields = ['bx_id', 'name']


class CrmSmartInvoiceAutocompleteView(AutocompleteMixin):
    entity = 'crm_smart_invoice'
    search_fields = ['bx_id', 'title']


class CrmStatusAutocompleteView(AutocompleteMixin):
    entity = 'crm_status'
    search_fields = ['bx_id', 'name']


class CrmTypeAutocompleteView(AutocompleteMixin):
    entity = 'crm_type'
    search_fields = ['bx_id', 'title']


class DepartmentAutocompleteView(AutocompleteMixin):
    entity = 'department'
    search_fields = ['bx_id', 'name']


class TaskAutocompleteView(AutocompleteMixin):
    entity = 'task'
    search_fields = ['bx_id', 'title']
