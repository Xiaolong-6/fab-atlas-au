"""Audit persistence tests use exact bytes and mocked release I/O, never live writes."""
import gzip
import os
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import audit_store as s
from scripts.setup import PINNED


def release_pointer(raw, tag='audit-archive-2026'):
    m = s.snapshot_metadata(raw)
    return dict(m, storage={'kind':'release','tag':tag,'asset':s.asset_name(m)})


class AuditStore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = Path(os.environ.get("FAB_PINNED_AUDIT",str(PINNED if PINNED.exists() else s.AUDIT))).read_bytes()
        cls.pinned = s.validate_manifest(json.loads(s.MANIFEST.read_text()))

    def test_exact_published_snapshot_round_trip(self):
        self.assertEqual(s.check_payload(self.raw, self.pinned), self.raw)
        pointer = release_pointer(self.raw)
        compressed = gzip.compress(self.raw, mtime=0)
        self.assertEqual(s.decode_asset(compressed, pointer), self.raw)
        self.assertLess(len(compressed), len(self.raw) // 2)
        self.assertEqual(json.loads(self.raw)['runs'],json.loads(s.decode_asset(compressed,pointer))['runs'])

    def test_reject_corrupt_or_unexpected_bytes(self):
        m = release_pointer(self.raw)
        for raw in (self.raw+b' ', b'', b'X'+self.raw[1:]):
            with self.assertRaises(ValueError):
                s.check_payload(raw,m)
        with self.assertRaises((ValueError, EOFError, OSError)):
            s.decode_asset(gzip.compress(self.raw)[:-10],m)
        with self.assertRaises(ValueError):
            s.decode_asset(gzip.compress(self.raw+b'x'),m)
        with self.assertRaises(ValueError):
            s.validate_manifest(dict(m, storage={'kind':'release','tag':'../wrong','asset':s.asset_name(m)}))
        with self.assertRaises(ValueError):
            s.validate_manifest(dict(m, storage={'kind':'release','tag':'audit-archive-2026','asset':'wrong.gz'}))

    def test_restore_refuses_stale_or_corrupt_local_and_is_atomic(self):
        m=release_pointer(self.raw)
        with tempfile.TemporaryDirectory() as tmp:
            manifest,audit=Path(tmp)/'manifest.json',Path(tmp)/'audit.json'
            manifest.write_text(json.dumps(m))
            audit.write_bytes(b'local experiment')
            with patch.object(s,'load_payload',return_value=self.raw) as download:
                with self.assertRaises(ValueError):
                    s.restore(manifest,audit)
                download.assert_not_called()
                self.assertEqual(audit.read_bytes(),b'local experiment')
                s.restore(manifest,audit,replace=True)
                self.assertEqual(audit.read_bytes(),self.raw)
            audit.unlink()
            with patch.object(s,'fetch_asset',return_value=gzip.compress(b'invalid')):
                with self.assertRaises(ValueError):
                    s.restore(manifest,audit)
                self.assertFalse(audit.exists())
            with patch.object(s,'fetch_asset',return_value=gzip.compress(self.raw)) as download:
                s.restore(manifest,audit)
                self.assertEqual(audit.read_bytes(),self.raw)
                download.assert_called_once_with(m['storage']['tag'],m['storage']['asset'])

    def test_archive_unchanged_does_not_upload_or_rewrite_manifest(self):
        m=release_pointer(self.raw)
        with tempfile.TemporaryDirectory() as tmp:
            manifest,audit=Path(tmp)/'manifest.json',Path(tmp)/'audit.json'
            original=json.dumps(m)
            manifest.write_text(original)
            audit.write_bytes(self.raw)
            with patch.object(s,'load_payload',return_value=self.raw),patch.object(s,'publish_asset') as publish:
                self.assertEqual(s.archive(manifest,audit),m)
                publish.assert_not_called()
            self.assertEqual(manifest.read_text(),original)

    def test_archive_advances_only_after_old_and_new_are_verified(self):
        old=release_pointer(self.raw)
        new_raw=self.raw+b'\n'  # same evidence, different content digest
        new=release_pointer(new_raw)
        with tempfile.TemporaryDirectory() as tmp:
            manifest,audit=Path(tmp)/'manifest.json',Path(tmp)/'audit.json'
            original=json.dumps(old)
            manifest.write_text(original)
            audit.write_bytes(new_raw)
            with patch.object(s,'load_payload',side_effect=RuntimeError('archive unavailable')),patch.object(s,'publish_asset') as publish:
                with self.assertRaises(RuntimeError):
                    s.archive(manifest,audit)
                publish.assert_not_called()
            self.assertEqual(manifest.read_text(),original)
            with patch.object(s,'load_payload',return_value=self.raw),patch.object(s,'publish_asset',side_effect=RuntimeError('upload failed')):
                with self.assertRaises(RuntimeError):
                    s.archive(manifest,audit)
            self.assertEqual(manifest.read_text(),original)
            with patch.object(s,'load_payload',return_value=self.raw),patch.object(s,'publish_asset',return_value=new):
                self.assertEqual(s.archive(manifest,audit),new)
            self.assertEqual(json.loads(manifest.read_text()),new)
            self.assertEqual(audit.read_bytes(),new_raw)

    def test_publish_new_existing_and_immutable_archives(self):
        raw=self.raw
        m=s.snapshot_metadata(raw)
        name=s.asset_name(m)
        annual='audit-archive-'+m['monitorAt'][:4]
        for info,command,tag in [
            (None,'create',annual),
            ({'prerelease':True,'assets':[]},'upload',annual),
            ({'prerelease':True,'assets':[{'name':name}]},None,annual),
            ({'prerelease':True,'immutable':True,'assets':[]},'create',annual+'-'+m['sha256'][:16]),
        ]:
            with self.subTest(command=command,info=info):
                states=[info,None] if info and info.get('immutable') else [info]
                with patch.object(s,'release_info',side_effect=states),patch.object(s,'gh') as gh,patch.object(s,'fetch_asset',return_value=gzip.compress(raw)) as download:
                    pointer=s.publish_asset(raw,m)
                    self.assertEqual(pointer['storage']['tag'],tag)
                    download.assert_called_once_with(tag,name)
                    if command:
                        args=gh.call_args.args
                        self.assertEqual(args[:3],('release',command,tag))
                        self.assertNotIn('--clobber',args)
                        if command=='create':
                            self.assertIn('--prerelease',args)
                            self.assertIn('--latest=false',args)
                    else:
                        gh.assert_not_called()
        with patch.object(s,'release_info',return_value={'prerelease':True,'assets':[{'name':name}]}),patch.object(s,'fetch_asset',return_value=gzip.compress(b'wrong')):
            with self.assertRaises(ValueError):
                s.publish_asset(raw,m)


if __name__ == '__main__':
    unittest.main()
