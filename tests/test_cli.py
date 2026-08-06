import io
import json
import os
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.cli import main


def _archive(directory, name, age_days):
    path = Path(directory) / name
    path.write_bytes(b"payload")
    stamp = time.time() - age_days * 86400
    os.utime(path, (stamp, stamp))
    return path


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.old = _archive(self.root, "build-2023.tar.gz", 90)
        self.recent = _archive(self.root, "build-2024.tar.gz", 2)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_leaves_tree_untouched(self):
        code = main([self.root, "--older-than", "30d", "--keep", "1", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertTrue(self.old.exists())
        self.assertTrue(self.recent.exists())

    def test_real_run_deletes_stale_archive(self):
        code = main([self.root, "--older-than", "30d", "--keep", "1"])
        self.assertEqual(code, 0)
        self.assertFalse(self.old.exists())
        self.assertTrue(self.recent.exists())

    def test_json_report_lists_deletions(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(
                [self.root, "--older-than", "30d", "--keep", "1", "--dry-run", "--json"]
            )
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertTrue(payload["dry_run"])
        self.assertEqual(len(payload["delete"]), 1)
        self.assertEqual(len(payload["keep"]), 1)

    def test_bad_age_returns_two(self):
        self.assertEqual(main([self.root, "--older-than", "30y"]), 2)

    def test_negative_keep_returns_two(self):
        self.assertEqual(main([self.root, "--keep=-2"]), 2)
