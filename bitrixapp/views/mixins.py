from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404
from django.utils.functional import cached_property
from oauth_client.models import Integration

from bitrixapp.services import is_admin
from bitrixapp.sync import get_syncronizer


class AuthMixin(LoginRequiredMixin, UserPassesTestMixin):

    @cached_property
    def user_is_admin(self):
        if not hasattr(self, 'request'):
            raise Exception('Must be used after setup()')

        user_is_admin = is_admin(self.request.user, self.integration)
        return user_is_admin

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)

        if self.request.user.is_authenticated:
            integration_id = self.request.session['integration_id']
            self.integration = get_object_or_404(
                Integration, id=integration_id)

            bitrix_user_model = get_syncronizer('user').model
            bitrix_user__bx_id = self.request.session['bitrix_user__bx_id']
            self.bitrix_user = get_object_or_404(
                bitrix_user_model, bx_id=bitrix_user__bx_id,
                integration=self.integration, user=self.request.user)

    def test_func(self):
        return True
