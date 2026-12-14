"""Fingerprint all ordered prompt evidence without copying the filing corpus."""
from hashlib import sha256
import json
from pathlib import Path


def fingerprint(rows):
    ordered = [[row['question'], [
        [[r['ticker'], r['year'], r['page'], r['text']] for r in row[group]]
        for group in ('supplied', 'rerank')]] for row in rows]
    return sha256(json.dumps(ordered, ensure_ascii=False).encode()).hexdigest()


if __name__ == '__main__':
    import gzip
    with gzip.open('pilot/contexts.json.gz', 'rt', encoding='utf-8') as f:
        print(fingerprint(json.load(f)))
