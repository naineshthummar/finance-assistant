"""Create weakly supervised cited answers from separate training and validation reports."""
from pathlib import Path
import json
import re
import random
import sys
from rag.generate import label,prompt
from rag.ingest import EVAL

def candidates(t,folder):
    doc=json.loads((folder/(t+'.json')).read_text())
    for i,page in enumerate(doc['pages'],1):
        for line in page.splitlines():
            text=' '.join(line.split())
            if not 25<=len(text)<=235:
                continue
            row=dict(ticker=t,year=2024,page=i,text=text)
            m=re.fullmatch(r'([A-Za-z][A-Za-z ,&/\-]{4,60}?)\s+\$?\s*([\d,]+)\s+\$?\s*([\d,]+)(?:\s.*)?',text)
            if m:
                name,a,b=m.groups()
                if not all(re.fullmatch(r'\d{1,3}(?:,\d{3})*',n) for n in (a,b)):
                    continue
                if name.lower().strip() in ('total','page','item') or a==b:
                    continue
                yield row,name,a.replace(',',''),b.replace(',','')
            elif len(text)>62 and re.fullmatch(r'[A-Z][a-zA-Z ,&’\-]+[.]',text) and len(text.split())>11:
                yield row,text[:text.rfind(' ',0,len(text)//2)],None,None

def create(symbols,folder,count):
    rng=random.Random(407)
    pool=list({r['text']:(r,name,a,b) for t in symbols for r,name,a,b in candidates(t,folder)}.values())
    rng.shuffle(pool)
    print('candidate rows',len(pool))
    out=[]
    seen=set()
    for r,name,a,b in pool:
        if len(out)==count:
            break
        other=[x[0] for x in rng.sample(pool, min(70,len(pool))) if x[0]['ticker']==r['ticker'] and name.lower() not in x[0]['text'].lower() and x[0]['page']!=r['page']]
        if len(other)<2:
            continue
        citation=label(r)
        if a:
            choices=[(f'What is the first reported amount in the {name} row?',a),
                     (f'For {name}, subtract the second figure from the first.',f'SUB({a},{b})')]
            if int(b)>0:
                choices.append((f'Express the first {name} value as a percentage of the second.',f'RATIO({a},{b})'))
        else:
            choices=[(f'Complete the filing statement beginning “{name}” using the missing words.',r['text'][len(name):].strip())]
        rng.shuffle(choices)
        for q,ans in choices:
            if (r['ticker'],q) in seen or len(out)==count:
                continue
            seen.add((r['ticker'],q))
            missing=len(out)%5==4
            rows=[other[0],other[1] if missing else r]
            rng.shuffle(rows)
            out.append(dict(input=prompt(q,rows),output='INSUFFICIENT' if missing else ans+' '+citation))
    if len(out)!=count:
        raise ValueError(f'Only {len(out)} examples available')
    rng.shuffle(out)
    return out

if __name__=='__main__':
    folder=Path(sys.argv[1] if len(sys.argv)>1 else 'corpus')
    train='NVDA KO CAT AMZN JNJ DIS META'.split()
    val=['PG']
    assert not set(train)&set(val) and not set(train+val)&{s.split('_')[1] for s in EVAL}
    for key,symbols,n in [('train',train,2500),('validation',val,250)]:
        rows=create(symbols,folder,n)
        Path(key+'.json').write_text(json.dumps(rows,ensure_ascii=False))
        print(key,len(rows),sum('INSUFFICIENT'==r['output'] for r in rows))
