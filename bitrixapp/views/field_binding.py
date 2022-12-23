from typing import List, Tuple

from dal_select2.widgets import Select2, ModelSelect2
from django import forms
from django.db.models import BLANK_CHOICE_DASH, QuerySet
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.generic import ListView, DeleteView

from bitrixapp.bitrix24 import get_api
from bitrixapp.models import BaseFieldBinding, BaseValueBinding, \
    BaseBitrixType, BaseLocalField
from bitrixapp.views import AuthMixinBase, ModelFormSetView


class UrlNameMixin:
    type_binding_url_name = 'type-binding'
    field_binding_url_name = 'field-binding'
    field_binding_delete_url_name = 'field-binding-delete'
    value_binding_url_name = 'value-binding'
    value_binding_delete_url_name = 'value-binding-delete'


class BaseTypeBindingView(AuthMixinBase, UrlNameMixin, ListView):
    """
    Выводит список типов для настройки маппинга
    """
    model = BaseBitrixType
    template_name = 'bitrixapp/field_binding/type_binding.html'

    def get_queryset(self) -> QuerySet[BaseBitrixType]:
        return super().get_queryset().filter(integration=self.integration)


class BaseFieldBindingView(AuthMixinBase, UrlNameMixin, ModelFormSetView):
    model = BaseFieldBinding
    template_name = 'bitrixapp/field_binding/field_binding.html'

    def dispatch(self, request, *args, **kwargs):
        self.bitrix_type = self.get_bitrix_type()
        return super().dispatch(request, *args, **kwargs)

    def get_bitrix_type(self) -> BaseBitrixType:
        BitrixField = self.model._meta.get_field('bitrix_field').related_model
        BitrixType = BitrixField._meta.get_field('bitrix_type').related_model
        return get_object_or_404(BitrixType, integration=self.integration,
                                 pk=self.kwargs['bitrix_type_pk'])

    def get_form_class(self):
        view = self

        class FieldBindingForm(forms.ModelForm):
            bitrix_field = forms.ModelChoiceField(
                queryset=view.get_bitrix_field_queryset(),
                widget=ModelSelect2(attrs={'data-width': '100%'}))
            local_field = forms.ModelChoiceField(
                queryset=view.get_local_field_queryset(),
                widget=ModelSelect2(attrs={'data-width': '100%'}))

            class Meta:
                model = view.model
                fields = ['bitrix_field', 'local_field']

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.instance.integration = view.integration

        return FieldBindingForm

    def get_bitrix_field_queryset(self) -> QuerySet[BaseBitrixType]:
        api = get_api(self.integration)
        method = '.'.join(self.bitrix_type.entity.split('_') + ['fields'])
        params = {}
        if self.bitrix_type.entity_type_id:
            params['entityTypeId'] = self.bitrix_type.entity_type_id
        result = api.call(method, params).get('result', {})
        # формат для старых сущностей crm отличается от формата для crm_item
        if 'fields' in result:
            result = result['fields']

        BitrixField = self.model._meta.get_field('bitrix_field').related_model
        BitrixField.objects.bulk_create([
            BitrixField(
                integration=self.integration,
                bitrix_type=self.bitrix_type,
                name=k,
                type=v['type'],
                label=v.get('formLabel', v['title']),
                items=v.get('items', [])
            ) for k, v in result.items()
        ], ignore_conflicts=True)

        return BitrixField.objects.filter(integration=self.integration,
                                          bitrix_type=self.bitrix_type)

    def get_local_field_queryset(self) -> QuerySet[BaseLocalField]:
        """
        Необходимо добавлять фильтрацию по content_type в зависимости от
        self.bitrix_type, чтобы нельзя было забиндить сделку на компанию и т.д.
        """
        LocalField = self.model._meta.get_field('local_field').related_model
        return LocalField.objects.all()

    def get_queryset(self) -> QuerySet[BaseFieldBinding]:
        return super().get_queryset().filter(integration=self.integration)


class BaseFieldBindingDeleteView(AuthMixinBase, UrlNameMixin, DeleteView):
    model = BaseFieldBinding
    template_name = 'bitrixapp/field_binding/field_binding_delete.html'

    def get_queryset(self) -> QuerySet[BaseFieldBinding]:
        return super().get_queryset().filter(integration=self.integration)

    def get_success_url(self) -> str:
        return reverse(self.field_binding_url_name, kwargs={
            'bitrix_type_pk': self.object.bitrix_field.bitrix_type.pk})


class BaseValueBindingView(AuthMixinBase, UrlNameMixin, ModelFormSetView):
    model = BaseValueBinding
    template_name = 'bitrixapp/field_binding/value_binding.html'

    def dispatch(self, request, *args, **kwargs):
        self.field_binding = self.get_field_binding()
        return super().dispatch(request, *args, **kwargs)

    def get_field_binding(self) -> BaseFieldBinding:
        model = self.model._meta.get_field('field_binding').related_model
        return get_object_or_404(model, integration=self.integration,
                                 pk=self.kwargs['field_binding_pk'])

    def get_form_class(self):
        view = self

        class ValueBindingForm(forms.ModelForm):
            bitrix_value = forms.ChoiceField(
                choices=BLANK_CHOICE_DASH + view.get_bitrix_value_choices(),
                widget=Select2())
            local_value = forms.ChoiceField(
                choices=BLANK_CHOICE_DASH + view.get_local_value_choices(),
                widget=Select2())

            class Meta:
                model = view.model
                fields = ['bitrix_value', 'local_value']

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.instance.integration = view.integration
                self.instance.field_binding = view.field_binding

        return ValueBindingForm

    def get_bitrix_value_choices(self) -> List[Tuple[str, str]]:
        return [(i['ID'], i['VALUE'])
                for i in self.field_binding.bitrix_field.items]

    def get_local_value_choices(self) -> List[Tuple[str, str]]:
        choices = getattr(self.field_binding.local_field.instance, 'choices')
        if choices:
            return choices
        return []

    def get_queryset(self) -> QuerySet[BaseValueBinding]:
        return super().get_queryset().filter(integration=self.integration,
                                             field_binding=self.field_binding)


class BaseValueBindingDeleteView(AuthMixinBase, UrlNameMixin, DeleteView):
    model = BaseValueBinding
    template_name = 'bitrixapp/field_binding/value_binding_delete.html'

    def get_queryset(self) -> QuerySet[BaseValueBinding]:
        return super().get_queryset().filter(integration=self.integration)

    def get_success_url(self) -> str:
        return reverse(self.value_binding_url_name, kwargs={
            'field_binding_pk': self.object.field_binding.pk})
