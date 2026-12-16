"""Reproduce the original and new paired comparisons without inference."""
import gzip
import json
from pilot.confirmation.run import ROOT, cases, tasks
from pilot.evaluate import score
from pilot import newco
from pilot.paired_stats import compare
from pilot.confirmation.grouped import grouped
from rag.generate import checked
from rag.tables import execute


def paired(rows, prompts, base, plans):
    left, right = [], []
    for row, (question, cells), old, plan in zip(rows, prompts, base, plans, strict=True):
        assert row["question"] == question
        if row["kind"] == "abstain":
            continue
        answer = execute(plan, cells, question)
        if answer == "INSUFFICIENT":
            answer = old
        for dest, text in ((left, old), (right, answer)):
            ok, page = score(row, text)
            dest.append(dict(ticker=row["ticker"], question=question,
                             correct=ok, cited=bool(ok and page)))
    for metric in ("correct", "cited"):
        print(metric, len(left), [sum(r[metric] for r in side) for side in (left, right)],
              compare(right, left, metric))
        print("Issuer sensitivity", grouped(left, right, metric))


def original():
    from pilot.table_eval import tasks as archived
    with gzip.open(newco.OUT / "contexts.json.gz") as f:
        contexts = json.load(f)
    drafts = json.loads((newco.OUT / "answers.json").read_text())
    base = [checked(s, ctx) for s, ctx in zip(drafts, contexts, strict=True)]
    plans = json.loads((newco.P / "table-results/large.json").read_text())
    n = len(base)
    paired(newco.cases(), list(archived())[:n], base, plans[:n])


if __name__ == "__main__":
    original()
    if (ROOT / "large.json").exists() and (ROOT / "v4.json").exists():
        paired(cases(), tasks(), json.loads((ROOT / "v4.json").read_text()),
               json.loads((ROOT / "large.json").read_text()))
