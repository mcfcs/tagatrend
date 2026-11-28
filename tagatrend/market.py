"""The trend market: every term as a ticker, priced on one shared scale.

Google scales each request to its own 0-100, so two terms are only comparable when they are
in the same request (at most five). Every batch here carries one anchor term; each batch is
rescaled so its anchor matches the first batch's, which puts all terms on one scale.

- Live board: the last 90 days of daily interest (Google's "today 3-m"), refreshed daily.
  Price is the trailing 7-day mean; 100 is the busiest 7 days of any listed term in the window.
- League table: the whole history (monthly, 2004 on) on one scale, with a second anchor for
  terms too small to register next to the first. "Attention" is the area under that curve.
"""
import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import BACKBONE_START, END_DATE, PROCESSED_DIR, RAW_DIR

MARKET_DIR = PROCESSED_DIR / "market"   # committed: the latest board and league table
MARKET_RAW = RAW_DIR / "market"         # every batch response, by pull date
for directory in (MARKET_DIR, MARKET_RAW):
    directory.mkdir(parents=True, exist_ok=True)

LIVE_ANCHOR = "marites"    # Evergreen with steady daily volume, so every batch can align on it.
LEAGUE_ANCHOR = "sana_all"
BATCH = 4                  # Terms per request besides the anchor (Google's limit is five).
PRICE_DAYS = 7
HALT_LEVEL = 0.5           # A 90-day high under this is below Google's reporting threshold.
MIN_BASE = 0.5             # Percent changes from a base under this are not meaningful.
MOVE_PCT = 25              # A 7-day move this big is a rally or a slide.
SMALL_PEAK = 3             # League terms peaking under this get re-measured on the second anchor.


def batches(slugs, anchor, size=BATCH):
    others = [s for s in slugs if s != anchor]
    return [[anchor, *others[i:i + size]] for i in range(0, len(others), size)] or [[anchor]]


# Rescale each batch so its anchor matches the first batch's, then join them into one frame.
def combine(frames, anchor):
    ref = frames[0][anchor]
    parts = [frames[0]]
    for frame in frames[1:]:
        col = frame[anchor].reindex(ref.index)
        shared = (ref > 0) & (col > 0)
        if shared.sum() < 3:
            raise ValueError(f"anchor {anchor} has too little overlap to align a batch")
        factor = ref[shared].sum() / col[shared].sum()
        parts.append(frame.drop(columns=anchor) * factor)
    return pd.concat(parts, axis=1)


def _clean(frame, columns):
    frame = frame.copy()
    frame.index = pd.to_datetime(frame.index)
    if "isPartial" in frame.columns:
        partial = frame.pop("isPartial").astype(str).str.lower() == "true"
        frame = frame.loc[~partial]
    frame.columns = columns
    return frame.apply(pd.to_numeric, errors="coerce").fillna(0).astype(float)


# One batch request, cached under data/raw/market so a rerun the same day costs nothing.
def pull_batch(entries, window, tag, raw_dir=MARKET_RAW):
    from .fetch import request_batch
    key = hashlib.sha1("|".join(e["query"] for e in entries).encode()).hexdigest()[:10]
    path = Path(raw_dir) / f"{tag}_{key}.csv"
    if path.exists():
        return pd.read_csv(path, index_col=0, parse_dates=True)
    frame = _clean(request_batch([e["query"] for e in entries], window), [e["slug"] for e in entries])
    frame.to_csv(path)
    return frame


# The last 90 days of daily interest for every entry, on one scale (busiest 7-day mean = 100).
def pull_live(entries, today=None, log=print):
    by_slug = {e["slug"]: e for e in entries}
    anchor = LIVE_ANCHOR if LIVE_ANCHOR in by_slug else entries[0]["slug"]
    tag = f"live_{today or date.today():%Y-%m-%d}"
    frames = []
    for group in batches(list(by_slug), anchor):
        log(f"  live: {', '.join(by_slug[s]['query'] for s in group)}")
        frames.append(pull_batch([by_slug[s] for s in group], "today 3-m", tag))
    return normalize(combine(frames, anchor))


def normalize(frame):
    peak = frame.rolling(PRICE_DAYS, min_periods=1).mean().max().max()
    return frame * (100 / peak) if peak > 0 else frame


# Whole-history monthly interest on one scale. Terms that peak under SMALL_PEAK next to the
# first anchor are measured again beside a mid-sized second anchor and converted back.
def pull_league(entries, log=print):
    by_slug = {e["slug"]: e for e in entries}
    window = f"{BACKBONE_START} {END_DATE}"
    frames = []
    for group in batches(list(by_slug), LEAGUE_ANCHOR):
        log(f"  league: {', '.join(by_slug[s]['query'] for s in group)}")
        frames.append(pull_batch([by_slug[s] for s in group], window, f"league_{END_DATE}"))
    league = combine(frames, LEAGUE_ANCHOR)
    peaks = league.max()
    small = [s for s in league if peaks[s] < SMALL_PEAK and s != LEAGUE_ANCHOR]
    mid = peaks[(peaks >= 8) & (peaks <= 30)]
    if small and len(mid):
        second = (mid - 15).abs().idxmin()
        log(f"  league: {len(small)} small terms re-measured against {by_slug[second]['query']}")
        frames = [pull_batch([by_slug[s] for s in group], window, f"league_{END_DATE}")
                  for group in batches(small, second)]
        fine = combine(frames, second)
        fine = fine * (league[second].sum() / fine[second].sum())
        league[small] = fine[small]
    return 100 * league / league.max().max()


def league_table(league):
    total = league.sum()
    rows = []
    for slug in league:
        series = league[slug]
        rows.append({"slug": slug, "peak": round(float(series.max()), 2),
                     "peak_month": f"{series.idxmax():%Y-%m}",
                     "attention_share_pct": round(float(100 * total[slug] / total.sum()), 2),
                     "last_12m": round(float(series.iloc[-12:].mean()), 3)})
    return sorted(rows, key=lambda r: -r["attention_share_pct"])


def _change(price, days):
    if len(price) <= days:
        return None, None
    now, base = float(price.iloc[-1]), float(price.iloc[-1 - days])
    pct = None if base < MIN_BASE else 100 * (now / base - 1)
    return now - base, pct


# Monday-to-Sunday candles from daily values: open, high, low, close.
def candles(daily):
    weeks = daily.resample("W-SUN")
    frame = pd.DataFrame({"o": weeks.first(), "h": weeks.max(), "l": weeks.min(), "c": weeks.last()})
    return [[f"{(end - pd.Timedelta(days=6)):%Y-%m-%d}", *(round(float(v), 2) for v in row)]
            for end, row in frame.dropna().iterrows()]


def status(price, pct7, pts7):
    if price.max() < HALT_LEVEL:
        return "Halted"
    if pct7 is None:  # The base is too small for a percentage: a full-point jump is a rally.
        return "Rallying" if pts7 is not None and pts7 >= 1 else "Steady"
    if pct7 >= MOVE_PCT:
        return "Rallying"
    if pct7 <= -MOVE_PCT:
        return "Sliding"
    return "Steady"


# The price: a trailing 7-day mean, one value per date (the first six average fewer days).
def prices(daily):
    return daily.rolling(PRICE_DAYS, min_periods=1).mean()


# One board row per ticker from the live frame (daily, shared scale).
def quote(slug, daily):
    price = prices(daily)
    pts1, pct1 = _change(price, 1)
    pts7, pct7 = _change(price, 7)
    pts30, pct30 = _change(price, 30)
    high = float(price.max())
    last = float(price.iloc[-1])
    return {
        "slug": slug, "price": round(last, 3),
        "change": {"1d": [pts1, pct1], "7d": [pts7, pct7], "30d": [pts30, pct30]},
        "high_90d": round(high, 3), "high_date": f"{price.idxmax():%Y-%m-%d}",
        "low_90d": round(float(price.min()), 3),
        "off_high_pct": None if high < MIN_BASE else round(100 * (last / high - 1), 1),
        "status": status(price, pct7, pts7),
        "spark": [round(float(v), 3) for v in price],
        "daily": [round(float(v), 2) for v in daily],
        "candles": candles(daily),
    }


# Equal-weight index of every trading ticker's price, 100 at the window's first day.
def composite(frame, trading):
    if not trading:
        return []
    prices = frame[trading].rolling(PRICE_DAYS, min_periods=1).mean()
    level = prices.sum(axis=1)
    level = 100 * level / level.iloc[0] if level.iloc[0] > 0 else level
    return [[f"{d:%Y-%m-%d}", round(float(v), 2)] for d, v in level.items()]


def round_change(change):
    return {k: [None if v is None else round(v, 3) for v in pair] for k, pair in change.items()}


# Forecast four weeks ahead from each trading ticker's live series with the production ensemble.
# The target is the forecast's last-7-day mean, comparable with the price.
def targets(frame, rows, forecaster, log=print):
    out = {}
    for row in rows:
        if row["status"] == "Halted" or row["price"] < 1:  # Too quiet now: zeros read as dropouts.
            continue
        try:
            result = forecaster.forecast(frame[row["slug"]], "daily")
        except Exception as error:  # A forecast is a bonus; the board works without one.
            log(f"  forecast {row['slug']}: {error}")
            continue
        q10, q50, q90 = (np.asarray(v) for v in result["models"]["Ensemble"])
        out[row["slug"]] = {
            "dates": result["dates"], "q10": q10.round(3).tolist(), "q50": q50.round(3).tolist(),
            "q90": q90.round(3).tolist(),
            "target": round(float(q50[-PRICE_DAYS:].mean()), 3),
            "low": round(float(q10[-PRICE_DAYS:].mean()), 3),
            "high": round(float(q90[-PRICE_DAYS:].mean()), 3),
        }
    return out


def build_board(frame, entries, forecasts=None, league=None, related=None, discoveries=None):
    by_slug = {e["slug"]: e for e in entries}
    rows = []
    for slug in frame:
        entry = by_slug[slug]
        row = quote(slug, frame[slug])
        row["change"] = round_change(row["change"])
        row.update({"ticker": entry["ticker"], "query": entry["query"], "kind": entry.get("kind"),
                    "group": entry.get("group"), "live": entry.get("live", False),
                    "forecast": (forecasts or {}).get(slug),
                    "league": next((r for r in league or [] if r["slug"] == slug), None),
                    "drifted": bool((related or {}).get(slug, {}).get("drifted"))})
        rows.append(row)
    trading = [r["slug"] for r in rows if r["status"] != "Halted"]
    counts = {s: sum(r["status"] == s for r in rows) for s in ("Rallying", "Steady", "Sliding", "Halted")}
    return {
        "as_of": f"{frame.index.max():%Y-%m-%d}", "start": f"{frame.index.min():%Y-%m-%d}",
        "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "anchor": by_slug.get(LIVE_ANCHOR, {}).get("query"),
        "dates": [f"{d:%Y-%m-%d}" for d in frame.index],
        "composite": composite(frame, trading), "counts": counts,
        "tickers": sorted(rows, key=lambda r: -r["price"]),
        "discoveries": discoveries or [],
    }


def save_board(board, out_dir=MARKET_DIR):
    path = Path(out_dir) / "board.json"
    path.write_text(json.dumps(board, ensure_ascii=False), encoding="utf-8")
    return path


def load_board(out_dir=MARKET_DIR):
    path = Path(out_dir) / "board.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
