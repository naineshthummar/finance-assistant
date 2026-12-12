const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert')
const els={}, element=()=>({value:'',add(o){this.value ||=o.name},replaceChildren(){this.rows=[]},append(a){this.rows??=[];this.rows.push(a.textContent)}})
const document={createElement:element,getElementById:id=>els[id]??=element(),querySelector:element}
document.getElementById('q').value='What was revenue in 2025?'
vm.runInNewContext(fs.readFileSync('static/index.html','utf8').split('<script>')[1].split('</script>')[0],{document,Option:class{constructor(name){this.name=name}}})
assert(els.results.rows[0].includes('$416,161'))
assert(els.stats.innerHTML.includes('6.4%'))
els.company.value='Microsoft'
els.company.onchange()
assert(els.stats.innerHTML.includes('36.1%'))
assert(els.results.rows[0].includes('$281,724'))
els.q.value='earnings FY2024'
els.company.onchange()
assert(els.results.rows[0].includes('$88,136'))
els.q.value='revenue 2030'
els.company.onchange()
assert.equal(els.results.rows.length,0)
els.q.value='Compare Apple and Microsoft net margins in 2025'
els.company.onchange()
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
