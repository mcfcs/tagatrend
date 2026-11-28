"""The meaning check: what people searched alongside a term, at its peak and in each later wave.

A Google Trends term counts every reason anyone typed it. Lodi's 2022-24 wave was an online
casino and Forda's 2026 wave was a person, not the slang. Comparing the related searches of
each later wave with those of the main peak flags a wave that is about something else.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import analysis
from .config import BACKBONE_START, END_DATE, PROCESSED_DIR, RAW_DIR
from .fetch import TrendsError, request_related

# Words that say nothing about which meaning a search is after.
STOPWORDS = {
    "meaning", "tagalog", "in", "ng", "sa", "ang", "na", "ni", "mga", "what", "is", "the", "a",
    "of", "to", "and", "for", "english", "translation", "means", "mean", "definition", "ibig",
    "sabihin", "word", "ba", "ko", "mo", "ka", "at",
}
DRIFT_OVERLAP = 0.15  # A later wave sharing under 15% of the peak's words is about something else.


# The words of a list of related searches, minus the term's own words and filler.
def words(queries, term):
    own = set(term.lower().split())
    found = set()
    for query, _ in queries:
        for word in str(query).lower().replace("-", " ").split():
            word = word.strip(".,?!'\"()")
            if len(word) > 1 and word not in STOPWORDS and word not in own:
                found.add(word)
    return found


# Jaccard overlap between two word sets; None when either side has no words to compare.
def overlap(a, b):
    if not a or not b:
        return None
    return len(a & b) / len(a | b)


# The windows to check: all time, the main peak (+/- 2 months), and up to three later waves.
def check_windows(monthly, year=None, end=END_DATE):
    from .series import peak_month
    end_ts = pd.Timestamp(end)
    peak = peak_month(monthly, year)
    windows = [("All time", pd.Timestamp(BACKBONE_START), end_ts),
               ("Peak", peak - pd.DateOffset(months=2), peak + pd.DateOffset(months=3) - pd.Timedelta(days=1))]
    waves = [w for w in analysis.resurgences(monthly) if pd.Timestamp(w["date"]) > peak + pd.DateOffset(months=6)]
    for wave in sorted(waves, key=lambda w: -w["level"])[:3]:
        month = pd.Timestamp(wave["date"])
        windows.append((f"Wave {month:%b %Y}", month - pd.DateOffset(months=1),
                        month + pd.DateOffset(months=2) - pd.Timedelta(days=1)))
    ordered = windows[:2] + sorted(windows[2:], key=lambda w: w[1])
    floor = pd.Timestamp(BACKBONE_START)
    return [(label, max(start, floor), min(stop, end_ts)) for label, start, stop in ordered]


# Related searches for one window, cached in data/raw like every other Google response.
def load_related(slug, query, start, end, raw_dir=RAW_DIR, refresh=False):
    path = Path(raw_dir) / f"{slug}_related_{start:%Y-%m-%d}_{end:%Y-%m-%d}.json"
    if path.exists() and not refresh:
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved.get("query") == query:
            return saved
    try:
        result = request_related(query, f"{start:%Y-%m-%d} {end:%Y-%m-%d}")
    except TrendsError as error:
        if "rate limited" in str(error):
            raise
        result = {"top": [], "rising": []}  # Too little volume for Google to list any.
    saved = {"query": query, **result,
             "extracted_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    path.write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")
    return saved


# Score each later wave against the peak and write <slug>_related.json.
def summarize(term, pulled):
    peak_words = None
    rows = []
    for label, start, end, result in pulled:
        found = words(result["top"] + result["rising"], term)
        if label == "Peak":
            peak_words = found
        share = overlap(found, peak_words) if label.startswith("Wave") else None
        rows.append({"label": label, "start": f"{start:%Y-%m-%d}", "end": f"{end:%Y-%m-%d}",
                     "top": result["top"][:10], "rising": result["rising"][:10],
                     "overlap_with_peak": share,
                     "drift": share is not None and share < DRIFT_OVERLAP})
    return {"query": term, "windows": rows, "drifted": any(r["drift"] for r in rows)}


def check_term(entry, monthly, out_dir=PROCESSED_DIR, raw_dir=RAW_DIR):
    pulled = [(label, start, end, load_related(entry["slug"], entry["query"], start, end, raw_dir))
              for label, start, end in check_windows(monthly, entry.get("year"))]
    report = summarize(entry["query"], pulled)
    report["checked_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (Path(out_dir) / f"{entry['slug']}_related.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report
