"""Separate FY2024 issuer test. Run in a clean checkout."""
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter

from .metrics import audit
from .holdout_answers import BASE, ADAPTER, REVISION
from rag.generate import messages

P = Path("pilot")
OUT = P / "newco-results"


def cases() -> list[dict]:
    data = (P / "newco.psv").read_bytes()
    if hashlib.sha256(data).hexdigest() != (P / "newco.sha256").read_text().strip():
        raise ValueError("Changed benchmark")
    rows = list(csv.DictReader(data.decode().splitlines(), delimiter="|"))
    sources = json.loads(Path("rag/newco.json").read_text())
    seen = set()
    for filename in ("training_sources.json", "sources.json"):
        seen.update(json.loads(Path("rag", filename).read_text()))
    if seen.intersection(sources) or len(sources) != 5:
        raise ValueError("Issuer overlap or wrong count")
    if Counter(r["ticker"] for r in rows) != dict.fromkeys(sources, 12):
        raise ValueError("Expected 12 cases per issuer")
    if len(set(r["question"] for r in rows)) != 60:
        raise ValueError("Repeated question")
    return rows


def retrieve() -> None:
    from rag.index import build
    from rag.retrieve import Search
    from rag.ingest import EVAL
    rows = cases()
    docs = json.loads((P / "newco-sources.json").read_text())
    for ticker, digest in docs.items():
        doc = json.loads(Path("corpus", ticker + ".json").read_text())
        if doc["sha256"] != digest or doc["ticker"] != ticker or doc["year"] != 2024:
            raise ValueError(ticker)
        for row in rows:
            if row["ticker"] != ticker or row["kind"] == "abstain":
                continue
            for number in row["pages"].split(","):
                text = " ".join(doc["pages"][int(number)-1].lower().split())
                if not all(token.lower() in text for token in row["evidence"].split(";")):
                    raise ValueError(row)
    if Path("index").exists():
        raise FileExistsError("Use a clean checkout to protect the original index")
    EVAL[:] = ["TEST_" + t for t in docs]
    build()
    engine = Search()
    evidence = []
    for row in rows:
        found = engine.retrieve(row["question"], row["ticker"], 2024)
        evidence.append([dict(ticker=r["ticker"], year=r["year"], text=r["text"], page=r["page"]) for r in found])
    with gzip.open(OUT / "contexts.json.gz", "xt") as f:
        json.dump(evidence, f)


def generate() -> None:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(BASE)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModelForCausalLM.from_pretrained(
        BASE, dtype=torch.float16 if device == "cuda" else torch.float32)
    model = PeftModel.from_pretrained(model, ADAPTER, revision=REVISION).to(device).eval()
    with gzip.open(OUT / "contexts.json.gz", "rt") as f:
        contexts = json.load(f)
    answers = []
    for row, evidence in zip(cases(), contexts, strict=True):
        prompt = tok.apply_chat_template(messages(row["question"], evidence),
                                         tokenize=False, add_generation_prompt=True)
        batch = tok(prompt, return_tensors="pt", add_special_tokens=False).to(device)
        with torch.inference_mode():
            output = model.generate(**batch, max_new_tokens=65, do_sample=False,
                                    pad_token_id=tok.pad_token_id)
        answers.append(tok.decode(output[0, batch.input_ids.shape[1]:], skip_special_tokens=True))
        print(len(answers), flush=True)
    (OUT / "answers.json").write_text(json.dumps(answers, indent=2))


def replay() -> None:
    with gzip.open(OUT / "contexts.json.gz", "rt") as f:
        contexts = json.load(f)
    answers = json.loads((OUT / "answers.json").read_text())
    scores = []
    for row, evidence, raw in zip(cases(), contexts, answers, strict=True):
        if len(set(r["page"] for r in evidence)) != 5 or any(
                r["ticker"] != row["ticker"] or r["year"] != 2024 for r in evidence):
            raise ValueError("Invalid context")
        result = audit(row, raw, evidence)
        result["hit"] = any(str(r["page"]) in row["pages"].split(",") for r in evidence)
        scores.append(result)
    for t in sorted({r["ticker"] for r in scores}) + ["Total"]:
        items = [r for r in scores if t in ("Total", r["ticker"])]
        pos = [r for r in items if r["kind"] != "abstain"]
        print(t, len(pos), sum(r["hit"] for r in pos), sum(r["content_correct"] for r in items),
              sum(r["correct"] for r in items), sum(r["correct"] and r["page_hit"] for r in pos),
              sum(r["correct"] for r in pos))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    {"retrieve": retrieve, "generate": generate, "replay": replay}[sys.argv[1]]()
