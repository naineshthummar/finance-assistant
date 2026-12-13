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

    def test_bulk_round_trip(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from zipfile import ZipFile
        from scripts import companyfacts
        with TemporaryDirectory() as work:
            folder = Path(work)
            index = folder / 'companies.json'
            archive = folder / 'sample.zip'
            output = folder / 'result.json'
            index.write_text(json.dumps([dict(cik=1,ticker=s,years=[]) for s in ('TEST','TEST.A')]))
            year = dict(start='2024-01-01',end='2024-12-31',filed='2025-02-01',
                        form='10-K',fp='FY',accn='abc',val=2000000)
            facts = {'Revenues':{'units':{'USD':[year]}},
                     'NetIncomeLoss':{'units':{'USD':[dict(year,val=100000)]}}}
            with ZipFile(archive,'w') as bundle:
                bundle.writestr('CIK0000000001.json',json.dumps(dict(cik=1,facts={'us-gaap':facts})))
            with patch.object(companyfacts,'ROOT',folder), patch('sys.argv',
                    ['companyfacts','--bulk',str(archive),'--output',str(output)]):
                companyfacts.main()
            rows = json.loads(output.read_text())
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[1]['years'][0]['r'][0],2)
            self.assertEqual(json.loads(index.read_text())[0]['years'],[])
