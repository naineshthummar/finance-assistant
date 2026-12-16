"""Follow-up analysis on already scored questions. No gold labels in model inputs."""
import csv
import json
import re
import sys
import gzip
from pathlib import Path
from .newco import cases, P, OUT
from .holdout_answers import BASE, inputs, correct, questions
from .evaluate import score
from rag.generate import checked, label
from rag.tables import candidates, extract, execute, select

ROOT = P / "table-results"
def prepare():
    tables = {}
    for folder in ("newdocs", "corpus"):
        for path in sorted(Path(folder).glob("*.json")):
            doc = json.loads(path.read_text())
            tables[doc["ticker"]] = extract(doc)
    ROOT.mkdir(exist_ok=True)
    (ROOT / "rows.json.gz").write_bytes(gzip.compress(json.dumps(tables).encode(), mtime=0))


def tasks():
    tables = json.loads(gzip.decompress((ROOT / "rows.json.gz").read_bytes()))
    for r in cases() + questions():
        q = r["question"]
        yield q, candidates(q, tables[r["ticker"]])


def generate():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    tok = AutoTokenizer.from_pretrained(BASE)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModelForCausalLM.from_pretrained(
        BASE, dtype=torch.float16 if device == "cuda" else torch.float32).to(device).eval()
    plans = []
    for q, rows in tasks():
        plan = select(q, rows, model, tok)
        plans.append(plan)
        (ROOT / "plans.json").write_text(json.dumps(plans, indent=2))
        print(len(plans), flush=True)


def replay(filename="plans.json"):
    new = cases()
    hold = questions()
    keys = list(csv.DictReader((P / "holdout-key.psv").read_text().splitlines(), delimiter="|"))
    raw = json.loads((OUT / "answers.json").read_text()) + json.loads((P / "holdout-predictions.json").read_text())["v4"]
    with gzip.open(OUT / "contexts.json.gz") as stream:
        contexts = json.load(stream) + [x["evidence"] for x in inputs()]
    plans = json.loads((ROOT / filename).read_text())
    results = []
    for i, ((q, rows), plan, draft, ctx, r) in enumerate(zip(tasks(), plans, raw, contexts, new + hold, strict=True)):
        base = checked(draft, ctx)
        answer = execute(plan, rows, q)
        fallback = answer == "INSUFFICIENT"
        if fallback:
            answer = base
        def grade(text, i=i, r=r):
            if i < len(new):
                ok, match = score(r, text)
                return ok, bool(ok and match)
            ok = correct(text, keys[i-len(new)])
            gold = {label(dict(ticker=r["ticker"], year=2024, page=p)) for p in r["pages"].split(",")}
            refs = set(re.findall(r'\[[^\]]+\]', text))
            return ok, ok and bool(refs) and refs <= gold
        results.append((*grade(base), *grade(answer), not fallback))
    for group in (results[:len(new)], results[len(new):]):
        print(len(group), [sum(col) for col in zip(*group)])


if __name__ == "__main__":
    {"prepare": prepare, "generate": generate, "replay": replay, "large": lambda: replay("large.json")}[sys.argv[1]]()
