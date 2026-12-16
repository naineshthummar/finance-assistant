"""Generate cited, period-sensitive examples from the training issuers only."""
import gzip
import json
import random
import re
from pathlib import Path
from rag.generate import label, prompt, checked

ROOT = Path("train/v5")
NAMES = dict(NVDA="NVIDIA", KO="Coca-Cola", CAT="Caterpillar", AMZN="Amazon",
             JNJ="Johnson & Johnson", DIS="Disney", META="Meta", PG="Procter & Gamble")


def excerpt(row):
    years = " | ".join(row["values"])
    values = " | ".join(row["values"].values())
    text = f"{row['statement']} statement (USD millions) FY {years}\n{row['item']} {values}"
    return dict(ticker=row["ticker"], page=row["page"], year=row["year"], text=text)


def build(validation=False):
    rng = random.Random(913 if validation else 407)
    with gzip.open(ROOT / "financial-rows.json.gz") as stream:
        pool = json.load(stream)
    if set(pool) != set(NAMES):
        raise ValueError("Unexpected issuer")
    samples = []
    for ticker, rows in pool.items():
        if (ticker == "PG") != validation:
            continue
        firm = NAMES[ticker]
        for row in rows:
            name = row["item"].strip().rstrip(":")
            years = sorted(row["values"], reverse=True)
            values = row["values"]
            if years[:2] != ["2024", "2023"]:
                continue
            choices = [(f"What was {firm}'s {name} in FY{y} in USD millions?", values[y], [y])
                       for y in years]
            choices += [(f"How did {firm}'s {name} change in USD millions from FY{y} to FY2024, later minus earlier?",
                         f"SUB({values['2024']},{values[y]})", ["2024", y]) for y in years[1:]]
            if "2022" in values:
                choices.append((f"What was the change in {firm}'s {name} between FY2022 and FY2023 in USD millions, later minus earlier?",
                                f"SUB({values['2023']},{values['2022']})", ["2023", "2022"]))
            denominator = next(r for r in rows if r["item"].lower() == "total assets")
            if row != denominator and row["statement"] == "balance":
                for y in years:
                    choices.append((f"What percentage of {firm}'s total assets did {name} represent in FY{y}?",
                                    f"RATIO({values[y]},{denominator['values'][y]})", [y]))
            others = [r for r in rows if r not in (row, denominator)
                      and name.lower() not in r["item"].lower()]
            for question, answer, periods in choices:
                ratio = answer.startswith("RATIO")
                selected = [row] + ([denominator] if ratio else [])
                negative = rng.random() < 0.18
                if negative:
                    selected = selected[1:]
                selected += rng.sample(others, 4-len(selected))
                rng.shuffle(selected)
                evidence = list(map(excerpt, selected))
                target = "INSUFFICIENT" if negative else answer + " " + label(row)
                if not negative and checked(target, evidence) == "INSUFFICIENT":
                    continue
                samples.append(dict(question=question, target=target, rows=evidence, years=periods,
                                    metric=name, ticker=ticker))
    rng.shuffle(samples)
    return samples[:250 if validation else 2500]


def validate(text, row):
    q = text.strip().strip('"')
    if not q.endswith("?") or len(q) > 210 or "\n" in q:
        return False
    if row["metric"].lower() not in q.lower() or set(re.findall(r"20\d\d", q)) != set(row["years"]):
        return False
    if "percentage" in row["question"]:
        return "total assets" in q.lower() and bool(re.search("percent|%", q, re.I))
    return "million" in q.lower() and (len(row["years"]) == 1 or bool(
        re.search("change|difference|minus|increase|decrease", q, re.I)))


def usable(row):
    metric = row["metric"]
    return not (metric[0].islower() or metric.startswith("-") or metric == "PERIOD" or
                re.search(r"basic|dilut|per common|number of|weighted.average|outstanding shares", metric, re.I))


def materialize(samples, proposals, name):
    out = []
    accepted = 0
    for row, text in zip(samples, proposals, strict=True):
        if not usable(row):
            continue
        use = validate(text, row)
        q = text.strip().strip('"') if use else row["question"]
        accepted += int(use)
        out.append(dict(input=prompt(q, row["rows"]), output=row["target"]))
    Path(name+".json").write_text(json.dumps(out, ensure_ascii=False))
    print(name, len(out), "teacher rewrites", accepted, flush=True)
    return out


if __name__ == "__main__":
    for split in (False, True):
        data = build(split)
        print(len(data), len({r["question"] for r in data}), sum(r["target"]=="INSUFFICIENT" for r in data))
