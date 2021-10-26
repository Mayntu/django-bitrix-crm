from typing import List, Tuple

from dal_select2.widgets import Select2
from django import forms
from django.db.models import BLANK_CHOICE_DASH
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView

from bitrixapp.bitrix24 import get_api
from bitrixapp.forms import BaseInstanceKwargsModelFormSet
from bitrixapp.models import BaseFieldBinding, BaseValueBinding
from bitrixapp.views import AuthMixinBase, ModelFormSetView


class BaseTypeBindingView(AuthMixinBase, TemplateView):
    """
    Выводит список типов для настройки маппинга
    """
    field_binding_url_name = ''
    template_name = 'bitrixapp/field_binding/type_binding.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['types'] = self.get_types()
        return ctx

    def get_types(self) -> List[Tuple[str, str, str]]:
        # вместо пустого entity_type_id нужно передавать _
        # [('crm_deal', '_', 'Сделка'), ('crm_item', 160, 'Мой смарт-процесс')]
        return []


class BaseFieldBindingView(AuthMixinBase, ModelFormSetView):
    value_binding_url_name = ''
    model = BaseFieldBinding
    formset_class = BaseInstanceKwargsModelFormSet
    template_name = 'bitrixapp/field_binding/field_binding.html'

    def dispatch(self, request, *args, **kwargs):
        self.entity = self.kwargs['entity']
        self.entity_type_id = self.kwargs['entity_type_id'].strip('_')
        return super().dispatch(request, *args, **kwargs)

    def get_form_class(self):

        class FieldBindingForm(forms.ModelForm):
            bitrix_field = forms.ChoiceField(
                choices=BLANK_CHOICE_DASH + self.get_bitrix_field_choices(),
                widget=Select2())
            local_field = forms.ChoiceField(
                choices=BLANK_CHOICE_DASH + self.get_local_field_choices(),
                widget=Select2())

            class Meta:
                model = self.model
                fields = ['bitrix_field', 'local_field']

        return FieldBindingForm

    def get_bitrix_field_choices(self):
        api = get_api(self.integration)
        method = '.'.join(self.entity.split('_') + ['fields'])
        params = {}
        if self.entity_type_id:
            params['entityTypeId'] = self.entity_type_id
        result = api.call(method, params).get('result', {})
        return [(k, v.get('formLabel', v['title'])) for k, v in result.items()]

    def get_local_field_choices(self):
        return []

    def get_formset_kwargs(self):
        fkwargs = super().get_formset_kwargs()
        fkwargs.setdefault('instance_kwargs', {})
        fkwargs['instance_kwargs']['integration'] = self.integration
        fkwargs['instance_kwargs']['entity'] = self.entity
        fkwargs['instance_kwargs']['entity_type_id'] = self.entity_type_id
        return fkwargs

    def get_queryset(self):
        return super().get_queryset().filter(integration=self.integration)


class BaseValueBindingView(AuthMixinBase, ModelFormSetView):
    model = BaseValueBinding
    formset_class = BaseInstanceKwargsModelFormSet
    template_name = 'bitrixapp/field_binding/value_binding.html'

    def dispatch(self, request, *args, **kwargs):
        self.field_binding = self.get_field_binding()
        return super().dispatch(request, *args, **kwargs)

    def get_field_binding(self):
        model = self.model._meta.get_field('field_binding').related_model
        return get_object_or_404(model, integration=self.integration,
                                 pk=self.kwargs['field_binding_pk'])

    def get_form_class(self):

        class ValueBindingForm(forms.ModelForm):
            bitrix_value = forms.ChoiceField(
                choices=BLANK_CHOICE_DASH + self.get_bitrix_value_choices(),
                widget=Select2())
            local_value = forms.ChoiceField(
                choices=BLANK_CHOICE_DASH + self.get_local_value_choices(),
                widget=Select2())

            class Meta:
                model = self.model
                fields = ['bitrix_value', 'local_value']

        return ValueBindingForm

    def get_bitrix_value_choices(self):
        api = get_api(self.integration)
        method = '.'.join(self.field_binding.entity.split('_') + ['fields'])
        params = {}
        if self.field_binding.entity_type_id:
            params['entityTypeId'] = self.field_binding.entity_type_id
        result = api.call(method, params).get('result', {})
        field = result.get(self.field_binding.bitrix_field, {})
        items = field.get('items', [])
        return [(i['ID'], i['VALUE']) for i in items]

    def get_local_value_choices(self):
        return []

    def get_formset_kwargs(self):
        fkwargs = super().get_formset_kwargs()
        fkwargs.setdefault('instance_kwargs', {})
        fkwargs['instance_kwargs']['integration'] = self.integration
        fkwargs['instance_kwargs']['field_binding'] = self.field_binding
        return fkwargs

    def get_queryset(self):
        return super().get_queryset().filter(integration=self.integration,
                                             field_binding=self.field_binding)
