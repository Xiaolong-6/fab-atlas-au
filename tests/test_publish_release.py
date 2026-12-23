"""Offline publication gates. No GitHub writes or network reads."""
import json
from pathlib import Path
from subprocess import CalledProcessError, CompletedProcess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import publish_release as release


class Publication(TestCase):
    snapshot = 'a' * 40

    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.notes = root / 'docs/RELEASE.md'
        self.notes.parent.mkdir()
        self.notes.write_text('# Fab Atlas Australia V3.0.10\n\nReady.\n')
        self.enterContext(patch.object(release, 'ROOT', root))
        self.enterContext(patch.object(release, 'META', {'version': '3.0.10'}))
        self.enterContext(patch.object(release.subprocess, 'check_output', return_value=self.snapshot+'\n'))
        self.info = self.enterContext(patch.object(release, 'release_info', return_value=None))
        self.gh = self.enterContext(patch.object(release, 'gh'))
        self.latest = 'v3.0.9'
        self.target = None
        self.created = []
        self.gh.side_effect = self.github

    def github(self, *args, **kwargs):
        if args[:2] == ('release', 'create'):
            self.created.append(args)
            self.target = args[args.index('--target')+1]
            return CompletedProcess(args, 0, b'created')
        self.assertEqual(args[0], 'api')
        if args[1].endswith('/releases/latest'):
            data = {'tag_name': self.latest}
        else:
            self.assertTrue(args[1].endswith('/git/ref/tags/v3.0.10'))
            if not self.target:
                return CompletedProcess(args, 1, b'', b'gh: Not Found (HTTP 404)')
            data = {'object': {'sha': self.target}}
        return CompletedProcess(args, 0, json.dumps(data).encode())

    def test_numeric_version_and_exact_target_once(self):
        release.publish(self.snapshot)
        self.latest = 'v3.0.10'
        release.publish(self.snapshot)
        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.target, self.snapshot)
        self.assertEqual(self.created[0][2], 'v3.0.10')
        self.assertIn('docs/RELEASE.md', self.created[0])

    def test_older_version_and_existing_release_are_skipped(self):
        self.latest = 'v3.1.0'
        release.publish(self.snapshot)
        self.latest = 'v3.0.9'
        self.info.return_value = {'tag_name': 'v3.0.10'}
        release.publish(self.snapshot)
        self.assertFalse(self.created)

    def test_existing_tag_and_failed_lookups_never_create(self):
        self.target = 'b' * 40
        with self.assertRaises(RuntimeError):
            release.publish(self.snapshot)
        self.gh.side_effect = CalledProcessError(1, 'gh')
        with self.assertRaises(CalledProcessError):
            release.publish(self.snapshot)
        self.gh.side_effect = [CompletedProcess([], 0, b'{"tag_name":"v3.0.9"}'),
                               CompletedProcess([], 1, b'', b'HTTP 403')]
        with self.assertRaises(RuntimeError):
            release.publish(self.snapshot)
        self.assertFalse(self.created)

    def test_stale_notes_snapshot_and_invalid_version_fail_closed(self):
        with self.assertRaises(ValueError):
            release.publish('b' * 40)
        for notes in ['', '# Fab Atlas Australia V3.0.9\nOld', '# Fab Atlas Australia V3.0.10\n']:
            self.notes.write_text(notes)
            with self.assertRaises(ValueError):
                release.publish(self.snapshot)
        for tag in ['audit-archive-2026', 'v3.0.04', 'v3.0.10-rc1']:
            with self.assertRaises(ValueError):
                release.version_number(tag)
        self.assertFalse(self.created)
