---
base_model: Qwen/Qwen2.5-1.5B-Instruct
library_name: peft
language:
- en
tags:
- finance
- qlora
- financial-question-answering
---

# Finance Assistant V5

Experimental PEFT adapter by Naineesh Thummar for cited numeric answers from company filings. Requires the Qwen2.5-1.5B-Instruct base model. The adapter does not contain a search index or a calculator. Use the [project prompt and checker](https://github.com/naineshthummar/finance-assistant/blob/main/rag/generate.py) for tool calls, page references and refusals.

## Loading

~~~python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = "Qwen/Qwen2.5-1.5B-Instruct"
tokenizer = AutoTokenizer.from_pretrained(base)
model = PeftModel.from_pretrained(
    AutoModelForCausalLM.from_pretrained(base, dtype="auto"),
    "Naineeshthummar/finance-assistant-v5",
).eval()
~~~

## Training

One pass of NF4 QLoRA with FP16 computation on a Tesla T4, 2,179,072 trainable parameters, rank 16, alpha 32, dropout 0.05, query and value projections. AdamW learning rate 0.0002, effective batch eight, microbatch two, seed 407. The 273 updates ended at validation loss 0.00996.

There were 2,180 examples from FY2024 statements of NVIDIA, Coca-Cola, Caterpillar, Amazon, Johnson & Johnson, Disney and Meta. Procter & Gamble supplied 250 validation cases. A 7B teacher rewrote 2,048 training questions. The rest retained programmatically generated wording. Answers came from reconstructed statement cells. Automated checks cannot guarantee correct extraction or paraphrase fidelity.

## Evaluation

| Retrieved evidence | V4 checked | V5 checked | V4 correct with page | V5 correct with page |
|---|---:|---:|---:|---:|
| Original question holdout |10/25|11/25|7/25|9/25|
| Additional companies |33/60|32/60|16/50|15/50|

The second set includes ten unanswerable questions excluded from page scoring. These are exploratory comparisons on previously examined questions. Precision and hardware differ on the new-company run. V5 has no consistent advantage over V4. The separate 7B table selector is not part of this adapter. [Details, losses and replay](https://github.com/naineshthummar/finance-assistant/tree/main/train/v5).

## Intended use and limitations

Research and educational use. Validate every amount, period, unit and page against the filing. Numeric hallucinations, unsupported citations and incorrect refusals remain possible. This is not investment advice.

The base model uses Apache-2.0. The adapter is a separate artifact.
