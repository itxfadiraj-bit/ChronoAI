# ChronoAI — System architecture and data flow

## 1. Component architecture

The Streamlit frontend orchestrates the user workflow. Scheduling, parsing, storage and evaluation remain independent Python modules. The solver works on validated Lesson values, not raw uploaded documents or LLM prose.

```mermaid
flowchart LR
    U["Student or timetable planner"] --> UI["Streamlit UI - app.py"]
    UI --> I["File intake - importer.py"]
    I --> N["Tables, PDF text, OCR and normalization"]
    N --> F["Scope and duplicate checks - import_workflow.py"]
    F -. "Optional local prompt" .-> A["Source-row selection - ai_assistant.py"]
    A -. "Candidate IDs only" .-> F
    F --> R["Editable review and validation"]
    UI --> M["Manual class-session forms"]
    M --> R
    R --> W["Active workspace - list of Lesson"]
    W --> S["Constraint optimizer and repair - engine.py"]
    S --> P["Validated proposed assignments"]
    P -->|"Explicit apply, complete result only"| W
    W --> DB["Named snapshots - storage.py / SQLite"]
    DB -->|"Confirmed load"| W
    W --> E["CSV, XLSX, ICS and weekly view"]
    W --> B["Read-only evaluation - benchmark.py"]
    T["Synthetic scenarios"] --> B
    B --> G["Greedy vs CSP metrics and charts"]
    G --> X["CSV / JSON trial evidence"]
```

The integrated optional source-grounded model is tested with mocked responses. Local model discovery was demonstrated with qwen2.5:3b on Windows. The experimental raw-text fallback does not provide the same source-ID guarantees and requires explicit review. Structured import is independent of both.

## 2. Input-to-workspace pipeline

```mermaid
flowchart TD
    A["Upload document or create manual class"] --> B{"Input route"}
    B -->|"Manual"| V["Validate required fields and time range"]
    B -->|"Upload"| C["Check extension and upload limit"]
    C --> D["Parse tables / text / OCR"]
    D --> E{"Recognized rows?"}
    E -->|"No"| H["Show extracted text; correct source or enter manually"]
    E -->|"Yes"| F["Choose semester and section"]
    F --> G["Build editable preview"]
    G --> V
    V --> J{"Valid rows and confirmed action?"}
    J -->|"No"| K["Show errors; do not replace workspace"]
    J -->|"Yes"| L["Append or replace; skip exact duplicates"]
    L --> W["Active Lesson records and revision"]
    W --> Q["Weekly view and conflict report"]
```

Each source row is normalized to course, section, faculty, room, weekday, start and end. Missing optional resource fields are carried as blank or unknown until verified; the optimizer will not treat TBA as a real resource. The upload token uses a SHA-256 hash of file name and contents to invalidate obsolete import previews. Semester and section scope matter because repeated labels may refer to different cohorts. An editable preview and confirmation guard against involuntary replacement.

Structured mode recognizes column aliases and the supported weekly-grid layout. OCR uses grayscale, autocontrast, optional upscaling and a local Tesseract subprocess; images are processed using temporary files. The fixed grid convention (G-L = Monday-Saturday; unmarked 1-7 = PM) must be checked against the document.

### Prompt assistant (integrated)

1. Scope already parsed candidates by semester and section, including labels inferred from user request.
2. Reject an oversized candidate set (more than 40) and contradictory/ambiguous selection instead of silently truncating. The prompt/input character limits are 2,000 and 16,000.
3. Send numbered source records and a JSON schema request to a fixed local Ollama endpoint; reject cloud model names/remote tags and HTTP redirects.
4. Validate that the model returns only a unique list of valid integer IDs.
5. Select the corresponding unchanged source rows; never trust generated times or instructor names as facts. Show the source count and editable preview, require review before save.
6. If the input contains only raw OCR text without recognizable rows, source-row selection cannot create a verified record. Experimental raw-text extraction, if offered, requires explicit source verification; otherwise use manual entry.

## 3. CSP formulation and optimizer

Let each required class meeting be a variable X_i. Its domain D_i consists of (day, start, room) assignments. Course, section, instructor and original duration are fixed.

Hard constraints:
- For two meetings on the same day, intervals overlap when start_i < end_j **and** start_j < end_i.
- Overlapping meetings cannot share any section, known instructor or room.
- Day, room and complete duration must lie in the allowed teaching domain.
- A blocked room or faculty member cannot be assigned while unavailable.
- When the room is locked, only that existing room is allowed.

The domain uses a configurable time interval and includes the original start time where valid. Example: 08:00–19:00, 30-minute slots. Unknown resources prevent reliable university-wide optimization.

The preference utility for an assigned meeting is:

`u_i = w_day * same_day + w_time * same_start + w_room * same_room`

Defaults: w_day=6, w_time=4, w_room=2. The objective is lexicographic: maximize the number assigned, then sum of preference utility. Unassigned classes earn zero. The maximum possible preference score is the total weight multiplied by the number of requested classes. A percentage is a utility measure, not prediction accuracy.

```mermaid
flowchart TD
    A["Active required sessions + real rooms/days/policy"] --> B["Build legal domains"]
    B --> C["Generate initial feasible incumbent"]
    C --> D["Choose MRV variable; degree tie-break"]
    D --> E["Try high-utility legal assignment"]
    E --> F["Forward-check remaining domains"]
    F --> G{"Can branch beat incumbent?"}
    G -->|"Yes"| D
    G -->|"No"| H["Backtrack / consider skip if partial"]
    H --> I{"Budget or proof reached?"}
    I -->|"No"| D
    I -->|"Yes"| J["Best found output + metrics"]
    J --> K{"All sessions assigned and validated?"}
    K -->|"Yes"| L["User review then explicit apply"]
    K -->|"No"| M["Report missing sessions; do not apply"]
```

Pseudocode is illustrative: the implementation maintains a feasible incumbent at each node, prunes using count and upper utility, and uses the search-limit flag to distinguish a bounded result from a completed proof.

## 4. Intelligent repair

Repair starts from a timetable and one or more ResourceBlock values. A block contains resource type (room/faculty), resource name, weekday and optional start/end. It identifies original conflicts, unavailable resources, illegal days and original assignments outside the teaching window. Unaffected sessions are locked by default; explicitly unlocking them allows wider changes.

Repair searches legal assignments compatible with fixed sessions, giving priority to:
1. Maximum assigned sessions.
2. Maximum unchanged original assignments.
3. Maximum weighted preference utility.

The response includes affected and changed sessions, original/proposed assignments, reasons, unassigned IDs, outage violations and completeness. A budget-limited result is reported as such; an incomplete proposal cannot replace the active timetable.

## 5. Local storage and export

The UI maintains an active list of Lesson values and a revision counter. A confirmed save creates a named SQLite snapshot. The database has a timetables table and an ordered sessions table linked by a foreign key. A transaction saves or explicitly overwrites the name and its session rows atomically. Deletion cascades only within the selected snapshot; it does not change active workspace rows. Loading a snapshot increments the revision and clears obsolete scheduling/import previews.

CSV and XLSX exports use normalized values, neutralize risky spreadsheet formulas and preserve text. Excel contains class sessions and a weekly view. ICS produces 16 weekly occurrences from a user-selected Monday. These files are local copies; the app does not automatically publish them to an institutional calendar.

## 6. Evaluation pipeline

```mermaid
flowchart LR
    A["Fixed synthetic case or active timetable"] --> B["Identical constraints and weights"]
    B --> C["Chronological first-fit greedy"]
    B --> D["Heuristic CSP"]
    C --> E["Independent verification"]
    D --> E
    E --> F["Raw trials"]
    F --> G["Median quality and solve time; worst coverage/conflicts"]
    G --> H["UI charts and CSV"]
    F --> I["CLI reports and config"]
    I --> J["GitHub benchmark artifacts"]
```

Both methods receive the same inputs, room/day domain, time budget and utility weights. Candidate checks, node counts, solve time, output conflicts, coverage, valid/complete flags and proof/budget flags are recorded. Independent validation checks demand, duration, allowed resources/days/windows and overlaps. The capacity-limited case deliberately cannot schedule all sessions; zero conflicts must never be reported as a complete solution in this case.

## 7. Boundaries and error handling

No authorization system or shared public database is implemented. The app is a local educational planner. It does not change university systems automatically. Inputs may contain inconsistent data; import review is required. Optimization is bounded and cannot guarantee feasibility under insufficient resources. The app detected the local model and correctly required the semester for an ambiguous section. Verify the actual preview rows against the original source in the submission demo.
