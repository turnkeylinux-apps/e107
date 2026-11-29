#!/usr/bin/python3
"""Check the accepted e107 site address contract in an app guest."""

import importlib.util
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


sys.path.insert(0, '/usr/lib/inithooks/bin')
spec = importlib.util.spec_from_file_location(
    'e107_setup', '/usr/lib/inithooks/bin/e107.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SiteUrlTests(unittest.TestCase):
    def test_explicit_addresses(self):
        for raw, expected in (
            ('wiki.example.test', 'https://wiki.example.test/'),
            ('http://wiki.example.test:8080/', 'http://wiki.example.test:8080/'),
            ('10.77.20.103', 'https://10.77.20.103/'),
            ('https://[2001:db8::1]/', 'https://[2001:db8::1]/'),
            ('DEFAULT', ''),
            ('', ''),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(module.site_url(raw), expected)

    def test_rejects_unusable_addresses(self):
        for raw in ('https://site.example/path', 'https://u:p@site.example',
                    'https://site.example?x=1', 'https://site.example#frag',
                    'https://bad host', 'https://bad\nhost',
                    'https://site.example:99999', 'ftp://site.example'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                module.site_url(raw)


class SetupGateTests(unittest.TestCase):
    def invoke(self, domain='', current='/', interactive=False, answers=(),
               fail_db=False, ignore_save=False):
        saved = {'url': current, 'errors': [], 'answers': list(answers)}

        class FakeDialog:
            def __init__(self, *args):
                pass

            def get_input(self, *args):
                return saved['answers'].pop(0)

            def error(self, message):
                saved['errors'].append(message)

        class FakeMySQL:
            def execute(self, *args):
                if fail_db:
                    raise RuntimeError('database unavailable')

        def preference(action, value=None):
            if action == 'set' and not ignore_save:
                saved['url'] = value
            return saved['url']

        argv = ['e107.py', '--pass=fixture-password', '--email=owner@example.test',
                '--domain=' + domain]
        with tempfile.TemporaryDirectory() as tmp:
            ready = Path(tmp) / 'ready'
            with patch.object(module, 'READY', str(ready)), \
                 patch.object(module, 'Dialog', FakeDialog), \
                 patch.object(module, 'MySQL', FakeMySQL), \
                 patch.object(module, 'preference', side_effect=preference), \
                 patch.object(module.inithooks_cache, 'write'), \
                 patch.object(module.subprocess, 'run', return_value=SimpleNamespace(stdout='$2y$fixture')), \
                 patch.object(sys, 'argv', argv), \
                 patch.object(sys.stdin, 'isatty', return_value=interactive), \
                 patch.dict(module.os.environ, {'_TURNKEY_INIT': '1'}, clear=True):
                try:
                    module.main()
                except RuntimeError:
                    if not (fail_db or ignore_save):
                        raise
                saved['ready'] = ready.exists()
        return saved

    def test_headless_without_address_stays_gated(self):
        self.assertFalse(self.invoke(domain='DEFAULT')['ready'])

    def test_explicit_preseed_opens_after_credentials(self):
        result = self.invoke(domain='site.example.test')
        self.assertTrue(result['ready'])
        self.assertEqual(result['url'], 'https://site.example.test/')

    def test_interactive_blank_reprompts(self):
        result = self.invoke(interactive=True, answers=('', '10.77.20.103'))
        self.assertEqual(len(result['errors']), 1)
        self.assertTrue(result['ready'])
        self.assertEqual(result['url'], 'https://10.77.20.103/')

    def test_existing_address_preserved_on_blank(self):
        result = self.invoke(current='https://existing.example.test/',
                             interactive=True, answers=('',))
        self.assertTrue(result['ready'])
        self.assertEqual(result['url'], 'https://existing.example.test/')

    def test_credential_failure_does_not_open_gate(self):
        self.assertFalse(self.invoke(domain='site.example.test', fail_db=True)['ready'])

    def test_unconfirmed_address_does_not_open_gate(self):
        self.assertFalse(self.invoke(domain='site.example.test',
                                     current='https://old.example.test/',
                                     ignore_save=True)['ready'])


if __name__ == '__main__':
    unittest.main()
