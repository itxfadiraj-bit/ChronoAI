# Architecture decisions
- Streamlit chosen for fast interactive Python UI and consistent local execution; tradeoff limited custom frontend controls compared to React.
- Custom CSP solver rather than OR-Tools so students can explain MRV, degree, branching and utility. Tradeoff: not ideal for very large institutions. Compare with OR-Tools in later development if useful.
- Use duration-preserving interval checks, not exact slot equality; adjacent lessons can share resources.
- Use a finite day/start/room domain (half-hour slots plus original start, between 08:00 and 19:00). Current repair block lasts one weekday; capacity, equipment and multi-week exceptions are future scope.
- Treat imported cells as untrusted data, not executable instructions. Local OCR and optional local LLM protect against unnecessary cloud transfers. Model output requires manual validation.
- A schedule that cannot assign all requested classes is shown as incomplete and cannot replace the active schedule.
- Session state instead of permanent multi-user database in prototype; CSV and calendar export.
