"""Read-only development-set inspection. Never update the checker or reference labels."""
import gzip
import json
from pathlib import Path
from .metrics import audit
from .verify import cases
from rag.generate import label


def failures():
    with gzip.open('pilot/contexts.json.gz','rt',encoding='utf-8') as f:
        rows=json.load(f)
    drafts=json.loads(Path('pilot/predictions.json').read_text())['rag_lora']
    for i,(case,row,raw) in enumerate(zip(cases(),rows,drafts,strict=True),1):
        assert case['question']==row['question']
        result=audit(case,raw,row['rerank'])
        if not result['invalid_format'] and not result['compliant']:
            yield dict(number=i,question=case['question'],raw=raw,reference=case['answer'],
                       accepted_pages=case['pages'],content_correct=result['content_correct'],
                       cited=[r['text'] for r in row['rerank'] if label(r) in raw])


if __name__=='__main__':
    print(json.dumps(list(failures()),indent=2,ensure_ascii=False))
