import html
import lxml.etree
import lxml.html
from urllib.parse import parse_qs, urlencode, urlparse

from django.conf import settings
from django.http import Http404, HttpResponseRedirect
from django.contrib.sessions.middleware import SessionMiddleware
from django.urls import resolve


DOCTYPE = '<!DOCTYPE html>'
FORM_INPUT_TAG = "<input type='hidden' name='{}' value='{}'/>"


class BitrixappSessionMiddleware(SessionMiddleware):
    """
    Install by replacing
    'django.contrib.sessions.middleware.SessionMiddleware'
    with 'bitrixapp.middleware.BitrixappSessionMiddleware'

    If the browser does not set cookies,
    then add the session parameter to the url and headers.
    Otherwise - use standard sessions based on cookies.
    """

    def __init__(self, get_response = None):
        super().__init__(get_response)
        self.cookieless = getattr(settings, 'COOKIELESS', {})
        self.cookies_usage = True
        self.session_cookie = settings.SESSION_COOKIE_NAME
        self.session_key = ''

    def process_request(self, request):
        """
        Looking for a session key and save it in request.session.
        Otherwise - create a new session.
        """
        self.cookies_usage = True
        super().process_request(request)

        cookie_not_found = self.session_cookie not in request.COOKIES
        path_not_excluded = request.path not in self.cookieless.get(
            'EXCLUDE_DIR', ['/admin/login/'])

        if cookie_not_found and path_not_excluded:
            self.cookies_usage = False

            try:
                match = resolve(request.path)
                setattr(match.func,'csrf_exempt', True)
            except Http404:
                pass
            except AttributeError:
                pass
            
            if request.POST:
                self.session_key = request.POST.get(self.session_cookie, '')
            if not self.session_key and request.GET:
                self.session_key = request.GET.get(self.session_cookie, '')
            if not self.session_key:
                self.session_key = request.META.get('HTTP_X_SESSIONID', '')

            try:
                request.session = self.SessionStore(self.session_key)
            except Exception:
                pass

            try:
                self.session_key = request.session.session_key
            except Exception:
                self.session_key = ''

            if not self.session_key:
                request.session = self.SessionStore()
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
        - use standart cookie-based process_response function
        """
        if not self.cookies_usage:
            response = self.nocookies_response(request, response)
            modified = False
            try:
                # accessed = request.session.accessed
                modified = request.session.modified
            except AttributeError:
                pass
            if modified or settings.SESSION_SAVE_EVERY_REQUEST:
                self.session_save(request.session)
            if self.session_key:
                response['X-SessionID'] = self.session_key
            response['Content-Length'] = len(response.content)
            return response

        return super().process_response(request, response)

    def nocookies_response(self, request, response):
        """ Option to rewrite urls to add sessionid param automatically """
        self.session_key = request.session.session_key
        session_params = {self.session_cookie: self.session_key}

        if isinstance(response, HttpResponseRedirect):
            url_path = urlparse(response.url).path
            new_url = merge_url_query_params(url_path, session_params)
            return HttpResponseRedirect(new_url)

        if 'html' in response['Content-Type']:
            content_decode = response.content.decode('utf-8')
            response.content = patch_urls_and_forms(content_decode, session_params)

        return response


def patch_urls_and_forms(content_decoded, session_params):

    def repl(href):
        if  href.startswith(('/static/', '#')):
            return href
        try:
            resolve(href)
        except Http404:
            return href
        new_href = merge_url_query_params(href, session_params)
        return new_href

    # Rewrites all the links in html doc using replacement function.
    response_content = b''
    try:
        response_html = lxml.html.fromstring(content_decoded)
        response_html.rewrite_links(repl)
        response_content = lxml.html.tostring(
            response_html, encoding='utf-8', doctype=DOCTYPE)
    except Exception:
        pass

    # Add input tag with sessionid into form.
    etree_parser = lxml.etree.HTMLParser(encoding='utf-8')
    try:
        tree = lxml.etree.fromstring(response_content, parser=etree_parser)
        forms = tree.findall('.//form')
        if forms:
            session_cookie = settings.SESSION_COOKIE_NAME
            session_key = session_params[session_cookie]
            for form in forms:
                input_tag = FORM_INPUT_TAG.format(session_cookie, session_key)
                form.append(lxml.etree.XML(input_tag))
                response_content = lxml.etree.tostring(
                    tree, encoding='utf-8', method='html', doctype=DOCTYPE)
        # Change &amp; to &
        response_content = html.unescape(response_content.decode('utf-8'))
    except Exception:
        pass

    return response_content

def merge_url_query_params(url, new_params):
    url_components = urlparse(url)
    query_params = parse_qs(url_components.query)
    query_params.update(new_params)
    updated_query = urlencode(query_params, doseq=True)
    new_url = url_components._replace(query=updated_query).geturl()
    return new_url
