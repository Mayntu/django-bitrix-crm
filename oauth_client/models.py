import logging
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import ExpressionWrapper, Q
from django.utils import timezone

logger = logging.getLogger(__name__)


class Preset(models.TextChoices):
    BX24 = 'bx24', 'Bitrix24'
    AMOCRM = 'amocrm', 'amoCRM'
    CUSTOM = 'custom', 'Custom'


class Provider(models.Model):
    Preset = Preset

    name = models.CharField(max_length=50, unique=True)
    preset = models.CharField(max_length=50, choices=Preset.choices)
    # поле предусмотрено для совместимости со старыми урлами, которых
    # провайдеры обозначались через кодовое имя или через сочетания кодового
    # имени и идентификатора, например как "bx" или "bx/1"
    slug = models.CharField(max_length=10)

    client_id = models.CharField(max_length=2048, blank=True)
    client_secret = models.CharField(max_length=2048, blank=True)

    authorization_url = models.URLField(max_length=2048, blank=True)
    token_url = models.URLField(max_length=2048, blank=True)

    read_only = models.BooleanField(default=False)

    def __str__(self) -> str:
        if self.read_only:
            return f'{self.name} [READ ONLY]'
        return f'{self.name}'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = f'{self.preset}/{self.id}'
        super().save(*args, **kwargs)


class IntegrationManager(models.Manager):

    def get_queryset(self):
        is_installed = ExpressionWrapper(Q(install_finish__isnull=False),
                                         models.BooleanField())
        qs = super().get_queryset().annotate(is_installed=is_installed)
        return qs


class Integration(models.Model):
    member_id = models.UUIDField(unique=True, null=True)
    endpoint = models.CharField(max_length=255, unique=True)
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        related_name='managed_integrations', blank=True, null=True)
    install_start = models.DateTimeField(blank=True, null=True)
    install_finish = models.DateTimeField(blank=True, null=True)
    app_url = models.CharField(max_length=255, blank=True)
    read_only = models.BooleanField(default=False)
    is_enabled = models.BooleanField(default=True)

    objects = IntegrationManager()

    def __str__(self):
        if self.read_only:
            return f'{self.endpoint} [READ ONLY]'
        return f'{self.endpoint}'

    @property
    def is_installed(self):
        return self.install_finish is not None

    @is_installed.setter
    def is_installed(self, value):
        if value:
            self.install_finish = self.install_finish or timezone.now()
        else:
            self.install_finish = None


class UserToken(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    provider = models.ForeignKey(
        Provider, on_delete=models.CASCADE)
    scope = models.TextField()
    access_token = models.CharField(max_length=2048)
    refresh_token = models.CharField(max_length=2048, blank=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    # не используется, убрать
    endpoint = models.CharField(max_length=255, null=True, blank=True)
    integration = models.ForeignKey(
        'oauth_client.Integration', on_delete=models.CASCADE,
        blank=True, null=True)
    refresh_lock_datetime = models.DateTimeField(blank=True, null=True)

    class Meta:
        unique_together = [
            ['user', 'provider', 'endpoint'],
            ['user', 'provider', 'integration'],
        ]

    def __str__(self) -> str:
        return f'{self.user} {self.provider} {self.integration}'

    @property
    def client_id(self) -> str:
        return self.provider.client_id

    @property
    def client_secret(self) -> str:
        return self.provider.client_secret

    @property
    def is_expired(self) -> bool:
        if self.expires_at:
            return self.expires_at < timezone.now() + timedelta(seconds=30)
        return False
