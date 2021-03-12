from datetime import timedelta
from time import sleep
from typing import Optional

from bitrix24 import Bitrix24
from django.db.models import Q
from django.utils import timezone
from django.utils.functional import cached_property
from oauth_client.models import UserToken
from oauthlib.oauth2 import TokenExpiredError


class Bitrix24Throttled(Bitrix24):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.called_queries = 0
        self.last_query_time = timezone.now()

    def call_method(self, *args, **kwargs):
        half_second_ago = timezone.now() - timedelta(seconds=0.5)
        if (self.called_queries > 45) and (self.last_query_time > half_second_ago):
            sleep(0.5)

        try:
            response = super().call_method(*args, **kwargs)
        except TokenExpiredError:
            self.refresh_tokens()
            response = super().call_method(*args, **kwargs)

        self.called_queries += 1
        self.last_query_time = timezone.now()

        return response

    def refresh_tokens(self, **extra_query):
        if self.user_token:
            self.user_token.refresh()
            self.access_token = self.user_token.token.access_token
            self.refresh_token = self.user_token.token.refresh_token
        else:
            super().refresh_tokens(**extra_query)

    @cached_property
    def user_token(self) -> Optional[UserToken]:
        # TODO get client id form provider too
        try:
            return UserToken.objects \
                .get(Q(integration__isnull=True) |
                     Q(integration__endpoint=self.domain),
                     provider_part__client_id=self.client_id,
                     provider_part__client_secret=self.client_secret.id,
                     access_token=self.access_token)
        except (UserToken.DoesNotExist, UserToken.MultipleObjectsReturned):
            return None
