import csv
import unittest
from pathlib import Path

from review.score import sample, score


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.rows = sample()
        for row in self.rows:
            row["answerable"] = "no" if row["answer"] == "INSUFFICIENT" else "yes"

    def test_blind_sheet(self):
        with Path("review/questions.csv").open() as file:
            sheet = list(csv.DictReader(file))
        self.assertEqual(len(sheet), 30)
        for public, ref in zip(sheet, self.rows, strict=True):
            for field in ("id", "ticker", "question", "filing"):
                self.assertEqual(public[field], ref[field])
            for field in ("answer", "pages", "answerable"):
                self.assertEqual(public[field], "")
        with self.assertRaises(ValueError):
            score(sheet)

    def test_synthetic_disagreement(self):
        row = next(r for r in self.rows if r["answerable"] == "yes")
        row.update(answerable="no", pages="0", answer="INSUFFICIENT")
        report = score(self.rows[::-1])
        self.assertEqual(report["answerability_matches"], 29)
        self.assertEqual(report["both_answerable"], 24)
        self.assertEqual(report["shared_page_count"], 24)

    def test_invalid_submission(self):
        with self.assertRaises(ValueError):
            score(self.rows[:-1] + [self.rows[0]])
        self.rows[0]["question"] = "changed"
        with self.assertRaises(ValueError):
            score(self.rows)
