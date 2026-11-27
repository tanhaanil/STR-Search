# Assessment submission checks

Based on assessment-brief (1).pdf, pp. 2, 4–6.

- Part A: original records in SQLite; client-specific math; all four hard rules; goal-based ranking; explanations; four endpoints; feedback refresh; automated logic tests; rep screen. Backend verified with pytest, frontend still needs local verification.
- Part B: use feedback comments, call summaries and market data; signal-driven ranking, rep notes, market discovery and rationale. Implemented using deterministic rules, no runtime LLM.
- Stack: Next.js, TypeScript, React, Tailwind, FastAPI; local shadcn-style UI components and configuration. Verify registry components locally if strict shadcn provenance is required. SQLite permitted; Supabase optional and not included.
- Scope: no authentication, deployment, client portal or seed CRUD.
- Run `docker compose up --build`; verify localhost:3000 and localhost:8000/docs. Run `docker compose run --rm backend python -m pytest -q`.
- In frontend, run `npm ci`, `npx tsc --noEmit`, `npm run build`. These were not verified in the build environment.
- Publish public Git repo with frontend/backend/tests and short README. Review README in print view for the two-page limit; do not claim external research you did not do.
- Record about 10 minutes: 0–1 client summary; 1–2 recommended deal and math; 2–3 excluded reasons; 3–4 feedback refresh; 4–5 undecided client C-12 and market suggestions. 5–6 architecture and database; 6–7 hard rules and scoring; 7–8 messy data and Part B; 8–9 actual AI mistake (database loading) and correction; 9–10 tests, tradeoffs and next steps. Rehearse against a running app.
- Reply to assessment email with public repo and Loom or unlisted YouTube link; check both in a private browser. No recording or repository has been created by this package.
