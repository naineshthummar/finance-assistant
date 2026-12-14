"""Replay exported raw generations in the exact order of the frozen cases."""
from pathlib import Path
import json
from .evaluate import cases, summary
from .metrics import audit
from .demo import NAMES


def main():
    root = Path('results')
    data = json.loads((root / 'contexts.json').read_text())
    from .digest import fingerprint
    if fingerprint(data) != Path("pilot/evidence.sha256").read_text().strip():
        raise ValueError("Evidence differs from published run. Regenerate predictions for this index.")
    predictions = json.loads(Path('pilot/predictions.json').read_text())
    if set(predictions) != set(NAMES):
        raise ValueError('Expected all six runs')
    for name in NAMES:
        outputs = []
        for row, gold, draft in zip(data, cases(), predictions[name], strict=True):
            if not all(row[k] == v for k,v in gold.items()):
                raise ValueError('Evidence set mismatch')
            rows = row['rerank' if name.startswith('rag') else 'supplied']
            outputs.append(audit(gold, draft, rows))
        report = summary(outputs)
        print(name, report)
        (root / (name+'.json')).write_text(json.dumps(dict(metrics=report,outputs=outputs)))


if __name__ == '__main__':
    main()
