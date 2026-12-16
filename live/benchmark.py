import json
import resource
import statistics
import time
from .engine import load_model, retrieve, select, resolve

QUESTIONS = [
    ("AAPL", "What were total net sales in 2024?"),
    ("NFLX", "What was operating income in 2024?"),
    ("PFE", "How much was goodwill in 2023?"),
    ("DAL", "What percentage of total operating revenue came from cargo in 2024?"),
    ("PGR", "How much did total revenues change from 2023 to 2024?"),
    ("TSLA", "What were total assets in 2024?"),
    ("JPM", "How much was net income in 2023?"),
    ("WMT", "What was operating income in FY2024?"),
    ("XOM", "What were total assets in 2023?"),
    ("PLD", "What was rental revenue in 2024?"),
]


def run():
    model = load_model()
    times = []
    answers = []
    for ticker, q in QUESTIONS[:1] + QUESTIONS * 2:
        t = time.monotonic()
        rows = retrieve(ticker, q)
        plan = select(model, q, rows)
        result = resolve(plan, rows, q)
        times.append(round(time.monotonic()-t, 3))
        answers.append((ticker, plan, result and result["answer"]))
        print(answers[-1],times[-1],flush=True)
    t = times[1:]
    print("REPORT",json.dumps(dict(p50=statistics.median(t),p95=sorted(t)[18],
                                      rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                                      seconds=t, samples=answers[1:11])),flush=True)


if __name__ == "__main__":
    run()
