import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app
from financial import route
from benchmarks.annual import close_percent, audit

client = TestClient(app)
sample = {'ABC': {'ticker':'ABC','cik':123,'years':[
    {'end':'2023-12-31','r':[100,'01-23'],'n':[3,'02-23']},
    {'end':'2024-12-31','r':[120,'01-24'],'n':[-12,'01-24']}]}}
query = dict(ticker='abc',year=2024,metric='margin')


@patch('financial.directory', return_value=sample)
class Financial(unittest.TestCase):
    def test_loss(self, _):
        result = client.post('/annual', json=query).json()
        self.assertEqual(result['answer'], 'Net margin was -10.00% [1].')
        self.assertIn('/123/0124/', result['sources'][0]['filings'][0])

    def test_growth(self, _):
        result = client.post('/annual', json=dict(query,metric='growth')).json()
        self.assertEqual(result['answer'], 'Revenue changed by +20.00% [1] [2].')
        self.assertEqual(len(result['sources'][0]['filings']), 2)

    def test_missing(self, _):
        for changes in [dict(ticker='ZZZ'), dict(year=2023,metric='growth'),dict(metric='debt')]:
            self.assertEqual(client.post('/annual',json=dict(query,**changes)).status_code,422)

    def test_guard(self, _):
        with patch.dict('os.environ', ANNUAL_ADAPTER='fixture'), patch('archive.app.verify_annual', return_value='overridden'):
            self.assertEqual(client.post('/annual',json=query).json()['answer'],'Net margin was -10.00% [1].')

    def test_tolerance(self, _):
        self.assertTrue(close_percent('26.92% [1]', '26.91% [1]'))
        for wrong in ['26.90% [1]', '26.92% [2]', '-26.92% [1]']:
            self.assertFalse(close_percent('26.92% [1]', wrong))

    def test_saved(self, _):
        text = 'header\n[1] ABC | 2024-12-31 | 120 | -12\n'
        self.assertIsNone(route(text+'What was debt for 2024-12-31?'))
        rows = [dict(user=text+'Find revenue for ABC at 2024-12-31.',
                     prediction='0',answer='ABC reported 120 million USD in revenue [1].')]
        self.assertEqual(audit(rows)['combined_exact'],1)
        self.assertEqual(audit(rows)['model_exact'],0)


class Comparison(unittest.TestCase):
    def setUp(self):
        self.body = dict(ticker='abc', peer='XYZ', year=2024, metric='compare')
        self.rows = ('Ticker | Period end | Revenue | Net income\n'
                     '[1] XYZ | 2024-06-30 | 300 | 4\n'
                     '[2] ABC | 2024-12-31 | 120 | -12\n')
        self.expected = 'ABC (2024-12-31): -10.00%. XYZ (2024-06-30): 1.33% [1] [2].'

    def test_reverse_rows(self):
        self.assertEqual(route(self.rows+'Compare ABC and XYZ net margins for the periods shown.'), self.expected)

    def test_reject_unsupported(self):
        question = 'Compare ABC and XYZ net margins for the periods shown.'
        for text in [self.rows.replace('300 |','0 |')+question, self.rows+question.replace('XYZ','DEF'),
                     self.rows+question.replace('net margins','revenue')]:
            self.assertIsNone(route(text))

    def test_api_comparison(self):
        peer = dict(ticker='XYZ', cik=456, years=[
            dict(end='2024-06-30', r=[300,'02-24'], n=[4,'02-24'])])
        with patch('financial.directory', return_value=dict(sample, XYZ=peer)):
            result = client.post('/annual', json=self.body).json()
            self.assertEqual(result['answer'], self.expected)
            self.assertEqual([(r['row'],r['ticker']) for r in result['sources']], [(1,'ABC'),(2,'XYZ')])
            self.assertIn('/456/0224/',result['sources'][1]['filings'][0])
            for bad in [None, 'ABC', 'missing']:
                self.assertEqual(client.post('/annual',json=dict(self.body,peer=bad)).status_code,422)
            self.assertEqual(client.post('/annual',json=dict(self.body,year=2023)).status_code,422)
