"""Exact, two-sided McNemar tests on paired content-only outcomes."""
from math import comb


def compare(v4, baseline):
    wins = losses = 0
    for a, b in zip(v4, baseline, strict=True):
        if (a['ticker'], a['question']) != (b['ticker'], b['question']):
            raise ValueError('Unpaired questions')
        wins += a['content_correct'] and not b['content_correct']
        losses += b['content_correct'] and not a['content_correct']
    n = wins + losses
    tail = sum(comb(n, k) for k in range(min(wins, losses) + 1))
    return dict(wins=wins, losses=losses, p=min(1., 2 * tail / 2**n))
