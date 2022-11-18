import warnings
from uuid import uuid4

from django.db import models
from django.utils.timezone import localtime, now


class Tariff(models.Model):
    name = models.CharField(
        verbose_name='Название тарифа', max_length=255)
    is_basic = models.BooleanField(
        verbose_name='Минимальный базовый тариф',
        blank=True, null=True, default=None, unique=True,
        choices=((True, 'Да'), (None, 'Нет')))
    is_trial = models.BooleanField(
        verbose_name='Триальный тариф',
        blank=True, null=True, default=None, unique=True,
        choices=((True, 'Да'), (None, 'Нет')))
    is_hidden = models.BooleanField(
        verbose_name='Скрытый', default=False)
    uuid = models.UUIDField(
        verbose_name='UUID тарифа', editable=False, default=uuid4, unique=True)
    description = models.TextField(
        verbose_name='Описание тарифа', blank=True)
    validity = models.PositiveSmallIntegerField(
        verbose_name='Срок действия тарифа в месяцах', default=1)
    amount = models.DecimalField(
        verbose_name='Стоимость тарифа в рублях', max_digits=32,
        decimal_places=2)
    scopes = models.JSONField(
        verbose_name='Возможности', blank=True, default=dict)

    class Meta:
        verbose_name = 'Тариф'
        verbose_name_plural = 'Тарифы'

    def __str__(self):
        return f'{self.name}'


# TODO возможно стоит убрать blank=True, null=True из subscription_start и
#  subscription_end т.к. тариф теперь обязателен
class IntegrationSubscription(models.Model):
    integration = models.OneToOneField(
        'oauth_client.Integration', on_delete=models.CASCADE,
        related_name='subscription', verbose_name='Интеграция')
    tariff =  models.ForeignKey(
        'bitrixapp.Tariff', on_delete=models.PROTECT,
        related_name='subscriptions', verbose_name='Тариф')
    auto_renewal = models.BooleanField(
        verbose_name='Автоматическое продление подписки', default=False,
        help_text='Должно включаться автоматически после успешного платежа')
    is_trial = models.BooleanField(
        verbose_name='Пробный период', default=False)
    subscription_start = models.DateTimeField(
        verbose_name='Дата начала подписки на тариф',
        blank=True, null=True)
    subscription_end = models.DateTimeField(
        verbose_name='Дата окончания действия тарифа',
        blank=True, null=True)

    class Meta:
        verbose_name = 'Подписка интеграции'
        verbose_name_plural = 'Подписки интеграций'

    def __str__(self) -> str:
        return f'{self.integration} - {self.tariff}'

    @property
    def is_active(self):
        end = self.subscription_end
        return end and (localtime(end).date() >= localtime(now()).date())

    @property
    def subscription_active(self):
        warnings.warn('Deprecated, use is_active', DeprecationWarning)
        return self.is_active
