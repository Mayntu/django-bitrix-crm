from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView

from bitrixapp.models import NewsletterMessage
from bitrixapp.sync import get_synchronizer
from bitrixapp.tasks import send_newsletter_message_task


class NewsletterMessageCreateView(LoginRequiredMixin, UserPassesTestMixin,
                                  SuccessMessageMixin, CreateView):
    model = NewsletterMessage
    fields = ['text']
    template_name = 'bitrixapp/newsletter_message_create.html'
    success_url = reverse_lazy('bitrixapp:newsletter-message-create')
    # первые 100 символов сообщения
    success_message = 'Сообщение "%(text).100s..." разослано'

    def test_func(self):
        return self.request.user.is_staff

    def form_valid(self, form):
        response = super().form_valid(form)
        transaction.on_commit(
            lambda: send_newsletter_message_task.delay(self.object.id))
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['previous_messages'] = \
            NewsletterMessage.objects.order_by('-create_datetime')[:5]
        return ctx


class NewsletterUnsubscribeView(TemplateView):
    template_name = 'bitrixapp/newsletter_unsubscribe.html'

    def dispatch(self, request, *args, **kwargs):
        BitrixUser = get_synchronizer('user').model
        bitrix_user = get_object_or_404(
            BitrixUser, newsletter_unsubscribe_token=self.kwargs['token'])
        if bitrix_user.newsletter:
            bitrix_user.newsletter = False
            bitrix_user.save(update_fields=['newsletter'])
        return super().dispatch(request, *args, **kwargs)
