import html
from typing import Optional

import lxml.etree
import lxml.html
from django.conf import settings
from django.contrib.sessions.middleware import SessionMiddleware
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponseRedirect, HttpRequest
from django.urls import resolve, Resolver404

from bitrixapp.utils import update_query_params

DOCTYPE = '<!DOCTYPE html>'
FORM_INPUT_TAG = "<input type='hidden' name='{}' value='{}'/>"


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

        # для api вьюх от кукилеса больше вреда чем пользы, возможна ошибка
        # You cannot access body after reading from request's data stream
        self.force_default = False
        if hasattr(request, '_force_auth_user') or \
                request.META.get('headers', {}).get('Authorization') or \
                request.META.get('headers', {}).get('HTTP_AUTHORIZATION'):
            self.force_default = True

        session_key = self.get_session_key(request)
        request.session = self.SessionStore(session_key)

    def get_session_key(self, request: HttpRequest) -> Optional[str]:
        cookie = settings.SESSION_COOKIE_NAME
        session_key = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
        if not session_key and not self.force_default:
            session_key = request.META.get('HTTP_X_SESSIONID') or \
                          request.GET.get(cookie) or \
                          request.POST.get(cookie)
        return session_key

    def process_response(self, request, response):
        """
        If cookies are used:
        - use standart cookie-based process_response function
        Else:
        - set X-SessionID header, patch Location header or all links and forms
        """
        response = super().process_response(request, response)

        if not request.COOKIES and not self.force_default:
            response['X-SessionID'] = request.session.session_key

            session_params = {
                settings.SESSION_COOKIE_NAME: request.session.session_key
            }

            if isinstance(response, HttpResponseRedirect):
                location = response['Location']
                response['Location'] = update_query_params(
                    location, **session_params)
                return response

            if 'html' in response['Content-Type']:
                content_decoded = response.content.decode('utf-8')
                response.content = self.patch_urls_and_forms(
                    content_decoded, session_params)
                response['Content-Length'] = len(response.content)

        return response

    @classmethod
    def patch_urls_and_forms(cls, content_decoded, session_params):
        # Rewrites all the links in html doc using replacement function.
        try:
            response_html = lxml.html.fromstring(content_decoded)
            response_html.rewrite_links(
                lambda link: cls.link_repl(link, session_params))
            response_content = lxml.html.tostring(
                response_html, encoding='utf-8', doctype=DOCTYPE)
        except Exception:
            # TODO report error
            response_content = b''

        # Add input tag with session id into form.
        etree_parser = lxml.etree.HTMLParser(encoding='utf-8')
        try:
            tree = lxml.etree.fromstring(response_content, parser=etree_parser)
            forms = tree.findall('.//form')
            if forms:
                session_cookie = settings.SESSION_COOKIE_NAME
                session_key = session_params[session_cookie]
                for form in forms:
                    input_tag = FORM_INPUT_TAG.format(
                        session_cookie, session_key)
                    form.append(lxml.etree.XML(input_tag))
                    response_content = lxml.etree.tostring(
                        tree, encoding='utf-8', method='html', doctype=DOCTYPE)
            # Change &amp; to &
            response_content = html.unescape(response_content.decode('utf-8'))
        except Exception:
            # TODO report error
            pass

        return response_content

    @classmethod
    def link_repl(cls, link, session_params):
        if  link.startswith(('/static/', '#')):
            return link

        try:
            resolve(link)
        except Resolver404:
            return link

        new_link = update_query_params(link, **session_params)
        return new_link
