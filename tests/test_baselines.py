import re
import unittest

from pilot.baselines import datasets, grammar
from rag.generate import label, checked


class BaselineTests(unittest.TestCase):
    def test_evidence(self):
        dev, hold = datasets()
        self.assertEqual((len(dev), len(hold)), (50, 25))
        for _, rows in dev + hold:
            regex = re.compile(grammar(rows))
            self.assertTrue(regex.fullmatch("INSUFFICIENT"))
            for row in rows:
                for text in ("SUB(-1, 2)", "RATIO(7.5,2)", "New York", "$6.08"):
                    self.assertTrue(regex.fullmatch(text + " " + label(row)))
            self.assertFalse(regex.fullmatch("1 [OTHER FY2024, p.1]"))
            self.assertFalse(regex.fullmatch("SUB(5) " + label(rows[0])))

    def test_syntax_does_not_bypass_checker(self):
        rows = [dict(ticker="ABC", year=2024, page=2, text="Revenue 10")]
        answer = "SUB(10,9) " + label(rows[0])
        self.assertTrue(re.fullmatch(grammar(rows), answer))
        self.assertEqual(checked(answer, rows), "INSUFFICIENT")
