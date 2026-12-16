// The default mode runs locally on the annual statement snapshot.
const ai = id('enable5')
let llama = null, loading = false
const cdn = 'https://cdn.jsdelivr.net/npm/@wllama/wllama@2.3.7/esm/'
const gguf = 'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf'
const scales={million:1000000,thousand:1000,billion:1000000000,share:1}
const words=s=>s.toLowerCase().replace(/fy\s*(?=\d)/g,'').replace(/[^a-z0-9]+/g,' ').trim()
const clean=s=>words(s).split(' ').filter(x=>!['the','of','in','on','was','for','to','as','a','from','and','at','did','by','what','how','much','were','total','net','usd','year'].includes(x))
const includes=(q,t)=>(' '+q+' ').includes(' '+t+' ')
const money=(r,y)=>Math.round(Number(r.values[y])*100)*scales[r.unit]
function rank(q,rows){
 const terms=terms7(q)
 return rows.map(r=>{
   const name=words(r.item),keys=terms7(name)
   let points=keys.filter(k=>terms.includes(k)).length*3
   if(includes(q,name))points+=25
   if(/\b(revenue|sales|revenues|margin)\b/.test(q)&&/^(total (net |operating )?(sales|revenues?)|revenues?)$/.test(name))points+=12
   if(q.includes('margin')&&name===(q.includes('operating')?'operating income':'net income'))points+=20
   if(points>0)points+=1/(1+keys.length)+(r.statement==='income'?.1:0)
   return {r,points}
 }).filter(x=>x.points>0).sort((a,b)=>b.points-a.points).slice(0,10).map(x=>x.r)
}
function direct(q,rows,years,pct){
 const names=rows.map(r=>words(r.item))
 const revenue=names.findIndex(n=>/^(total (net |operating )?(sales|revenues?)|revenues?)$/.test(n))
 const i=names.findIndex(n=>includes(q,n))
 const diff=/\b(change|difference|increase|rise|decrease|grew|growth|fell|minus)\b/.test(q)
 if(pct){
   if(years.length>1||diff||revenue<0)return null
   const j=q.includes('margin')?names.indexOf(q.includes('operating')?'operating income':'net income'):names.findIndex((n,k)=>k!==revenue&&includes(q,n)&&!names[revenue].includes(n))
   if(j<0||(!q.includes('margin')&&!/revenue|sales/.test(q)))return null
   return ['RATIO',j,years[0],revenue,years[0]]
 }
 const key=i>=0?i:/\b(revenues?|sales)\b/.test(q)?revenue:-1
 if(key<0)return null
 if(diff&&years.length===2)return ['SUB',key,years[0],key,years[1]]
 return diff||years.length!==1?null:['GET',key,years[0]]
}
function calculate(plan,rows,years,q,pct){
 if(!plan)return null
 const [op,i,y,j,z]=plan
 if(pct!==(op==='RATIO')||years[0]!==y||!rows[i]||!(y in rows[i].values))return null
 if(op==='SUB'&&(i!==j||years.length!==2||z!==years[1]))return null
 if(op==='RATIO'&&(i===j||y!==z))return null
 if(op!=='SUB'&&years.length>1)return null
 const list=op==='GET'?[[i,y]]:[[i,y],[j,z]]
 if(list.some(([k,t])=>!rows[k]||!(t in rows[k].values)||!terms7(rows[k].item).some(w=>terms7(q+' '+(pct?'income sales revenue revenues':'')).includes(w))&&!/^(total )?(net )?sales$/.test(words(rows[k].item))))return null
 const cells=list.map(([k,t])=>({...rows[k],year:t,value:rows[k].values[t]}))
 const scale=q.match(/\b(million|billion|thousand)s?\b/)?.[1]
 if(cells.some(c=>(c.unit==='share')!==(cells[0].unit==='share'))||(scale&&cells[0].unit==='share'))return null
 const unit=scale||cells[0].unit
 const a=money(rows[i],y),b=op==='GET'?0:money(rows[j],z)
 if(![a,b,a-b].every(Number.isSafeInteger)||pct&&b<=0)return null
 const value=pct?(100*a/b).toFixed(2):(a-b)/100/scales[unit]
 return {answer:String(value),cells,unit:pct?'%':unit==='share'?'USD per share':'USD '+unit}
}
async function timed(work,ms){
 let timer
 try{return await Promise.race([work,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('timeout')),ms)})])}
 finally{clearTimeout(timer)}
}
ai.onclick=async()=>{
 if(loading||llama)return
 loading=true;ai.disabled=true;state.textContent='Loading Qwen locally. Statement search remains available.'
 let instance
 try{
  const {Wllama}=await import(cdn+'index.js')
  instance=new Wllama({'single-thread/wllama.wasm':cdn+'single-thread/wllama.wasm'})
  await timed(instance.loadModelFromUrl(gguf,{n_ctx:2048,n_threads:1,progressCallback:({loaded,total})=>{
   if(loading&&total)state.textContent='Downloading Qwen · '+Math.floor(loaded*100/total)+'%'
  }}),180000)
  llama=instance;ai.textContent='Qwen enabled';state.textContent='Qwen 1.5B · Runs in this browser · Verify the cited rows.'
 }catch(error){console.warn(String(error));ai.disabled=false;state.textContent='Model unavailable. Local statement search is still ready.';instance?.exit().catch(()=>{})}
 finally{loading=false}
}
async function modelPlan(q,rows,years,pct){
 if(!pct&&years.length===1&&!/change|difference|increase|decrease|growth/.test(q)){
  const picks=rows.slice(0,4)
  const grammar='root ::= "0" | '+picks.map((_,i)=>'"'+(i+1)+'"').join(' | ')+'\n'
  const prompt='<|im_start|>user\nReturn only the matching row number. Use 0 if absent. Question: '+q+'\n'+picks.map((r,i)=>(i+1)+' '+r.item+' FY'+Object.keys(r.values).join(',')).join('\n')+'<|im_end|>\n<|im_start|>assistant\n'
  const choice=Number(await timed(llama.createCompletion(prompt,{nPredict:3,sampling:{temp:0,grammar}}),120000))
  console.info('Selected row',choice);return choice?['GET',choice-1,years[0]]:null
 }
 const options=rows.map((r,i)=>(i+1)+' '+r.statement+' | '+r.item+' | '+Object.keys(r.values).join(',')).join('\n')
 const grammar='root ::= "NONE" | "GET " cell | ("RATIO " | "SUB ") cell " " cell\ncell ::= ('+rows.map((r,i)=>'"'+(i+1)+'"').join(' | ')+') " " ("2024" | "2023" | "2022")\n'
 const prompt='<|im_start|>system\nSelect rows and years. GET 1 2024 for one amount. SUB 1 2024 1 2023 for a change. RATIO 2 2024 1 2024 for a percentage. Use NONE for missing details. Default year 2024.<|im_end|>\n<|im_start|>user\n'+options+'\n'+q+'<|im_end|>\n<|im_start|>assistant\n'
 const raw=await timed(llama.createCompletion(prompt,{nPredict:25,sampling:{temp:0,grammar}}),120000)
 const [op,i,y,j,z]=raw.trim().split(/\s+/)
 return ['GET','SUB','RATIO'].includes(op)?[op,Number(i)-1,y,Number(j)-1,z]:null
}
const stop7=new Set(('a an the of by as to for in on from at netted was is were are do did how much many what which and between its it s inc company corporation fiscal during year end ended ending december dec 31 march june september report reported record recorded earn earned spend spent pay paid generate generated provide provided have hold held show give me tell balance amount dollar dollars usd thousand thousands million millions billion billions value carrying consolidated before after than higher lower change difference increase rise decrease grew growth fell minus signed previous prior percentage percent ratio represent represents came went toward').split(' '))
function terms7(text){
 return words(text).replace(/\br d\b/g,'research development').replace(/\beps\b/g,'earnings per share')
 .replace(/\b(sales|revenues)\b/g,'revenue').replace(/\bexpenses\b/g,'expense').replace(/\bprofit\b/g,'income')
 .split(' ').filter(x=>x&&!stop7.has(x)&&!/^\d+$/.test(x))
}
function match7(q,rows,ticker,years,pct){
 const company=new Set(terms7(issuer.selectedOptions[0].textContent+' '+ticker))
 const request=terms7(q).filter(x=>!company.has(x))
 if(!request.length)return null
 const change=/\b(change|difference|increase|rise|decrease|grew|growth|fell|minus|higher|lower)\b/.test(q)
 const names=rows.map(r=>terms7(r.item))
 const choices=names.map((keys,k)=>{
  const shares=rows[k].unit==='share'
  if(shares!==/per share|\beps\b/.test(q))return null
  const need=request.filter(x=>!['total','net','earnings','per','share'].includes(x))
  if(!need.length||!need.every(x=>keys.includes(x)))return null
  if(request.includes('net')&&!keys.includes('net')&&!request.includes('revenue'))return null
  const missing=keys.filter(x=>!request.includes(x)&&!['net','total'].includes(x))
  if(missing.length&&!includes(q,words(rows[k].item))&&
     !(need.length===1&&need[0]==='revenue'&&/^total (operating |net )?revenues?$/.test(words(rows[k].item))))return null
  return {k,score:keys.filter(x=>request.includes(x)).length*5-missing.length+(rows[k].statement==='income'?1:0)}
 }).filter(Boolean).sort((a,b)=>b.score-a.score)
 if(pct){
  if(years.length!==1||change)return null
  if(q.includes('margin')||q.includes('came from'))return direct(q,rows,years,true)
  const parts=q.match(/(?:percentage|percent) of (.+?) (?:was|were|did|came|went|consisted) (.+)/)
  if(!parts)return null
  const pick=t=>match7(t,rows,ticker,years,false)?.[1]
  const j=pick(parts[1]),i=pick(parts[2])
  return i!=null&&j!=null&&i!==j?['RATIO',i,years[0],j,years[0]]:null
 }
 if(!choices.length)return null
 const i=choices[0].k
 if(change&&years.length===2)return ['SUB',i,years[0],i,years[1]]
 return !change&&years.length===1?['GET',i,years[0]]:null
}
async function browserAsk(ticker,question){
 const t=performance.now(),q=words(question).replace(/\br d\b/g,'research and development').replace(/\boperating profit\b/g,'operating income')
 const search=q.replace(/\b(spend|spent)\b/g,'expense').replace(/\beps\b/g,'earnings per share')
 const rows=rank(search,tableData[ticker])
 const years=[...new Set(q.match(/\b(?:19|20)\d{2}\b/g)||['2024'])].sort().reverse()
 if(years.length===1&&/\b(previous|prior)\b/.test(q))years.push(String(Number(years[0])-1))
 const pct=/margin|percent|\bratio\b/.test(q)||question.includes('%')
 let result=null,status='insufficient'
 const vocab=new Set(terms7(issuer.selectedOptions[0].textContent+' '+ticker+' margin revenue net total '+rows.map(r=>r.item).join(' ')))
 const supported=terms7(q).every(x=>vocab.has(x))
 const excluded=/\b(segment|forecast|quarter|projected|route|region|alone|standalone|only|specifically|growth rate|per cent change|percent change|gross margin)\b/.test(q)
 if(supported&&rows.length&&years.length<=2&&!excluded){
  try{
   let plan=match7(q,rows,ticker,years,pct)
   let method='Statement lookup'
   if(!plan&&llama&&!years.some(y=>!rows.some(r=>y in r.values))){
    plan=await modelPlan(q,rows,years,pct)
    method='Qwen row selection'
   }
   result=calculate(plan,rows,years,search,pct)
   if(result)status='answered'
   state.textContent=method+' · Check the selected period and row.'
  }catch(e){status=e.message==='timeout'?'timeout':'failed';const old=llama;llama=null;ai.disabled=false;ai.textContent='Enable Qwen · ~1.1 GB';old?.exit().catch(()=>{});state.textContent='Model unavailable. Local search is ready.'}
 }
 const ms=Math.round(performance.now()-t)
 console.info({event:'statement-query',ticker,status,ms})
 return {result,status,ms,rows,url:sourceData[ticker]}
}
