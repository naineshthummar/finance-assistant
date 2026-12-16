"""Rebuild annual USD financials from a public SEC financial statement snapshot."""
import csv
import json
import urllib.request
from pathlib import Path
import duckdb

def build():
    url="https://raw.githubusercontent.com/jadchaar/sec-cik-mapper/main/mappings/stocks/mappings.csv"
    with urllib.request.urlopen(url,timeout=45) as response:
        issuers=list(csv.DictReader(response.read().decode().splitlines()))
    db=duckdb.connect("sec_edgar.duckdb",read_only=True,config={"enable_external_access":"false","threads":2,"memory_limit":"4GB"})
    cols={row[0].lower() for row in db.execute("describe numbers").fetchall()}
    print(cols,flush=True)
    filters="".join(f" and coalesce(trim(cast(n.{c} as varchar)),'')=''" for c in ('coreg','segments') if c in cols)
    rows=db.execute("""
        SELECT s.cik, s.adsh, s.filed, n.ddate, n.tag, n.value
        FROM numbers n JOIN submissions s ON s.adsh=n.adsh
        WHERE s.form in ('10-K','10-K/A') AND n.uom='USD' AND n.qtrs=4
        AND n.tag IN ('NetIncomeLoss','RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet')
        AND n.value IS NOT NULL AND left(cast(n.ddate as varchar),4) between '2021' and '2026'
        AND n.ddate=s.period
    """+filters+" order by s.filed desc").fetchall()
    records={}
    for cik,acc,_,day,tag,val in rows:
        day=str(day).replace('-','')[:8]
        end=f"{day[:4]}-{day[4:6]}-{day[6:]}"
        rec=records.setdefault((int(cik),end,acc),{})
        rec.setdefault(tag,set()).add(float(val)/1e6)
    by_id={}
    for (cik,end,acc),rec in records.items():
        rev=next((k for k in ('RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet') if k in rec),None)
        if not rev or len(rec[rev])!=1 or len(rec.get('NetIncomeLoss',[]))!=1:
            continue
        r=next(iter(rec[rev]))
        if r<=0:
            continue
        by_id.setdefault(cik,{}).setdefault(end,dict(end=end,r=[r,acc,rev],n=[next(iter(rec['NetIncomeLoss'])),acc,'NetIncomeLoss']))
    output=[]
    for c in issuers:
        cik=int(c["CIK"])
        if cik in by_id:
            output.append(dict(cik=cik,ticker=c["Ticker"],name=c["Name"],years=sorted(by_id[cik].values(),key=lambda x:x["end"])[-5:]))
    print(len(output),"ticker records",flush=True)
    if len(output)<500:
        raise RuntimeError("Insufficient matched companies")
    for item in output:
        if item['ticker'] in ('AAPL','NVDA','TSLA','MSFT'):
            print(item)
    Path("companies.json").write_text(json.dumps(output,separators=(',',':'),allow_nan=False))

if __name__=="__main__":
    build()
