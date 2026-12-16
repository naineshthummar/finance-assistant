"""Regression checks for the archived browser audit and numeric protocol."""
import json
import unittest
from pathlib import Path

from live.audit_report import report
from pilot.confirmation.run import cases
from pilot.newco import cases as original


class ArchivedAudits(unittest.TestCase):
    def test_browser_results(self):
        for split, expected in {
            "newco": [(11, 1, 59), (10, 0, 60)],
            "holdout": [(0, 0, 25), (0, 0, 25)],
        }.items():
            for mode, counts in zip(("default", "qwen"), expected, strict=True):
                self.assertEqual(report(split, mode), counts)

    def test_same_deployment(self):
        hashes = {
            json.loads(Path(f"live/audit/{split}.json").read_text())["sha256"]
            for split in ("newco", "holdout")
        }
        self.assertEqual(len(hashes), 1)

    def test_disjoint_prompts(self):
        fresh = {r["question"] for r in cases()}
        self.assertEqual(len(fresh), 25)
        self.assertFalse(fresh.intersection(r["question"] for r in original()))


class UpdatedAudit(unittest.TestCase):
    def test_public_page_is_consistent(self):
        hashes = set()
        for split, size in (("holdout", 25), ("newco", 60), ("mixed", 20)):
            data = json.loads(Path(f"live/audit/v2/{split}.json").read_text())
            hashes.add(data["sha256"])
            self.assertEqual(len(data["rows"]), 2 * size)
            for mode in ("default", "qwen"):
                self.assertEqual([r[1] for r in data["rows"] if r[0] == mode], list(range(size)))
        self.assertEqual(len(hashes), 1)

    def test_frozen_mixed(self):
        import hashlib
        digest = hashlib.sha256(Path("pilot/mixed.psv").read_bytes()).hexdigest()
        self.assertEqual(digest, Path("pilot/mixed.sha256").read_text().split()[0])
        for mode in ("default", "qwen"):
            self.assertEqual(report("mixed", mode, "live/audit/v2"), (10, 5, 15))

    def test_grouped(self):
        from pilot.confirmation.grouped import grouped
        rows = [dict(ticker=str(i), question="one", cited=False) for i in range(5)]
        other = [dict(r, cited=True) for r in rows]
        result = grouped(rows, other, "cited")
        self.assertEqual(result["sign_flip"], 2 / 32)
        self.assertEqual(result["interval"], (100, 100))
