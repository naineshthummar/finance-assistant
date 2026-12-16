"""Score rendered outputs. Only answer links count, never evidence suggestions."""
import csv
import json
import re
from pathlib import Path
from pilot.evaluate import score
from pilot.holdout_answers import correct


def report(split: str, mode: str, folder: str = "live/audit") -> tuple[int, int, int]:
    data = json.loads(Path(f"{folder}/{split}.json").read_text())
    rows = [r for r in data["rows"] if r[0] == mode]
    cases = list(csv.DictReader(Path(f"pilot/{split}.psv").read_text().splitlines(), delimiter="|"))
    keys = list(csv.DictReader(Path("pilot/holdout-key.psv").read_text().splitlines(), delimiter="|"))
    accepted = cited = refused = 0
    for i, (case, item) in enumerate(zip(cases, rows, strict=True)):
        _, number, answers, links, message = item
        assert number == i
        if not answers:
            if "verify an answer" in message:
                refused += 1
                accepted += int(case.get("kind") == "abstain")
            continue
        ticker, answer = answers[0].split(" · ")
        assert ticker == case["ticker"]
        refs = {re.findall(r"[0-9]+", link)[0] for link in links}
        ok = score(case, answer)[0] if split != "holdout" else correct(answer, keys[i])
        accepted += int(ok)
        cited += int(ok and bool(refs) and refs <= set(case["pages"].split(",")))
    return accepted, cited, refused


if __name__ == "__main__":
    for group in ("newco", "holdout"):
        for setting in ("default", "qwen"):
            print(group, setting, report(group, setting))
    for group in ("newco", "holdout", "mixed"):
        for setting in ("default", "qwen"):
            print("Updated", group, setting, report(group, setting, "live/audit/v2"))
