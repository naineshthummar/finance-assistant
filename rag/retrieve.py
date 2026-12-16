"""Rank filing excerpts and return at most one passage per PDF page."""
import json
import re
from collections.abc import Iterator
from typing import Any
from pathlib import Path
from functools import cached_property
from .index import EMBED, RERANK

Row = dict[str, Any]

def tokens(text: str) -> list[str]:
    return re.findall(r'[a-z0-9]+',text.lower())

def fuse(lists: list[list[int]]) -> tuple[list[int], dict[int, float]]:
    totals: dict[int, float] = {}
    for ranking in lists:
        for rank,i in enumerate(ranking,1):
            totals[i]=totals.get(i,0)+1/(60+rank)
    return sorted(totals, key=totals.__getitem__, reverse=True), totals

def hint(q: str) -> str:
    q=q.lower()
    if re.search(r'cash and|balance sheet|short.term investment|property and equipment|assets|liabilities',q):
        return 'consolidated balance sheet'
    if re.search(r'cash flow|operating activities',q):
        return 'consolidated statement of cash flows'
    if re.search(r'income|sales|revenues?|earnings|profit|interest|credits|fees|margin|provision|tax expense',q):
        return 'consolidated statement of income or operations'
    if re.search(r'segments?|reorganization|businesses',q):
        return 'business segments'
    return ''

def distinct_pages(order: list[int], rows: list[Row]) -> Iterator[int]:
    seen=set()
    for i in order:
        key=rows[i]['ticker'],rows[i]['page']
        if key not in seen:
            seen.add(key)
            yield i

class Search:
    def __init__(self, root: str = 'index') -> None:
        import faiss
        from rank_bm25 import BM25Okapi
        self.rows: list[Row] = json.loads(Path(root,'records.json').read_text())
        self.index=faiss.read_index(str(Path(root,'dense.faiss')))
        if self.index.ntotal != len(self.rows):
            raise ValueError('Rebuild mismatched index')
        self.bm=BM25Okapi([tokens(r['section']+' '+r['text']) for r in self.rows])

    @cached_property
    def encoder(self) -> Any:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(EMBED)

    @cached_property
    def reranker(self) -> Any:
        from sentence_transformers import CrossEncoder
        return CrossEncoder(RERANK,max_length=512)

    def _dense(self, query: str, candidates: set[int]) -> dict[int, float]:
        prefix = "Represent this sentence for searching relevant passages: "
        vector = self.encoder.encode([prefix + query], normalize_embeddings=True)
        values, ids = self.index.search(vector, len(self.rows))
        return {int(i): float(v) for i, v in zip(ids[0], values[0]) if i in candidates}

    def _primary(self, guide: str, candidates: set[int], scores: Any) -> list[int]:
        """Reserve up to eight likely primary statement passages."""
        if not guide.startswith("consolidated"):
            return []
        terms = guide.split(" or ")[0].replace("statement of ", "")
        pattern = "(?:income|operations|earnings)" if "income" in terms else terms.split(" ", 1)[1]
        title = re.compile(r"consolidated (?:statements? of )?" + pattern, re.I)
        matches = [i for i in sorted(candidates) if title.search(self.rows[i]["text"][:150])]
        return sorted(matches, key=lambda i: -scores[i])[:8]

    def _rerank(self, query: str, shortlist: list[int], primary: list[int]) -> dict[int, float]:
        """Reorder in place, retaining the best primary statement at the front."""
        pairs = [(query, self.rows[i]["section"] + " " + self.rows[i]["text"]) for i in shortlist]
        cross = dict(zip(shortlist, map(float, self.reranker.predict(pairs))))
        shortlist.sort(key=cross.__getitem__, reverse=True)
        if primary:
            best = max(primary, key=cross.__getitem__)
            shortlist.remove(best)
            shortlist.insert(0, best)
        return cross

    def retrieve(
        self, q: str, ticker: str | None = None, year: int | None = None, mode: str = "rerank"
    ) -> list[Row]:
        candidates = {
            i for i, row in enumerate(self.rows)
            if (not ticker or row["ticker"] == ticker) and (not year or row["year"] == year)
        }
        if not candidates:
            return []
        guide = hint(q)
        query = (q + " " + guide).strip()
        scores = self.bm.get_scores(tokens(query))
        rankings = [sorted(candidates, key=lambda i: (-scores[i], i))[:60]]
        dense = {}
        if mode != "bm25":
            dense = self._dense(query, candidates)
            rankings.append(list(dense)[:60])
        ranked, rrf = fuse(rankings)
        primary = self._primary(guide, candidates, scores)
        shortlist = list(dict.fromkeys(primary + ranked[:40]))[:40]
        cross = self._rerank(query, shortlist, primary) if mode == "rerank" else {}
        pages = list(distinct_pages(shortlist, self.rows))[:5]
        return [
            dict(self.rows[i], bm25=float(scores[i]), cosine=dense.get(i),
                 rrf=rrf.get(i, 0.0), cross=cross.get(i))
            for i in pages
        ]
