import gzip
import json
import unittest
from rag.tables import extract, execute


class Tables(unittest.TestCase):
    def test_header_order(self):
        for years in ("2024 2023", "2023 2024"):
            text = "Consolidated Balance Sheets\n(in millions) " + years
            text += "\nReceivables $ 1,200 (4)" * 5
            rows = extract(dict(ticker="ABC", year=2024, pages=[text]))
            self.assertEqual(list(rows[0]["values"].items()), list(zip(years.split(), ["1200", "-4"])))

    def test_execution(self):
        row = dict(ticker="ABC", year=2024, page=5, unit="million", values={"2024":"1250","2023":"1000"})
        rows = [row, dict(row, unit="thousand", values={"2024":"250000"})]
        self.assertEqual(execute("SUB 1 2024 2 2024", rows, "in billions"), "1 [ABC FY2024, p.5]")
        self.assertEqual(execute("RATIO 2 2024 1 2024", rows, ""), "20.00% [ABC FY2024, p.5]")
        for plan in ("GET 0 2024", "GET 1 2021", "GET 3 2024", "SUB 1 2024", "eval()"):
            self.assertEqual(execute(plan, rows, ""), "INSUFFICIENT")

    def test_snapshot(self):
        with gzip.open("pilot/table-results/rows.json.gz", "rt") as f:
            tables = json.load(f)
        self.assertEqual(len(tables), 10)
        for rows in tables.values():
            self.assertEqual({r["statement"] for r in rows}, {"balance", "cash", "income"})
