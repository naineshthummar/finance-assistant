import json
import unittest
from pathlib import Path
from train.v5.data import build, validate, usable
from rag.generate import checked


class V5Data(unittest.TestCase):
    def test_separation_and_targets(self):
        train, val = build(), build(True)
        config = json.loads(Path("train/v5/config.json").read_text())
        self.assertEqual(sum(map(usable, train)), config["examples"])
        self.assertEqual(len(val), 250)
        self.assertEqual({x["ticker"] for x in val}, {"PG"})
        excluded = set(json.loads(Path("rag/sources.json").read_text()))
        excluded.update(json.loads(Path("rag/newco.json").read_text()))
        self.assertFalse(excluded.intersection({x["ticker"] for x in train + val}))
        self.assertFalse(any(x["ticker"] == "PG" for x in train))
        for x in train + val:
            if x["target"] != "INSUFFICIENT":
                self.assertNotEqual(checked(x["target"], x["rows"]), "INSUFFICIENT")
            else:
                self.assertFalse(any(x["metric"].lower() in r["text"].splitlines()[-1].lower() for r in x["rows"]))

    def test_year_drift(self):
        sample = next(x for x in build() if x["years"] == ["2024"])
        self.assertFalse(validate(sample["question"].replace("2024", "2021"), sample))
