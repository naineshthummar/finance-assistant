"""Refresh the bundled issuer universe from SEC Company Facts, without changing training data."""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BULK = 'https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip'
API = 'https://data.sec.gov/api/xbrl/companyfacts/CIK{:010d}.json'
TAGS = ('RevenueFromContractWithCustomerExcludingAssessedTax', 'Revenues', 'SalesRevenueNet')


def annual(data):
    facts = data.get('facts', {}).get('us-gaap', {})
    filings = {}
    for tag in (*TAGS, 'NetIncomeLoss'):
        for item in facts.get(tag, {}).get('units', {}).get('USD', []):
            if item.get('form') not in ('10-K', '10-K/A') or item.get('fp') != 'FY':
                continue
            if not all(item.get(k) for k in ('start','end','accn','filed')):
                continue
            start, end, filed = map(dt.date.fromisoformat, (item['start'], item['end'], item['filed']))
            if not (350 <= (end-start).days <= 378 and 0 <= (filed-end).days <= 365):
                continue
            v = item.get('val')
            if not isinstance(v, (int,float)) or not math.isfinite(v):
                continue
            key = (item['end'],item['filed'],item['accn'],item['start'])
            filings.setdefault(key, {}).setdefault(tag,set()).add(v)
    by_end = {}
    for end, filed, acc, start in sorted(filings, reverse=True):
        row = filings[end,filed,acc,start]
        tag = next((t for t in TAGS if t in row),None)
        if not tag or len(row[tag]) != 1 or len(row.get('NetIncomeLoss',())) != 1:
            continue
        r = next(iter(row[tag]))
        if r > 0:
            by_end.setdefault(end,dict(end=end,r=[r/1e6,acc,tag],
                n=[next(iter(row['NetIncomeLoss']))/1e6,acc,'NetIncomeLoss']))
    return [by_end[k] for k in sorted(by_end)[-5:]]


def fetch(cik):
    agent = os.environ.get('SEC_USER_AGENT','')
    if '@' not in agent:
        raise SystemExit('Set SEC_USER_AGENT to your application name and contact email.')
    time.sleep(.25)
    with urlopen(Request(API.format(cik),headers={'User-Agent':agent}),timeout=45) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--bulk', type=Path, help=BULK)
    source.add_argument('--tickers', nargs='+', help='Refresh selected tickers and all aliases by CIK')
    parser.add_argument('--output', type=Path, default=Path('companies.next.json'))
    args = parser.parse_args()
    records = json.loads((ROOT/'companies.json').read_text())
    mapping = {r['ticker']:int(r['cik']) for r in records}
    ids = set(mapping.values())
    if args.tickers:
        symbols = {t.upper() for t in args.tickers}
        if symbols - mapping.keys():
            parser.error('Unknown ticker in selection')
        ids = {mapping[t] for t in symbols}
    updates = {}
    archive = ZipFile(args.bulk) if args.bulk else None
    try:
        for cik in sorted(ids):
            if archive:
                try:
                    data = json.loads(archive.read(f'CIK{cik:010d}.json'))
                except KeyError:
                    continue
            else:
                data = fetch(cik)
            if int(data['cik']) != cik:
                raise ValueError('Mismatched issuer')
            years = annual(data)
            if years:
                updates[cik] = years
    finally:
        if archive:
            archive.close()
    if len(updates) < len(ids)*.95 or (args.tickers and len(updates)!=len(ids)):
        raise SystemExit(f'Insufficient coverage ({len(updates)}/{len(ids)}). No output written.')
    out = [dict(r,years=updates[int(r['cik'])]) if int(r['cik']) in updates else r
           for r in records if int(r['cik']) not in ids or int(r['cik']) in updates]
    tmp = args.output.with_suffix('.tmp')
    tmp.write_text(json.dumps(out,separators=(',',':'),allow_nan=False))
    tmp.replace(args.output)
    print(f'{len(updates)}/{len(ids)} issuers refreshed. {len(out)} ticker records.')
    print('Missing CIKs:', sorted(ids-updates.keys()))


if __name__ == '__main__':
    main()
