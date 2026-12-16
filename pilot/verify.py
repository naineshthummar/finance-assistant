import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

def cases():
    source=Path('pilot/questions.psv')
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    if digest!=Path('pilot/frozen.sha256').read_text().strip():
        raise ValueError('Question set changed')
    return list(csv.DictReader(source.read_text().splitlines(),delimiter='|'))

def verify():
    rows=cases()
    assert len({r['question'] for r in rows})==50
    assert Counter(r['ticker'] for r in rows)==dict.fromkeys('AAPL JPM WMT TSLA XOM'.split(),10)
    for r in rows:
        doc=json.loads(Path('corpus',r['ticker']+'.json').read_text())
        if r['kind']=='abstain':
            assert r['pages']=='0' and r['answer']=='INSUFFICIENT'
            continue
        tokens=r['evidence'].split(';')
        for p in r['pages'].split(','):
            text=' '.join(doc['pages'][int(p)-1].lower().split())
            assert all(t.lower() in text for t in tokens), (r['question'],p)
        if r['kind']=='text':
            continue
        values=[Decimal(v.replace(',','')) for v in tokens]
        answer=values[0]
        if r['kind']=='calculation':
            answer=round(answer*100/values[1],2)
        if r['kind']=='comparison':
            answer-=values[1]
        assert answer==Decimal(r['answer']),r['question']
    print('50 cases checked',Counter(r['kind'] for r in rows))
if __name__=='__main__':
    verify()
