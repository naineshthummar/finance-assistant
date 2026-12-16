"""One pass over 10,000 examples. Requires a CUDA notebook."""
if 'data' not in globals():
    from dataset import SYSTEM,build,read_data
    data=build(read_data())
import torch
import json
import shutil
import random
from pathlib import Path
from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig
from peft import get_peft_model,LoraConfig,prepare_model_for_kbit_training
if __name__=='__main__':
    assert torch.cuda.is_available(), 'Select a GPU'
    torch.manual_seed(920)
    base='Qwen/Qwen2.5-1.5B-Instruct'
    tokenizer=AutoTokenizer.from_pretrained(base)
    model=AutoModelForCausalLM.from_pretrained(base,device_map={'':0},quantization_config=BitsAndBytesConfig(
        load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_compute_dtype=torch.float16))
    model=get_peft_model(prepare_model_for_kbit_training(model,use_gradient_checkpointing=False),
        LoraConfig(task_type='CAUSAL_LM',r=8,lora_alpha=16,target_modules=['q_proj','v_proj']))
    model.print_trainable_parameters()
    def prompt_ids(text):
        return tokenizer.apply_chat_template([dict(role='system',content=SYSTEM),dict(role='user',content=text)],
                                             add_generation_prompt=True,return_dict=False)
    def encode(row):
        x=prompt_ids(row['user'])
        y=tokenizer.encode(row['answer'],add_special_tokens=False)+[tokenizer.eos_token_id]
        return x+y,[-100]*len(x)+y
    training=sorted([encode(r) for r in data['train']],key=lambda p:len(p[0]))
    batches=[training[i:i+8] for i in range(0,len(training),8)]
    random.Random(920).shuffle(batches)
    params=[p for p in model.parameters() if p.requires_grad]
    opt=torch.optim.AdamW(params,lr=1e-4)
    model.train()
    for i,batch in enumerate(batches,1):
        ids,labels=zip(*batch)
        def pad(values,fill):
            return torch.nn.utils.rnn.pad_sequence([torch.tensor(v) for v in values],batch_first=True,padding_value=fill).cuda()
        x=pad(ids,tokenizer.pad_token_id)
        y=pad(labels,-100)
        # Only compute vocabulary logits for positions predicting the answer.
        cut=min(next(k for k,z in enumerate(label_row) if z!=-100) for label_row in labels)-1
        logits=model(input_ids=x,attention_mask=x.ne(tokenizer.pad_token_id),use_cache=False,logits_to_keep=x.shape[1]-cut).logits
        loss=torch.nn.functional.cross_entropy(logits[:,:-1].float().reshape(-1,logits.size(-1)),y[:,cut+1:].reshape(-1))
        if not torch.isfinite(loss):
            raise RuntimeError('Nonfinite loss')
        (loss/2).backward()
        del logits
        if i%2==0:
            torch.nn.utils.clip_grad_norm_(params,1.0)
            opt.step()
            opt.zero_grad(set_to_none=True)
        if i in (1,10) or i%50==0:
            print(i*8,'of 10000 examples. Batch loss',round(loss.item(),4),flush=True)
        if i%250==0 or i==10:
            model.save_pretrained('v3-adapter',safe_serialization=True)
            Path('v3-adapter/progress.json').write_text(json.dumps({'examples':i*8,'base':base}))
            shutil.make_archive('finance-v3','zip','v3-adapter')
            if 'backup' in globals():
                globals()["backup"]('finance-v3.zip')
    print('Training complete')
