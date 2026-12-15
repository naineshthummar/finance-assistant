from pathlib import Path
import gzip
import json
import re
from collections import Counter
from rag.tables import extract


def prepare(folder: Path) -> None:
    docs = {}
    hashes = json.loads(Path("pilot/sources.sha256.json").read_text())
    for ticker in "NVDA KO CAT AMZN JNJ DIS META PG".split():
        doc = json.loads((folder / f"{ticker}.json").read_text())
        if doc["ticker"] != ticker or doc["sha256"] != hashes[ticker]:
            raise ValueError(ticker)
        rows = extract(doc)
        names = Counter(r["item"].lower() for r in rows)
        docs[ticker] = [r for r in rows if names[r["item"].lower()] == 1
                        and r["unit"] == "million" and len(r["values"]) >= 2
                        and 4 <= len(r["item"]) <= 64
                        and not re.search(r"per share|^basic|^diluted|\d|^other$|^total$|^less:|^respectively",
                                          r["item"], re.I)]
    Path("train/v5/financial-rows.json.gz").write_bytes(gzip.compress(json.dumps(docs).encode(), mtime=0))


if __name__ == "__main__":
    prepare(Path("training_docs"))
