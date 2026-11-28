"""The meaning check: related searches at each term's peak and later waves.

    python scripts/check_meaning.py              # every catalog term without a report
    python scripts/check_meaning.py lodi forda   # only these (re-checked)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tagatrend.catalog import TRENDS  # noqa: E402
from tagatrend.config import PROCESSED_DIR  # noqa: E402
from tagatrend.fetch import TrendsError  # noqa: E402
from tagatrend.related import check_term  # noqa: E402
from tagatrend.series import read_series  # noqa: E402

wanted = set(sys.argv[1:])
for entry in TRENDS:
    slug = entry["slug"]
    if wanted and slug not in wanted:
        continue
    if not wanted and (PROCESSED_DIR / f"{slug}_related.json").exists():
        continue
    monthly = read_series(slug, "monthly")
    if monthly is None:
        print(f"{entry['query']}: no monthly series; build it first")
        continue
    try:
        report = check_term(entry, monthly)
    except TrendsError as error:
        print(f"{entry['query']}: {error}")
        continue
    for row in report["windows"]:
        top = ", ".join(q for q, _ in row["top"][:4]) or "(too little data)"
        flag = "  <- about something else" if row["drift"] else ""
        print(f"{entry['query']} | {row['label']}: {top}{flag}")
