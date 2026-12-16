"""Generate a fixed, paired report from saved retrieval results."""
import argparse
import json
import re
from pathlib import Path
from decimal import Decimal
from rag.generate import messages
from .verify import cases
from .metrics import audit


def reference(case,doc):
    if case['kind']=='abstain':
        return case['rerank'][:2]
    page=int(case['pages'].split(',')[0])
    text=' '.join(doc['pages'][page-1].split())
    indexes=[text.lower().index(v.lower()) for v in case['evidence'].split(';')]
    start=max(0,min(indexes)-360)
    end=max(indexes)+220
    row=dict(ticker=case['ticker'],year=2024,page=page,text=text[start:end],
             url=doc['url']+f'#page={page}')
    distractor=next((x for x in case['rerank'] if x['page']!=page),None)
    return [row]+([distractor] if distractor else [])


def score(row,answer):
    abstain=answer.strip()=='INSUFFICIENT'
    if row['kind']=='abstain':
        return abstain,None
    if abstain:
        return False,False
    cited=re.findall(r'\['+re.escape(row['ticker'])+r' FY2024, p\.(\d+)\]',answer)
    valid=bool(cited) and set(cited)<=set(row['pages'].split(','))
    body=re.sub(r'\[[^\]]+\]','',answer).strip().lower()
    if row['kind']=='text':
        correct=all(word.lower() in body for word in row['answer'].split(';'))
    else:
        vals=re.findall(r'-?\d+(?:\.\d+)?',body.replace(',',''))
        correct=len(vals)==1 and abs(Decimal(vals[0])-Decimal(row['answer']))<=Decimal('0.01')
    return correct,valid


def summary(dataset):
    n=len(dataset)
    true_neg=sum(r['kind']=='abstain' and r['answer']=='INSUFFICIENT' for r in dataset)
    abstained=sum(r['answer']=='INSUFFICIENT' for r in dataset)
    ok=sum(r['correct'] for r in dataset)
    return dict(grounding_failed=sum(not r['invalid_format'] and not r['compliant'] for r in dataset),
                content_correct=sum(r['content_correct'] for r in dataset),
                invalid_format=sum(r['invalid_format'] for r in dataset),
                compliant=sum(r['compliant'] for r in dataset),correct=ok,n=n,cited_correct=sum(r['correct'] and bool(r['page_hit']) for r in dataset),
                abstention_precision=true_neg/abstained if abstained else None,
                abstention_recall=true_neg/sum(r['kind']=='abstain' for r in dataset))


def run(model,tok,outdir='results',adapter=False):
    import torch
    root=Path(outdir)
    compact=(root/'contexts.json').exists()
    data=json.loads((root/('contexts.json' if compact else 'retrieved.json')).read_text())
    gold=cases()
    assert len(data)==len(gold) and all(all(r[k]==v for k,v in c.items()) for r,c in zip(data,gold))
    docs={} if compact else {t:json.loads(Path('corpus',t+'.json').read_text()) for t in {r['ticker'] for r in data}}
    examples=json.loads(Path('train.json').read_text())
    few=[next(r for r in examples if r['output'].startswith(prefix)) for prefix in ('1','SUB','RATIO','INSUFFICIENT')]
    tok.padding_side='left'
    model.eval()
    for name in (['lora','rag_lora'] if adapter else ['zero','few','rag_base','rag_few']):
        output=[]
        for i in range(0,len(data),2):
            rows=data[i:i+2]
            contexts=[r['rerank'] if name.startswith('rag') else r['supplied'] if compact else reference(r,docs[r['ticker']]) for r in rows]
            prompts=[tok.apply_chat_template(messages(r['question'],ctx,few if name in ('few','rag_few') else []),
                        tokenize=False,add_generation_prompt=True) for r,ctx in zip(rows,contexts)]
            batch=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False).to(model.device)
            with torch.inference_mode():
                out=model.generate(**batch,max_new_tokens=65,do_sample=False,pad_token_id=tok.pad_token_id)
            for case,ctx,raw in zip(rows,contexts,tok.batch_decode(out[:,batch.input_ids.shape[1]:],skip_special_tokens=True)):
                output.append(audit(case,raw,ctx))
        report=summary(output)
        print('PILOT_RESULT',name,report,flush=True)
        (root/(name+'.json')).write_text(json.dumps(dict(metrics=report,outputs=output),indent=2))


if __name__=='__main__':
    from transformers import AutoModelForCausalLM,AutoTokenizer
    import torch
    parser=argparse.ArgumentParser()
    parser.add_argument('--adapter')
    args=parser.parse_args()
    base=json.loads(Path('train/config.json').read_text())['base']
    tok=AutoTokenizer.from_pretrained(base)
    model=AutoModelForCausalLM.from_pretrained(base,torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                                               device_map='auto')
    if args.adapter:
        from peft import PeftModel
        model=PeftModel.from_pretrained(model,args.adapter)
    run(model,tok,adapter=bool(args.adapter))
