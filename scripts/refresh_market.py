"""Refresh the trend market: pull the last 90 days on one scale, forecast, write board.json.

    python scripts/refresh_market.py              # the daily refresh (about 20 Google requests)
    python scripts/refresh_market.py --league     # also redo the whole-history league table
    python scripts/refresh_market.py --no-discover --no-forecast

The server does the same once a day on its own when it runs with --prod.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tagatrend import service  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--league", action="store_true", help="Re-pull the whole-history league table")
parser.add_argument("--no-discover", action="store_true", help="Skip the rising-searches scan")
parser.add_argument("--no-forecast", action="store_true", help="Skip the four-week targets")
args = parser.parse_args()

board = service.refresh_market(league=args.league, discover=not args.no_discover,
                               forecast=not args.no_forecast)
counts = ", ".join(f"{n} {s.lower()}" for s, n in board["counts"].items())
print(f"Board as of {board['as_of']}: {len(board['tickers'])} tickers ({counts}); "
      f"{len(board['discoveries'])} rising lookups.")
for row in board["tickers"][:10]:
    pct = row["change"]["7d"][1]
    print(f"  {row['ticker']:<5} {row['price']:7.2f}  7d {'—' if pct is None else f'{pct:+.0f}%'}  {row['status']}")
