# Handoff

_Last updated: 2026-11-23_

## This session

- **deploy.bat fixed.** The server crashed on startup with `ModuleNotFoundError: No module named 'flask'`. `.venv` had `waitress` but not `flask`, and `deploy.bat` only checked for `waitress`. It now checks for both and installs whichever is missing. Flask 3.1.3 is now installed in `.venv`. Verified: the frontend builds, the server starts, and Tailscale Serve is up at `http://100.77.201.75:18723/` and `https://pavlik.tail580e35.ts.net/`.
- **Added [RULES.md](RULES.md):** short commits with no co-author lines, ask clarifying questions, keep this file updated. **[CLAUDE.md](CLAUDE.md)** imports it so Claude Code loads the rules automatically.
- **Reviewed the uncommitted `google_trends_ml.ipynb` changes.** The code is unchanged; the only difference is saved outputs from a clean run on 2026-11-04 at 20:55, on the GPU with no errors. The earlier Claude session did not make this run (it executed into a scratchpad copy). The results match the notebook's own text. In the initial run, Pabebe Girls' test period is all zeros, so its skill is NaN. In the improved run, ARIMA beats naive on Sana All (+12.9%) and Pabebe Girls (+4.7%), and MLP beats it on Sana All weekly (+18.2%). Nothing beats naive on Never Grow Old.

- **2026-11-28: "site can't be reached" right after deploy.bat.** The server was not broken; it was still loading torch/scipy/pandas before binding the port, while deploy.bat had already printed the URLs. deploy.bat now says to wait for the `Tagatrend on ...` line.

## State

- `google_trends_ml.ipynb` still has its uncommitted outputs; waiting on the owner's decision. If it is committed, update line 105 of `docs/tagatrend_documentation.md` (and the .docx), which says the notebook "has no saved outputs".
- `uv` is not on PATH, so `deploy.bat` falls back to `pip`.
- `.venv` runs Python 3.11.9, but the README says to use 3.12. It works for now.

## Next steps

- Decide whether to commit or discard the notebook outputs (recommended: commit).
