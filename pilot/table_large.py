"""Exploratory second selector. Keep plans separate from the first experiment."""
import json
from .table_eval import tasks, ROOT
from rag.tables import RULES


def main():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
    from train.v5.teacher import TEACHER, REVISION
    tok = AutoTokenizer.from_pretrained(TEACHER, revision=REVISION, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(
        TEACHER, revision=REVISION, device_map={"": 0 if torch.cuda.is_available() else "cpu"}, dtype=torch.float16,
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                              bnb_4bit_compute_dtype=torch.float16)).eval()
    prompts = []
    for q, rows in tasks():
        lines = [f"Row {i} | {r['statement']} | {r['item']} | {r['unit']} | {r['values']}"
                 for i,r in enumerate(rows,1)]
        chat = [dict(role="system", content=RULES + " Output only the command. The company is already selected. "
                     "Ordinary questions asking for the amount of an item require GET, even if units differ."),
                dict(role="user", content="\n".join(lines + ["Question: " + q]))]
        prompts.append(tok.apply_chat_template(chat, tokenize=False, add_generation_prompt=True))
    plans = []
    for i in range(0, len(prompts), 6):
        batch = tok(prompts[i:i+6], padding=True, return_tensors="pt", add_special_tokens=False).to(model.device)
        with torch.inference_mode():
            output = model.generate(**batch, do_sample=False, max_new_tokens=25, pad_token_id=tok.pad_token_id)
        plans.extend(tok.batch_decode(output[:,batch.input_ids.shape[1]:], skip_special_tokens=True))
    (ROOT / "large.json").write_text(json.dumps(plans, indent=2))


if __name__ == "__main__":
    main()
