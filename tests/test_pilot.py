import unittest
from rag.generate import checked
from rag.retrieve import fuse
from pilot.evaluate import score
from pilot.verify import cases


class Pilot(unittest.TestCase):
    def setUp(self):
        self.row=dict(ticker='DEMO',year=2024,page=24,text='Profit 120 and sales 1,000')
        self.ref=' [DEMO FY2024, p.24]'

    def test_refusal(self):
        for text in ['120','120 [DEMO FY2024, p.23]','98'+self.ref,
                     'RATIO(120,12)'+self.ref,'SUB(900,120)'+self.ref]:
            self.assertEqual(checked(text,[self.row]),'INSUFFICIENT')

    def test_percent(self):
        self.assertEqual(checked('RATIO(120,1000)'+self.ref,[self.row]),'12.00%'+self.ref)

    def test_order(self):
        self.assertEqual(fuse([[3,2],[5,2]])[0][0],2)

    def test_labels(self):
        self.assertEqual(len(cases()),50)
        self.assertEqual(score(cases()[0],'391,035 [AAPL FY2024, p.32]'),(True,True))
        self.assertEqual(score(cases()[0],'391,035 [AAPL FY2024, p.18]'),(True,False))

    def test_separate_content_from_format(self):
        from pilot.metrics import audit
        case=cases()[0]
        self.assertTrue(audit(case,'391,035',[])['content_correct'])
        self.assertTrue(audit(case,'391,035',[])['invalid_format'])
        negative=next(c for c in cases() if c['kind']=='abstain')
        rejected=audit(negative,'unsupported',[])
        self.assertFalse(rejected['content_correct'])
        self.assertFalse(rejected['compliant'])
        self.assertTrue(audit(negative,'INSUFFICIENT',[])['compliant'])

    def test_tool_content(self):
        from pilot.metrics import content
        self.assertEqual(content('RATIO(25,100) [wrong]'),'25')
        self.assertEqual(content('SUB(123, 80)'),'43')
        self.assertEqual(content('RATIO(25,0)'),'')

    def test_diversity(self):
        from rag.retrieve import distinct_pages,hint
        self.assertEqual(list(distinct_pages([0,1],[self.row,self.row])),[0])
        self.assertIn('income',hint('reported income statement'))

    def test_numeric_grounding_is_separate(self):
        from pilot.metrics import audit
        c=dict(question='Amount?',kind='lookup',ticker='DEMO',pages='24',answer='121')
        row=audit(c,'121'+self.ref,[self.row])
        self.assertTrue(row['content_correct'])
        self.assertFalse(row['invalid_format'])
        self.assertFalse(row['compliant'])

    def test_wrong_operation(self):
        from pilot.metrics import valid_format
        self.assertFalse(valid_format('SUB(120,1000)'+self.ref,[self.row],'calculation'))
        self.assertTrue(valid_format('RATIO(120,1000)'+self.ref,[self.row],'calculation'))

    def test_published_replay(self):
        import json
        from pathlib import Path
        from pilot.demo import NAMES
        demo=json.loads(Path('pilot/demo.json').read_text())
        self.assertEqual(set(demo['answers']),set(NAMES.values()))
        pred=json.loads(Path('pilot/predictions.json').read_text())
        for i,(r,c) in enumerate(zip(demo['cases'],cases(),strict=True)):
            self.assertEqual(r['question'],c['question'])
            self.assertEqual(len(set(x['page'] for x in r['rows'])),5)
            for key,title in NAMES.items():
                self.assertEqual(r['raw'][title],pred[key][i])
