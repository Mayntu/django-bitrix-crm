from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView

from bitrixapp.models import NotificationMessage
from bitrixapp.tasks import notify_users_tasks


User = get_user_model()


class NotificationMessageView(LoginRequiredMixin, UserPassesTestMixin,
                              CreateView):
    template_name = 'bitrixapp/support_chat.html'
    success_url = reverse_lazy('bitrixapp:notification-chat')
    model = NotificationMessage

    def test_func(self):
        return self.request.user.is_staff

    def get_form_class(self):

        class MessageForm(forms.ModelForm):
            class Meta:
                model = NotificationMessage
                fields = ['message']
                widgets = {
                    'message': forms.Textarea(attrs={'rows': '2'})
                }

        return MessageForm

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['object_list'] = self.model.objects.all()[:5]
        return ctx

    def form_valid(self, form):
        message = form.cleaned_data.get('message')
        notify_users_tasks.delay(message)
        return super().form_valid(form)


class NotificationDisableView(TemplateView):
    template_name = 'bitrixapp/notification_disable.html'

    def dispatch(self, request, *args, **kwargs):
        kwarg_uuid = self.kwargs.get('uuid')
        user = get_object_or_404(User, bitrix_user__uuid=kwarg_uuid)
        bitrix_user = user.bitrix_user
        bitrix_user.notify = False
        bitrix_user.save(update_fields=['notify'])
        return super().dispatch(request, *args, **kwargs)
