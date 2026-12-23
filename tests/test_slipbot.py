import threading
import time

import uvicorn

import bot
import site_app
from rules import check_bet, settle


def test_settlement():
    assert settle("result", "home", 2, 1)
    assert settle("result", "draw", 0, 0)
    assert settle("total", "over", 2, 1)
    assert settle("total", "under", 1, 1)


def test_safety_rules():
    assert check_bet("a", 100, {}) is None
    assert check_bet("a", 100, {"a": 100}) == "duplicate"
    assert check_bet("b", 501, {}) == "stake limit"
    assert check_bet("c", 100, {"a": 500, "b": 500}) == "total limit"


def test_bot_never_double_bets(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # keeps test files out of your project
    server = uvicorn.Server(uvicorn.Config(site_app.app, port=8765, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.1)
    try:
        first = bot.run("http://127.0.0.1:8765")
        second = bot.run("http://127.0.0.1:8765")
        assert first > 0
        assert second == 0
        assert len(site_app.BETS) == first
    finally:
        server.should_exit = True