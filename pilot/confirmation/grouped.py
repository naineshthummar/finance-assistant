"""Enumerate the complete five-company paired bootstrap and sign-flip distributions."""
from collections import defaultdict
from itertools import product


def grouped(left: list[dict], right: list[dict], metric: str) -> dict:
    by_company = defaultdict(list)
    for a, b in zip(left, right, strict=True):
        assert (a["ticker"], a["question"]) == (b["ticker"], b["question"])
        by_company[a["ticker"]].append(int(b[metric]) - int(a[metric]))
    assert len(by_company) == 5 and len({len(v) for v in by_company.values()}) == 1
    deltas = [sum(v) for v in by_company.values()]
    n = len(left)
    # Equal-sized clusters. Resample paired differences, never separate systems.
    dist = sorted(sum(draw) for draw in product(deltas, repeat=5))
    observed = sum(deltas)
    tail = sum(abs(x - observed) >= abs(observed) for x in dist)
    flips = [sum(a*b for a, b in zip(sign, deltas, strict=True))
             for sign in product((-1, 1), repeat=5)]
    return dict(gains=dict(zip(by_company, deltas, strict=True)),
                points=100*observed/n, interval=(100*dist[78]/n, 100*dist[-79]/n),
                centered_bootstrap=tail/len(dist),
                sign_flip=sum(abs(v) >= abs(observed) for v in flips)/len(flips))
