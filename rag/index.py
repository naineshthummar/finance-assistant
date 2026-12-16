"""Build a local CPU index from evaluation filings only."""
import json
from pathlib import Path

EMBED='BAAI/bge-small-en-v1.5'
RERANK='BAAI/bge-reranker-base'

def build():
    from .ingest import EVAL,chunks
    import faiss
    from sentence_transformers import SentenceTransformer
    dest=Path('index')
    dest.mkdir(exist_ok=True)
    records=[]
    for symbol in EVAL:
        source=Path('corpus',symbol.split('_')[1]+'.json')
        doc=json.loads(source.read_text())
        records.extend(chunks(doc))
    model=SentenceTransformer(EMBED)
    vectors=model.encode([r['ticker']+' '+r['section']+' '+r['text'] for r in records],
                         normalize_embeddings=True,show_progress_bar=False)
    index=faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index,str(dest/'dense.faiss'))
    (dest/'records.json').write_text(json.dumps(records))
    print(len(records),'indexed')

if __name__=='__main__':
    build()
