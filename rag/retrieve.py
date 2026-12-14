import re,json
from pathlib import Path
from functools import cached_property
from .index import EMBED,RERANK

def tokens(text):
    return re.findall(r'[a-z0-9]+',text.lower())

def fuse(lists):
    totals={}
    for ranking in lists:
        for rank,i in enumerate(ranking,1):
            totals[i]=totals.get(i,0)+1/(60+rank)
    return sorted(totals,key=totals.get,reverse=True),totals

def hint(q):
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

def distinct_pages(order,rows):
    seen=set()
    for i in order:
        key=rows[i]['ticker'],rows[i]['page']
        if key not in seen:
            seen.add(key)
            yield i

class Search:
    def __init__(self,root='index'):
        import faiss
        from rank_bm25 import BM25Okapi
        self.rows=json.loads(Path(root,'records.json').read_text())
        self.index=faiss.read_index(str(Path(root,'dense.faiss')))
        if self.index.ntotal!=len(self.rows):raise ValueError('Rebuild mismatched index')
        self.bm=BM25Okapi([tokens(r['section']+' '+r['text']) for r in self.rows])

    @cached_property
    def encoder(self):
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(EMBED)

    @cached_property
    def reranker(self):
        from sentence_transformers import CrossEncoder
        return CrossEncoder(RERANK,max_length=512)

    def retrieve(self,q,ticker=None,year=None,mode='rerank'):
        candidates={i for i,r in enumerate(self.rows) if (not ticker or r['ticker']==ticker)
                    and (not year or r['year']==year)}
        if not candidates:return []
        guide=hint(q)
        query=(q+' '+guide).strip()
        scores=self.bm.get_scores(tokens(query))
        lexical=sorted(candidates,key=lambda i:(-scores[i],i))[:60]
        rankings=[lexical]
        dense={}
        if mode!='bm25':
            vector=self.encoder.encode(['Represent this sentence for searching relevant passages: '+query],
                                       normalize_embeddings=True)
            values,ids=self.index.search(vector,len(self.rows))
            dense={int(i):float(v) for i,v in zip(ids[0],values[0]) if i in candidates}
            rankings.append(list(dense)[:60])
        ranked,rrf=fuse(rankings)
        shortlist=ranked[:40]
        # Reserve candidates for likely primary statements, even on weak lexical matches.
        primary=[]
        if guide.startswith('consolidated'):
            terms=guide.split(' or ')[0].replace('statement of ','')
            pattern='(?:income|operations|earnings)' if 'income' in terms else terms.split(' ',1)[1]
            primary=[i for i in sorted(candidates) if re.search(
                r'consolidated (?:statements? of )?'+pattern, self.rows[i]['text'][:150], re.I)]
            primary=sorted(primary,key=lambda i:-scores[i])[:8]
            shortlist=list(dict.fromkeys(primary+shortlist))[:40]
            for i in primary:rrf.setdefault(i,0.0)
        cross={}
        if mode=='rerank':
            pairs=[(query,self.rows[i]['section']+' '+self.rows[i]['text']) for i in shortlist]
            cross=dict(zip(shortlist,map(float,self.reranker.predict(pairs))))
            shortlist.sort(key=cross.get,reverse=True)
            if primary:
                best=max(primary,key=cross.get)
                shortlist.remove(best)
                shortlist.insert(0,best)
        shortlist=list(distinct_pages(shortlist,self.rows))
        return [dict(self.rows[i],bm25=float(scores[i]),cosine=dense.get(i),rrf=rrf[i],
                     cross=cross.get(i)) for i in shortlist[:5]]
