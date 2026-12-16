"""Extract page-preserving sections and overlapping line groups from annual reports."""
import hashlib
import json
import re
import time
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
        if not res.content.startswith(b'%PDF'):
            raise ValueError('Not a PDF')
        path.write_bytes(res.content)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=json.loads(Path('pilot/sources.sha256.json').read_text())[ticker]:
        raise ValueError('Source PDF changed')
    with fitz.open(path) as doc:
        pages=[p.get_text(sort=True).strip() for p in doc]
        if ticker=='WMT' and '648,125' not in pages[55]:
            import subprocess
            for i,page in enumerate(doc):
                if i<4 or i>94:
                    continue
                pix=page.get_pixmap(dpi=190,colorspace=fitz.csGRAY)
                pages[i]=subprocess.run(['tesseract','stdin','stdout','--psm','6'],
                    input=pix.tobytes('png'),stdout=subprocess.PIPE,check=True).stdout.decode()
    print(ticker,len(pages),digest, ' '.join(' '.join(pages[:4]).split())[:110],flush=True)
    return dict(ticker=ticker,year=year,url=url,sha256=digest,pages=pages)

def chunks(doc):
    """Keep title and time columns with every slice of a statement."""
    section='Front matter'
    for page,text in enumerate(doc['pages'],1):
        lines=[' '.join(s.split()) for s in text.splitlines() if s.strip()]
        block=[]
        header=[]
        table=False

        def emit(page, section, header, block):
            return dict(ticker=doc['ticker'],year=doc['year'],page=page,section=section,
                        text='\n'.join(header+block),url=doc['url']+f'#page={page}')

        for i,line in enumerate(lines):
            statement=re.match(r'(?i)^(?:[\w ., &]{0,40})?consolidated (?:statements? of (?:income|operations|earnings|cash flows)|balance sheets?)\b',line)
            heading=statement or re.match(r'(?i)^item\s+\d+[a-z]?\s*[.:]',line)
            years=len(re.findall(r'\b20\d\d\b',line))>=2 and len(line)<100
            if heading or (years and len(block)>5):
                if block:
                    yield emit(page, section, header, block)
                if heading:
                    section=line[:110]
                header=[]
                block=[]
                table=bool(statement or years)
            if statement or (years and len(header)<4 and sum(map(len,block))<280):
                table=True
                header=header+block+[line]
                block=[]
                continue
            if block and sum(map(len,block))+len(line)>950:
                yield emit(page, section, header, block)
                block=block[-1:] if table else block[-2:]
            block.append(line)
        if block:
            yield emit(page, section, header, block)

if __name__=='__main__':
    import sys
    for code in (TRAIN if '--train' in sys.argv else EVAL):
        try:
            doc=read(code)
            Path('corpus',doc['ticker']+'.json').write_text(json.dumps(doc))
        except Exception as e:
            print('FAILED',code,str(e)[:160],flush=True)
