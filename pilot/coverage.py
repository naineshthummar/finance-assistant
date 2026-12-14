"""Diagnostic only. Check annotated strings within individual retrieved passages."""
import json
from pathlib import Path
from .verify import cases


def matches(case, row):
    text = ' '.join(row['text'].lower().split())
    return str(row['page']) in case['pages'].split(',') and all(
        ' '.join(token.lower().split()) in text for token in case['evidence'].split(';'))


def coverage(data):
    summary = {}
    for key in ('bm25', 'hybrid', 'rerank'):
        hit = 0
        for row, case in zip(data, cases(), strict=True):
            assert row['question'] == case['question']
            if case['pages'] != '0' and any(matches(case, r) for r in row[key]):
                hit += 1
        summary[key] = hit
    return summary


if __name__ == '__main__':
    print(coverage(json.loads(Path('results/retrieved.json').read_text())))
