"""Create a blind review sheet and score an independently completed copy."""
import csv
import hashlib
import json
import random
import sys
from pathlib import Path

FIELDS = ["id", "ticker", "question", "filing", "answerable", "answer", "pages"]
Row = dict[str, str]


def sample() -> list[Row]:
    data = Path("pilot/newco.psv").read_bytes()
    expected = Path("pilot/newco.sha256").read_text().strip()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Frozen question set changed")
    rows = list(csv.DictReader(data.decode().splitlines(), delimiter="|"))
    urls = json.loads(Path("rag/newco.json").read_text())
    rng = random.Random(407)
    selected: list[Row] = []
    for ticker in sorted(urls):
        for kind in ("lookup", "lookup", "calculation", "comparison", "text", "abstain"):
            choices = [r for r in rows if r["ticker"] == ticker and r["kind"] == kind]
            row = rng.choice(choices)
            rows.remove(row)
            row["filing"] = urls[ticker]
            selected.append(row)
    rng.shuffle(selected)
    for i, row in enumerate(selected, 1):
        row["id"] = f"Q{i:02}"
    return selected


def export(path: Path) -> None:
    with path.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in sample():
            writer.writerow({key: row[key] for key in FIELDS[:4]})


def score(rows: list[Row]) -> dict[str, int | float]:
    key = {r["id"]: r for r in sample()}
    if len(rows) != len(key) or {r["id"] for r in rows} != set(key):
        raise ValueError("Provide all 30 distinct IDs exactly once")
    matches = both = overlap = 0
    for row in rows:
        ref = key[row["id"]]
        if any(ref[k] != row[k] for k in FIELDS[:4]):
            raise ValueError(f"Changed question or source at {row['id']}")
        label = row["answerable"].strip().lower()
        answer = row["answer"].strip()
        pages = {int(p) for p in row["pages"].split(",")}
        if label == "yes" and answer and answer != "INSUFFICIENT" and min(pages) > 0:
            supported = True
        elif label == "no" and answer == "INSUFFICIENT" and pages == {0}:
            supported = False
        else:
            raise ValueError(f"Incomplete or inconsistent label at {row['id']}")
        original = ref["answer"] != "INSUFFICIENT"
        matches += int(original == supported)
        if original and supported:
            both += 1
            overlap += int(bool(pages.intersection(map(int, ref["pages"].split(",")))))
    return {"questions": len(rows), "answerability_matches": matches,
            "answerability_percent": round(100 * matches / len(rows), 2),
            "both_answerable": both, "shared_page_count": overlap}


if __name__ == "__main__":
    if len(sys.argv) == 1:
        export(Path("review/questions.csv"))
    else:
        with Path(sys.argv[1]).open(encoding="utf-8-sig", newline="") as file:
            print(json.dumps(score(list(csv.DictReader(file))), indent=2))
