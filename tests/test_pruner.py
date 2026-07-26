import os
import tempfile
import time
import unittest
from pathlib import Path

from src.pruner import (
    AgeFormatError,
    Candidate,
    collect,
    parse_age,
    remove,
    select,
    summarize,
)


class ParseAgeTest(unittest.TestCase):
    def test_units(self):
        self.assertEqual(parse_age("90s"), 90)
        self.assertEqual(parse_age("5m"), 300)
        self.assertEqual(parse_age("2h"), 7200)
        self.assertEqual(parse_age("30d"), 2592000)
        self.assertEqual(parse_age("1w"), 604800)

    def test_rejects_unknown_unit(self):
        with self.assertRaises(AgeFormatError):
            parse_age("30y")

    def test_rejects_plain_number(self):
        with self.assertRaises(AgeFormatError):
            parse_age("30")


def _touch(directory, name, age_days, size=10):
    path = Path(directory) / name
    path.write_bytes(b"x" * size)
    stamp = time.time() - age_days * 86400
    os.utime(path, (stamp, stamp))
    return path


class SelectTest(unittest.TestCase):
    def test_keeps_newest_even_when_old(self):
        now = 1_000_000.0
        items = [
            Candidate(Path("a.tar"), 1, now - 100 * 86400),
            Candidate(Path("b.tar"), 1, now - 50 * 86400),
            Candidate(Path("c.tar"), 1, now - 40 * 86400),
        ]
        stale, kept = select(items, keep=1, max_age=30 * 86400, now=now)
        self.assertEqual([item.path.name for item in kept], ["a.tar"])
        self.assertEqual([item.path.name for item in stale], ["b.tar", "c.tar"])

    def test_recent_files_survive(self):
        now = 1_000_000.0
        items = [Candidate(Path("new.tar"), 1, now - 86400)]
        stale, kept = select(items, keep=0, max_age=30 * 86400, now=now)
        self.assertEqual(stale, [])
        self.assertEqual(len(kept), 0)

    def test_negative_keep_rejected(self):
        with self.assertRaises(ValueError):
            select([], keep=-1, max_age=0, now=0.0)


class CollectRemoveTest(unittest.TestCase):
    def test_collect_orders_newest_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            _touch(tmp, "old.tar", 20)
            _touch(tmp, "fresh.tar.gz", 1)
            (Path(tmp) / "notes.txt").write_text("skip me")
            names = [item.path.name for item in collect(tmp)]
            self.assertEqual(names, ["fresh.tar.gz", "old.tar"])

    def test_remove_dry_run_keeps_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _touch(tmp, "old.tar", 20)
            items = collect(tmp)
            removed = remove(items, dry_run=True)
            self.assertEqual(len(removed), 1)
            self.assertTrue(path.exists())
            remove(items)
            self.assertFalse(path.exists())

    def test_summarize_counts_bytes(self):
        items = [Candidate(Path("a.tar"), 5, 0.0)]
        payload = summarize(items, [], dry_run=True)
        self.assertEqual(payload["reclaimed_bytes"], 5)
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["delete"][0]["path"], "a.tar")
