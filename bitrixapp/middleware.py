import html
import logging
from typing import Optional
from urllib.parse import urljoin, urlsplit

import lxml.etree
import lxml.html
from django.conf import settings
from django.contrib.sessions.middleware import SessionMiddleware
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest, HttpResponse
from django.http.response import HttpResponseRedirectBase
from django.urls import resolve, Resolver404

from bitrixapp.utils import update_query_params

COOKIE_NAME = settings.SESSION_COOKIE_NAME
DOCTYPE = '<!DOCTYPE html>'
FORM_INPUT_TAG = "<input type='hidden' name='{}' value='{}'/>"

logger = logging.getLogger(__name__)


class CookielessMiddleware(SessionMiddleware):
    """
    Install by replacing
    'django.contrib.sessions.middleware.SessionMiddleware'
    with 'bitrixapp.middleware.BitrixappSessionMiddleware'

    If the browser does not set cookies,
    then add the session parameter to the url and headers.
    Otherwise - use standard sessions based on cookies.
    """

    def process_request(self, request):
        """
        Looking for a session key and save it in request.session.
        Otherwise - create a new session.
        """
        if not settings.CSRF_USE_SESSIONS:
            raise ImproperlyConfigured('CSRF_USE_SESSIONS must be True')

        session_key = self.get_session_key(request)
        request.session = self.SessionStore(session_key)

    def get_session_key(self, request: HttpRequest) -> Optional[str]:
        session_key = request.COOKIES.get(COOKIE_NAME) or \
                      request.META.get('HTTP_X_SESSIONID') or \
                      request.GET.get(COOKIE_NAME)
        return session_key

    def process_response(self, request, response):
        """
        Если куки есть - отдаём без изменений.
        Если нет - добавляем сессию в виде заголовка. Для редиректов обновляем
        ссылку. Если отдаётся хтмл - патчим ссыки и формы.
        """
        response = super().process_response(request, response)

        if request.COOKIES:
            return response

        session_key = request.session.session_key

        response['X-SessionID'] = session_key

        if isinstance(response, HttpResponseRedirectBase):
            response['Location'] = self.link_repl(
                response['Location'], session_key)
        # у rest_framework.response.Response может не быть Content-Type
        elif 'html' in response.get('Content-Type', ''):
            response = self.patch_urls_and_forms(request, response)
            response['Content-Length'] = len(response.content)

        return response

    @classmethod
    def patch_urls_and_forms(cls, request: HttpRequest,
                             response: HttpResponse) -> HttpResponse:
        if not response.content:
            return response

        session_key = request.session.session_key

        # Rewrites all the links in html doc using replacement function.
        try:
            response_html = lxml.html.fromstring(
                response.content.decode('utf-8'))
            response_html.rewrite_links(
                lambda link: cls.link_repl(link, session_key))
            response.content = lxml.html.tostring(
                response_html, encoding='utf-8', doctype=DOCTYPE)
        except Exception as e:
            logger.exception('Link replacing failed')

        # Add input tag with session id into form.
        etree_parser = lxml.etree.HTMLParser(encoding='utf-8')
        try:
            tree = lxml.etree.fromstring(response.content, parser=etree_parser)
            forms = tree.findall('.//form')
            for form in forms:
                if form.attrib['method'].lower() == 'post':
                    action = form.attrib.get('action', '') or \
                             request.get_full_path()
                    form.attrib['action'] = cls.link_repl(action, session_key)
                else:  # "get" - дефолтный метод, может быть не указан
                    input_tag = FORM_INPUT_TAG.format(COOKIE_NAME, session_key)
                    form.append(lxml.etree.XML(input_tag))
            response.content = lxml.etree.tostring(
                tree, encoding='utf-8', method='html', doctype=DOCTYPE)
            # Change &amp; to &
            response.content = html.unescape(response.content.decode('utf-8'))
        except Exception as e:
            logger.exception('Forms patching failed')

        return response

    @classmethod
    def link_repl(cls, link, session_key):
        if  link.startswith(('/static/', '#')):
            return link

        # TODO надо чёнить поумнее, домен сверять для абсолютных ссылок и т.п.
        # проверка ссылки на пустоту сделана для поддержки action=""
        if link:
            try:
                resolve(link)
            except Resolver404:
                # пробуем ещё раз, без квери параметров
                try:
                    resolve(urljoin(link, urlsplit(link).path))
                except Resolver404:
                    return link

        new_link = update_query_params(link, **{COOKIE_NAME: session_key})
        return new_link
