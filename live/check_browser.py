"""Run from repository root after python -m live.build."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch_persistent_context("",executable_path=os.environ.get("CHROME"))
    page = browser.new_page()
    page.on("pageerror", lambda exc: print("ERROR", str(exc)[:120]))
    page.on("console",lambda msg:print(msg.text[:240],flush=True) if msg.text.startswith("Selected row") or msg.type in ("warning","error") else None)
    page.goto(os.environ.get("TEST_URL",Path("index-live.html").resolve().as_uri()),wait_until="domcontentloaded")
    picker = page.locator("#saved7 select")
    assert picker.locator("option").count() == 25
    card = page.locator("#saved7 article:visible")
    assert "204 USD million" in card.inner_text()
    assert card.locator("a").count() == 2
    picker.select_option("24")
    assert "68.05%" in card.inner_text()
    picker.select_option("14")
    assert "Miss" in card.inner_text()
    picker.select_option("4")
    assert "fallback" in card.inner_text()
    for ticker, expected in [("AAPL","391,035"),("NFLX","10,417,614"),("DAL","1.33%")]:
        page.locator(f'[data-company="{ticker}"]').click(timeout=4000)
        page.wait_for_function("v=>document.getElementById('answer5').textContent.includes(v)",arg=expected,timeout=5000)
        assert "#page=" in page.locator("#answer5 a").first.get_attribute("href")
        print(ticker,expected,flush=True)
    page.locator("#q5").fill("What were total assets in 2026?")
    page.locator("#submit5").click()
    page.wait_for_function("document.getElementById('answer5').textContent.includes('verify')",timeout=3000)
    if os.getenv("WEB_MODEL"):
        page.on("requestfailed",lambda req: print("Fail",req.url[:120],req.failure,flush=True))
        page.locator("#enable5").click()
        page.wait_for_function("document.querySelector('#enable5').innerText.includes('enabled') || document.querySelector('#status5').innerText.includes('unavailable')",timeout=210000)
        print(page.locator("#status5").inner_text(),flush=True)
        assert "enabled" in page.locator("#enable5").inner_text()
        page.locator('[data-company="AAPL"]').click()
        page.wait_for_function("!document.getElementById('submit5').disabled",timeout=125000)
        print(page.locator('#answer5').inner_text()[:250])
        assert "391,035" in page.locator('#answer5 strong').inner_text(timeout=2000)
    browser.close()
