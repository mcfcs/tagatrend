# Handoff

_Last updated: 2026-11-23_

## This session

- **deploy.bat fixed.** The server crashed on startup with `ModuleNotFoundError: No module named 'flask'`. `.venv` had `waitress` but not `flask`, and `deploy.bat` only checked for `waitress`. It now checks for both and installs whichever is missing. Flask 3.1.3 is now installed in `.venv`. Verified: the frontend builds, the server starts, and Tailscale Serve is up at `http://100.77.201.75:18723/` and `https://pavlik.tail580e35.ts.net/`.
- **Added [RULES.md](RULES.md):** short commits with no co-author lines, ask clarifying questions, keep this file updated.

## State

- `google_trends_ml.ipynb` has uncommitted changes that were already there before this session. They were left as they are.
- `uv` is not on PATH, so `deploy.bat` falls back to `pip`.
- `.venv` runs Python 3.11.9, but the README says to use 3.12. It works for now.

## Next steps

- Decide whether to commit or discard the notebook changes.
- Optional: add a `CLAUDE.md` that imports `RULES.md` so AI agents load the rules automatically.
