import unittest,io
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas
from app import app
client=TestClient(app)
def fixture():
    b=io.BytesIO()
    c=Canvas(b)
    for line in ['Revenue in 2024 was $11 million.', 'Net sales in 2025 were $28 million.']:
        c.drawString(50,600,line)
        c.showPage()
    c.save()
    return b.getvalue()
class Search(unittest.TestCase):
    def test_pdf(self):
        pages=client.post('/pdf',content=fixture()).json()['pages']
        rows=client.post('/ask',json=dict(q='Revenue in 2025',pages=pages)).json()['rows']
        self.assertEqual(rows[0]['page'],2)
        self.assertIn('$28',rows[0]['text'])
    def test_empty(self):
        self.assertFalse(client.post('/ask',json=dict(q='debt',pages=['Sales'])).json()['rows'])
    def test_invalid(self):
        self.assertEqual(client.post('/pdf',content=b'broken').status_code,422)
    def test_limit(self):
        self.assertEqual(client.post('/pdf',content=b'x'*8000001).status_code,413)

from unittest.mock import patch
from app import retrieve

class Ranking(unittest.TestCase):
    def test_year(self):
        self.assertEqual(retrieve('sales FY2025',['Net sales 2024','Debt 2025']),[])
    def test_synonym(self):
        self.assertEqual(retrieve('capex',['Capital expenditures increased'])[0]['page'],1)
    def test_boundary(self):
        self.assertIn('cash from operations',retrieve('operating cash flow',['x '*247+'cash from operations'])[0]['text'])
    @patch('archive.app.semantic_scores',return_value=[.05,.82])
    def test_vector_only(self, scores):
        self.assertEqual(retrieve('liquidity',['Warehouses','Cash balances'],True)[0]['page'],2)
    @patch('archive.app.semantic_scores',return_value=[.13,.97])
    def test_fusion(self, scores):
        self.assertEqual(retrieve('debt',['Debt','Long-term debt obligations'],True)[0]['page'],2)
    @patch.dict('os.environ',{'SEMANTIC':'1'})
    @patch('archive.app.semantic_scores',side_effect=OSError())
    def test_missing_encoder(self, scores):
        self.assertEqual(client.post('/ask',json=dict(q='debt',pages=['Debt'])).status_code,503)
    @patch.dict('os.environ',{'ADAPTER':'test'})
    @patch('archive.app.load',side_effect=ValueError())
    def test_missing_adapter(self, load):
        self.assertEqual(client.post('/ask',json=dict(q='debt',pages=['Debt'])).status_code,503)

class TableHeaders(unittest.TestCase):
    def test_long_table(self):
        page = 'Years ended 2025 2024\n' + 'Other items 12 11\n'*40 + 'Revenue 83 72'
        result = retrieve('Revenue 2025',[page])[0]
        self.assertIn('Years ended 2025 2024',result['text'])
        self.assertIn('Revenue 83 72',result['text'])

    def test_boundaries(self):
        for pages in [['2025\nDebt 2\n2024\nRevenue 1'],['2025\nDebt 2','Revenue 1'],
                      ['2025\nDebt 2\n\nRevenue 1']]:
            self.assertEqual(retrieve('Revenue 2025', pages), [])
