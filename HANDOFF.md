# Handoff

_Last updated: 2026-11-23_

## This session

- **deploy.bat fixed.** The server crashed on startup with `ModuleNotFoundError: No module named 'flask'`. `.venv` had `waitress` but not `flask`, and `deploy.bat` only checked for `waitress`. It now checks for both and installs whichever is missing. Flask 3.1.3 is now installed in `.venv`. Verified: the frontend builds, the server starts, and Tailscale Serve is up at `http://100.77.201.75:18723/` and `https://pavlik.tail580e35.ts.net/`.
- **Added [RULES.md](RULES.md):** short commits with no co-author lines, ask clarifying questions, keep this file updated. **[CLAUDE.md](CLAUDE.md)** imports it so Claude Code loads the rules automatically.
- **Reviewed the uncommitted `google_trends_ml.ipynb` changes.** The code is unchanged; the only difference is saved outputs from a clean run on 2026-11-04 at 20:55, on the GPU with no errors. The earlier Claude session did not make this run (it executed into a scratchpad copy). The results match the notebook's own text. In the initial run, Pabebe Girls' test period is all zeros, so its skill is NaN. In the improved run, ARIMA beats naive on Sana All (+12.9%) and Pabebe Girls (+4.7%), and MLP beats it on Sana All weekly (+18.2%). Nothing beats naive on Never Grow Old.

- **2026-11-28: "site can't be reached" right after deploy.bat.** The server was not broken; it was still loading torch/scipy/pandas before binding the port, while deploy.bat had already printed the URLs. deploy.bat now says to wait for the `Tagatrend on ...` line.

- **2026-11-28: results assessment (from `data/models/*/metrics.json`).** The trained ensemble is not clearly better than zero-shot TimesFM. It beats TimesFM on only 6/14 daily and 5/16 weekly terms, and weekly MAE is 6.75 vs 6.73. Rise-phase skill is about 0 (daily +0.5%, weekly +8%). The newest terms do worst: Trentahin is negative for the ensemble in both daily and weekly, and Never Grow Old and Werpa are negative daily. The 80% bands cover 72-73% overall and 61% in the daily rise phase. Sana All supplies 27% of the scored daily rows. Arctic Shift (arctic-shift.photon-reddit.com) has `/api/{posts,comments}/search/aggregate?aggregate=created_utc&frequency=day` for daily mention counts, and monthly dumps on Academic Torrents (2005-06 to 2026-10). Keyword search on titles and comment bodies needs a `subreddit`. It could replace the planned Shreddit scraper for historical backfill. No decision taken yet.
- **2026-11-28: Arctic Shift feasibility check.** Every keyword search in r/Philippines timed out ("Timeout. Maybe slow down a bit"): full-history counts, one-month comment searches and one-year post searches. An r/CasualPH monthly count also timed out. Plain date-window queries do work. r/Philippines has about 1.7-3.9M comments per year (2018-2025, from `/api/time_series?key=r/Philippines/comments/count`). Approach: download date windows around each term's Google Trends peak (or the dumps) and search the text locally. Context: this is an internship capstone. The owner's proposal ("Taglish_NLP MAIN DOCS.pdf", not in the repo) plans Phases A-D: registry, Google Trends backbone, social-media text, annotation with local LLMs. So far only Phase B and forecasting are built.
- **2026-11-28: scope and plan.** The internship ends 2026-12-11. The owner's scope has moved to Google Trends plus ML forecasting; NLP and annotation are out for now. Test pull, PH, 2016-2024 monthly, 5 terms in one request on a shared scale. Peaks: Lodi 100, Sana All 68, Budol 40, Marites 29, Forda 12. YouTube search (`gprop="youtube"`) is too thin to use: all zero or near zero except Sana All. A 10-day plan was proposed to the owner and is awaiting approval: evaluation rigor, more terms including ones that fizzled, shared-scale league table, lifecycle-level prediction targets, optional Reddit lead-lag, write-up.

## State

- `google_trends_ml.ipynb` still has its uncommitted outputs; waiting on the owner's decision. If it is committed, update line 105 of `docs/tagatrend_documentation.md` (and the .docx), which says the notebook "has no saved outputs".
- `uv` is not on PATH, so `deploy.bat` falls back to `pip`.
- `.venv` runs Python 3.11.9, but the README says to use 3.12. It works for now.

## Next steps

- Decide whether to commit or discard the notebook outputs (recommended: commit).
