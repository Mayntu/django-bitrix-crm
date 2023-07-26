from django import forms
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, DeleteView, ListView

from bitrixapp.models import ListenSignal
from bitrixapp.services import get_bizproc_templates
from bitrixapp.views.mixins import AuthMixinBase


class ListenSignalMixin(AuthMixinBase):
    model = ListenSignal

    def test_func(self):
        return self.user_is_admin


class ListenSignalFormMixin(ListenSignalMixin):
    template_name = 'bitrixapp/listen_signal_form.html'
    fields = ['signal_name', 'bizproc_template_id']
    success_url = reverse_lazy('bitrixapp:listen-signal-list')

    def get_form_class(self):
        form_class = super().get_form_class()

        signal_choices = [
            (signal_config.name, signal_config.label)
            for signal_config in settings.BITRIXAPP_CONFIG.signals]
        form_class.base_fields['signal_name'] = forms.ChoiceField(
            choices=signal_choices, label='Событие')

        bizproc_choices = [
            (raw_data['ID'], raw_data['NAME'])
            for raw_data in get_bizproc_templates(self.integration)]
        form_class.base_fields['bizproc_template_id'] = forms.ChoiceField(
            choices=bizproc_choices, label='Бизнес-процесс')

        return form_class

    def form_valid(self, form) -> HttpResponse:
        self.object = form.save(commit=False)
        self.object.integration = self.integration
        for bizproc_id, label \
                in form.base_fields['bizproc_template_id'].choices:
            if bizproc_id == self.object.bizproc_template_id:
                self.object.bizproc_template_label = label
        self.object.save()
        return super().form_valid(form)


class ListenSignalCreateView(ListenSignalFormMixin, CreateView):
    pass


class ListenSignalUpdateView(ListenSignalFormMixin, UpdateView):

    def get_queryset(self):
        return super().get_queryset().filter(integration=self.integration)


class ListenSignalDeleteView(ListenSignalMixin, DeleteView):
    template_name = 'bitrixapp/listen_signal_delete.html'
    success_url = reverse_lazy('bitrixapp:listen-signal-list')

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.integration != self.integration:
            raise PermissionDenied()
        return obj


class ListenSignalListView(ListenSignalMixin, ListView):
    template_name = 'bitrixapp/listen_signal_list.html'

    def get_queryset(self):
        self.qs = super().get_queryset() \
            .filter(integration=self.integration)
        return self.qs
