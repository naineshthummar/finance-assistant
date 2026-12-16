import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pilot.paired_stats import compare
from pilot.demo import NAMES


class Replay(unittest.TestCase):
    def test_offline(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            subprocess.run([sys.executable,'-S','-m','pilot.rescore','--output',tmp],
                           check=True,capture_output=True)
            expected=json.loads(Path('pilot/demo.json').read_text())['answers']
            results={}
            for key, name in NAMES.items():
                report=json.loads(Path(tmp,key+'.json').read_text())
                self.assertEqual(report['metrics'],expected[name])
                metrics=report['metrics']
                self.assertEqual(sum(metrics[k] for k in ('grounding_failed','invalid_format','compliant')),50)
                results[key]=report['outputs']
            for key,w,losses,p in [('rag_base',7,1,0.0703125),('rag_few',15,2,0.002349853515625)]:
                self.assertEqual(compare(results['rag_lora'],results[key]),dict(wins=w,losses=losses,p=p))
