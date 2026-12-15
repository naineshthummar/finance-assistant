import unittest
from collections import Counter

from pilot.newco import cases
from pilot.metrics import audit
from rag.generate import label


class NewIssuerTest(unittest.TestCase):
    def test_mix_and_answer_key(self):
        rows = cases()
        for ticker in {row["ticker"] for row in rows}:
            self.assertEqual(Counter(row["kind"] for row in rows if row["ticker"] == ticker),
                             dict(lookup=4, calculation=2, comparison=2, text=2, abstain=2))
        for row in rows:
            kind = row["kind"]
            with self.subTest(question=row["question"]):
                if kind == "abstain":
                    self.assertEqual((row["answer"], row["pages"]), ("INSUFFICIENT", "0"))
                    continue
                page = int(row["pages"].split(",")[0])
                self.assertGreater(page, 0)
                evidence = dict(ticker=row["ticker"], year=2024, page=page,
                                text=row["evidence"].replace(";", " "))
                body = row["answer"]
                if kind in ("calculation", "comparison"):
                    op = "RATIO" if kind == "calculation" else "SUB"
                    operands = row["evidence"].replace(",", "").replace(";", ",")
                    body = f"{op}({operands})"
                scored = audit(row, body + " " + label(evidence), [evidence])
                self.assertTrue(scored["correct"] and scored["page_hit"])
