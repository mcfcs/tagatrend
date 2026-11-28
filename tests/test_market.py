import numpy as np
import pandas as pd
import pytest

from tagatrend import market


def frame(columns, days=30, start="2026-10-01"):
    index = pd.date_range(start, periods=days, freq="D")
    return pd.DataFrame({k: np.asarray(v, dtype=float) for k, v in columns.items()}, index=index)


def test_batches_put_the_anchor_in_every_request():
    groups = market.batches(["a", "b", "c", "d", "e", "f"], "c", size=4)
    assert groups == [["c", "a", "b", "d", "e"], ["c", "f"]]
    assert all(len(g) <= 5 for g in groups)


def test_combine_rescales_each_batch_on_its_anchor():
    anchor = np.linspace(10, 20, 30)
    first = frame({"anchor": anchor, "x": anchor * 2})
    second = frame({"anchor": anchor / 4, "y": anchor / 4 * 3})  # same truth, Google's scale / 4
    combined = market.combine([first, second], "anchor")
    assert list(combined.columns) == ["anchor", "x", "y"]
    np.testing.assert_allclose(combined["y"], anchor * 3)


def test_combine_needs_the_anchor_in_both_batches():
    first = frame({"anchor": np.ones(30), "x": np.ones(30)})
    second = frame({"anchor": np.zeros(30), "y": np.ones(30)})
    with pytest.raises(ValueError):
        market.combine([first, second], "anchor")


def test_normalize_puts_the_busiest_week_at_100():
    out = market.normalize(frame({"a": [5.0] * 30, "b": [0] * 20 + [40.0] * 10}))
    assert out.rolling(7, min_periods=1).mean().max().max() == pytest.approx(100)


def test_quote_flags_a_rally_and_its_numbers():
    rising = np.r_[np.full(20, 10.0), np.linspace(10, 30, 10)]
    row = market.quote("x", frame({"x": rising})["x"])
    assert row["status"] == "Rallying"
    pts, pct = row["change"]["7d"]
    assert pts > 0 and pct > market.MOVE_PCT
    assert row["off_high_pct"] == 0.0 and row["high_date"] == "2026-10-30"
    assert len(row["spark"]) == len(row["daily"]) == 30


def test_quote_halts_a_ticker_below_googles_threshold():
    row = market.quote("x", frame({"x": np.r_[np.zeros(29), 1.0]})["x"])
    assert row["status"] == "Halted"


def test_percent_change_is_withheld_from_a_tiny_base():
    jump = np.r_[np.zeros(23), np.full(7, 3.0)]
    row = market.quote("x", frame({"x": jump})["x"])
    pts, pct = row["change"]["7d"]
    assert pct is None and pts == pytest.approx(3.0)
    assert row["status"] == "Rallying"


def test_candles_are_monday_to_sunday_ohlc():
    # 2 Nov 2026 is a Monday.
    daily = frame({"x": np.arange(14.0)}, days=14, start="2026-11-02")["x"]
    assert market.candles(daily) == [["2026-11-02", 0.0, 6.0, 0.0, 6.0],
                                      ["2026-11-09", 7.0, 13.0, 7.0, 13.0]]


def test_composite_starts_at_100():
    f = frame({"a": np.linspace(10, 20, 30), "b": np.linspace(10, 5, 30)})
    level = market.composite(f, ["a", "b"])
    assert level[0][1] == 100 and len(level) == 30


def test_league_table_shares_add_up():
    league = frame({"a": [100.0] * 5, "b": [50.0] * 5, "c": [0, 0, 10.0, 0, 0]}, days=5)
    rows = market.league_table(league)
    assert [r["slug"] for r in rows] == ["a", "b", "c"]
    assert sum(r["attention_share_pct"] for r in rows) == pytest.approx(100, abs=0.05)


def test_pull_league_remeasures_small_terms(monkeypatch):
    # A big anchor, a mid-sized term m, and a tiny term t that rounds to 0 next to the big anchor.
    truth = {"sana_all": np.full(10, 100.0), "m": np.full(10, 15.0), "t": np.full(10, 0.4)}

    def fake(entries, window, tag, raw_dir=None):
        slugs = [e["slug"] for e in entries]
        top = max(truth[s].max() for s in slugs)
        return frame({s: np.round(100 * truth[s] / top) for s in slugs}, days=10)

    monkeypatch.setattr(market, "pull_batch", fake)
    league = market.pull_league([{"slug": s, "query": s} for s in truth], log=lambda m: None)
    # Next to the big anchor it rounds to 0; beside m it reads 3/100 of 15, within Google's rounding.
    assert league["t"].mean() == pytest.approx(0.4, abs=0.1)


def test_build_board_ranks_and_counts():
    entries = [{"slug": s, "query": s.title(), "ticker": s.upper()} for s in ("a", "b")]
    f = frame({"a": np.linspace(5, 40, 30), "b": np.zeros(30)})
    board = market.build_board(f, entries, related={"a": {"drifted": True}})
    assert [t["slug"] for t in board["tickers"]] == ["a", "b"]
    assert board["counts"]["Halted"] == 1 and board["tickers"][0]["drifted"]
    assert board["as_of"] == "2026-10-30" and len(board["dates"]) == 30


def test_targets_skip_halted_and_dead_tickers():
    class Fake:
        def forecast(self, series, freq):
            q = np.full(28, 5.0)
            return {"dates": [f"d{i}" for i in range(28)], "models": {"Ensemble": [q - 1, q, q + 1]}}

    rows = [{"slug": "live", "status": "Steady", "price": 12.0},
            {"slug": "dead", "status": "Sliding", "price": 0.01},  # crashed to zero: no target
            {"slug": "quiet", "status": "Halted", "price": 0.2}]
    out = market.targets({"live": None}, rows, Fake(), log=lambda m: None)
    assert list(out) == ["live"]
    assert out["live"]["target"] == 5.0 and out["live"]["low"] == 4.0 and out["live"]["high"] == 6.0
