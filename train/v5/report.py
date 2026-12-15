"""Reproduce the two V5 evaluations and render the recorded training curve."""
import csv
import json
from pathlib import Path
from .evaluate import report

ROOT = Path("train/v5")


def plot():
    import matplotlib.pyplot as plt
    with (ROOT / "loss.csv").open() as f:
        rows = list(csv.DictReader(f))
    x = [int(r["examples"]) for r in rows]
    fig, ax = plt.subplots(figsize=(7, 3.4), layout="constrained")
    for key, title, color in (("train_loss", "Training interval", "#15599c"),
                              ("validation_loss", "Validation", "#af4b20")):
        ax.plot(x, [float(r[key]) for r in rows], marker="o", label=title, color=color)
    ax.set(xlabel="Training examples processed", ylabel="Answer-token loss",
           xticks=x, ylim=(0, 0.045), title="V5  ·  Qwen2.5 1.5B  ·  One training pass")
    ax.grid(axis="y", alpha=.2)
    ax.legend(frameon=False)
    fig.savefig(ROOT / "loss.png", dpi=150)


if __name__ == "__main__":
    import sys
    report(json.loads((ROOT / "predictions.json").read_text()))
    if "--plot" in sys.argv:
        plot()
