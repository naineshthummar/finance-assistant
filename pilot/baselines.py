"""Additional frozen-context comparisons. Original predictions stay read-only."""
import argparse
import hashlib
import gzip
import json
import re
from pathlib import Path

from rag.generate import label, messages
from .digest import fingerprint
from .holdout_answers import BASE, P, inputs, score
from .metrics import audit
from .paired_stats import compare
from .verify import cases

LARGE = "Qwen/Qwen2.5-7B-Instruct"


def datasets():
    with gzip.open(P / "contexts.json.gz", "rt") as f:
        dev = json.load(f)
    if fingerprint(dev) != (P / "evidence.sha256").read_text().strip():
        raise ValueError("Changed evidence")
    for row, key in zip(dev, cases(), strict=True):
        if row["question"] != key["question"]:
            raise ValueError("Changed question order")
    return [(r["question"], r["rerank"]) for r in dev], [
        (r["question"], r["evidence"]) for r in inputs()]


def grammar(rows: list[dict]) -> str:
    pages = "|".join(re.escape(label(r)).replace("\\ ", " ") for r in rows)
    number = r"-?[0-9]+(\.[0-9]+)?"
    call = rf"(RATIO|SUB)\({number}, *{number}\)"
    answer = r"[A-Za-z0-9$-][A-Za-z0-9$.,% &/'-]{0,80}"
    return rf"(INSUFFICIENT|({call}|{answer}) ({pages}))"


def generate(name, path):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from lmformatenforcer import RegexParser
    from lmformatenforcer.integrations.transformers import (
        build_transformers_prefix_allowed_tokens_fn, build_token_enforcer_tokenizer_data,
    )

    dev, hold = datasets()
    constrained = name == "constrained"
    model_id = BASE if constrained else LARGE
    options = {} if constrained else dict(quantization_config=BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16))
    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id, device_map={"": 0}, torch_dtype=torch.float16, **options).eval()
    print(name, model.config._commit_hash, flush=True)
    tokenizer_data = build_token_enforcer_tokenizer_data(tok) if constrained else None
    sequence = dev + hold
    digest = hashlib.sha256(json.dumps([name, model.config._commit_hash, sequence]).encode()).hexdigest()
    marker = path.with_suffix(".sha256")
    results = []
    if path.exists():
        if not marker.exists() or marker.read_text() != digest:
            raise ValueError("Choose a fresh output directory for a different run")
        results = json.loads(path.read_text())
    marker.write_text(digest)
    for q, rows in sequence[len(results):]:
        prompt = tok.apply_chat_template(messages(q, rows), tokenize=False, add_generation_prompt=True)
        batch = tok(prompt, return_tensors="pt", add_special_tokens=False).to(model.device)
        kwargs = {}
        if constrained:
            kwargs["prefix_allowed_tokens_fn"] = build_transformers_prefix_allowed_tokens_fn(
                tokenizer_data, RegexParser(grammar(rows)))
        with torch.inference_mode():
            out = model.generate(**batch, max_new_tokens=65, do_sample=False,
                                 pad_token_id=tok.pad_token_id, **kwargs)
        results.append(tok.decode(out[0, batch.input_ids.shape[1]:], skip_special_tokens=True))
        path.write_text(json.dumps(results, indent=2))
        if len(results) % 5 == 0:
            print(name, len(results), flush=True)


def report(root):
    dev, hold = datasets()
    old = json.loads((P / "predictions.json").read_text())
    saved = json.loads((P / "holdout-predictions.json").read_text())
    runs = {"base": old["rag_base"] + saved["base"], "v4": old["rag_lora"] + saved["v4"]}
    for name in ("constrained", "7b"):
        runs[name] = json.loads((root / (name + ".json")).read_text())
    table = ["| Split | Model | Content | Checked | Checked + page |",
             "|---|---|---|---|---|"]
    for split, data in [("Development", dev), ("Holdout", hold)]:
        scores = {}
        for name, raw in runs.items():
            if len(raw) != len(dev) + len(hold):
                raise ValueError("Incomplete run")
            if data is hold:
                scores[name] = score([dict(evidence=r) for _, r in hold],
                                     dict(base=raw[len(dev):], v4=saved["v4"]))["base"]
            else:
                scores[name] = []
                for key, draft, (_, rows) in zip(cases(), raw[:len(dev)], dev, strict=True):
                    row = audit(key, draft, rows)
                    row.update(app_correct=row["correct"], cited=bool(row["correct"] and row["page_hit"]))
                    scores[name].append(row)
        for name, rows in scores.items():
            cells = [split, name]
            for metric in ("content_correct", "app_correct", "cited"):
                subset = [r for r in rows if metric != "cited" or r.get("kind") != "abstain"]
                ref = [r for r in scores["v4"] if metric != "cited" or r.get("kind") != "abstain"]
                cell = f"{sum(r[metric] for r in subset)}/{len(subset)}"
                if name != "v4":
                    cell += f" (p={compare(ref, subset, metric)['p']:.4g})"
                cells.append(cell)
            table.append("| " + " | ".join(cells) + " |")
    (root / "table.md").write_text("\n".join(table) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["constrained", "7b", "report"])
    parser.add_argument("--root", type=Path, default=P / "baselines")
    args = parser.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    if args.mode == "report":
        report(args.root)
    else:
        generate(args.mode, args.root / (args.mode + ".json"))
