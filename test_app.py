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
