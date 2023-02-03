from typing import List, Tuple

from dal_select2.widgets import Select2, ModelSelect2
from django import forms
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import BLANK_CHOICE_DASH, QuerySet
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.generic import ListView, DeleteView, FormView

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


class FieldQuerysetsMixin:
    """
    Миксин обеспечивает получение кверисетов локальных полей и полей Битрикс24
    """
    model = BaseFieldBinding
    bitrix_type = None

    def dispatch(self, request, *args, **kwargs):
        self.bitrix_type = self.get_bitrix_type()
        return super().dispatch(request, *args, **kwargs)

    def get_bitrix_type(self) -> BaseBitrixType:
        BitrixField = self.model._meta.get_field('bitrix_field').related_model
        BitrixType = BitrixField._meta.get_field('bitrix_type').related_model
        return get_object_or_404(BitrixType, integration=self.integration,
                                 pk=self.kwargs['bitrix_type_pk'])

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
                status_entity_id=v.get('statusType', ''),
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


class BaseFieldBindingView(AuthMixinBase, UrlNameMixin, FieldQuerysetsMixin,
                           ModelFormSetView):
    template_name = 'bitrixapp/field_binding/field_binding.html'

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

    def get_queryset(self) -> QuerySet[BaseFieldBinding]:
        return super().get_queryset().filter(integration=self.integration)


class BaseFieldBindingFormView(AuthMixinBase, UrlNameMixin, FieldQuerysetsMixin,
                               SuccessMessageMixin, FormView):
    """
    Альтернативная вьюха для указания привязок полей. Основная использует
    формсеты, что позволяет привязывать произвольное количество полей.
    В случае, когда список полей небольшой и заранее определённый, выгоднее
    использовать одну форму с несколькими ModelChoiceField, где название поля
    в форме будет соответствовать названию LocalField.
    """
    template_name = 'bitrixapp/field_binding/field_binding_form.html'
    success_message = 'Сохранено'
    success_url = reverse_lazy(UrlNameMixin.field_binding_url_name)

    def get_form_class(self):
        bitrix_fields = self.get_bitrix_field_queryset()
        local_fields = self.get_local_field_queryset()
        f = {
            local_field.name: forms.ModelChoiceField(
                queryset=bitrix_fields, required=False,
                widget=ModelSelect2(attrs={'data-width': '100%'}),
                label=local_field.label)
            for local_field in local_fields
        }
        return type('FieldBindingForm', (forms.BaseForm,), {'base_fields': f})

    def get_form(self, form_class=None):
        """
        Расставляем начальные значения для полей и добавляем существующие
        привязки в качестве атрибутов для полей формы, чтобы можно было
        реализовать, например, ссылки на удаление привязок.
        """
        local_fields = self.get_local_field_queryset()
        field_bindings = self.get_field_bindings(local_fields)

        if form_class is None:
            form_class = self.get_form_class()

        form_kwargs = self.get_form_kwargs()
        for fb in field_bindings:
            form_kwargs['initial'][fb.local_field.name] = fb.bitrix_field.id

        form = form_class(**form_kwargs)

        for fb in field_bindings:
            form.fields[fb.local_field.name].field_binding = fb

        return form

    def form_valid(self, form):
        local_fields = self.get_local_field_queryset()
        field_bindings_map = {
            fb.local_field: fb for fb in self.get_field_bindings(local_fields)
        }

        for local_field in local_fields:
            field_binding = field_bindings_map.get(local_field)
            bitrix_field = form.cleaned_data.get(local_field.name)

            if field_binding and not bitrix_field:
                field_binding.delete()
            elif not field_binding and bitrix_field:
                self.model.objects.create(
                    integration=self.integration, local_field=local_field,
                    bitrix_field=bitrix_field)
            elif field_binding and field_binding.bitrix_field != bitrix_field:
                field_binding.bitrix_field = bitrix_field
                field_binding.save(update_fields=['bitrix_field'])

        return super().form_valid(form)

    def get_field_bindings(self, local_fields):
        return self.model.objects \
            .filter(integration=self.integration, local_field__in=local_fields) \
            .prefetch_related('local_field', 'bitrix_field')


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
