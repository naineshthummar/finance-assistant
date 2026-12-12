"""Build the US issuer search index from SEC calendar frames."""
import csv, json, time, urllib.request
from datetime import date
from pathlib import Path

def read(url):
    for attempt in range(3):
        time.sleep(1+attempt*3)
        try:
            request=urllib.request.Request(url,headers={"User-Agent":"Finance Assistant naineshthummar@users.noreply.github.com"})
            with urllib.request.urlopen(request,timeout=45) as response:
                return list(csv.DictReader(response.read().decode().splitlines())) if url.endswith(".csv") else json.load(response)
        except OSError:
            if attempt==2: raise

def build():
    issuers=read("https://raw.githubusercontent.com/jadchaar/sec-cik-mapper/main/mappings/stocks/mappings.csv")
    records={}
    for tag in ("NetIncomeLoss","RevenueFromContractWithCustomerExcludingAssessedTax","Revenues","SalesRevenueNet"):
        for year in range(2022,2027):
            url=f"https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/CY{year}.json"
            try: data=read(url)["data"]
            except urllib.error.HTTPError as error:
                if error.code==404: continue
                raise
            for row in data:
                if (row.get("start","")[:4] < "2020" or
                    not 350 <= (date.fromisoformat(row["end"])-date.fromisoformat(row["start"])).days <= 378): continue
                key=(row["cik"],row["start"],row["end"])
                slot=records.setdefault(key,{})
                slot.setdefault("n" if tag=="NetIncomeLoss" else "r",[row["val"]/1e6,row["accn"],tag])
    by_id={}
    for (cik,start,end),pair in records.items():
        if len(pair)==2 and pair["r"][0]>0:
            by_id.setdefault(cik,[]).append(dict(start=start,end=end,**pair))
    output=[]
    for company in issuers:
        cik=int(company["CIK"])
        if cik in by_id:
            output.append(dict(cik=cik,ticker=company["Ticker"],name=company["Name"],years=sorted(by_id[cik],key=lambda x:x["end"])[-5:]))
    if len(output)<500: raise RuntimeError("Insufficient matched companies")
    print(len(output),"ticker records")
    Path("companies.json").write_text(json.dumps(output,separators=(',',':')))

if __name__=="__main__": build()
