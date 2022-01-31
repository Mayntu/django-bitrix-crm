from importlib import import_module
from lxml import html
from urllib.parse import parse_qs, urlencode, urlparse

from django.conf import settings
from django.http import HttpResponseRedirect
from django.contrib.sessions.middleware import SessionMiddleware
from django.urls import resolve


class BitrixappSessionMiddleware:
    """
    Install by replacing
    'django.contrib.sessions.middleware.SessionMiddleware'
    with 'bitrixapp.middleware.BitrixappSessionMiddleware'

    If the browser does not set cookies,
    then add the session parameter to the url and headers.
    Otherwise - use standard sessions based on cookies.
    """

    def __init__(self, get_response=None):
        self.cookies_usage = False
        self.cookieless = getattr(settings, 'COOKIELESS', '')
        self.get_response = get_response
        engine = import_module(settings.SESSION_ENGINE)
        self.session_store = engine.SessionStore
        self.standard_session = SessionMiddleware()

    def __call__(self, request):
        # Code to be executed for each request before
        # the view (and later middleware) are called.
        self.process_request(request)
        response = self.get_response(request)
        # Code to be executed for each request/response after
        # the view is called.
        response = self.process_response(request, response)
        return response

    def process_request(self, request):
        """
        Looking for a session key and save it in request.session.
        Otherwise - create a new session.
        """
        cookie_name = settings.SESSION_COOKIE_NAME
        session_key = ''

        if cookie_name in request.COOKIES:
            session_key = request.COOKIES.get(cookie_name, '')
            self.cookies_usage = True
        else:
            match = resolve(request.path)
            setattr(match.func,'csrf_exempt', True)
        if not session_key and request.POST:
            session_key = request.POST.get(cookie_name, '')
        if not session_key and request.GET:
            session_key = request.GET.get(cookie_name, '')
        if not session_key:
            session_key = request.META.get('HTTP_X_SESSIONID', '')

        try:
            request.session = self.session_store(session_key)
        except Exception:
            pass

        try:
            session_key = request.session.session_key
        except Exception:
            session_key = ''

        if not session_key:
            request.session = self.session_store()
            self.session_save(request.session)

    def session_save(self, session):
        """
        Ensure all keys are strings - 
        required by move to JSON serializer with 1.6.
        """
        for key in session.keys():
            if type(key) not in (type(''), type(u''), type(True)):
                session[str(key)] = str(session[key])
                del session[key]
        session.save()

    def process_response(self, request, response):
        """
        If cookies are not used:
        - patch all internal links in response.content, 
        - patch response header and save the session.
        Else:
        - use standart cookie-based function
        """
        if not self.cookies_usage and \
           request.path not in self.cookieless.get('EXCLUDE_DIR', ["/admin"]):

            response = self.nocookies_response(request, response)
            try:
                # accessed = request.session.accessed
                modified = request.session.modified
            except AttributeError:
                pass
            if modified or settings.SESSION_SAVE_EVERY_REQUEST:
                self.session_save(request.session)
            if request.session.session_key:
                response['X-SessionID'] = request.session.session_key
            return response
        return self.standard_session.process_response(request, response)

    def nocookies_response(self, request, response):
        """ Option to rewrite urls to add sessionid param automatically """
        name = settings.SESSION_COOKIE_NAME
        session_key = request.session.session_key
        session_param = {name: session_key}

        if session_key and \
           request.path not in self.cookieless.get('EXCLUDE_DIR'):

            if type(response) is HttpResponseRedirect:               
                url_path = urlparse(response.url).path
                new_url = self.merge_url_query_params(url_path, session_param)
                return HttpResponseRedirect(new_url)

            # Rewrites all the links in html doc using replacement function.
            def repl(href):
                if  href.startswith(("http","/static/","#")) or \
                    href.endswith('.js'):
                    return href
                new_url = self.merge_url_query_params(href, session_param)
                return new_url

            response_decode = response.content.decode()

            if "<html" in response_decode:
                response_html = html.fromstring(response_decode)
                response_html.rewrite_links(repl)
                response.content = html.tostring(response_html)
           
        response['Content-Length'] = len(response.content)
        return response

    def merge_url_query_params(self, url, new_params):
        url_components = urlparse(url)
        query_params = parse_qs(url_components.query)
        query_params.update(new_params)
        updated_query = urlencode(query_params, doseq=True)
        new_url = url_components._replace(query=updated_query).geturl()
        return new_url
