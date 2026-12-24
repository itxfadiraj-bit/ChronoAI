# AI-assisted development record — ChronoAI

## 1. Tools and ethical use

ChatGPT was used as an AI coding assistant for planning, generating and reviewing source code, designing tests, debugging, and drafting documentation. VS Code, PowerShell, Git and GitHub were used by the student to integrate the code, run the application, execute tests and maintain development history. The project does not claim that all code was written manually. AI assistance is disclosed in accordance with the supplied CCP brief.

There are two different uses of AI:
- **Development assistance:** ChatGPT supported the implementation and verification workflow.
- **Runtime AI component:** an optional local Ollama model helps interpret timetable import requests. Its source-grounded implementation is integrated into main. Local model discovery was demonstrated; exact live preview rows were not independently recorded. The scheduling engine itself is a deterministic CSP search algorithm, not an LLM.

A human must understand, review and test AI-generated code. Uploaded files and model responses are untrusted data. Use synthetic or authorized inputs and never put secrets, private documents, databases or model files in public Git history.

## 2. Planning and acceptance criteria

The project selected B01 automated university timetable optimization. The requirement was expanded to include a premium local interface, manual scheduling, document import (including pictures), section/semester filtering, optional natural-language prompts, schedule repair, local storage and measurable evaluation.

The architecture separated the frontend, file parsing, constraint solver, persistence and evaluation. Acceptance criteria established during development:
- A validated manual or extracted session contains required course, section, weekday and increasing start/end times.
- An import can be previewed, edited and deliberately appended or replaced; changing the file invalidates earlier previews.
- A schedule respects room, section, instructor, duration, teaching-window and resource-availability constraints.
- Incomplete results are reported and cannot replace the workspace automatically.
- Repair explains which assignments are affected and changed.
- Timetable snapshots persist locally, with explicit overwrite/delete confirmation.
- Greedy and CSP are compared using identical cases, real benchmark measurements and completeness/validity checks.

## 3. Representative prompts and implementation record

The prompts below are paraphrased from the actual development requests and related implementation stages; they are not invented verbatim transcripts.

| Development stage | Representative request | AI-assisted change and verification |
|---|---|---|
| Project planning | Read the project titles and B01 requirements; build the project in Streamlit and guide me step by step in VS Code. | Planned modular architecture, repository structure, course concept mapping and incremental milestones. |
| Interface and manual entry | Make a premium app and allow a student to enter a timetable manually. | Streamlit dashboard, class forms, editing/deleting, duplicate prevention, weekly view and conflict detection. AppTest and engine tests. |
| Git and CI | Add meaningful commits and workflows alongside every development stage. | Branch-based development, pytest CI, pull-request checks, explicit push/merge instructions. Screenshots showed successful workflow checks. |
| Document import | Accept Excel, PDF, Word files and pictures, then let me specify which section of the timetable to import. | Local document extraction, OCR, normalized fields, weekly-grid parser, semester filtering, editable preview and duplicate handling. User demonstrated an A8 timetable with 11 sessions and one detected overlap. |
| Local prompt integration | Let a student explain the uploaded file through an AI prompt. Ollama takes a long time to download. | Added optional local model client, scoped source-record ID selection, local model discovery and strict JSON validation. Mocked responses were tested; local model discovery was demonstrated with qwen2.5:3b and the developer reported completing the scoped import retry. Exact result rows were not recorded. |
| Optimizer | Improve the schedule and remove conflicts without losing the original times unnecessarily. | Configurable CSP domains, MRV/degree heuristic, forward checking, weighted utility and search budget. User's six-session sample showed 6/6 scheduled, zero conflicts, 91.67% preferences retained and a budget-limited result. |
| Repair | Repair the timetable when an instructor or room is unavailable. | ResourceBlock, multiple full/partial-day blocks, affected-session analysis, default locking of unaffected sessions, changed-session report and tests. |
| Database and exports | Save timetables so they survive a restart; add Excel format. | SQLite transactions, named snapshots, confirmations, spreadsheet-safe CSV and formatted XLSX. Fresh-session persistence and export tests. |
| Benchmarking | Compare the optimizer with greedy and add performance charts and workflow. | Five synthetic cases, repeated trials, independent validation, summary and config output, dashboard and benchmark artifact workflow. User's laptop produced 30 measured trials. |
| Technical documentation | Complete the required repository documents while the model downloads. | Architecture flow, decision record, README, development rules, evaluation methodology, AI usage and reflection. Final model status and participant contributions remain explicitly identified. |

## 4. Observed challenges and corrections

| Issue | Response | Evidence / lesson |
|---|---|---|
| Shell prompt was accidentally copied as a command. | Explained that only the command after the PowerShell prompt should be entered. | Copying terminal display text is not the same as executing a command. |
| A long Git branch list appeared to hang. | Exit the pager with Q; use git --no-pager for diagnostics. | Git pager is expected behavior, not a program failure. |
| Tesseract installation/PATH issue caused an OCR test to skip. | Installed or located Tesseract, checked its version and added its actual installation directory to the current terminal PATH. | An optional OCR skip is not a solver failure; rerun configured tests. |
| OCR test font resource error on Windows. | Replaced platform-specific font dependency with a Pillow default font in the synthetic OCR fixture. | Portable tests need reproducible fixture assets. |
| An Excel timetable layout did not match generic table headers. | Added specific weekly-grid parsing and semester disambiguation; retained source review. | Layout assumptions require checking. A8 extraction was displayed by the user, not assumed from the parser alone. |
| Repair files appeared crossed out after a branch change; test count fell to 42. | Compared branches and found repair commits on GitHub main, while the local database branch was stale. Fetched and merged origin/main. | Repair tests returned; user reported resolving the last OCR skip. Do not recreate missing files before diagnosing branch history. |
| Ollama download was slow. | Continued deterministic scheduling, repair, database, evaluation and documentation while the optional model download progressed. | Core application should remain usable without a model. Actual local inference cannot be claimed based on a mock. |
| A schedule had zero conflicts but limited resources could not accommodate all classes. | Added an intentionally capacity-limited case and reported completeness, unassigned sessions and utility. | Zero conflicts alone is not a sufficient success metric. |

## 5. Verification evidence and boundaries

- Tests were developed for parser formats/normalization, OCR when installed, manual validation, import preview invalidation and duplicate handling, CSP hard constraints, time budgets, repair and outages, SQLite CRUD, literal spreadsheet strings, benchmark validation and Streamlit pages.
- The assistant's earlier dashboard checkpoint had 68 passing tests. After AI integration, the assistant environment reported 79 passing tests in 51.32 seconds (one dependency warning). On 24 December 2026, a Windows terminal screenshot recorded **79 passed in 52.98s** on the clean, synchronized main branch. No tests failed or skipped.
- The Windows CLI output supplied by the user recorded 30 trials across five scenarios. Both methods had zero output conflicts, and the capacity-limited case scheduled only one of three meetings. Preference and runtime measurements are retained in the evaluation outputs. This is scheduling evidence, not LLM accuracy.
- The local Ollama client was exercised with mocked HTTP responses and invalid IDs. A Windows UI screenshot showed local Ollama connected with one installed model, qwen2.5:3b. A request for Section A8 initially required semester disambiguation. The developer reported completing the corrected request; exact output rows and latency were not independently recorded. Mock tests are not proof of live accuracy.
- Git history counts and contributor identities must be verified from the actual repository, not fabricated. The final Windows screenshot shows 24 non-merge commits reachable from main before the final verification documentation update.

## 6. Human review before final submission

The final integrated main suite has been run successfully. Inspect the last CI run and benchmark artifacts, compare the model preview against the source and review constraints in the recorded and live demonstration. Record any additional actual outcomes without inventing results. Each team member should record their own genuine review, implementation or testing contributions in CONTRIBUTING.md and prepare to explain the full system individually.
