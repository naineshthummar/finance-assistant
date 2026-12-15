"""Generate paraphrases, preserving period, metric and answer with automatic checks."""
import json
import random
import sys
from pathlib import Path
from .data import build, materialize

TEACHER = "Qwen/Qwen2.5-7B-Instruct"
REVISION = "a09a35458c702b33eeacc393d103063234e8bc28"


def rewrite(index, workers):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    tok = AutoTokenizer.from_pretrained(TEACHER, revision=REVISION, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(
        TEACHER, revision=REVISION, device_map={"": 0}, dtype=torch.float16,
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                              bnb_4bit_compute_dtype=torch.float16)).eval()
    samples = (build() + build(True))[index::workers]
    texts = []
    for row in samples:
        system = ("Rewrite this as one concise, natural financial analyst question. Keep the company, "
                  "years, calculation direction, financial metric and units unchanged. "
                  "No answer or commentary. Preserve this exact metric: " + row["metric"])
        texts.append(tok.apply_chat_template([dict(role="system", content=system),
                                              dict(role="user", content=row["question"])],
                                             tokenize=False, add_generation_prompt=True))
    dest = Path(f"rewrites-{index}.json")
    answers = json.loads(dest.read_text()) if dest.exists() else []
    for start in range(len(answers), len(texts), 24):
        batch = tok(texts[start:start+24], padding=True, return_tensors="pt",
                    add_special_tokens=False).to(model.device)
        with torch.inference_mode():
            output = model.generate(**batch, do_sample=False, max_new_tokens=60, pad_token_id=tok.pad_token_id)
        answers.extend(tok.batch_decode(output[:,batch.input_ids.shape[1]:], skip_special_tokens=True))
        dest.write_text(json.dumps(answers))
        if start % 240 == 0:
            print("teacher", index, len(answers), flush=True)


def merge(workers):
    parts = [json.loads(Path(f"rewrites-{i}.json").read_text()) for i in range(workers)]
    train, val = build(), build(True)
    proposals = [parts[i % workers][i // workers] for i in range(len(train) + len(val))]
    data = materialize(train, proposals[:len(train)], "v5-train")
    materialize(val, proposals[len(train):], "v5-validation")
    Path("review-200.json").write_text(json.dumps(random.Random(407).sample(data, 200), indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "merge":
        merge(int(sys.argv[2]))
    else:
        rewrite(int(sys.argv[1]), int(sys.argv[2]))
