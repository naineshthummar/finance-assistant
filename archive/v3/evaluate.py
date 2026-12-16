"""Notebook continuation. Run after the archived training cell."""
import json
from pathlib import Path

import torch

model = globals()["model"]
tokenizer = globals()["tokenizer"]
prompt_ids = globals()["prompt_ids"]
data = globals()["data"]
@torch.inference_mode()
def measure(rows,label):
    model.eval()
    tokenizer.padding_side='left'
    answers=[]
    for j in range(0,len(rows),8):
        chunk=rows[j:j+8]
        b=tokenizer.pad({'input_ids':[prompt_ids(r['user']) for r in chunk]},return_tensors='pt').to('cuda')
        out=model.generate(**b,max_new_tokens=80,do_sample=False)
        for row,pred in zip(chunk,tokenizer.batch_decode(out[:,b.input_ids.shape[1]:],skip_special_tokens=True)):
            answers.append(dict(**row,prediction=pred.strip()))
    exact=sum(x['answer']==x['prediction'] for x in answers)
    print(label,exact,'exact answers of',len(rows))
    Path(label+'.json').write_text(json.dumps(answers,indent=2))
    if 'backup' in globals():
        globals()["backup"](label+'.json')
with model.disable_adapter():
    measure(data['test'],'v3-base')
measure(data['validation'],'v3-validation')
measure(data['test'],'v3-final')
