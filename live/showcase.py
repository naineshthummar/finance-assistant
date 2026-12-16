"""Render the frozen experiment independently of the live search path."""
import json
from html import escape
from pathlib import Path
from pilot.confirmation.run import cases, tasks, ROOT
from pilot.evaluate import score
from rag.tables import execute
from .engine import URLS


def showcase() -> str:
    plans = json.loads((ROOT / "large.json").read_text())
    base = json.loads((ROOT / "v4.json").read_text())
    cards = []
    options = []
    hits = 0
    for i, (case, (_, rows), plan, prior) in enumerate(zip(cases(), tasks(), plans, base, strict=True)):
        ticker = case["ticker"]
        q = escape(case["question"])
        output = execute(plan, rows, case["question"])
        fallback = output == "INSUFFICIENT"
        answer = prior if fallback else output
        ok = all(score(case, answer))
        hits += int(ok)
        labels = []
        values = []
        parts = plan.split()
        unit = ""
        if not fallback:
            for index, year in zip(parts[1::2], parts[2::2], strict=True):
                row = rows[int(index)-1]
                page = row["page"]
                value = f'{int(row["values"][year]):,}'
                unit = "USD " + row["unit"]
                values.append(value)
                labels.append(f'<div class="operand"><span>FY{year} · {escape(row["item"])}</span>'
                              f'<b>{value}</b><a href="{URLS[ticker]}#page={page}" target="_blank" rel="noopener">PDF p. {page} ↗</a></div>')
        if fallback:
            equation = "No selected rows · V4 fallback"
            result = escape(answer)
        elif parts[0] == "RATIO":
            equation = " ÷ ".join(values) + " × 100"
            result = answer.split()[0]
        else:
            equation = " − ".join(values) if len(values) == 2 else "Direct lookup"
            result = f'{int(answer.split()[0]):,} {unit}'
        verdict = "Answer and page match" if ok else "Miss · reference " + escape(case["answer"])
        options.append(f'<option value="{i}">{i+1:02} · {ticker} · {q}</option>')
        cards.append(f'<article {"" if i == 3 else "hidden"}><h2>{q}</h2>'
                     f'<small>{ticker} · FY2024 filing · {unit}</small>{"".join(labels)}'
                     f'<div class="math"><span>{equation}</span><strong>{result}</strong></div>'
                     f'<small class="{"hit" if ok else "miss"}">{verdict}</small> · <code>{escape(plan)}</code></article>')
    assert hits == 22 and len(cards) == 25
    return Path("live/showcase.html").read_text().replace("OPTIONS7", "".join(options)).replace("CARDS7", "".join(cards))
