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
