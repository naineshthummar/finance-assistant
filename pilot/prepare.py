"""Package the frozen contexts locally for a paired GPU replay."""
from pathlib import Path
import json
from .evaluate import reference
from .verify import cases

data=json.loads(Path('results/retrieved.json').read_text())
for row,gold in zip(data,cases(),strict=True):
    assert all(row[k]==v for k,v in gold.items())
    doc=json.loads(Path('corpus',row['ticker']+'.json').read_text())
    row['supplied']=reference(row,doc)
    del row['bm25'],row['hybrid']
Path('results/contexts.json').write_text(json.dumps(data))
