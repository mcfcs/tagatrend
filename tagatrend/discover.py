"""Find terms that are rising right now: the words Filipinos suddenly started looking up.

Google's "rising" related searches for lookup phrases ("meaning", "tagalog", "ibig sabihin")
list the queries whose volume grew most over the window. A new slang word shows up there as
"<word> meaning" days before it is big enough to stand out on its own. Many hits are ordinary
English words in the news, so a candidate is a lead for the meaning check, not a trend yet.
"""
import re

from .catalog import TRENDS
from .fetch import TrendsError, request_related

SEEDS = ["meaning", "tagalog", "ibig sabihin", "slang"]
WINDOWS = {"today 3-m": "90 days", "now 7-d": "7 days"}
# Lookup wording around the word itself, longest first so "meaning in tagalog" goes before "meaning".
FILLER = sorted(["meaning in tagalog", "in tagalog", "tagalog meaning", "meaning tagalog",
                 "ibig sabihin ng", "ibig sabihin", "ano ang", "what is", "what does", "meaning of",
                 "meaning", "tagalog", "english", "slang", "translate", "translation", "mean",
                 "word", "to"], key=len, reverse=True)


# The word being looked up in one related query, or None if nothing usable is left.
def strip_lookup(query):
    text = f" {query.lower()} "
    for phrase in FILLER:
        text = text.replace(f" {phrase} ", " ")
    text = " ".join(text.split())
    if not text or len(text) < 3 or len(text.split()) > 2 or re.search(r"\d", text):
        return None
    return text


# Rising lookups across seeds and windows, best first, minus terms already listed.
def candidates(results, known=None):
    known = {k.lower() for k in (known or [])}
    found = {}
    for (seed, window), rising in results.items():
        for query, value in rising:
            term = strip_lookup(query)
            if not term or term in known:
                continue
            row = found.setdefault(term, {"term": term, "growth_pct": 0, "seen_in": []})
            row["growth_pct"] = max(row["growth_pct"], int(value))
            row["seen_in"].append(f"“{query}” ({WINDOWS.get(window, window)})")
    return sorted(found.values(), key=lambda r: (-len(r["seen_in"]), -r["growth_pct"]))


def scan(seeds=SEEDS, windows=WINDOWS, log=print):
    results = {}
    for window in windows:
        for seed in seeds:
            try:
                results[(seed, window)] = request_related(seed, window)["rising"]
            except TrendsError as error:
                log(f"  discover {seed} {window}: {error}")
    return candidates(results, known=[t["query"] for t in TRENDS])
