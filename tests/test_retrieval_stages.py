import unittest
from unittest.mock import Mock

from rag.retrieve import Search


class RetrievalStages(unittest.TestCase):
    def setUp(self):
        search = Search.__new__(Search)
        search.rows = [
            dict(ticker="A", year=2024, page=1, section="Notes", text="Sales"),
            dict(ticker="A", year=2024, page=1, section="Notes", text="Sales detail"),
            dict(ticker="A", year=2024, page=2, section="Main",
                 text="Consolidated statements of income"),
            dict(ticker="B", year=2024, page=3, section="Main", text="Sales"),
        ]
        search.bm = Mock()
        search.bm.get_scores.return_value = [10, 9, 1, 100]
        search.encoder = Mock()
        search.index = Mock()
        search.index.search.return_value = ([[1, .8, .7, .6]], [[3, 0, 1, 2]])
        search.reranker = Mock()
        search.reranker.predict.return_value = [.1, .8, .9]
        self.search = search

    def test_primary_reservation_and_deduplication(self):
        result = self.search.retrieve("sales", "A", 2024)
        self.assertEqual([r["page"] for r in result], [2, 1])
        self.assertEqual(result[1]["text"], "Sales detail")
        self.assertEqual(result[1]["cosine"], .7)

    def test_lexical_and_missing(self):
        result = self.search.retrieve("sales", "A", 2024, mode="bm25")
        self.assertEqual([r["page"] for r in result], [2, 1])
        self.assertEqual(self.search.retrieve("sales", "A", 2026), [])
        self.search.encoder.encode.assert_not_called()
        self.search.reranker.predict.assert_not_called()
