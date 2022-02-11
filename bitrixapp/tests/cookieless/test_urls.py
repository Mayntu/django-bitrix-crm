from pathlib import Path

from django.conf import settings
from django.test import TestCase

from bitrixapp.middleware import CookielessMiddleware


class CookielessTests(TestCase):
    maxDiff = None

    def test_rewrite_links_and_forms(self):
        source_path = Path(__file__).resolve().parent / 'source.html'
        target_path = Path(__file__).resolve().parent / 'target.html'

        source = open(source_path, 'rb').read()
        target = open(target_path, 'rb').read().decode('utf8')

        session_key = 'ziwe0qc3s17shc3cr16v4l1fh67my1en'
        session_cookie = settings.SESSION_COOKIE_NAME
        session_params = {session_cookie: session_key}

        return_value = CookielessMiddleware.patch_urls_and_forms(
            source, session_params)

        self.assertEqual(return_value, target)
