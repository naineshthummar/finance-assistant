"""Replay exported raw generations in the exact order of the frozen cases."""
from pathlib import Path
import argparse
import gzip
import json
from .paired_stats import compare
from .evaluate import cases, summary
from .metrics import audit
from .demo import NAMES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--contexts', type=Path, default=Path('pilot/contexts.json.gz'))
    parser.add_argument('--output', type=Path, default=Path('results/replay'))
    args = parser.parse_args()
    root = args.output
    root.mkdir(exist_ok=True, parents=True)
    opener = gzip.open if args.contexts.suffix == '.gz' else open
    with opener(args.contexts, 'rt', encoding='utf-8') as f:
        data = json.load(f)
    from .digest import fingerprint
    if fingerprint(data) != Path("pilot/evidence.sha256").read_text().strip():
        raise ValueError("Evidence differs from published run. Regenerate predictions for this index.")
    predictions = json.loads(Path('pilot/predictions.json').read_text())
    if set(predictions) != set(NAMES):
        raise ValueError('Expected all six runs')
    paired = {}
    for name in NAMES:
        outputs = []
        for row, gold, draft in zip(data, cases(), predictions[name], strict=True):
            if not all(row[k] == v for k,v in gold.items()):
                raise ValueError('Evidence set mismatch')
            rows = row['rerank' if name.startswith('rag') else 'supplied']
            outputs.append(audit(gold, draft, rows))
        paired[name] = outputs
        report = summary(outputs)
        print(name, report)
        (root / (name+'.json')).write_text(json.dumps(dict(metrics=report,outputs=outputs)))


    for name in ('rag_base', 'rag_few'):
        print('V4 vs', name, compare(paired['rag_lora'], paired[name]))


if __name__ == '__main__':
    main()
