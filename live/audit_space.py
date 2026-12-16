"""Submit unmodified questions through the deployed Space controls."""
import csv
import hashlib
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = "https://naineeshthummar-finance-assistant.static.hf.space/index.html"


def run(split: str) -> None:
    cases = list(csv.DictReader(Path(f"pilot/{split}.psv").read_text().splitlines(), delimiter="|"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch_persistent_context("")
        page = browser.new_page()
        response = page.goto(URL, wait_until="domcontentloaded")
        assert response and response.ok
        assert page.locator("#saved7 option").count() == 25
        print("SOURCE", hashlib.sha256(response.body()).hexdigest())
        for mode in ("default", "qwen"):
            for i, row in enumerate(cases):
                if mode == "qwen" and "enabled" not in page.locator("#enable5").inner_text():
                    page.locator("#enable5").click()
                    page.wait_for_function("document.querySelector('#enable5').innerText.includes('enabled')", timeout=220000)
                page.select_option("#issuer5", row["ticker"])
                page.fill("#q5", row["question"])
                page.click("#submit5")
                page.wait_for_function("!document.querySelector('#submit5').disabled", timeout=135000)
                box = page.locator("#answer5")
                value = box.locator("strong").all_text_contents()
                links = box.locator(":scope > p a").all_text_contents()
                result = [mode, i, value, links, box.inner_text().splitlines()[0]]
                print("CASE", json.dumps(result, ensure_ascii=True), flush=True)
        browser.close()


if __name__ == "__main__":
    run(sys.argv[1])
