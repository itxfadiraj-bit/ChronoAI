# ChronoAI — Automated University Timetable Optimizer

**UMT | Introduction to Artificial Intelligence | Complex Computing Problem (CCP) | B01**

ChronoAI is a local, interactive university timetable planning application. It imports and edits weekly class sessions, identifies resource conflicts, proposes a constraint-satisfying schedule, repairs disruptions, stores named snapshots, and evaluates the optimizer against a chronological first-fit greedy baseline.

## Problem statement

University schedules contain competing demands for rooms, instructors, sections, teaching days and time windows. Manually resolving overlaps or responding to a suddenly unavailable instructor or classroom can disrupt many classes. The system addresses the problem of assigning a day, start time and room to each required session while preserving its course, section, instructor and duration. It first seeks to schedule as many required sessions as possible, then prefers existing assignments where feasible.

ChronoAI is an educational decision-support prototype, not an official university scheduling authority. Users must verify resource availability and review every proposed change before applying it.

## Features and development status

| Feature | Behavior |
|---|---|
| Overview and My timetable | Weekly view, manual add/edit/delete, bulk edit, duplicate prevention and overlap detection. |
| Smart document import | Reads supported tables and text; previews, filters and validates sessions before saving. |
| Local OCR | Tesseract extracts text from images and scanned PDF pages; recognized entries require review. |
| Schedule optimizer | Configurable CSP domains, time windows, room choices, preference weights and search budget. |
| Intelligent repair | Full-day or partial-day room/faculty unavailability; multiple blocks; impact analysis and proposed changes. |
| Saved timetables | Named SQLite snapshots, explicit overwrite/load/delete confirmations; no automatic save of workspace edits. |
| Downloads | CSV, formatted Excel (class list and weekly view), calendar (.ics), and repair/evaluation reports. |
| Evaluation | Repeated greedy/CSP trials, independent constraint validation, comparison charts and CSV evidence. |
| GitHub Actions | Main test CI and a dedicated synthetic benchmark workflow; confirm final branch checks on GitHub. |
| Optional AI prompt | The integrated local Ollama assistant selects source-row IDs and validates responses. The Windows app detected the installed qwen2.5:3b model. A live request correctly required semester disambiguation; the developer reported completing the retry, but the exact resulting rows were not independently recorded. Structured filters and rule-based text requests do not require Ollama. |

The import implementation also includes an experimental local raw-text LLM fallback for documents without recognizable rows. Its outputs are unverified and must not be confused with source-grounded selection. Both require source review before saving. The core CSP engine, repair, storage and evaluation do not use an LLM.

## Technology stack

| Component | Technology |
|---|---|
| Application | Python 3.11/3.12, Streamlit, pandas, Altair |
| Scheduling | Custom CSP search, MRV, degree heuristic, forward checking and utility bounds |
| Document handling | pandas/openpyxl/xlrd, python-docx, PyMuPDF, Pillow, Tesseract OCR |
| Optional prompt assistant | Local Ollama with a small installed local model (e.g. qwen2.5:3b) |
| Database | Python standard-library SQLite |
| Export | CSV, openpyxl XLSX, iCalendar text |
| Testing and automation | pytest, Streamlit AppTest, Git and GitHub Actions |

## Quick start (Windows, VS Code)

1. Clone the repository or extract the source ZIP. Open the **ChronoAI** root folder in VS Code, not an individual Python file.
2. Install Python and open a PowerShell terminal inside the project folder.
3. Create a virtual environment and install the dependencies.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If Python 3.11 is installed, use `py -3.11` instead. If the virtual environment already exists, reuse it. Open the local URL printed by Streamlit (usually http://localhost:8501). Keep the server terminal running; press Ctrl+C to stop it.

### Linux/macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

### Optional OCR and local AI

- Install Tesseract separately. Verify `tesseract --version`. On Windows add the actual installation directory to PATH. If it is installed at the common path and the current terminal cannot find it, run `$env:Path += ";C:\Program Files\Tesseract-OCR"` for that terminal. Restart VS Code after making a permanent PATH change.
- For optional local AI, install Ollama, then run `ollama pull qwen2.5:3b` and `ollama list`. Model download can take time. Start the local service if necessary (Ollama application or `ollama serve` in a separate terminal).
- Use an installed local model. Do not expose the Ollama port publicly or send private timetable data to cloud models. The improved client uses the fixed loopback endpoint and rejects remote/cloud models.
- Only report successful live inference once verified on the actual machine. Rule-based import and scheduling remain usable without a model.

## User workflow

1. Click **Load sample timetable** or open **My timetable** and add entries.
2. For document import, choose **AI document import**, upload a supported file and click **Read document**. Inspect extracted text and detected sessions.
3. Choose **Structured filters** or **Text request (section / semester)**. Specify one semester if labels repeat, and choose the desired section. For a local LLM, select AI prompt (local Ollama), click Check AI connection, choose an installed model, enter a request and narrow the semester/section when necessary.
4. Click **Prepare preview**. Verify course, section, teacher, room, day and exact times. Correct missing values; choose append or replace and confirm saving.
5. In **Schedule optimizer**, provide actual available rooms/days, teaching hours, slot spacing, room-change permission, utility weights and search budget. Click **Find conflict-free schedule**. Review completeness, conflicts, preference breakdown and search-limit status. Apply only a complete, validated proposal.
6. In **Repair schedule**, configure at least one resource outage (all day or a time range). See affected sessions, preserve unaffected sessions by default, and review before applying a complete result.
7. In **Saved timetables**, save a named snapshot. A later session can preview and reload it after confirmation. Export through My timetable or saved snapshot controls.
8. In **Evaluation**, choose synthetic scenarios or the active timetable and run the comparison. This is read-only; it does not modify the workspace.

### Accepted inputs

CSV, XLSX, XLS, DOCX, PDF, TXT, PNG, JPG/JPEG, WEBP and BMP. Limits include 20 MB per upload, 25 PDF pages, 10,000 rows per parsed table and 35 million pixels per OCR image before resizing. Legacy DOC and arbitrary binary files are unsupported. A structured import requires recognizable columns or a supported weekly grid.

The weekly-grid parser specifically recognizes a university-style layout where columns G–L represent Monday–Saturday and unmarked 1–7 clock values are interpreted as PM. This is a layout assumption, not a universal timetable rule. Review the original document. Section labels can repeat across semesters, so the user must disambiguate before import. OCR may return text without valid timetable rows; use manual entry when necessary.

### Data model

One record is one class meeting, not one entire subject.

```csv
course,section,faculty,room,day,start,end
Artificial Intelligence,A8,Instructor 1,R101,Monday,09:00,10:15
```

Course, section, weekday and valid increasing start/end times are required. Faculty and room may be unspecified for a personal draft, but optimization/repair require known resources. Import can carry semester metadata for filtering; the active lesson schema has seven fields.

## Course concept mapping

| Course concept | Working implementation | Verification |
|---|---|---|
| Constraint satisfaction (CSP) | Each session is a variable; legal assignments form its finite domain. Hard constraints prevent overlapping instructor, room or section assignments and preserve durations, availability and teaching hours. | `src/engine.py`, `test_advanced_scheduler.py` |
| Informed/heuristic search | MRV selects the variable with the smallest remaining domain; degree breaks ties in optimization, value ordering prefers retained assignments, forward checking removes incompatible candidates, branch-and-bound prunes noncompetitive branches. | `solve()`, `repair_schedule()`, benchmark trial counters |
| Rational / utility-based decisions | Maximize assigned count first, then preference utility; repair additionally maximizes unchanged original assignments before utility. The default weights are day 6, start 4, room 2. | `SchedulePolicy`, `preference()`, repair tests and benchmark results |

**Independent exploration:** the project implements OCR/document parsing, SQLite transactional snapshots and formatted calendar/spreadsheet exports beyond the core solver. Document processing is evaluated on synthetic tests and an authorized timetable layout; OCR is imperfect. SQLite persists locally, not across independently hosted users. Students should identify which techniques were unfamiliar and explain their learning during the viva. The optional local LLM is a component of import, not the scheduling algorithm.

See [FLOW.md](FLOW.md) for data flow and [DECISIONS.md](DECISIONS.md) for alternatives, trade-offs and detailed algorithms.

## Evaluation and testing

Run the suite with the same executable used by the app:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
.\.venv\Scripts\python.exe -m src.benchmark --repeats 3 --seconds-limit 1 --output-dir evaluation/runs
```

The benchmark executes 30 measured trials: 5 fixed synthetic scenarios × 2 algorithms × 3 repeats. Both methods use identical case constraints; the evaluation includes impossible capacity to demonstrate that zero conflicts do not necessarily mean complete scheduling. See [evaluation/README.md](evaluation/README.md) and the generated trial/summary/config files for actual results. On 24 December 2026, the integrated Windows main branch was up to date with origin/main, its working tree was clean, it had 24 non-merge commits, and the full regression suite reported **79 passed in 52.98 seconds** (no skips or failures). See [final verification](evaluation/final_verification.md). The source-grounded AI tests use mocked local model responses, not live model accuracy testing.

## Project structure

```text
ChronoAI/
  app.py                        Streamlit views and integration
  src/
    engine.py                   Lesson, constraints, CSP and repair
    importer.py                 File parsing and OCR
    import_workflow.py          Scope, previews and duplicate handling
    ai_assistant.py             Source-grounded local AI
    storage.py                  SQLite snapshots
    exports.py                  Safe CSV and XLSX exports
    benchmark.py                Synthetic cases, metrics and CLI
  tests/                        Backend and Streamlit AppTest cases
  samples/timetable.csv         Synthetic demonstration input
  evaluation/                   Measured results and reproduction guide
  .github/workflows/            Test CI and benchmark automation
  .streamlit/config.toml        Local UI settings
  requirements.txt              Python dependencies
  .env.example                  Non-secret configuration example
  AGENTS.md                     Development and safety rules
  DECISIONS.md                  Technical decisions
  FLOW.md                       Architecture and data flow
  AI_USAGE.md                   AI-assisted development record
  CONTRIBUTING.md               Verified individual contributions
  REFLECTION.md                 Challenges, lessons and limitations
```

## Privacy, limitations and safe operation

The app is designed for a trusted local single-user computer. Named snapshots are stored in `.chronoai/timetables.sqlite3` by default and excluded from Git. The optional process environment variable `CHRONOAI_DB_PATH` selects a different database path. Snapshot files are not encrypted by this application. Never commit private files, databases, credentials, model binaries, virtual environments or personal information. Do not deploy the shared SQLite store publicly without authentication and per-user isolation.

Search is budget-bounded. A feasible result may not be globally optimal, and an incomplete result cannot replace the active schedule. Room capacity, equipment requirements, institutional approval, multi-week exceptions, travel times and actual university-wide policies are not modeled. Large domains may exceed safety limits. Calendar export contains floating local weekly events for 16 occurrences from a selected Monday, not an official academic holiday calendar. Import and AI extraction need human review.

## Final submission checklist

- Integrated source-grounded AI and verified local model discovery. Compare the live preview with the source during the recorded demonstration; no quantitative LLM accuracy is claimed.
- Verify final main branch CI, reproducible tests, synthetic benchmark files and meaningful commit history.
- Confirm team details and real contributions in CONTRIBUTING.md; do not invent participation.
- Submit repository ZIP, accessible GitHub link and approximately 2–3 minute recorded working demonstration. Bring the runnable system for compulsory live demo and individual viva. A slide deck and paid deployment are not required by the supplied brief.

Repository: https://github.com/itxfadiraj-bit/ChronoAI

## Reference resources

- Streamlit: https://docs.streamlit.io/
- Python SQLite: https://docs.python.org/3/library/sqlite3.html
- PyMuPDF: https://pymupdf.readthedocs.io/
- Tesseract: https://tesseract-ocr.github.io/
- Ollama: https://docs.ollama.com/
- GitHub Actions artifacts: https://docs.github.com/en/actions/tutorials/store-and-share-data
- Instructor-provided organization reference (not copied): https://github.com/omerfarooq223/ospilot-agent
