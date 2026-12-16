"""Generate one static Space page with an embedded, compressed statement snapshot."""
import base64
import json
from pathlib import Path
from .engine import URLS
from .showcase import showcase


def build():
    panel = Path("live/panel.html").read_text()
    panel = panel.replace('<div id="answer5"', '<p><button id="enable5">Enable Qwen · ~1.1 GB</button> <small>Optional row selection for unresolved questions · Runs on your device</small></p><div id="answer5"')
    panel = panel.replace('Checking model availability…','Local statement search · No model download required · Not investment advice.')
    data = base64.b64encode(Path("pilot/table-results/rows.json.gz").read_bytes()).decode()
    module = f"""const sourceData={json.dumps(URLS)}
const zipped=Uint8Array.from(atob('{data}'),c=>c.charCodeAt(0))
const loadedRows=new Response(new Blob([zipped]).stream().pipeThrough(new DecompressionStream('gzip'))).json()
let tableData
""" + Path('live/browser.js').read_text()
    panel = panel[:panel.index("async function check")] + module + panel[panel.index("const reasons="):]
    panel = panel[:panel.index(" const controller=")] + """
 try{
 tableData=await loadedRows
 if(llama)box.textContent="Running Qwen locally. This may take up to two minutes."
 const d=await browserAsk(ticker,question),a=d.result
""" + panel[panel.index(" box.replaceChildren()"):]
    panel = panel.replace('clearTimeout(timer);','').replace('Server time','Device time')
    html = Path('static/index.html').read_text()
    return html.replace('<section id="v4">',showcase()+panel+'<section id="v4">')

if __name__ == "__main__":
    Path('index-live.html').write_text(build())
