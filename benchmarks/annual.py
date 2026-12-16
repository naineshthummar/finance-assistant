"""Audit structured routing separately from saved v3 model predictions."""
from collections import Counter
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from financial import route


def close_percent(expected, actual):
    # Require identical wording, dates, currency amounts, signs and citations.
    pattern = r'(?<![\d.])([+-]?\d+(?:\.\d+)?)%'
    a, b = [re.findall(pattern, s) for s in (expected, actual)]
    return (re.sub(pattern, '%', expected) == re.sub(pattern, '%', actual)
            and len(a) == len(b) and all(
                (Decimal(x).is_signed() == Decimal(y).is_signed())
                and abs(Decimal(x)-Decimal(y)) <= Decimal('0.01')
                for x,y in zip(a,b)))


def audit(rows):
    results = Counter()
    saved = all('prediction' in r for r in rows)
    for row in rows:
        result = route(row['user'])
        expected = row['answer']
        if result is not None:
            results['routed'] += 1
            results['calculator_exact'] += result == expected
        if saved:
            output = result if result is not None else row['prediction']
            results['model_exact'] += row['prediction'].strip() == expected
            results['combined_exact'] += output.strip() == expected
            results['combined_with_tolerance'] += close_percent(expected, output.strip())
    return dict(total=len(rows), **results)


if __name__ == '__main__':
    path = Path(sys.argv[1])
    raw = path.read_text()
    rows = json.loads(raw) if path.suffix=='.json' else list(map(json.loads,raw.splitlines()))
    print(audit(rows))
