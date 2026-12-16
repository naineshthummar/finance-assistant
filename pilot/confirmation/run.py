"""Use the existing evaluation functions with separate inputs and outputs."""
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path
from pilot import newco, table_large
from rag.tables import candidates

ROOT = Path("pilot/confirmation")


def cases():
    data = (ROOT / "questions.psv").read_bytes()
    if hashlib.sha256(data).hexdigest() != (ROOT / "frozen.sha256").read_text().split()[0]:
        raise ValueError("Frozen questions changed")
    return list(csv.DictReader(data.decode().splitlines(), delimiter="|"))


def tasks():
    with gzip.open("pilot/table-results/rows.json.gz") as f:
        tables = json.load(f)
    for row in cases():
        q = row["question"]
        yield q, candidates(q, tables[row["ticker"]])


if __name__ == "__main__":
    if sys.argv[1] == "v4":
        newco.cases = cases
        newco.OUT = ROOT
        newco.retrieve()
        newco.generate()
        from rag.generate import checked
        with gzip.open(ROOT / "contexts.json.gz") as f:
            contexts = json.load(f)
        drafts = json.loads((ROOT / "answers.json").read_text())
        result = [checked(s, ctx) for s, ctx in zip(drafts, contexts, strict=True)]
    else:
        table_large.tasks = tasks
        table_large.ROOT = ROOT
        table_large.main()
        result = json.loads((ROOT / "large.json").read_text())
    print("FROZEN", json.dumps(result))
