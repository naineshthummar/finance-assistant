import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app
from financial import route
from score_financial import close_percent, audit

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
        with patch.dict('os.environ', ANNUAL_ADAPTER='fixture'), patch('app.verify_annual', return_value='overridden'):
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
