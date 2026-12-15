"""Parse conservative annual statement rows and execute model-selected cell IDs."""
from decimal import Decimal
import re
from financial import Record
from .generate import label

TITLE = re.compile(r"consolidated (balance sheets?|statements? of (?:operations|earnings|income|cash flows|comprehensive income))", re.I)
AMOUNT = r"(?:-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\)|[—–-])"
SCALES = {"million": 10**6, "thousand": 1000, "billion": 10**9, "share": 1, "dollar": 1}


def extract(doc: dict) -> list[dict]:
    sheets = {}
    for page, text in enumerate(doc["pages"], 1):
        lines = [" ".join(x.split()) for x in text.splitlines() if x.strip()]
        head = " ".join(lines)[:330]
        title = TITLE.search(head[:145])
        unit = re.search(r"\b(million|thousand|billion)s\b", head, re.I)
        if not title or not unit or "analysis" in head[:145].lower():
            continue
        name = title[1].lower()
        kind = "balance" if "balance" in name else "cash" if "cash" in name else "income"
        if kind in sheets:
            continue
        header = next(((i, re.findall(r"\b20\d\d\b", line)) for i, line in enumerate(lines[:11])
                       if re.search(r"\b20\d\d\s+20\d\d\b", line)), None)
        if not header:
            continue
        index, years = header
        if list(map(int, years)) != [doc["year"]-j for j in range(len(years))]:
            continue
        pattern = re.compile(r"(.+?)" + (r"\s+(?:\$\s*)?(" + AMOUNT + ")") * len(years))
        rows = []
        section = ""
        for line in lines[index+1:]:
            m = pattern.fullmatch(line)
            if not m:
                if len(line) < 100 and not re.search(r"\d", line):
                    section = line.rstrip(":")
                continue
            item = re.sub(r"\s+\d{1,2}$", "", m[1])
            if not re.search("[a-zA-Z]", item) or re.search(r"\d,\d{3}$", item):
                continue
            desc = item.lower()
            if "shares" in desc and "per share" not in desc:
                continue
            if re.search(r"weighted.average|shares used", section, re.I) and re.match("basic|diluted", desc):
                continue
            scale = unit[1].lower()
            if re.search(r"per (?:common )?share|^(?:basic|diluted)\b", desc) or (
                    "per share" in section.lower() and any("." in x for x in m.groups()[1:])):
                scale = "share"
            values = {}
            for year, raw in zip(years, m.groups()[1:], strict=True):
                if raw in ("—", "–", "-"):
                    continue
                values[year] = raw.replace(",", "").replace("(", "-").replace(")", "")
            if values:
                rows.append(dict(ticker=doc["ticker"], year=doc["year"], page=page,
                                 statement=kind, item=item, section=section, unit=scale, values=values))
        if len(rows) >= 5:
            sheets[kind] = rows
    return [r for sheet in sheets.values() for r in sheet]


def tokens(text: str) -> set[str]:
    return {s.rstrip("s") for s in re.findall("[a-z]+", text.lower())
            if s not in "the in of year from to how much was on what and at for as did by a".split()}


def candidates(q: str, rows: list[dict]) -> list[dict]:
    words = tokens(q)
    if "margin" in words:
        words.update(["income", "revenue"])
    def rank(row):
        terms = tokens(row["item"])
        overlap = len(words & terms)
        return overlap * 2 + overlap / max(1, len(terms))
    return [r for r in sorted(rows, key=rank, reverse=True) if rank(r) > 0][:18]


def execute(plan: str, rows: list[dict], q: str) -> str:
    """Reject missing cells and incompatible units. Never evaluate generated code."""
    m = re.fullmatch(r"(GET|SUB|RATIO) ([1-9]\d*) (20\d\d)(?: ([1-9]\d*) (20\d\d))?", plan.strip())
    if not m or (m[1] == "GET") != (m[4] is None):
        return "INSUFFICIENT"
    cells = []
    refs = []
    units = set()
    requested = re.search(r"\b(thousand|million|billion)s?\b", q.lower())
    for i, year in [(m[2], m[3]), (m[4], m[5])]:
        if not i:
            continue
        if int(i) > len(rows):
            return "INSUFFICIENT"
        row = rows[int(i)-1]
        if year not in row["values"] or row["ticker"] != rows[0]["ticker"]:
            return "INSUFFICIENT"
        unit = row["unit"]
        units.add(unit == "share")
        if requested and unit == "share":
            return "INSUFFICIENT"
        cells.append(Decimal(row["values"][year]) * SCALES[unit])
        refs.append(label(row))
    if len(units) > 1:
        return "INSUFFICIENT"
    if m[1] == "RATIO":
        if cells[1] <= 0:
            return "INSUFFICIENT"
        result = f"{Record('', '', cells[1], cells[0], 1).margin():.2f}%"
    else:
        value = cells[0] if m[1] == "GET" else cells[0] - cells[1]
        result = format(value / SCALES[requested[1] if requested else rows[int(m[2])-1]["unit"]], "f")
    return result + " " + " ".join(dict.fromkeys(refs))
