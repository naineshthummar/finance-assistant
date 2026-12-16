"""Replay the same held-out passages for both generators on one CUDA GPU."""
import json
import shutil
from pathlib import Path
import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM,AutoTokenizer
from .evaluate import run

if __name__=='__main__':
    config=json.loads(Path('train/config.json').read_text())
    base=config['base']
    model=AutoModelForCausalLM.from_pretrained(base,torch_dtype=torch.float16,device_map={'':0})
    tok=AutoTokenizer.from_pretrained(base)
    run(model,tok)
    model=PeftModel.from_pretrained(model,'v4-adapter')
    run(model,tok,adapter=True)
    Path('outputs').mkdir(exist_ok=True)
    for name in ['zero','few','lora','rag_base','rag_few','rag_lora']:
        shutil.copy('results/'+name+'.json','outputs/')
    shutil.copy('v4-adapter/loss.csv','outputs/')
    shutil.copy('v4-adapter/loss.png','outputs/')
    shutil.make_archive('pilot-outputs','zip','outputs')
