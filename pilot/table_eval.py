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
from rag.tables import candidates, extract, execute

ROOT = P / "table-results"
RULES = """Choose cells in the supplied company's financial statements. Return one line only.
GET row year for one amount. SUB row later_year row earlier_year for a change.
RATIO numerator_row year denominator_row year for percentages or margins.
Use row numbers, not values. For example GET 2 2024 or SUB 3 2024 3 2023 or RATIO 5 2024 7 2024.
Use 2024 unless otherwise requested. Reject missing segments, locations or other unsupported specifics with NONE."""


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
        lines = [f"{i} {r['statement']} {r['section'][:35]} / {r['item']} ({r['unit']}) years {','.join(r['values'])}"
                 for i, r in enumerate(rows, 1)]
        plan = "NONE"
        if lines:
            chat = [dict(role="system", content=RULES),
                    dict(role="user", content="\n".join(lines + [q]))]
            prompt = tok.apply_chat_template(chat, tokenize=False, add_generation_prompt=True)
            batch = tok(prompt, add_special_tokens=False, return_tensors="pt").to(device)
            with torch.inference_mode():
                out = model.generate(**batch, do_sample=False, max_new_tokens=25, pad_token_id=tok.pad_token_id)
            plan = tok.decode(out[0, batch.input_ids.shape[1]:], skip_special_tokens=True).strip()
        plans.append(plan)
        (ROOT / "plans.json").write_text(json.dumps(plans, indent=2))
        print(len(plans), flush=True)


def replay():
    new = cases()
    hold = questions()
    keys = list(csv.DictReader((P / "holdout-key.psv").read_text().splitlines(), delimiter="|"))
    raw = json.loads((OUT / "answers.json").read_text()) + json.loads((P / "holdout-predictions.json").read_text())["v4"]
    contexts = json.load(gzip.open(OUT / "contexts.json.gz")) + [x["evidence"] for x in inputs()]
    plans = json.loads((ROOT / "plans.json").read_text())
    results = []
    for i, ((q, rows), plan, draft, ctx, r) in enumerate(zip(tasks(), plans, raw, contexts, new + hold, strict=True)):
        base = checked(draft, ctx)
        answer = execute(plan, rows, q)
        fallback = answer == "INSUFFICIENT"
        if fallback:
            answer = base
        def grade(text):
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
    {"prepare": prepare, "generate": generate, "replay": replay}[sys.argv[1]]()
