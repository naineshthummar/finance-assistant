"""Private, local live mode. The public Space uses cached pilot outputs."""
from functools import lru_cache
import os
from pathlib import Path
from typing import Literal
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from .generate import checked,messages
from .retrieve import Search

app=FastAPI(title='Finance Assistant v4')

class Query(BaseModel):
    ticker:Literal['AAPL','JPM','TSLA','WMT','XOM']
    question:str=Field(min_length=2,max_length=350)
    mode:Literal['base','lora']='base'

@app.get('/')
def home():
    return FileResponse('static/index.html')

@app.get('/health')
def health():
    if not all(Path('index',name).exists() for name in ('records.json','dense.faiss')):
        raise HTTPException(503,'Build the index with python -m rag.index')
    return {'ready':bool(search().rows),'adapter_configured':bool(os.environ.get('V4_ADAPTER'))}

@lru_cache(maxsize=1)
def search():
    return Search()

@lru_cache(maxsize=1)
def model_pair():
    from transformers import AutoModelForCausalLM,AutoTokenizer
    import torch
    base='Qwen/Qwen2.5-1.5B-Instruct'
    model=AutoModelForCausalLM.from_pretrained(base,torch_dtype=torch.float32)
    if os.getenv('V4_ADAPTER'):
        from peft import PeftModel
        model=PeftModel.from_pretrained(model,os.environ['V4_ADAPTER'])
    return model.eval(),AutoTokenizer.from_pretrained(base)

@app.post('/v4/ask')
async def ask(body:Query):
    import torch
    from contextlib import nullcontext
    if body.mode=='lora' and not os.getenv('V4_ADAPTER'):
        raise HTTPException(503,'Configure V4_ADAPTER for LoRA requests.')
    health()
    rows=search().retrieve(body.question,body.ticker,2024)
    if not rows:
        return {'answer':'INSUFFICIENT','rows':[]}
    model,tok=model_pair()
    ids=tok.apply_chat_template(messages(body.question,rows),add_generation_prompt=True,
        return_tensors='pt',return_dict=False)
    ctx=model.disable_adapter() if body.mode=='base' and hasattr(model,'disable_adapter') else nullcontext()
    with torch.inference_mode(),ctx:
        out=model.generate(ids,attention_mask=torch.ones_like(ids),do_sample=False,max_new_tokens=65)
    draft=tok.decode(out[0,ids.shape[1]:],skip_special_tokens=True)
    return dict(answer=checked(draft,rows),rows=rows)


@lru_cache(maxsize=1)
def statement_rows() -> dict:
    import gzip
    import json
    with gzip.open("pilot/table-results/rows.json.gz", "rt") as source:
        return json.load(source)


class StatementQuery(BaseModel):
    ticker: str = Field(pattern=r"^[A-Z]{1,6}$")
    question: str = Field(min_length=2, max_length=350)


@app.post("/v4/statements")
async def statements(body: StatementQuery):
    """Return a structured answer or explicitly refuse unsupported cell selections."""
    from contextlib import nullcontext
    from .tables import candidates, execute, select
    if body.ticker not in statement_rows():
        raise HTTPException(404, "No structured statements for this ticker")
    rows = candidates(body.question, statement_rows()[body.ticker])
    model, tok = model_pair()
    ctx = model.disable_adapter() if hasattr(model, "disable_adapter") else nullcontext()
    with ctx:
        plan = select(body.question, rows, model, tok)
    return dict(plan=plan, answer=execute(plan, rows, body.question), rows=rows)
