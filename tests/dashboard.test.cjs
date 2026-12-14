const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert')
const els={}, element=()=>({value:'',add(o){this.value ||=o.name},replaceChildren(){this.rows=[]},append(a){this.rows??=[];this.rows.push(a.textContent)}})
const form=element();const document={createElement:element,getElementById:id=>els[id]??=element(),querySelector:()=>form}
document.getElementById('q').value='What was revenue in 2025?'
vm.runInNewContext(fs.readFileSync('static/index.html','utf8').split('<script>')[1].split('</script>')[0],{document,Option:class{constructor(name){this.name=name}}})
assert(els.results.rows[0].includes('$416,161'))
assert(els.period.textContent.includes('2024'))
els.yearPick.value='2'
els.yearPick.onchange()
assert(els.stats.innerHTML.includes('6.4%'))
els.company.value='Microsoft'
els.company.onchange()
assert(els.stats.innerHTML.includes('36.1%'))
assert(els.results.rows[0].includes('$281,724'))
els.q.value='earnings FY2024'
form.onsubmit({preventDefault(){}})
assert(els.results.rows[0].includes('$88,136'))
els.q.value='revenue 2030'
form.onsubmit({preventDefault(){}})
assert.equal(els.results.rows.length,0)
els.q.value='Compare Apple and Microsoft net margins in 2025'
form.onsubmit({preventDefault(){}})
assert.equal(els.results.rows.length,2)
assert(els.results.rows[0].includes('26.92%'))
assert(els.results.rows[1].includes('36.15%'))
const box={document,Option:class{constructor(name){this.name=name}}}
vm.runInNewContext(fs.readFileSync('static/index.html','utf8').split('<script>')[1].split('</script>')[0],box)
const pdf=['Revenue for 2024 was $2.', 'Net sales for 2025 were $5.','Cash from operations: $8 million.']
assert.equal(box.rank('turnover FY2025',pdf,false)[0].page,2)
assert.equal(box.rank('operating cash flow',pdf,false)[0].page,3)
assert.equal(box.rank('debt 2025',pdf,false).length,0)
assert.equal(box.rank('gross margin 2025',[],true).length,0)
box.selectRecord({ticker:'TEST',name:'Example & Co',cik:456,years:[{end:'2022-12-31',r:[10,'0000000456-23-000001'],n:[-2,'0000000456-23-000001']},{end:'2023-12-31',r:[12,'0000000456-24-000001'],n:[1,'0000000456-24-000001']}]})
assert(els.stats.innerHTML.includes('20.0%'))
assert(els.results.rows[0].includes('$12 million'))
assert(els.filing.innerHTML.includes('/456/000000045624000001/'))
assert.equal(box.rank('TEST income 2022',[],true)[0].text.includes('$-2'),true)
assert.equal(box.rank('Unlisted revenue 2025',[],true).length,0)
const [r,n]=box.candidates(['Total revenue $1,230.45','Net income (10.55)'])
assert.equal(r.number,1230.45)
assert.equal(n.number,-10.55)
assert.equal(n.page,2)
for(const field of ['issuer','sales','profit','year']) document.getElementById(field)
els.issuer.value='Demo <b>'
els.sales.value='200'
els.profit.value='-20'
els.year.value='2024'
els.apply.onclick()
assert(els.stats.innerHTML.includes('-10.0%'))
assert(els.compare.innerHTML.includes('Demo &#60;b&#62;'))
assert.equal(box.resolveFollowup('And 2024?', 'Microsoft revenue in 2025').trim().replace(/ +/g,' '),'Microsoft revenue in 2024')
assert(box.csvData().includes('2024,200,-20'))
assert.equal(box.excerpts('Risk factors',['Cash on hand','Material risk from litigation'])[0].page,2)
assert(box.rank('Apple growth in 2025',[],true)[0].text.includes('6.43%'))
assert.equal(box.rank('Example income 2022',[],true).length,1)
assert.equal(box.rank('Unknown income 2022',[],true).length,0)
assert.equal(box.excerpts('Report highlights',['Revenue increased.','Material risks are listed.']).length,2)
els.company.value='Apple'
els.company.onchange()
els.metric.value='margin'
els.yearPick.value='1'
els.align.checked=true
els.yearPick.onchange()
assert(els.detail.textContent.includes('24.0%'))
assert(els.stats.innerHTML.includes('$391,035M'))
assert(els.chart.innerHTML.includes('Select 2023'))
assert(els.compare.innerHTML.includes('No 2024 record'))
els.yearPick.value='0'
els.metric.value='growth'
els.metric.onchange()
assert(els.detail.textContent.includes('—'))
assert(els.compare.innerHTML.includes('No 2023 record'))
assert.equal(box.series([{year:2021,r:8},{year:2023,r:20}],'growth')[1],null)
const tablePage='Years ended 2025 2024\n'+'Other items 12 11\n'.repeat(40)+'Revenue 83 72'
const datedRows=box.rank('revenue 2025',[tablePage],false)
assert(datedRows[0].text.includes('Years ended 2025 2024'))
assert(datedRows[0].text.includes('Revenue 83 72'))
assert.equal(box.rank('revenue 2025',['2025\nDebt 2\n2024\nRevenue 1'],false).length,0)
