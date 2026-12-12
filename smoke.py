"""Exercise the actual HTTP service using an in-memory two-page PDF."""
from io import BytesIO
import json
import sys
from urllib.request import urlopen, Request
from reportlab.pdfgen.canvas import Canvas

def check(ai):
    url = "http://127.0.0.1:7860"
    def post(path, body, mime):
        with urlopen(Request(url + path, data=body, headers={"Content-Type": mime}), timeout=600) as r:
            return json.load(r)
    assert b"Finance Assistant" in urlopen(url, timeout=10).read()
    output = BytesIO()
    doc = Canvas(output)
    for line in ["Example Co | Period ended 2025-12-31 | net income: USD 11 million",
                 "Example Co | Period ended 2025-12-31 | revenue: USD 79 million"]:
        doc.drawString(40,650,line)
        doc.showPage()
    doc.save()
    pages = post("/pdf",output.getvalue(),"application/pdf")["pages"]
    assert len(pages)==2
    body = dict(q="What was Example Co's revenue for the year ending 2025-12-31?", pages=pages)
    result = post("/ask",json.dumps(body).encode(),"application/json")
    print(result, flush=True)
    assert result["mode"] == ("Qwen selection" if ai else "Ranked excerpts")
    row = result["rows"][0]
    assert row["page"]==2 and "79 million" in row["text"] and row["text"] in pages[1]
    if ai:
        assert len(result["rows"]) == 1

if __name__ == "__main__":
    check("--ai" in sys.argv)
