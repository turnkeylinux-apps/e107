#!/usr/bin/python3
"""Check the accepted e107 site address contract in an app guest."""

import importlib.util
import sys
import unittest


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


if __name__ == '__main__':
    unittest.main()
