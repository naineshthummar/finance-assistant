"""One supervised QLoRA pass on cited filing questions. Run python -m train.fit."""
import json
import random
import csv
import shutil
from pathlib import Path
import matplotlib.pyplot as plt
import torch
from peft import get_peft_model,prepare_model_for_kbit_training,LoraConfig
from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig
from rag.generate import SYSTEM

def train(config="train/config.json"):
    if not torch.cuda.is_available():
        raise RuntimeError('A CUDA runtime is required')
    c=json.loads(Path(config).read_text())
    torch.manual_seed(c['seed'])
    tok=AutoTokenizer.from_pretrained(c['base'])
    quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_compute_dtype=torch.float16)
    base=AutoModelForCausalLM.from_pretrained(c['base'],device_map={'':0},quantization_config=quant)
    model=get_peft_model(prepare_model_for_kbit_training(base,use_gradient_checkpointing=c.get("checkpointing", False)),
        LoraConfig(task_type='CAUSAL_LM',r=c['rank'],lora_alpha=c['alpha'],lora_dropout=c['dropout'],
                   target_modules=['q_proj','v_proj']))
    model.print_trainable_parameters()
    def encode(row):
        x=tok.apply_chat_template([dict(role='system',content=SYSTEM),dict(role='user',content=row['input'])],
                                  add_generation_prompt=True,return_dict=False)
        y=tok.encode(row['output'],add_special_tokens=False)+[tok.eos_token_id]
        return x+y,[-100]*len(x)+y
    def batches(name,n):
        rows=json.loads(Path(name+'.json').read_text())
        assert len(rows)==n
        encoded=sorted(map(encode,rows),key=lambda p:len(p[0]))
        return [encoded[i:i+c['batch']] for i in range(0,n,c['batch'])]
    data=batches(c.get('training_file','train'),c.get('examples',2500))
    validation=batches(c.get('validation_file','validation'),250)
    random.Random(c['seed']).shuffle(data)
    params=[p for p in model.parameters() if p.requires_grad]
    opt=torch.optim.AdamW(params,lr=c['lr'])
    def batch_loss(batch):
        ids,labels=zip(*batch)
        def pad(values,fill):
            return torch.nn.utils.rnn.pad_sequence([torch.tensor(v) for v in values],batch_first=True,padding_value=fill).cuda()
        x=pad(ids,tok.pad_token_id)
        y=pad(labels,-100)
        start=min(next(j for j,z in enumerate(label_row) if z!=-100) for label_row in labels)-1
        logits=model(input_ids=x,attention_mask=x.ne(tok.pad_token_id),use_cache=False,logits_to_keep=x.shape[1]-start).logits
        loss=torch.nn.functional.cross_entropy(logits[:,:-1].float().reshape(-1,logits.size(-1)),y[:,start+1:].reshape(-1))
        if not torch.isfinite(loss):
            raise RuntimeError('Nonfinite loss')
        return loss,sum(sum(z!=-100 for z in label_row) for label_row in labels)
    dest=Path(c.get('output','v4-adapter'))
    dest.mkdir(exist_ok=True)
    records=[]
    total=weight=seen=0
    model.train()
    for i,batch in enumerate(data,1):
        micro = c.get("microbatch", c["batch"])
        count = sum(sum(z != -100 for z in labels) for _, labels in batch)
        for start in range(0, len(batch), micro):
            loss, n = batch_loss(batch[start:start+micro])
            (loss * (n / count)).backward()
            total += loss.item() * n
            weight += n
        torch.nn.utils.clip_grad_norm_(params,1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)
        seen+=len(batch)
        if i==1 or i%20==0:
            print('step',i,'examples',seen,'loss',round(total/weight,4),flush=True)
        if i%c['validate_every']==0 or i==len(data):
            model.eval()
            with torch.no_grad():
                scores=[(float(v),m) for v,m in map(batch_loss,validation)]
            val=sum(v*m for v,m in scores)/sum(m for _,m in scores)
            records.append([i,seen,total/weight,val])
            print('validation',records[-1],flush=True)
            total=weight=0
            with open(dest/'loss.csv','w') as f:
                w=csv.writer(f)
                w.writerow(['step','examples','train_loss','validation_loss'])
                w.writerows(records)
            for k,name in [(2,'Training'),(3,'Validation')]:
                plt.plot([r[0] for r in records],[r[k] for r in records],marker='o',label=name)
            plt.xlabel('Optimizer step')
            plt.ylabel('Answer token cross-entropy')
            plt.legend()
            plt.tight_layout()
            plt.savefig(dest/'loss.png',dpi=180)
            plt.close()
            model.save_pretrained(dest,safe_serialization=True)
            shutil.make_archive(c.get('archive','finance-v4'),'zip',dest)
            model.train()
    print('Training complete',flush=True)
    return model,tok

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="train/config.json")
    train(parser.parse_args().config)
