# Team contributions — ChronoAI

The project is being developed by a two-member team. The team reports that the course instructor allowed groups of two. The supplied written brief uses a three-member format, so retain the instructor's approval for assessment if requested.

| Member | Completed work reported at this checkpoint | Remaining responsibilities (planned, not yet credited) |
|---|---|---|
| Fahad Ali | Primary student developer. Defined project requirements, integrated AI-assisted source and tests in VS Code, managed Git branches/commits/workflows and pull requests, troubleshot installation and branch issues, demonstrated document import and optimizer, ran the 30-trial benchmark, installed and connected Ollama, resolved the final app merge conflict using the combined code, and demonstrated a clean main branch with 24 non-merge commits and 79 passing tests. | Record the demo, verify the final CI status and compare the live AI preview against its source. |
| Erva Farooq | Team member. No completed technical contribution has been reported at this checkpoint. | Independent reproducibility testing, OCR/import ground-truth review, repair edge-case testing, documentation verification and demo preparation. Record actual results and any own code/documentation changes once performed. |

No contribution percentage is assigned without evidence. The plan above is a division of remaining work, not a claim that it is already complete. Student roll numbers are reserved for the university submission rather than this public repository.

## Suggested concrete verification tasks

### Independent installation and import check
- Use a separate clean checkout and environment. Follow README setup instructions.
- Run the tests with skip reasons, verify OCR installation, and record the command output and date.
- Compare structured import from a synthetic spreadsheet or authorized anonymized timetable against manually verified session rows. Record missing, extra and incorrect sessions.
- If Ollama is available, verify the source-grounded prompt output against the candidate rows. Document actual behavior, including failure cases.

### Scheduling and repair review
- Create a small conflict case and verify section, faculty and room overlap detection.
- Create a room outage or partial-day instructor outage, check unchanged sessions and resource violations, and verify incomplete schedules cannot be applied.
- Run the five-case benchmark independently. Compare the obtained results against prior reports without replacing or selectively omitting results.
- Report a reproducible issue if found; contribute an appropriate test, fix or documentation correction through the member's own account.

### Documentation and demo
- Verify README installation steps and architecture description against the actual final code.
- Prepare a concise demo of real input → review → optimized schedule → outage repair → evaluation. Both team members should be able to explain algorithm choices and limitations independently.
- Update the contribution evidence below after each actual contribution.

## Contribution evidence

| Member | Evidence / link | Status |
|---|---|---|
| Fahad Ali | Repository history, shared development screenshots and benchmark outputs | Work reported and observed, including final Windows regression and main history count. Individual commit authors can be inspected in Git. |
| Erva Farooq | Add actual commit/PR links, test report or reviewed changes when completed | Pending |

## Development process

1. Clone the repository and use an individual GitHub account.
2. Create a feature, fix or documentation branch for a meaningful task.
3. Implement or review the change, run appropriate tests and document results.
4. Submit a focused commit and pull request; verify automated checks before merging.
5. Update this record truthfully with the completed task, date and evidence.

Do not create empty commits, use another person's account, fabricate contributor history, or claim equal completed implementation without supporting evidence. Both team members are responsible for understanding the full project and participating genuinely in the final viva.
