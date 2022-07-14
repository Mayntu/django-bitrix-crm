import functools
from typing import Optional, Dict
from urllib.parse import urlsplit, urlunsplit

from django.conf import settings
from django.core.cache import cache
from django.core.signing import Signer
from django.db.models import Model
from django.http import HttpRequest, QueryDict
from django.template.response import TemplateResponse
from oauth_client.models import Integration


def report(
        message: str,
        level: str = 'debug',
        extra: Optional[Dict] = None
) -> None:
    if extra is None:
        extra = {}
    try:
        import sentry_sdk
        with sentry_sdk.push_scope() as scope:
            for k, v in extra.items():
                scope.set_extra(k, v)
            sentry_sdk.capture_message(message=message, level='warning')
    except ImportError:
        print(message, extra)


def placement404(request: HttpRequest, placement: str,
                 template: str) -> TemplateResponse:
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


def update_query_params(url_before: str, is_sign: bool = False, **kwargs) -> str:
    scheme, netloc, path, query_before, fragment = urlsplit(url_before)
    query_dict = QueryDict(query_before, mutable=True)
    # на query_dict.update() не менять, иначе будет ?page=1&page=2
    for k, v in kwargs.items():
        if is_sign:
            signer = Signer(key=settings.KASSA_SIGNER_KEY)
            query_dict[k] =  signer.sign(v)
        else:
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

        return cache.get_or_set(key, func(*args, **kwargs), timeout)

    return wrapper
