# Rules

Rules for anyone (human or AI agent) working in this repo.

## Commits

- Commit every relevant change as you go. Leave unrelated working-tree changes alone.
- Keep commit messages short: one line, imperative, no body unless it is essential.
- No `Co-Authored-By` trailers or other AI attribution in commits or PRs.

## Tests

- Run the tests before every commit; do not commit with a failing test:
  - Python: `.venv/Scripts/python -m pytest` (from the repo root).
  - Frontend: `cd web && npm test` (and `npm run build`, which type-checks).
- New or changed logic gets a test in the same commit: `tests/` for Python, `web/src/**/*.test.ts(x)` for the frontend.
- Tests never call Google Trends or need the GPU. Fake the response (monkeypatch) instead.
- A UI change is checked in a real browser at desktop and phone widths before it is called done.
- If a test fails because the test was wrong, fix the test and say so in the handoff; never weaken a test just to make it pass.

## Working style

- Always ask clarifying questions before starting when a request is ambiguous, underspecified, or has more than one reasonable reading.

## Handoff

- At the end of every session, write or update [HANDOFF.md](HANDOFF.md): what changed, the current state, open issues, and next steps. Commit it with the rest of the work.
