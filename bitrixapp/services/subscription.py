from decimal import Decimal
from typing import Optional

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone
from django.utils.timezone import localtime
from oauth_client.models import Integration

from bitrixapp.models import Tariff, IntegrationSubscription


def ensure_basic_tariff() -> Tariff:
    tariff, _ = Tariff.objects.get_or_create(
        is_basic=True, defaults={'name': 'Базовый', 'validity': 1200,
                                 'amount': Decimal(0), 'scopes': {}})
    return tariff


def ensure_subscription(integration: Integration,
                        tariff: Optional[Tariff] = None
                        ) -> IntegrationSubscription:
    if tariff is None:
        tariff = ensure_basic_tariff()

    now = timezone.now()
    subscription, _ = IntegrationSubscription.objects.get_or_create(
        integration=integration, defaults={
            'tariff': tariff,
            'auto_renewal': False,
            'auto_renewal_tariff': tariff,
            'is_trial': bool(tariff.is_trial),  # в тарифе True и None
            'subscription_start': now,
            'subscription_end': now + relativedelta(months=tariff.validity)
        })
    return subscription


@transaction.atomic
def apply_tariff(integration, tariff, auto_renewal=False, is_trial=False):
    """
    Добавляет к точке отсчёта количество месяцев, указанное в validity тарифа.
    Если подписка активна и тариф не изменился, то точкой отсчёта считается
    дата/время окончания подписки, в противном случае - текущий момент.

    Проверка изменения тарифа делается по полю auto_renewal_tariff, т.к.
    в основном поле tariff может быть не тот тариф, который был оплачен, а
    более старший, поставленный вручную, например, в рекламных целях.

    auto_renewal должен передаваться только в случае успешного платежа,
    т.е. в случае активации бесплатного тарифа этот параметр не передаётся.

    is_trial указывает на то, что после окончания подписки тариф должен быть
    сброшен на базовый.
    """
    isub = IntegrationSubscription.objects \
        .select_for_update() \
        .get(integration=integration)

    now = timezone.now()
    sub_tariff_is_different = isub.auto_renewal_tariff != tariff
    sub_is_expired = localtime(isub.subscription_end).date() < localtime(now).date()

    if sub_tariff_is_different or sub_is_expired:
        isub.subscription_start = now
        isub.subscription_end = now  # увеличивается ниже

    if sub_tariff_is_different:
        isub.tariff = tariff
        isub.auto_renewal_tariff = tariff

    isub.auto_renewal = auto_renewal
    isub.is_trial = is_trial
    isub.subscription_end += relativedelta(months=tariff.validity)
    isub.save()
