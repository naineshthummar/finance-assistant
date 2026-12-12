"""Run from the root with python -m benchmarks.selector [--hybrid] [--live]."""
import argparse
import json
from pathlib import Path
from app import retrieve, terms


def evaluate(cases, hybrid=False, live=False):
    results = {}
    for case in cases:
        query, pages, gold = case['q'], case['choices'], case['expected']
        rows = retrieve(query, pages, hybrid)
        first = rows[0] if rows else None
        metric = {'revenue'} if 'revenue' in terms(query) else {'net', 'income'}
        picks = {'top1': first['page'] if first else 0,
                 'top1_metric_guard': first['page'] if first and metric <= set(terms(first['text'])) else 0,
                 'saved_hybrid_qwen': case['predicted']}
        if live:
            from app import select_evidence
            selected = select_evidence(query, rows) if rows else []
            picks['live_qwen'] = selected[0]['page'] if selected else 0
        for method, pick in picks.items():
            score = results.setdefault(method, dict(correct=0, supported_correct=0, false_selections=0))
            score['correct'] += int(pick == gold)
            score['supported_correct'] += int(pick == gold and gold != 0)
            score['false_selections'] += int(gold == 0 and pick != 0)
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--hybrid', action='store_true')
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    cases = json.loads(Path(__file__).with_suffix('.json').read_text())
    assert len(cases) == 100 and sum(x['expected']==0 for x in cases)==20
    print('SELECTOR_RESULTS', json.dumps(evaluate(cases, args.hybrid, args.live)))
