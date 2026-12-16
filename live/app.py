"""Public FY2024 demo. One bounded CPU worker with an evidence-only fallback."""
import asyncio
import json
import logging
import multiprocessing as mp
import time
from typing import Any
from multiprocessing.process import BaseProcess
from multiprocessing.connection import Connection
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field
from .engine import TABLES, URLS, load_model, retrieve, resolve, select

LOG = logging.getLogger("uvicorn.error")


def worker(channel: Connection) -> None:
    model = load_model()
    channel.send("ready")
    while True:
        question, rows = channel.recv()
        channel.send(select(model, question, rows))


class Runner:
    def __init__(self) -> None:
        self.busy = False
        self.ready = False
        self.process: BaseProcess | None = None
        self.next_try = 0.0

    def stop(self) -> None:
        if self.process is not None:
            self.process.terminate()
            self.process.join(1)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(1)
            self.channel.close()
            self.process = None
        self.ready = False

    def check(self) -> bool:
        if self.busy:
            return self.ready
        if self.process is not None and not self.process.is_alive():
            self.stop()
        if self.process is None and time.monotonic() >= self.next_try:
            ctx = mp.get_context("spawn")
            self.channel, other = ctx.Pipe()
            self.process = ctx.Process(target=worker, args=(other,), daemon=True)
            self.process.start()
            other.close()
            self.next_try = time.monotonic() + 30
            self.deadline = time.monotonic() + 240
        if self.process and not self.ready:
            if time.monotonic() > self.deadline:
                self.stop()
            elif self.channel.poll():
                try:
                    self.ready = self.channel.recv() == "ready"
                except EOFError:
                    self.stop()
        return self.ready

    async def predict(
        self, question: str, rows: list[dict], timeout: float = 15
    ) -> tuple[dict | None, str]:
        if self.busy:
            return None, "busy"
        if not self.check():
            return None, "warming"
        self.busy = True
        try:
            self.channel.send((question, rows))
            if not await asyncio.to_thread(self.channel.poll, timeout):
                self.stop()
                return None, "timeout"
            result = resolve(self.channel.recv(), rows, question)
            return result, "answered" if result else "insufficient"
        except asyncio.CancelledError:
            self.stop()
            raise
        except Exception:
            self.stop()
            LOG.warning('{"event":"model_failed"}')
            return None, "failed"
        finally:
            self.busy = False


runner = Runner()


@asynccontextmanager
async def lifespan(app):
    runner.check()
    try:
        yield
    finally:
        runner.stop()


app = FastAPI(lifespan=lifespan)


class Query(BaseModel):
    ticker: str = Field(pattern=r"^[A-Z]{1,6}$")
    question: str = Field(min_length=3, max_length=300)


@app.get("/")
def home():
    html = Path("static/index.html").read_text()
    html = html.replace('<section id="v4">', Path("live/panel.html").read_text() + '<section id="v4">')
    return HTMLResponse(html.replace("https://raw.githubusercontent.com/naineshthummar/finance-assistant/main/", "/"))


@app.get("/companies.json")
def companies():
    return FileResponse("companies.json")


@app.get("/pilot/demo.json")
def demo():
    return FileResponse("pilot/demo.json")


@app.get("/health")
async def health() -> dict[str, Any]:
    return dict(ready=all(TABLES.values()) and set(TABLES)==set(URLS),
                model_ready=runner.check(), companies=len(TABLES), busy=runner.busy)


@app.post("/ask")
async def ask(query: Query) -> dict[str, Any]:
    start = time.monotonic()
    q = " ".join(query.question.split())
    if query.ticker not in TABLES or len(q)<3 or "<|" in q:
        raise HTTPException(422, "Choose a listed company and enter a question.")
    rows = retrieve(query.ticker, q)
    result, status = await runner.predict(q, rows) if rows else (None, "insufficient")
    elapsed = round(1000*(time.monotonic()-start))
    LOG.info(json.dumps(dict(event="query", ticker=query.ticker, status=status, ms=elapsed)))
    return dict(result=result, status=status, ms=elapsed, url=URLS[query.ticker], rows=rows)
