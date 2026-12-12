"""Financial operations on cited annual records. Money is in USD millions."""
from dataclasses import dataclass
from decimal import Decimal as D
from functools import lru_cache
import json
from pathlib import Path
import re


@dataclass(frozen=True)
class Record:
    ticker: str
    end: str
    revenue: D
    income: D
    ref: int

    def margin(self):
        if self.revenue <= 0:
            raise ValueError("Margin needs positive revenue.")
        return self.income * 100 / self.revenue

    def line(self):
        return f'[{self.ref}] {self.ticker} | {self.end} | {self.revenue} | {self.income}'


def calculate(metric, current, previous=None):
    c = current
    ref = f'[{c.ref}]'
    if metric in ('revenue', 'net income'):
        amount = c.revenue if metric == 'revenue' else c.income
        return f'{c.ticker} reported {amount} million USD in {metric} {ref}.'
    if metric == 'margin':
        return f'Net margin was {c.margin():.2f}% {ref}.'
    if metric not in ('growth', 'summary') or previous is None:
        raise ValueError("Missing prior record or unsupported metric.")
    p = previous
    if (p.ticker != c.ticker or int(c.end[:4]) != int(p.end[:4])+1
            or p.revenue <= 0):
        raise ValueError("Growth needs consecutive years and positive prior revenue.")
    growth = (c.revenue - p.revenue) * 100 / p.revenue
    refs = ' '.join(f'[{i}]' for i in sorted([c.ref, p.ref]))
    prefix = (f'{c.end}: revenue {c.revenue} million USD, net income {c.income} million USD. '
              if metric == 'summary' else '')
    return f'{prefix}Revenue changed by {growth:+.2f}% {refs}.'


@lru_cache(maxsize=1)
def directory():
    data = json.loads(Path(__file__).with_name('companies.json').read_text(), parse_float=D)
    return {item['ticker']: item for item in data}


def retrieve_records(ticker, year, metric):
    company = directory().get(ticker.upper())
    if not company:
        raise ValueError('Ticker unavailable.')
    records, sources = [], []
    years = [year-1, year] if metric in ('growth', 'summary') else [year]
    for i, y in enumerate(years, 1):
        matches = [v for v in company['years'] if int(v['end'][:4]) == y]
        if len(matches) != 1:
            raise ValueError(f'No unique annual record ending in {y}.')
        v = matches[0]
        records.append(Record(company['ticker'], v['end'], D(v['r'][0]), D(v['n'][0]), i))
        links = [f"https://www.sec.gov/Archives/edgar/data/{int(company['cik'])}/{acc.replace('-', '')}/"
                 for acc in dict.fromkeys([v['r'][1], v['n'][1]])]
        sources.append(dict(row=i, end=v['end'], filings=links))
    return records, sources


def table_prompt(records, question):
    return ('Ticker | Period end | Revenue | Net income\n' +
            '\n'.join(r.line() for r in records) + '\n' + question)


def route(text):
    """Only automate unambiguous single-company table requests."""
    *lines, question = text.splitlines()
    rows = []
    for line in lines[1:]:
        name, end, revenue, income = line.split(' | ')
        label, ticker = name.split()
        rows.append(Record(ticker, end, D(revenue), D(income), int(label.strip('[]'))))
    if not rows or len({r.ticker for r in rows}) != 1:
        return None
    rows.sort(key=lambda r:r.end)
    dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b', question)
    q = question.lower()
    if not dates and len(rows) == 2 and 'revenue' in q:
        if q.startswith('summarize') and 'trend' in q:
            return calculate('summary', rows[-1], rows[0])
        if 'year over year' in q and 'change' in q:
            return calculate('growth', rows[-1], rows[0])
    if len(dates) != 1 or 'which row' in q:
        return None
    selected = [r for r in rows if r.end == dates[0]]
    metrics = [m for m in ['net margin','net income','revenue'] if m in q]
    if len(selected) == len(metrics) == 1:
        return calculate('margin' if metrics[0]=='net margin' else metrics[0], selected[0])
