"""Publish short snippets, scores, model answers and source links."""
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from .verify import cases

NAMES={'rag_base':'Retrieved · zero-shot','rag_few':'Retrieved · few-shot','rag_lora':'Retrieved · LoRA','zero':'Supplied · zero-shot',
       'few':'Supplied · few-shot','lora':'Supplied · LoRA'}

def snippet(row,question):
    words={s.lower() for s in re.findall(r'[a-zA-Z]{5,}',question)}
    tokens=row['text'].split()
    start=max(range(0,len(tokens),6),key=lambda j:len(words & set(re.findall('[a-z]+',' '.join(tokens[j:j+24]).lower()))))
    return ('… ' if start else '')+' '.join(tokens[start:start+24])+(' …' if start+24<len(tokens) else '')

def build():
    root=Path('results')
    data=json.loads((root/'retrieved.json').read_text())
    assert len(data)==50
    scores={}
    for mode,name in [('bm25','BM25'),('hybrid','Hybrid'),('rerank','Hybrid + statement hints + reranker')]:
        ranks=[]
        for r in data:
            if r['pages']=='0':
                continue
            pages=r['pages'].split(',')
            ranks.append(next((i for i,x in enumerate(r[mode],1) if str(x['page']) in pages),0))
        scores[name]=dict(hits=sum(map(bool,ranks)),mrr=sum(1/x for x in ranks if x)/len(ranks))
    for item in scores.values():
        item['display_mrr']=str(Decimal(str(item['mrr'])).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP))
    reports={title:json.loads((root/(file+'.json')).read_text()) for file,title in NAMES.items() if (root/(file+'.json')).exists()}
    public=[]
    for i,(r,original) in enumerate(zip(data,cases(),strict=True)):
        assert r['question']==original['question']
        models={}
        raw={}
        for name,run in reports.items():
            saved=run['outputs'][i]
            assert saved['question']==r['question']
            models[name]=saved['answer']
            raw[name]=saved['raw']
        ref=r['answer'].replace(';',', ')+(' · p. '+r['pages'] if r['pages']!='0' else '')
        rows=[dict(x,text=snippet(x,r['question']),section='') for x in r['rerank']]
        public.append(dict(ticker=r['ticker'],question=r['question'],models=models,raw=raw,reference=ref,rows=rows))
    from .holdout import grade, questions
    report=grade(questions(),json.loads(Path('pilot/holdout-results.json').read_text()))
    report['display_mrr']=str(Decimal(str(report['mrr'])).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP))
    from .holdout_answers import inputs, score
    paired=score(inputs(),json.loads(Path('pilot/holdout-predictions.json').read_text()))
    report['generation']={name:{k:sum(r[k] for r in results)
                          for k in ('content_correct','app_correct','cited','refused')}
                          for name,results in paired.items()}
    report['items']=[dict(ticker=q['ticker'],question=q['question'],pages=q['pages'],
                     runs={name:{k:results[i][k] for k in ('raw','answer','content_correct','cited')}
                           for name,results in paired.items()})
                     for i,q in enumerate(questions())]
    payload=dict(holdout=report,cases=public,scores=scores,answers={k:v['metrics'] for k,v in reports.items()})
    Path('pilot/demo.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')))
    print(scores,payload['answers'])

if __name__=='__main__':
    build()
