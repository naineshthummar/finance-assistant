from pathlib import Path
import json
from .verify import cases,verify
from rag.retrieve import Search
from rag.index import build

if __name__=='__main__':
    verify()
    build()
    engine=Search()
    data=cases()
    Path('results').mkdir(exist_ok=True)
    for mode in ('bm25','hybrid','rerank'):
        ranks=[]
        for r in data:
            rows=engine.retrieve(r['question'],r['ticker'],2024,mode)
            valid=list(map(int,r['pages'].split(',')))
            if valid!=[0]:
                ranks.append(next((i for i,v in enumerate(rows,1) if v['page'] in valid),0))
            r[mode]=rows
        print('RETRIEVAL',mode,sum(bool(x) for x in ranks),len(ranks),sum(1/x for x in ranks if x)/len(ranks),flush=True)
    Path('results/retrieved.json').write_text(json.dumps(data))
