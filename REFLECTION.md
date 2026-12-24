# Project reflection — ChronoAI

This technical reflection summarizes the actual development and verification observed so far. Before submission, each team member should add their own genuine lessons and final demo findings rather than invent personal experiences.

## Problem and complexity

A university timetable is more than a calendar display. Every meeting competes for instructor, section and room availability; different durations and overlapping intervals matter. A timetable might be free of overlapping pairs simply because some required meetings were never assigned. That is why the engine treats coverage and hard constraints as primary, and preferences as a secondary optimization objective.

The project evolved from manual entry and a simple schedule comparison toward a configurable CSP solver, outage-aware repair, document import, persistent snapshots and reproducible evaluation. This separate-module design made it possible to test the solver independently of the user interface and optional language model.

## Challenges encountered and what they revealed

**1. Real timetable formats are inconsistent.** A generic row-based importer initially could not interpret the uploaded weekly university grid. Detecting the specific day columns and time conventions, plus separating repeated sections by semester, addressed the observed format. The broader lesson is that parsing assumptions must be shown to the user and checked against the source. OCR may still misread times or names.

**2. Feasibility and preference are different.** Hard constraints prevent overlaps and preserve duration; weighted utility rewards preferred day/start/room. The optimizer must not discard required sessions to improve its preference percentage. In repair, maintaining unaffected assignments matters because a feasible global reorganization can still be unnecessarily disruptive.

**3. Search speed and quality compete.** MRV and forward checking reduce unnecessary work, but a Python search can still face a large domain. A time/node budget bounds search effort and returns a feasible incumbent when one is available. A best-found result is not a mathematical proof of optimality just because conflicts are zero.

**4. Local tools have setup dependencies.** Tesseract must be installed and discoverable in PATH. A font assumption broke a synthetic OCR test on Windows and was replaced by a portable fixture. Ollama's model download was slow, motivating a design in which structured imports and scheduling can work without a model.

**5. Branch synchronization matters.** After switching to a new database branch, repair files and tests appeared missing because the local branch did not contain the latest merged GitHub main. Comparing branch logs and merging from origin/main restored the missing work. This demonstrated why checking branch identity and status is safer than recreating files or deleting history.

**6. Persistence introduces data responsibility.** SQLite makes named timetables survive session restart without a separate database server. Explicit replacement confirmations and Git exclusions protect against common accidental actions. It does not provide public multi-user security; local saved data should remain private.

## What the evaluation showed

The student ran the five-case benchmark with three trials per method. In the six-session overlapping sample, both greedy and CSP scheduled all six meetings with zero output conflicts. The observed preference scores were 33.33% for greedy and 91.67% for CSP. The median solve times were approximately 0.0064 s and 1.0000 s respectively on that laptop. The difference demonstrates a measured quality/time trade-off, not a universal performance claim.

The intentionally limited-capacity case achieved zero conflicts but scheduled only one of three meetings. This is a valid partial solution, not a successful complete timetable. Reporting completeness, budget flags and independent validation alongside preference and speed prevents misleading conclusions. See the stored benchmark trials and evaluation guide.

## AI-assisted development lessons

ChatGPT produced and reviewed substantial portions of the source, test and documentation content. Integrating that work required running the application, interpreting errors, resolving dependencies, inspecting Git history and verifying actual behavior. AI-generated code cannot be assumed correct solely because it looks plausible; examples of branch mismatch, OCR portability and incomplete schedule handling motivated explicit diagnostics and tests.

The optional source-grounded local AI component is designed to select existing source record IDs instead of inventing class details. Mocked model-response tests verify the protocol and guards. Final integration was verified on the clean main branch with 79 passing tests. The Windows UI detected qwen2.5:3b and rejected an ambiguous request until a semester was specified. The developer reported completing the corrected request; exact model-selected rows and latency remain unrecorded. The LLM does not replace the deterministic CSP algorithm.

## Limitations and future improvements

- Add room capacity, equipment, instructor preferences, travel time, academic holidays, rotation weeks and institution-specific policies only when real requirements are provided.
- Evaluate larger authorized or anonymized instances and compare another solver (such as OR-Tools CP-SAT) under identical constraints; the current evidence does not establish university-wide scalability.
- Build a labeled import evaluation set and measure missing/extra/incorrect rows and OCR accuracy instead of assuming perfect extraction.
- Verify local model behavior and document limitations concerning scope, incomplete selections, latency and malformed responses.
- Add authentication and per-user data isolation before any shared public deployment; local snapshots are not a production service.
- Consider additional accessible interface refinements and export options after the core functionality is verified.

## Final reflection to be completed by both members

Each member should record a short truthful account of what they personally implemented, reviewed or tested, one technical challenge they investigated, the evidence of their work and one improvement they would make. The final Windows suite and local model discovery are recorded in evaluation/final_verification.md. Verify the actual model preview against its source and inspect the final CI run before submitting. Planned contributions do not count as completed work until performed.
