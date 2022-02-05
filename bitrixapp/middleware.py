import html
from lxml import etree as et
from lxml import html as ht
from urllib.parse import parse_qs, urlencode, urlparse

from django.conf import settings
from django.http import Http404, HttpResponseRedirect
from django.contrib.sessions.middleware import SessionMiddleware
from django.urls import resolve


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
        self.name = settings.SESSION_COOKIE_NAME
        self.session_key = ''

    def process_request(self, request):
        """
        Looking for a session key and save it in request.session.
        Otherwise - create a new session.
        """
        self.cookies_usage = True
        super().process_request(request)

        if self.name not in request.COOKIES:
            if request.path not in self.cookieless.get(
                'EXCLUDE_DIR', ["/admin/"]):

                self.cookies_usage = False
                match = resolve(request.path)
                setattr(match.func,'csrf_exempt', True)
                
                if request.POST:
                    self.session_key = request.POST.get(self.name, '')
                if not self.session_key and request.GET:
                    self.session_key = request.GET.get(self.name, '')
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
            return response

        return super().process_response(request, response)

    def nocookies_response(self, request, response):
        """ Option to rewrite urls to add sessionid param automatically """
        self.session_key = request.session.session_key
        session_param = {self.name: self.session_key}
 
        if type(response) is HttpResponseRedirect:               
            url_path = urlparse(response.url).path
            new_url = self.merge_url_query_params(url_path, session_param)
            return HttpResponseRedirect(new_url)

        # Rewrites all the links in html doc using replacement function.
        def repl(href):
            if  href.startswith(('/static/', '#')):
                return href
            try:
                resolve(href)
            except Http404 as e:
                return href
            new_href = self.merge_url_query_params(href, session_param)
            return new_href

        if 'html' in response['Content-Type']:
            response_content = response.content.decode('utf-8')
            response_html = ht.fromstring(response_content)
            response_html.rewrite_links(repl)
            response.content = ht.tostring(
                response_html, encoding='utf-8')

        # Add input tag with sessionid into form.
        tree = et.fromstring(
            response.content, parser=et.HTMLParser(encoding='utf-8'))
        form = tree.find('.//form')

        if form is not None:   
            input_tag = FORM_INPUT_TAG.format(self.name, self.session_key)
            form.append(et.XML(input_tag))
            response.content = et.tostring(
                tree, encoding='utf-8', method='html')
        
        # Change &amp; to &
        response.content = html.unescape(response.content.decode('utf-8'))
        return response

    def merge_url_query_params(self, url, new_params):
        url_components = urlparse(url)
        query_params = parse_qs(url_components.query)
        query_params.update(new_params)
        updated_query = urlencode(query_params, doseq=True)
        new_url = url_components._replace(query=updated_query).geturl()
        return new_url
