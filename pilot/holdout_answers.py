"""Generate once on the frozen passages or replay saved predictions offline."""
import csv
import gzip
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from .holdout import questions
from .metrics import content
from .paired_stats import compare
from rag.generate import messages, checked, label

BASE = 'Qwen/Qwen2.5-1.5B-Instruct'
ADAPTER = 'Naineeshthummar/finance-assistant-v4'
REVISION = 'db1be76f6d6e3edaee4ec87668fcafa02442b699'
P = Path('pilot')


def inputs():
    with gzip.open(P/'holdout-contexts.json.gz','rt',encoding='utf-8') as f:
        rows = json.load(f)
    frozen = json.loads((P/'holdout-results.json').read_text())
    for row, q, ref in zip(rows,questions(),frozen,strict=True):
        assert row['question']==ref['question']==q['question']
        assert row['ticker']==ref['ticker']==q['ticker']
        assert [x['page'] for x in row['evidence']]==ref['pages']
        assert all(x['ticker']==row['ticker'] and x['year']==2024 for x in row['evidence'])
    return rows


def correct(raw,key):
    text = ' '.join(content(raw.strip()).lower().split())
    if key['unit']=='text':
        return all(any(opt in text for opt in part.split('/')) for part in key['answer'].split(';'))
    numbers = re.findall(r'-?\d+(?:\.\d+)?',text.replace(',',''))
    if len(numbers)!=1:
        return False
    value = Decimal(numbers[0])
    unit = re.search(r'\b(thousand|million|billion|trillion)s?\b',text)
    if unit and key['unit'] in ('million','people'):
        value *= 10**(3*('thousand','million','billion','trillion').index(unit[1])+3)
        if key['unit']=='million':
            value /= 1000000
    return any(abs(value-Decimal(x))<=Decimal('0.01') for x in key['answer'].split('/'))


def score(rows, predictions):
    keys = list(csv.DictReader((P/'holdout-key.psv').read_text().splitlines(),delimiter='|'))
    results = {}
    for model in ('base','v4'):
        out = []
        for r,q,key,raw in zip(rows,questions(),keys,predictions[model],strict=True):
            answer = checked(raw.strip(),r['evidence'])
            accepted = correct(answer,key)
            refs = set(re.findall(r'\[[^\]]+\]',answer))
            gold = {label(dict(ticker=q['ticker'],year=2024,page=p)) for p in q['pages'].split(',')}
            out.append(dict(question=q['question'],ticker=q['ticker'],raw=raw,answer=answer,
                            content_correct=correct(raw,key),app_correct=accepted,
                            cited=accepted and bool(refs) and refs<=gold, refused=answer=='INSUFFICIENT'))
        results[model] = out
        print(model,{k:sum(r[k] for r in out) for k in ('content_correct','app_correct','cited','refused')})
    print('Content pairs',compare(results['v4'],results['base']))
    for metric in ('app_correct', 'cited'):
        print('Post-hoc', metric, compare(results['v4'], results['base'], metric))
    return results


def generate(rows):
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    tok=AutoTokenizer.from_pretrained(BASE)
    tok.padding_side='left'
    model=AutoModelForCausalLM.from_pretrained(BASE,torch_dtype=torch.float16,device_map={'':0})
    output={}
    for name in ('base','v4'):
        if name=='v4':
            model=PeftModel.from_pretrained(model,ADAPTER,revision=REVISION)
        model.eval()
        output[name]=[]
        for i in range(0,len(rows),2):
            prompts=[tok.apply_chat_template(messages(r['question'],r['evidence']),tokenize=False,
                        add_generation_prompt=True) for r in rows[i:i+2]]
            batch=tok(prompts,padding=True,return_tensors='pt',add_special_tokens=False).to(model.device)
            with torch.inference_mode():
                generated=model.generate(**batch,max_new_tokens=65,do_sample=False,pad_token_id=tok.pad_token_id)
            output[name].extend(tok.batch_decode(generated[:,batch.input_ids.shape[1]:],skip_special_tokens=True))
        print(name,len(output[name]),flush=True)
    (P/'holdout-predictions.json').write_text(json.dumps(output,indent=2))


if __name__=='__main__':
    rows=inputs()
    if '--generate' in sys.argv:
        generate(rows)
    score(rows,json.loads((P/'holdout-predictions.json').read_text()))
