import asyncio
import unittest
from unittest.mock import patch, AsyncMock, MagicMock

from live.app import Query, Runner, ask, home
from live.engine import retrieve, resolve, TABLES, URLS


class LiveTest(unittest.IsolatedAsyncioTestCase):
    def test_cells(self):
        self.assertEqual(set(TABLES), set(URLS))
        self.assertEqual(len(TABLES), 10)
        q = "What were total net sales in 2024?"
        rows = retrieve("AAPL", q)
        self.assertEqual(resolve("GET 1 2024", rows, q)["answer"], "391035 [AAPL FY2024, p.32]")
        for plan in ["GET 1 2023","GET 88 2024","NONE","RATIO 1 2024 1 2024"]:
            self.assertIsNone(resolve(plan,rows,q))
        self.assertIn(b'id="desk"',home().body)

    async def test_timeout(self):
        engine = Runner()
        engine.channel = MagicMock()
        engine.channel.poll.return_value = False
        with patch.object(engine, "check", return_value=True):
            self.assertEqual(await engine.predict("sales", [], timeout=.01), (None,"timeout"))
        self.assertFalse(engine.busy)
        engine.busy = True
        self.assertEqual(await engine.predict("sales", []), (None,"busy"))

    async def test_fallback(self):
        with patch("live.app.runner.predict",new=AsyncMock(return_value=(None,"failed"))):
            output = await ask(Query(ticker="NFLX", question="2024 operating income"))
        self.assertIsNone(output["result"])
        self.assertTrue(output["rows"])
        self.assertEqual(output["status"],"failed")
