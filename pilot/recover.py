"""Reconstruct missing passages, verifying all published page IDs and ranks."""
import json
from pathlib import Path
from .holdout import questions
from rag.index import build
from rag.retrieve import Search

if __name__ == '__main__':
    build()
    engine = Search()
    original = json.loads(Path('pilot/holdout-results.json').read_text())
    rows = []
    for q, saved in zip(questions(), original, strict=True):
        assert (q['ticker'], q['question']) == (saved['ticker'], saved['question'])
        found = engine.retrieve(q['question'], q['ticker'], 2024)
        assert [x['page'] for x in found] == saved['pages'], q['question']
        rows.append(dict(question=q['question'], ticker=q['ticker'],
                         evidence=[{k:x[k] for k in ('ticker','year','page','text')} for x in found]))
    Path('holdout-contexts.json').write_text(json.dumps(rows,ensure_ascii=False))
