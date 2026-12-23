# System flow
```mermaid
flowchart TD
 A[Manual course/session preferences] --> D[Editable normalized records]
 B[Document upload] --> C[Table extraction / text / OCR]
 C --> L[Optional local LLM or structured section filter]
 L --> D
 D --> E[Human review and validation]
 E --> F[Active timetable]
 F --> G[CSP domains and overlap constraints]
 H[Rooms, teaching days, outage] --> G
 G --> I[MRV heuristic / branch and bound]
 G --> J[Greedy baseline]
 I --> K[Utility and feasible proposal]
 J --> M[Benchmark metrics]
 K --> M
 K --> N[Review and apply]
 N --> F
 F --> O[Weekly view, CSV, ICS]
```
Data schema: course, section, faculty, room, day, start, end. Each row is one session. Time stored as HH:MM, converted to integer minutes for overlap checks.
