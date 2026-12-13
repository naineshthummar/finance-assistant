import unittest
from scripts.companyfacts import annual


class CompanyFacts(unittest.TestCase):
    def test_pairing(self):
        item = dict(start='2024-01-01',end='2024-12-31',filed='2025-02-01',
                    form='10-K',fp='FY',accn='abc',val=2000000)
        sales = [item,dict(item,accn='other',filed='2025-03-01',val=999)]
        income = [dict(item,val=-100000)]
        data = {'facts':{'us-gaap':{'Revenues':{'units':{'USD':sales}},
                                   'NetIncomeLoss':{'units':{'USD':income}}}}}
        self.assertEqual(annual(data),[dict(end='2024-12-31',r=[2,'abc','Revenues'],
                                              n=[-.1,'abc','NetIncomeLoss'])])
        income.append(dict(item,val=300000))
        self.assertEqual(annual(data),[])
        income[:] = [dict(item,start='2024-10-01')]
        self.assertEqual(annual(data),[])
