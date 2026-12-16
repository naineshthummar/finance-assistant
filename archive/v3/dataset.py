"""Generate filing-grounded tasks. Values in the snapshot are USD millions."""
from collections import Counter
import json
import random
from decimal import Decimal as D
from pathlib import Path
from urllib.request import urlopen

SNAPSHOT = '1120818d814db01ff4d48604d16105f6556ecd25'
COUNTS = dict(lookup=2000, ratio=1500, summary=1500, risk=1000,
              compare=1000, table=1000, evidence=1000, abstain=1000)
SYSTEM = ('Answer from the supplied annual figures only. Cite rows as [1] or [2]. '
          'Money is in USD millions. If unsupported, say what is missing.')

def read_data():
    with urlopen(f'https://raw.githubusercontent.com/naineshthummar/finance-assistant/{SNAPSHOT}/companies.json',timeout=90) as f:
        records=json.load(f)
    unique={}
    for c in records:
        unique.setdefault(c['cik'],[c['cik'],c['ticker'],c['name'],
            [[v['end'],v['r'][0],v['n'][0],v['r'][1]] for v in c['years']]])
    return list(unique.values())

def example(kind,c,other,i,rng):
    pairs=[(a,b) for a,b in zip(c[3],c[3][1:]) if int(b[0][:4])-int(a[0][:4])==1]
    a,b=rng.choice(pairs)
    first,second=c,c
    if kind=='compare':
        first=other
        a=other[3][-1]
        b=c[3][-1]
    def row(co,v):
        return f"{co[1]} | {v[0]} | {v[1]} | {v[2]}"
    rows=[row(first,a),row(second,b)]
    sources=[[first[0],a[3]],[second[0],b[3]]]
    if rng.randrange(2):
        rows.reverse()
        sources.reverse()
    ix=rows.index(row(second,b))+1
    ref=f'[{ix}]'
    both='[1] [2]'
    r,n=D(str(b[1])),D(str(b[2]))
    old=D(str(a[1]))
    margin=n*100/r
    change=(r/old-1)*100
    metric=rng.randrange(2)
    what=['revenue','net income'][metric]
    who=c[1]
    date=b[0]
    if kind=='lookup':
        q=rng.choice([f'What was {who}’s {what} for {date}?',f'Find {what} for {who} at {date}.',f'{date} {who} {what}?'])
        ans=f'{who} reported {b[1+metric]} million USD in {what} {ref}.'
    elif kind=='ratio':
        if i%2:
            q=f'Calculate net margin for {who} in the period ending {date}.'
            ans=f'Net margin was {margin:.2f}% {ref}.'
        else:
            q=f'How much did {who} revenue change year over year?'
            ans=f'Revenue changed by {change:+.2f}% {both}.'
    elif kind=='summary':
        q=f'Summarize the latest {who} figures and revenue trend.'
        ans=f'{date}: revenue {b[1]} million USD, net income {b[2]} million USD. Revenue changed by {change:+.2f}% {both}.'
    elif kind=='risk':
        q='Check for a revenue decline or a net loss in the later year.'
        flags=[]
        if r<old:
            flags.append('revenue declined')
        if n<0:
            flags.append('net loss')
        ans=(' and '.join(flags).capitalize() if flags else 'Neither flag is present')+f' {both}.'
    elif kind=='compare':
        q=f'Compare {first[1]} and {who} net margins for the periods shown.'
        ans=f'{first[1]} ({a[0]}): {D(str(a[2]))*100/old:.2f}%. {who} ({date}): {margin:.2f}% {both}.'
    elif kind=='table':
        q=f'Which period had higher {what}?'
        ans=(a[0] if a[metric+1]>b[metric+1] else date if b[metric+1]>a[metric+1] else 'Equal')+f' {both}.'
    elif kind=='evidence':
        q=f'Which row supports the {who} figures for {rng.choice([date,a[0]])}?'
        ans=ref if date in q else f'[{3-ix}]'
    else:
        missing=rng.choice(['cash flow','debt','EPS','operating profit','dividends','headcount','capital expenditure','gross margin'])
        q=f'What was {who}’s {missing} for {date}?'
        ans=f'Insufficient evidence. The table omits {missing}.'
    table='Ticker | Period end | Revenue | Net income\n'+'\n'.join(f'[{j}] {s}' for j,s in enumerate(rows,1))
    return dict(task=kind,user=table+'\n'+q,answer=ans,sources=sources)

def build(records):
    rng=random.Random(920)
    pool=[c for c in records if all(v[1]>0 and abs(v[2])<=v[1] for v in c[3]) and any(int(b[0][:4])-int(a[0][:4])==1 for a,b in zip(c[3],c[3][1:]))]
    rng.shuffle(pool)
    result={}
    for split,companies,div in [('train',pool[400:],1),('validation',pool[:200],20),('test',pool[200:400],20)]:
        rows=[]
        seen=set()
        for kind,count in COUNTS.items():
            i=0
            for _ in range(count*10):
                if i==count//div:
                    break
                row=example(kind,*rng.sample(companies,2),i,rng)
                if row['user'] in seen:
                    continue
                seen.add(row['user'])
                rows.append(row)
                i+=1
            assert i==count//div
        rng.shuffle(rows)
        result[split]=rows
        print(split,len(rows),Counter(r['task'] for r in rows))
    groups=[{s[0] for r in rows for s in r['sources']} for rows in result.values()]
    assert all(not a&b for i,a in enumerate(groups) for b in groups[i+1:])
    return result

if __name__=='__main__':
    data=build(read_data())
    for name,rows in data.items():
        Path(name+'.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
