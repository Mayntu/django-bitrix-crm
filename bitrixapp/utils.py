import functools
from typing import Optional, Dict
from urllib.parse import urlsplit, urlunsplit

from django.core.cache import cache
from django.db import transaction
from django.db.models import Model, QuerySet
from django.db.models.utils import resolve_callables
from django.http import HttpRequest, QueryDict
from django.template.response import TemplateResponse
from oauth_client.models import Integration


# FIXME долой этот костыль, сентри умеет подписываться на питоновские логи!
def report(
        message: str,
        level: str = 'warning',
        extra: Optional[Dict] = None
) -> None:
    if extra is None:
        extra = {}
    try:
        import sentry_sdk
        with sentry_sdk.push_scope() as scope:
            for k, v in extra.items():
                scope.set_extra(k, v)
            sentry_sdk.capture_message(message=message, level=level)
    except ImportError:
        print(message, extra)


def placement404(request: HttpRequest, placement: str,
                 template: str = 'bitrixapp/errors/404_placement.html',
                 msg: Optional[str] = None) -> TemplateResponse:
    """
    Для "больших" встроек (вкладок в карточках)
    """
    if msg is None:
        if placement.startswith('CRM_LEAD'):
            msg = 'Лид ещё не сохранён'
        elif placement.startswith('CRM_COMPANY'):
            msg = 'Компания ещё не сохранена'
        elif placement.startswith('CRM_CONTACT'):
            msg = 'Контакт ещё не сохранён'
        elif placement.startswith('CRM_DEAL'):
            msg = 'Сделка ещё не сохранена'
        else:
            msg = 'Объект ещё не сохранён'
        msg += ', перейдите на вкладку "Общие"'
    return TemplateResponse(request, template, {'error_message': msg})


def field404(request: HttpRequest, placement: str,
             template: str = 'bitrixapp/errors/404_field.html',
             msg: Optional[str] = None) -> TemplateResponse:
    """
    Для "маленьких" встроек (полей)
    """
    if msg is None:
        if placement.startswith('CRM_LEAD'):
            msg = 'Лид ещё не сохранён'
        elif placement.startswith('CRM_COMPANY'):
            msg = 'Компания ещё не сохранена'
        elif placement.startswith('CRM_CONTACT'):
            msg = 'Контакт ещё не сохранён'
        elif placement.startswith('CRM_DEAL'):
            msg = 'Сделка ещё не сохранена'
        else:
            msg = 'Объект ещё не сохранён'
    return TemplateResponse(request, template, {'error_message': msg})


def update_query_params(url_before: str, **kwargs) -> str:
    scheme, netloc, path, query_before, fragment = urlsplit(url_before)
    query_dict = QueryDict(query_before, mutable=True)
    # на query_dict.update() не менять, иначе будет ?page=1&page=2
    for k, v in kwargs.items():
        query_dict[k] = v
    query_after = query_dict.urlencode()
    url_after = urlunsplit((scheme, netloc, path, query_after, fragment))
    return url_after


def cache_function_result(func, qualname=None, timeout=86400):
    """
    Кэширует результаты фукнции, принимающей первым аргументом интеграцию,
    используется как декаратор
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # собираем ключ для кэша
        integration = kwargs.get('integration', args[0] if args else None)
        assert isinstance(integration, Integration)
        key_items = [
            f'integration_{integration.id}',
            func.__qualname__ if qualname is None else qualname,
        ]
        for v in args:
            if isinstance(v, Model):
                if not isinstance(v, Integration):
                    key_items.append(f'{v._meta.label}_{v.id}')
            else:
                key_items.append(f'{v}')
        for k, v in kwargs.items():
            if isinstance(v, Model):
                if not isinstance(v, Integration):
                    key_items.append(f'{k}_{v._meta.label}_{v.id}')
            else:
                key_items.append(f'{k}_{v}')
        key = '|'.join(key_items)
        print(key)

        return cache.get_or_set(key, lambda: func(*args, **kwargs), timeout)

    return wrapper


def non_blocking_update_or_create(objects: QuerySet, defaults=None, **kwargs):
    """
    Аналогично QuerySet.update_or_create, но без select_for_update.
    Допускает гонки, но не блокирует базу (транзакции по-прежнему используются
    при записи)
    """
    defaults = defaults or {}

    obj, created = objects.get_or_create(defaults, **kwargs)
    if created:
        return obj, created

    objects._for_write = True
    with transaction.atomic(using=objects.db):
        for k, v in resolve_callables(defaults):
            setattr(obj, k, v)
        obj.save(using=objects.db)
    return obj, False
