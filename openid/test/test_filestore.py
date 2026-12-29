import os
import shutil
import tempfile
import time
import unittest

from openid.association import Association
from openid.consumer.consumer import Consumer
from openid.store.filestore import FileOpenIDStore, _safe64
from openid.store.nonce import mkNonce


class FileOpenIDStoreTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.outside_dir = tempfile.mkdtemp()
        self.store = FileOpenIDStore(self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        shutil.rmtree(self.outside_dir, ignore_errors=True)

    def _make_assoc(self, handle='h1'):
        return Association(
            handle, b'secret12345678901234', int(time.time()), 600, 'HMAC-SHA1')

    def test_association_filename_escapes_proto(self):
        http_fn = self.store.getAssociationFilename(
            'http://example.com/op', 'h1')
        https_fn = self.store.getAssociationFilename(
            'https://example.com/op', 'h1')
        self.assertTrue(os.path.basename(http_fn).startswith('http-'))
        self.assertTrue(os.path.basename(https_fn).startswith('https-'))

        unsafe_urls = [
            '../../escape://example.com/op',
            '/tmp/escape://example.com/op',
            'C:\\tmp\\escape://example.com/op',
            'a/b\\c://example.com/op',
            'http\x00://example.com/op',
        ]
        for url in unsafe_urls:
            fn = self.store.getAssociationFilename(url, 'h1')
            self.assertEqual(
                os.path.dirname(os.path.normpath(fn)),
                self.store.association_dir)
            base = os.path.basename(fn)
            self.assertNotIn('/', base)
            self.assertNotIn('\\', base)
            self.assertNotIn('\x00', base)

    def test_store_and_remove_association_confined_to_store(self):
        rel_url = '../../%s/escaped://example.com/op' % (
            os.path.basename(self.outside_dir), )
        abs_url = os.path.join(self.outside_dir, 'escaped') + '://example.com/op'

        for url in (rel_url, abs_url):
            assoc = self._make_assoc('h1')
            self.store.storeAssociation(url, assoc)
            self.assertEqual(os.listdir(self.outside_dir), [])
            self.assertEqual(self.store.getAssociation(url, 'h1'), assoc)
            self.assertEqual(self.store.getAssociation(url), assoc)
            self.assertTrue(self.store.removeAssociation(url, 'h1'))
            self.assertIsNone(self.store.getAssociation(url, 'h1'))

    def test_consumer_complete_does_not_delete_outside_file(self):
        rel_url = '../../%s/victim://example.com/op' % (
            os.path.basename(self.outside_dir), )
        sentinel = os.path.join(
            self.outside_dir,
            'victim-example.com-%s-%s' % (_safe64(rel_url), _safe64('h1')))
        with open(sentinel, 'wb') as f:
            f.write(b'not an association')

        return_to = 'https://rp.example.com/callback'
        query = {
            'openid.ns': 'http://specs.openid.net/auth/2.0',
            'openid.mode': 'id_res',
            'openid.op_endpoint': rel_url,
            'openid.return_to': return_to,
            'openid.assoc_handle': 'h1',
            'openid.response_nonce': mkNonce(),
            'openid.sig': 'AAAA',
            'openid.signed': 'op_endpoint,return_to,response_nonce,assoc_handle',
        }
        Consumer({}, self.store).complete(query, return_to)
        self.assertTrue(os.path.exists(sentinel))

    def test_use_nonce_escapes_proto_and_handles_missing_scheme(self):
        timestamp = int(time.time())
        urls = [
            '../../escape://example.com/op',
            'a/b\\c://example.com/op',
            'Phone Home',
            '../../escape',
        ]
        for idx, url in enumerate(urls):
            salt = 'salt%d' % idx
            self.assertTrue(self.store.useNonce(url, timestamp, salt))
            self.assertFalse(self.store.useNonce(url, timestamp, salt))
        self.assertEqual(os.listdir(self.outside_dir), [])
        self.assertEqual(len(os.listdir(self.store.nonce_dir)), len(urls))

    def test_get_association_filename_requires_scheme_separator(self):
        self.assertRaises(
            ValueError, self.store.getAssociationFilename, 'not-a-url', 'h1')


if __name__ == '__main__':
    unittest.main()
