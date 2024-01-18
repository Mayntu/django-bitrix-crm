import functools
import logging
from typing import List, Tuple

from dal_select2.widgets import Select2, ModelSelect2
from django import forms
from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import BLANK_CHOICE_DASH, QuerySet
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import ListView, DeleteView, FormView

from bitrixapp.choices import BitrixFieldType
from bitrixapp.exceptions import SynchronizerNotConfigured
from bitrixapp.models import BaseFieldBinding, BaseValueBinding, \
    BaseBitrixType, BaseBitrixField, BaseLocalField
from bitrixapp.services import sync_bitrix_fields
from bitrixapp.sync import get_synchronizer
from bitrixapp.views import AuthMixinBase, ModelFormSetView

logger = logging.getLogger(__name__)


class UrlNameMixin:
    type_binding_url_name = 'type-binding'
    field_binding_url_name = 'field-binding'
    field_binding_delete_url_name = 'field-binding-delete'
    value_binding_url_name = 'value-binding'
    value_binding_delete_url_name = 'value-binding-delete'


class BaseTypeBindingView(AuthMixinBase, UrlNameMixin, ListView):
    """
    Выводит список типов для настройки привязок полей.

    Схема работы: вызывается хук `ensure_bitrix_types`, в котором должно
    обеспечиваться существование необходимых типов. Хук должен вернуть их
    идентификаторы в виде списка.

    Если в списке будет несколько идентификаторов, то соответствующие типы
    будут отображены на странице для выбора.

    Если будет возвращен только один идентификатор, то вместо отображения
    выполнится редирект на вьюху настройки привязок полей.

    Внимание, при возврате пустого списка будут показаны все доступные типы!
    """
    model = BaseBitrixType
    template_name = 'bitrixapp/field_binding/type_binding.html'
    skip_if_single = True
    go_back_url = ''

    def dispatch(self, request, *args, **kwargs):
        self.bitrix_type_id_list = self.ensure_bitrix_types()
        # для совместимости (раньше возвращался int)
        if isinstance(self.bitrix_type_id_list, int):
            self.bitrix_type_id_list = [self.bitrix_type_id_list]

        # TODO подумать над указанием необходимости редиректа в явном виде,
        #  иначе при возврате с вьюхи выбора полей оказываемся в ловушке
        #  ("назад" перекидывает сюда, а редирект обратно)
        if self.skip_if_single and len(self.bitrix_type_id_list) == 1:
            return redirect(self.field_binding_url_name,
                            bitrix_type_pk=self.bitrix_type_id_list[0])

        return super().dispatch(request, *args, **kwargs)

    def ensure_bitrix_types(self) -> List[int]:
        """
        Хук для проверки наличия и создания нужных типов.
        >>> bitrix_type, _ = BitrixType.objects.get_or_create(
        ...     integration=self.integration,
        ...     entity='crm_deal', title='Сделка')
        ... return [bitrix_type.pk]
        """
        return []

    def get_queryset(self) -> QuerySet[BaseBitrixType]:
        filter_kwargs = {'integration': self.integration}
        if self.bitrix_type_id_list:
            filter_kwargs['id__in'] = self.bitrix_type_id_list
        return super().get_queryset().filter(**filter_kwargs)


class FieldQuerysetsMixin:
    """
    Миксин обеспечивает получение кверисетов локальных полей и полей Битрикс24
    """
    model = BaseFieldBinding
    bitrix_type = None

    @functools.cached_property
    def bitrix_type_model(self):
        BitrixField = self.bitrix_field_model
        return BitrixField._meta.get_field('bitrix_type').related_model

    @functools.cached_property
    def bitrix_field_model(self):
        FieldBinding = self.model
        return FieldBinding._meta.get_field('bitrix_field').related_model

    @functools.cached_property
    def local_field_model(self):
        FieldBinding = self.model
        return FieldBinding._meta.get_field('local_field').related_model

    def dispatch(self, request, *args, **kwargs):
        self.bitrix_type = self.get_bitrix_type()
        return super().dispatch(request, *args, **kwargs)

    def get_bitrix_type(self) -> BaseBitrixType:
        BitrixType = self.bitrix_type_model
        return get_object_or_404(BitrixType, integration=self.integration,
                                 pk=self.kwargs['bitrix_type_pk'])

    def get_bitrix_field_queryset(self) -> QuerySet[BaseBitrixField]:
        BitrixField = self.bitrix_field_model
        try:
            qs = sync_bitrix_fields(self.integration, self.bitrix_type,
                                    out=True)
        except Exception:
            logger.exception('Не удалось получить поля из Битрикс24',
                             extra={'integration': self.integration})
            qs = BitrixField.objects.filter(integration=self.integration,
                                            bitrix_type=self.bitrix_type)
        return qs

    def get_local_field_queryset(self) -> QuerySet[BaseLocalField]:
        """
        Необходимо добавлять фильтрацию по content_type в зависимости от
        self.bitrix_type, чтобы нельзя было забиндить сделку на компанию и т.д.
        """
        LocalField = self.local_field_model
        return LocalField.objects.all()


class BaseFieldBindingView(AuthMixinBase, UrlNameMixin, FieldQuerysetsMixin,
                           ModelFormSetView):
    field_binding_type = 'common'
    template_name = 'bitrixapp/field_binding/field_binding.html'
    success_message = 'Сохранено'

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
                self.instance.type = view.field_binding_type

        return FieldBindingForm

    def construct_formset(self):
        """
        На случай переопределения формы проверяем, правильно ли указана
        интеграция и тип привязки
        """
        formset = super().construct_formset()
        for form in formset:
            assert form.instance.integration == self.integration
            assert form.instance.type == self.field_binding_type
        return formset

    def get_queryset(self) -> QuerySet[BaseFieldBinding]:
        """
        Должно соответствовать BaseFieldBindingFormView.get_field_bindings
        """
        qs = super().get_queryset().filter(integration=self.integration)
        if self.field_binding_type == 'common':
            qs = qs.filter(bitrix_field__bitrix_type=self.bitrix_type,
                           local_field__in=self.get_local_field_queryset())
        else:
            qs = qs.filter(type=self.field_binding_type)
        return qs

    def formset_valid(self, formset):
        response = super().formset_valid(formset)
        if self.success_message:
            messages.success(self.request, self.success_message)
        return response


class BaseFieldBindingFormView(AuthMixinBase, UrlNameMixin, FieldQuerysetsMixin,
                               SuccessMessageMixin, FormView):
    """
    Альтернативная вьюха для указания привязок полей. Основная использует
    формсеты, что позволяет привязывать произвольное количество полей.
    В случае, когда список полей небольшой и заранее определённый, выгоднее
    использовать одну форму с несколькими ModelChoiceField, где название поля
    в форме будет соответствовать названию LocalField.
    """
    field_binding_type = 'common'
    template_name = 'bitrixapp/field_binding/field_binding_form.html'
    success_message = 'Сохранено'

    def get_form_class(self):
        bitrix_fields = self.get_bitrix_field_queryset()
        local_fields = self.get_local_field_queryset()
        f = {
            local_field.name: forms.ModelChoiceField(
                queryset=bitrix_fields, required=local_field.required,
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
                    bitrix_field=bitrix_field, type=self.field_binding_type)
            elif field_binding and field_binding.bitrix_field != bitrix_field:
                field_binding.bitrix_field = bitrix_field
                field_binding.save(update_fields=['bitrix_field'])

        return super().form_valid(form)

    def get_field_bindings(self, local_fields):
        """
        Должно соответствовать BaseFieldBindingView.get_queryset
        """
        qs = self.model.objects.filter(integration=self.integration)
        if self.field_binding_type == 'common':
            qs = qs.filter(bitrix_field__bitrix_type=self.bitrix_type,
                           local_field__in=local_fields)
        else:
            qs = qs.filter(type=self.field_binding_type)
        return qs.prefetch_related('local_field', 'bitrix_field')

    def get_success_url(self):
        # перезагружаем страницу
        return self.request.get_full_path()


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
    success_message = 'Сохранено'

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
        bitrix_field = self.field_binding.bitrix_field

        if bitrix_field.type == BitrixFieldType.CRM_STATUS:
            try:
                synchronizer = get_synchronizer('crm_status')
                synchronizer.from_integration(self.integration, extra_filter={
                    'ENTITY_ID': bitrix_field.status_entity_id})
                qs = synchronizer.model.objects \
                    .filter(integration=self.integration,
                            entity_id=bitrix_field.status_entity_id)
                return [(i.status_id, i.name) for i in qs]
            except SynchronizerNotConfigured:
                return []

        return [(i['ID'], i['VALUE']) for i in bitrix_field.items]

    def get_local_value_choices(self) -> List[Tuple[str, str]]:
        local_field = self.field_binding.local_field
        return getattr(local_field.instance, 'choices', None) or []

    def construct_formset(self):
        """
        На случай переопределения формы проверяем, правильно ли указана
        интеграция и привязка полей
        """
        formset = super().construct_formset()
        for form in formset:
            assert form.instance.integration == self.integration
            assert form.instance.field_binding == self.field_binding
        return formset

    def get_queryset(self) -> QuerySet[BaseValueBinding]:
        return super().get_queryset().filter(integration=self.integration,
                                             field_binding=self.field_binding)

    def formset_valid(self, formset):
        response = super().formset_valid(formset)
        if self.success_message:
            messages.success(self.request, self.success_message)
        return response


class BaseValueBindingDeleteView(AuthMixinBase, UrlNameMixin, DeleteView):
    model = BaseValueBinding
    template_name = 'bitrixapp/field_binding/value_binding_delete.html'

    def get_queryset(self) -> QuerySet[BaseValueBinding]:
        return super().get_queryset().filter(integration=self.integration)

    def get_success_url(self) -> str:
        return reverse(self.value_binding_url_name, kwargs={
            'field_binding_pk': self.object.field_binding.pk})
