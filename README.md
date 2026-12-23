# ChronoAI — Automated University Timetable Optimizer (B01)

A local Streamlit application for importing, editing, optimizing and repairing university timetables. Built as a working development prototype for UMT Introduction to AI CCP.

## Setup in VS Code (Windows)
1. Extract the ZIP. Open the **ChronoAI** folder itself in VS Code.
2. Install Python 3.11 or 3.12 and Python extension. Open Terminal > New Terminal (PowerShell).
3. Create and install into a virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If Python 3.11 is installed instead, change the first command to `py -3.11`. On Linux/macOS use `python3 -m venv .venv`, then `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/python -m streamlit run app.py`.

Open the displayed local URL (usually http://localhost:8501). Click Load sample timetable to explore, then Schedule optimizer > Find conflict-free schedule. Use Repair schedule to block one room or instructor on one day. Apply a complete proposed schedule only after review. My timetable permits adding required sessions/preferences, and exporting CSV and weekly calendar events.

## AI file import
- CSV/XLSX/XLS/DOCX with recognizable course, section, faculty, room, day, start and end headers work through local structured table extraction. PDF uses text and table detection; scanned PDF and images use OCR. TXT supports text extraction.
- Install Tesseract OCR separately for images/scanned pages and add its installation directory to PATH, then restart VS Code. Check `tesseract --version`.
- For free-form layouts, install Ollama locally from its official site and run `ollama pull qwen2.5:3b`. Ensure its server is running; test `ollama list`. If needed, run `ollama serve` in a separate terminal. This is optional and requires a model download and enough RAM. Use the model name in the app. No API key is needed for localhost. Never choose a cloud model for private timetable documents.
- Example prompt: “Extract only Section A8 from the second page. Preserve course, faculty, room, day and exact start/end times.” Choose AI prompt mode and review every row before confirming. Structured mode supports section filtering only.
- No extraction is guaranteed on every layout. Legacy .doc, arbitrary binary files and badly scanned images are unsupported. AI may miss or misread entries. Validate against original.
- Use authorized data only. There is no authentication or persistent shared database; session data stays in local Streamlit process and CSV gives durable storage.

## Course alignment
* CSP: variables = required sessions; domain = available day/start/room; hard constraints = no overlapping faculty, section or room, and resource unavailability.
* Heuristic search: minimum remaining values, degree tie-break, preference-ordered options, branch-and-bound; 15,000 node / 3 second search budget (best feasible result, not guaranteed global optimum).
* Utility-based decisions: lexicographically maximize scheduled sessions then retain preferred day (6 points), time (4) and room (2).
* Independent exploration: pandas, document extraction and OCR, local Ollama structured response, calendar export.
* Baseline: deterministic first-fit greedy, same domains and hard constraints, no preference optimization.

## Evidence and reproduction
Run `python -m pytest -q` from project folder (or `.\.venv\Scripts\python.exe -m pytest -q`). Results in evaluation/ use synthetic sample, not actual UMT records. Check completion as well as conflicts and preference satisfaction. Timings vary. No external AI model is needed for core scheduling/tests; local LLM integration needs an installed model and has not been live-tested here.

## Reference documentation
- https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader
- https://docs.ollama.com/quickstart
- https://pymupdf.readthedocs.io/
- Instructor repository reference: https://github.com/omerfarooq223/ospilot-agent (study as a team; not copied here).

## Before submission
Use real authorized sample layouts, evaluate import accuracy, expand tests, review architecture, implement any required missing scope, and record genuine individual contributions. Create an accessible GitHub repo with at least 20 substantive commits by all three students during development; no fabricated history. Submit repository ZIP and link and 2–3 minute recorded demo. Individual live viva required. This prototype is not a completed institutional system.
