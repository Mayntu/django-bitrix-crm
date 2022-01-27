import re
from importlib import import_module

from django.conf import settings
from django.http import HttpResponseRedirect
from django.contrib.sessions.middleware import SessionMiddleware
from django.urls import resolve


LINKS_RE = r'<a(?P<pre_href>[^>]*?)href=["\'](?P<in_href>[^"\']*?)(?P<anchor>#\S+)?["\'](?P<post_href>[^>]*?)>'


class BitrixappSessionMiddleware:

    def __init__(self, get_response=None):
        self._re_links = re.compile(LINKS_RE, re.I)
        self._re_forms = re.compile('</form>', re.I)
        self._re_body = re.compile('</body>', re.I)
        self.cookies_usage = False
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
        required by move to JSON serializer with 1.6
        """
        for key in session.keys():
            if type(key) not in (type(''), type(u''), type(True)):
                session[str(key)] = str(session[key])
                del session[key]
        session.save()

    def process_response(self, request, response):
        if not self.cookies_usage:
            response = self.nocookies_response(request, response)
            if request.session.session_key:
                response['X-SessionID'] = request.session.session_key
            try:
                # accessed = request.session.accessed
                modified = request.session.modified
            except AttributeError:
                pass
            if modified or settings.SESSION_SAVE_EVERY_REQUEST:
                self.session_save(request.session)
            return response
        return self.standard_session.process_response(request, response)

    def nocookies_response(self, request, response):
        """ Option to rewrite forms and urls to add session automatically """
        name = settings.SESSION_COOKIE_NAME
        cookieless = getattr(settings, 'COOKIELESS', '')
        session_key = request.session.session_key

        if session_key and not request.path.startswith(
            cookieless.get('EXCLUDE_DIR', '/admin')):

            if type(response) is HttpResponseRedirect:
                host = request.META.get('HTTP_HOST', 'localhost')
                redirect_url = [
                    x[1] for x in response.items() if x[0] == 'Location'
                ][0]
                if not host in redirect_url:                   
                    proto = request.META.get('HTTP_X_FORWARDED_PROTO', 'https')
                    redirect_url = f'{proto}://{host}{redirect_url}'
                if redirect_url.find(host) > -1:
                    redirect_url = self.prepare_url(redirect_url)
                    return HttpResponseRedirect('%s%s=%s' % (                        
                        redirect_url, name, session_key
                    ))
                return HttpResponseRedirect(redirect_url)

            def new_url(match):
                anchor_value = ''
                if match.groupdict().get('anchor'):
                    anchor_value = match.groupdict().get('anchor')
                return_str = '<a%shref="%s%s=%s%s"%s>' % (
                    match.groupdict()['pre_href'],
                    self.prepare_url(match.groupdict()['in_href']),
                    name,
                    session_key,
                    anchor_value,
                    match.groupdict()['post_href'],
                )
                return return_str

            try:
                print('NOCOOKIES', session_key)
                response.content = self._re_links.sub(
                    new_url, response.content.decode()).encode()
            except Exception:
                pass

            # Check in case response has already got a manual session_id inserted
            repl_form = '<input type="hidden" name="%s"' % name
            if (
                hasattr(response, "content")
                and repl_form not in response.content.decode()
            ):
                repl_form = """%s value="%s" />
                               </form>""" % (
                    repl_form,
                    session_key,
                )
                try:
                    response.content = self._re_forms.sub(
                        repl_form, response.content.decode()).encode()
                except Exception:
                    pass

        response['Content-Length'] = len(response.content)
        return response

    def prepare_url(self, url):
        patt = None
        if url.find('?') == -1:
            patt = '%s?'
        else:
            patt = '%s&amp;'
        return patt % (url,)
