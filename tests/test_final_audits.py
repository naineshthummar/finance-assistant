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
