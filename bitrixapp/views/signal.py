import functools

from django import forms
from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.views.generic import CreateView, UpdateView, DeleteView, ListView

from bitrixapp.models import ListenSignal
from bitrixapp.services import get_bizproc_templates
from bitrixapp.views.mixins import AuthMixinBase


class ListenSignalMixin(AuthMixinBase):
    create_url_name = 'bitrixapp:listen-signal-create'
    update_url_name = 'bitrixapp:listen-signal-update'
    delete_url_name = 'bitrixapp:listen-signal-delete'
    list_url_name = 'bitrixapp:listen-signal-list'

    model = ListenSignal

    def test_func(self):
        return self.user_is_admin

    def get_queryset(self):
        return super().get_queryset().filter(integration=self.integration)


class ListenSignalFormMixin(ListenSignalMixin):
    template_name = 'bitrixapp/listen_signal_form.html'
    fields = ['signal_name', 'bizproc_template_id']

    @functools.cached_property
    def bizproc_templates(self) -> dict:
        data = {}
        for t in get_bizproc_templates(self.integration):
            data[t['ID']] = {
                'name': t['NAME'],
                'params': t.get('PARAMETERS') or []
            }
        return data

    def get_form_class(self):
        form_class = super().get_form_class()

        signal_choices = [
            (signal_config.name, signal_config.label)
            for signal_config in settings.BITRIXAPP_CONFIG.signals]
        form_class.base_fields['signal_name'] = forms.ChoiceField(
            choices=signal_choices, label='Событие')

        bizproc_choices = [
            (bizproc_id, bizproc_data['name'])
            for bizproc_id, bizproc_data in self.bizproc_templates.items()]
        form_class.base_fields['bizproc_template_id'] = forms.ChoiceField(
            choices=bizproc_choices, label='Бизнес-процесс')

        return form_class

    def form_valid(self, form) -> HttpResponse:
        self.object = form.save(commit=False)
        self.object.integration = self.integration
        bizproc_data = self.bizproc_templates[self.object.bizproc_template_id]
        self.object.bizproc_template_label = bizproc_data['name']
        self.object.bizproc_template_params = bizproc_data['params']
        self.object.save()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(self.list_url_name)


class ListenSignalCreateView(ListenSignalFormMixin, CreateView):
    pass


class ListenSignalUpdateView(ListenSignalFormMixin, UpdateView):
    pass


class ListenSignalDeleteView(ListenSignalMixin, DeleteView):
    template_name = 'bitrixapp/listen_signal_delete.html'

    def get_success_url(self):
        return reverse(self.list_url_name)


class ListenSignalListView(ListenSignalMixin, ListView):
    template_name = 'bitrixapp/listen_signal_list.html'
