# ChronoAI: development instructions

## Context and goal
B01 UMT Introduction to AI CCP: generate and repair feasible university weekly timetables using CSP, heuristic search and utility decisions; compare the result with greedy. This is educational local decision-support software, not an authorized university scheduling service.

## File boundaries
- app.py: Streamlit pages, session state, user confirmations and orchestration.
- src/engine.py: immutable Lesson, normalization assumptions, pure constraints, optimizer, repair, calendar export.
- src/importer.py and src/import_workflow.py: local file extraction, OCR, semester/section filtering and duplicate detection.
- src/ai_assistant.py: optional source-grounded local model client, when integrated. Do not replace deterministic constraint validation with LLM output.
- src/storage.py and src/exports.py: transactional local snapshots and safe data exports.
- src/benchmark.py: deterministic fixture cases, independent verification, comparable trial/summary generation.
- tests/: unit and Streamlit AppTest verification; samples/: synthetic inputs; evaluation/: measured output and methodology.

## Code and behavior conventions
- Preserve the seven-field Lesson schema. Validate required data and time intervals; use integer minutes for overlap checks. Do not silently change durations, instructors or section identity.
- No fabricated rooms or availability. Missing/TBA resources may be personal drafts but cannot authorize a university-wide schedule.
- Keep hard constraints independent from soft preference utility. Distinguish coverage from conflict count and global optimality from a budget-limited result.
- Do not apply partial or invalid proposals. Require deliberate confirmation for replacing or deleting data, snapshot overwrite and schedule application. Invalidate stale results when inputs change.
- Treat uploaded documents and prompt text as untrusted data. Never execute document content; do not route private timetable data to an external model. Source-grounded AI may select verified source records, not silently fabricate class details.
- Keep storage single-user and local unless authentication, access control and data isolation are implemented. Never expose private SQLite files, credentials, model binaries or raw personal timetable documents in Git or public artifacts.
- Use focused, meaningful commits, feature branches and pull requests. Do not fabricate contributor history or artificially split changes to meet a count.

## Validation
Run `python -m pytest -q -rs` from repository root after changes (Windows: `.\.venv\Scripts\python.exe -m pytest -q -rs`). The OCR test is skipped if Tesseract is unavailable; verify it on a configured machine. Use synthetic fixtures for automated tests. The local model protocol tests use mocks; mark live inference separately. Run the benchmark with `python -m src.benchmark --repeats 3 --seconds-limit 1 --output-dir evaluation/runs`; retain real trial evidence, not invented figures.

Update README, FLOW, DECISIONS and AI_USAGE when architecture changes. Report limitations, test failures, unresolved checks and real evidence. Do not change existing working features or unrelated files as part of a focused change.
