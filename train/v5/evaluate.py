"""Generate V5 outputs against saved contexts without rebuilding retrieval."""
import gzip
import json
from pathlib import Path
from pilot.holdout_answers import BASE, inputs, score
from pilot.newco import OUT, cases
from pilot.metrics import audit
from rag.generate import messages


def run():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel
    base = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.float16, device_map={"": 0})
    model = PeftModel.from_pretrained(base, "v5-adapter").eval()
    tok = AutoTokenizer.from_pretrained(BASE, padding_side="left")
    with gzip.open(OUT / "contexts.json.gz") as stream:
        evidence = json.load(stream)
    pairs = [(r["question"], ctx) for r, ctx in zip(cases(), evidence, strict=True)]
    pairs.extend((r["question"], r["evidence"]) for r in inputs())
    output = []
    for i in range(0, len(pairs), 2):
        prompts = [tok.apply_chat_template(messages(q, rows), tokenize=False, add_generation_prompt=True)
                   for q, rows in pairs[i:i+2]]
        batch = tok(prompts, padding=True, return_tensors="pt", add_special_tokens=False).to(model.device)
        with torch.inference_mode():
            result = model.generate(**batch, max_new_tokens=65, do_sample=False, pad_token_id=tok.pad_token_id)
        output.extend(tok.batch_decode(result[:, batch.input_ids.shape[1]:], skip_special_tokens=True))
    Path("v5-predictions.json").write_text(json.dumps(output, indent=2))
    report(output)


def report(output):
    with gzip.open(OUT / "contexts.json.gz") as stream:
        evidence = json.load(stream)
    results = [audit(r, answer, ctx) for r, answer, ctx in zip(cases(), output[:60], evidence, strict=True)]
    print("New companies raw, checked, matching page", sum(r["content_correct"] for r in results),
          sum(r["correct"] for r in results), sum(bool(r["correct"] and r["page_hit"]) for r in results))
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        hold = score(inputs(), {"base": output[60:], "v4": output[60:]})["base"]
    print("Holdout raw, checked, matching page",
          [sum(r[k] for r in hold) for k in ("content_correct", "app_correct", "cited")])


if __name__ == "__main__":
    run()
