import json
import sys
from pathlib import Path

import pytest

from tagatrend import catalog, market, service

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))
import app as server  # noqa: E402


def test_catalog_slugs_and_tickers_are_unique():
    slugs = [t["slug"] for t in catalog.TRENDS]
    tickers = [t["ticker"] for t in catalog.TRENDS]
    assert len(set(slugs)) == len(slugs) and len(set(tickers)) == len(tickers)
    assert all(1 <= len(t) <= 4 and t.isupper() for t in tickers)
    assert {t["kind"] for t in catalog.TRENDS} <= {"slang", "meme", "fad", "news"}


def test_make_ticker():
    assert catalog.make_ticker("Bardagulan") == "BRDG"
    assert catalog.make_ticker("ok") == "OK"
    assert catalog.make_ticker("Aeiou") == "AEIO"


@pytest.fixture
def client():
    server.app.config.update(TESTING=True, MARKET_AUTO=False)
    return server.app.test_client()


def test_trends_list_carries_tickers(client):
    body = client.get("/api/trends").get_json()
    assert body["trends"] and all("ticker" in t and "kind" in t for t in body["trends"])


def test_unknown_term_is_a_json_404(client):
    response = client.get("/api/trends/not_a_term")
    assert response.status_code == 404 and "error" in response.get_json()


def test_market_serves_the_saved_board(client, monkeypatch, tmp_path):
    board = {"as_of": "2026-11-27", "built_utc": "2026-11-29T00:00:00+00:00", "tickers": [], "counts": {}}
    (tmp_path / "board.json").write_text(json.dumps(board), encoding="utf-8")
    monkeypatch.setattr(market, "load_board", lambda out_dir=None: board)
    body = client.get("/api/market").get_json()
    assert body["board"]["as_of"] == "2026-11-27" and body["refreshing"] is False


def test_market_is_a_404_before_the_first_refresh(client, monkeypatch):
    monkeypatch.setattr(market, "load_board", lambda out_dir=None: None)
    assert client.get("/api/market").status_code == 404


def test_market_refresh_is_rate_limited(client, monkeypatch):
    monkeypatch.setattr(service.MARKET, "age_hours", lambda: 0.2)
    response = client.post("/api/market/refresh")
    assert response.status_code == 429 and "hour" in response.get_json()["error"]


def test_market_refresh_starts_a_job(client, monkeypatch):
    calls = []
    monkeypatch.setattr(service.MARKET, "age_hours", lambda: 30.0)
    monkeypatch.setattr(service.MARKET, "start", lambda force=False: calls.append(force) or True)
    assert client.post("/api/market/refresh").get_json()["started"] and calls == [True]
