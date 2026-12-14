"""One fixed retrieval pass. Grade only after collecting all page rankings."""
import csv
import hashlib
import json
from pathlib import Path
from collections import Counter


def questions():
    source = Path('pilot/holdout.psv')
    assert hashlib.sha256(source.read_bytes()).hexdigest() == Path('pilot/holdout.sha256').read_text().strip()
    rows = list(csv.DictReader(source.read_text().splitlines(), delimiter='|'))
    assert Counter(row['ticker'] for row in rows) == dict.fromkeys('AAPL JPM TSLA XOM WMT'.split(), 5)
    assert len({r['question'] for r in rows}) == 25
    return rows


def validate(rows):
    for row in rows:
        doc = json.loads(Path('corpus',row['ticker']+'.json').read_text())
        for page in row['pages'].split(','):
            text = ' '.join(doc['pages'][int(page)-1].lower().split())
            assert all(a.lower() in text for a in row['anchors'].split(';')), row


def grade(rows, outputs):
    ranks = []
    for row, output in zip(rows, outputs, strict=True):
        assert output['question'] == row['question'] and output['ticker']==row['ticker']
        assert len(set(output['pages'])) == len(output['pages']) == 5
        gold = set(map(int,row['pages'].split(',')))
        ranks.append(next((i for i,p in enumerate(output['pages'],1) if p in gold),0))
    return dict(hits=sum(map(bool,ranks)), n=len(ranks), mrr=sum(1/r for r in ranks if r)/len(ranks), ranks=ranks)


if __name__ == '__main__':
    from rag.index import build
    from rag.retrieve import Search
    rows = questions()
    validate(rows)
    build()
    engine = Search()
    outputs = []
    for row in rows:
        found = engine.retrieve(row['question'], row['ticker'], 2024)
        outputs.append(dict(question=row['question'],ticker=row['ticker'],pages=[r['page'] for r in found]))
    Path('pilot/holdout-results.json').write_text(json.dumps(outputs,indent=2))
    print(grade(rows,outputs))
