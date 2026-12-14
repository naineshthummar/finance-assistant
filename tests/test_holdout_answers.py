import unittest
from pilot.audit_rejections import failures
from pilot.holdout_answers import correct
from rag.generate import checked


class GroundingAudit(unittest.TestCase):
    def test_rejections(self):
        items=list(failures())
        self.assertEqual(len(items),11)
        self.assertEqual([x['number'] for x in items if x['content_correct']],[21,41])

    def test_existing_behavior(self):
        row=dict(ticker='TEST',year=2024,page=1,text='$97.69 billion and 6.08')
        citation=' [TEST FY2024, p.1]'
        self.assertEqual(checked('$6.08'+citation,[row]),'$6.08'+citation)
        self.assertEqual(checked('97690'+citation,[row]),'INSUFFICIENT')

    def test_scoring_units(self):
        self.assertTrue(correct('$97.69 billion',dict(unit='million',answer='97690')))
        self.assertFalse(correct('97.69',dict(unit='million',answer='97690')))
        self.assertTrue(correct('SUB(90,60)',dict(unit='million',answer='30')))

    def test_published_holdout(self):
        import json
        from pathlib import Path
        from pilot.holdout_answers import inputs, score, questions
        self.assertEqual(sum(',' in q['pages'] for q in questions()),12)
        outputs=score(inputs(),json.loads(Path('pilot/holdout-predictions.json').read_text()))
        for name,expected in [('base',[11,1,1,24]),('v4',[15,10,7,10])]:
            self.assertEqual([sum(row[k] for row in outputs[name])
                              for k in ('content_correct','app_correct','cited','refused')],expected)
        from pilot.paired_stats import compare
        for metric,wins,p in [('app_correct',9,0.00390625),('cited',6,0.03125)]:
            self.assertEqual(compare(outputs['v4'],outputs['base'],metric),
                             dict(wins=wins,losses=0,p=p))

    def test_kaggle_log(self):
        import base64
        import zlib
        from pathlib import Path
        payload=''
        for line in Path('pilot/kaggle-holdout.log').read_text().splitlines():
            if line.startswith('PAIR25 '):
                _,offset,part=line.split()
                self.assertEqual(int(offset),len(payload))
                payload+=part
        self.assertEqual(zlib.decompress(base64.b64decode(payload,validate=True)),
                         Path('pilot/holdout-predictions.json').read_bytes())
