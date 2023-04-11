from pathlib import Path

from django.contrib.sessions.backends.db import SessionStore
from django.http import HttpResponse, HttpRequest
from django.test import TestCase

from bitrixapp.middleware import CookielessMiddleware


class CookielessTests(TestCase):
    maxDiff = None

    def test_rewrite_links_and_forms(self):
        request = HttpRequest()
        request.session = SessionStore(
            session_key='ziwe0qc3s17shc3cr16v4l1fh67my1en')

        source_path = Path(__file__).resolve().parent / 'source.html'
        target_path = Path(__file__).resolve().parent / 'target.html'

        source = HttpResponse(open(source_path, 'rb').read())
        target = HttpResponse(open(target_path, 'rb').read().decode('utf8'))

        result = CookielessMiddleware.patch_urls_and_forms(request, source)

        print(result.content.decode('utf8'))
        self.assertEqual(result.content, target.content)
