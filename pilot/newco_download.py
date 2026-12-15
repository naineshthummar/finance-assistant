"""Reconstruct the five frozen source documents in a fresh checkout."""
import hashlib
import json
from pathlib import Path
import time


def main() -> None:
    import fitz
    import requests

    urls = json.loads(Path("rag/newco.json").read_text())
    hashes = json.loads(Path("pilot/newco-sources.json").read_text())
    folder = Path("corpus")
    folder.mkdir(exist_ok=True)
    for ticker, url in urls.items():
        dest = folder / f"{ticker}.json"
        if dest.exists():
            raise FileExistsError(dest)
        time.sleep(2)
        response = requests.get(url, timeout=90)
        response.raise_for_status()
        digest = hashlib.sha256(response.content).hexdigest()
        if digest != hashes[ticker]:
            raise ValueError(f"{ticker} filing has changed")
        with fitz.open(stream=response.content, filetype="pdf") as doc:
            pages = [page.get_text(sort=True).strip() for page in doc]
        dest.write_text(json.dumps(dict(ticker=ticker, year=2024, url=url,
                                        sha256=digest, pages=pages)))


if __name__ == "__main__":
    main()
