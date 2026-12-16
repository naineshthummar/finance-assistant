"""One GGUF worker selects IDs. Only the Decimal executor produces numbers."""
import gzip
from typing import Any
import json
import os
import re
from pathlib import Path
from rag.tables import candidates, execute, tokens

with gzip.open("pilot/table-results/rows.json.gz") as stream:
    TABLES = json.load(stream)
URLS = {k: v for path in ["rag/sources.json", "rag/newco.json"]
        for k, v in json.loads(Path(path).read_text()).items()}
MODEL = "Qwen/Qwen2.5-1.5B-Instruct-GGUF"
FILE = "qwen2.5-1.5b-instruct-q4_k_m.gguf"


def load_model() -> Any:
    import llama_cpp
    from huggingface_hub import hf_hub_download
    path = hf_hub_download(MODEL, FILE, revision=os.getenv("MODEL_REVISION", "main"))
    layers = int(os.getenv("GPU_LAYERS", "0"))
    if layers and not llama_cpp.llama_supports_gpu_offload():
        raise RuntimeError("CUDA backend unavailable")
    return llama_cpp.Llama(model_path=path, n_ctx=2048, n_threads=2, n_gpu_layers=layers,
                           verbose=False, seed=407, chat_format="chatml")


def retrieve(ticker: str, question: str) -> list[dict]:
    q = re.sub(r"\brevenues?\b", "revenue sales", question, flags=re.I)
    rows = candidates(q, TABLES[ticker])
    return rows[:10]


def select(model: Any, question: str, rows: list[dict]) -> str:
    import llama_cpp
    options = []
    for i, row in enumerate(rows, 1):
        options.append(f"{i} {row['statement']} | {row['item']} | {','.join(row['values'])}")
    ids = " | ".join(f'"{i}"' for i in range(1, len(rows)+1))
    years = " | ".join(f'"{y}"' for y in sorted({y for r in rows for y in r['values']}))
    grammar = ('root ::= "NONE" | "GET " cell | ("RATIO " | "SUB ") cell " " cell\n'
               'cell ::= (' + ids + ') " " (' + years + ')\n')
    system = ("Choose a financial statement row by number and year. The issuer is preselected. "
              "GET 1 2024 means amount in row 1. SUB 1 2024 1 2023 means annual change. "
              "RATIO 2 2024 1 2024 means row 2 divided by row 1 as a percentage. "
              "Use 2024 by default. Choose NONE if the exact metric, segment or year is absent.")
    result = model.create_chat_completion(
        messages=[{"role":"system","content":system},
                  {"role":"user","content":"\n".join(options) + "\nQuestion: " + question}],
        temperature=0, max_tokens=25, grammar=llama_cpp.LlamaGrammar.from_string(grammar, verbose=False))
    return result["choices"][0]["message"]["content"].strip()


def resolve(plan: str, rows: list[dict], question: str) -> dict | None:
    answer = execute(plan, rows, question)
    if answer == "INSUFFICIENT":
        return None
    parts = plan.split()
    years = set(re.findall(r"\b(?:19|20)\d{2}\b", question, re.I))
    years.update(re.findall(r"FY\s*(20\d\d)", question, re.I))
    if years and years != set(parts[2::2]):
        return None
    if not years and parts[2] != "2024":
        return None
    if parts[0] == "SUB" and (parts[1] != parts[3] or parts[2] <= parts[4]):
        return None
    if parts[0] == "RATIO" and (parts[1] == parts[3] or parts[2] != parts[4]):
        return None
    pct = bool(re.search(r"margin|percent|%|ratio", question, re.I))
    if pct != (parts[0] == "RATIO"):
        return None
    selected = [rows[int(n)-1] for n in parts[1::2]]
    if any(not (tokens(question + " income revenue sales" if pct else question) & tokens(r["item"]))
           for r in selected):
        return None
    if pct:
        # A shared word such as "operating" cannot ground a different numerator.
        named = {r["item"].lower() for r in rows
                 if re.search(r"\b" + re.escape(r["item"].lower()) + r"\b", question.lower())}
        if not named.issubset({r["item"].lower() for r in selected}):
            return None
    unit = selected[0]["unit"]
    scale = re.search(r"\b(thousand|million|billion)s?\b", question, re.I)
    if scale:
        unit = scale[1].lower()
    return dict(answer=answer, plan=plan, unit="%" if pct else "USD per share" if unit=="share" else "USD "+unit,
                cells=[dict(item=r["item"], year=y, value=r["values"][y], unit=r["unit"], page=r["page"])
                       for r,y in zip(selected, parts[2::2])])
