"""Extract page-preserving sections and overlapping line groups from annual reports."""
import hashlib,json,re,time
from pathlib import Path
import fitz

EVAL='NASDAQ_AAPL NYSE_JPM NYSE_WMT NASDAQ_TSLA NYSE_XOM'.split()
TRAIN_URLS=json.loads(Path(__file__).with_name('training_sources.json').read_text())
TRAIN=['TRAIN_'+t for t in TRAIN_URLS]
def read(code,year=2024):
    ticker=code.split('_')[1]
    url=TRAIN_URLS.get(ticker)
    url=json.loads(Path(__file__).with_name('sources.json').read_text()).get(ticker,url)
    path=Path('corpus')/f'{ticker}-{year}.pdf'
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        time.sleep(1)
        import requests
        res=requests.get(url,timeout=50)
        res.raise_for_status()
        if not res.content.startswith(b'%PDF'):raise ValueError('Not a PDF')
        path.write_bytes(res.content)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=json.loads(Path('pilot/sources.sha256.json').read_text())[ticker]:raise ValueError('Source PDF changed')
    with fitz.open(path) as doc:
        pages=[p.get_text(sort=True).strip() for p in doc]
        if ticker=='WMT' and '648,125' not in pages[55]:
            import subprocess
            for i,page in enumerate(doc):
                if i<4 or i>94:continue
                pix=page.get_pixmap(dpi=190,colorspace=fitz.csGRAY)
                pages[i]=subprocess.run(['tesseract','stdin','stdout','--psm','6'],
                    input=pix.tobytes('png'),stdout=subprocess.PIPE,check=True).stdout.decode()
    print(ticker,len(pages),digest, ' '.join(' '.join(pages[:4]).split())[:110],flush=True)
    return dict(ticker=ticker,year=year,url=url,sha256=digest,pages=pages)

def chunks(doc):
    section='Front matter'
    for page,text in enumerate(doc['pages'],1):
        block=[]
        def emit():
            return dict(ticker=doc['ticker'],year=doc['year'],page=page,section=section,
                        text='\n'.join(block),url=doc['url']+f'#page={page}')
        for line in text.splitlines():
            line=' '.join(line.split())
            if not line:continue
            heading=re.match(r'(?i)^item\s+\d+[a-z]?\s*[.:]',line) or re.match(r'(?i)^consolidated (statements|balance sheets)',line)
            if heading or sum(map(len,block))+len(line)>1050:
                if block:yield emit()
                block=[] if heading else block[-2:]
            if heading:section=line[:110]
            block.append(line)
        if block:yield emit()

if __name__=='__main__':
    import sys
    for code in (TRAIN if '--train' in sys.argv else EVAL):
        try:
            doc=read(code)
            Path('corpus',doc['ticker']+'.json').write_text(json.dumps(doc))
        except Exception as e:print('FAILED',code,str(e)[:160],flush=True)
