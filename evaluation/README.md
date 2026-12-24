# Reproducible scheduling evaluation

The assessment compares chronological first-fit greedy with the heuristic CSP optimizer. The evaluation is of scheduling quality and computational effort, not a prediction or classification accuracy score.

## Run locally

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m src.benchmark --repeats 3 --seconds-limit 1 --output-dir evaluation/runs
```

On Linux/macOS use the environment's Python executable. Five fixed synthetic cases, two algorithms and three repeats produce 30 trials. Both algorithms receive identical case constraints, duration, room/day choices and weights. Their trial order alternates. The time budget is one second per run in this protocol; the CSP node limit is 15,000. Domain creation and final measurement can slightly extend actual time beyond the search limit.

## Cases

| Case | Required sessions | Purpose |
|---|---:|---|
| clean | 4 | Already feasible preferences; verify original assignments can be retained. |
| sample_clashes | 6 | Built-in sample with two resource-overlap pairs. |
| congested | 12 | Many sessions competing for two rooms. |
| faculty_outage | 6 | Instructor 1 unavailable Monday; enforce blocked resource. |
| capacity_limited | 3 | One room and one slot; only one meeting can fit, intentionally incomplete. |

The outage benchmark tests the optimizer's full-day blocking constraint; the dedicated partial-day and multiple-block repair behavior is verified separately in repair tests. Do not interpret this suite as a measured benchmark of every repair scenario.

## Metrics

- **Conflicts:** number of overlapping, shared-resource session pairs. Count a pair once even if multiple resource types overlap.
- **Coverage:** scheduled / required (also report unassigned count and complete trials).
- **Preference satisfaction:** awarded day/start/room utility divided by the maximum possible utility across all requested sessions. Default weights 6/4/2. Unassigned meetings contribute zero.
- **Runtime:** measured wall-clock solve seconds; report median and range of repeated trials. Rounded values can display 0.0000 for very fast operations.
- **Search effort:** candidate checks and algorithm-specific state counters. Greedy and CSP count states differently, so not directly comparable alone.
- **Validation:** independent demand, duration, resource/day/window, outage and overlap checks. A valid partial schedule is not a complete solution.
- **Proof/budget:** the search-limited flag is not proof of global optimality.

## Observed Windows demonstration

The developer ran the CLI and shared the result in the development conversation (24 December 2026). These are the observed medians, not hardcoded program outputs. Inspect the committed `runs/benchmark_trials.csv` and `runs/benchmark_summary.csv` for the exact machine-generated evidence.

| Case | Greedy / CSP scheduled | Greedy preference | CSP preference | Greedy median s | CSP median s |
|---|---|---:|---:|---:|---:|
| clean | 4/4 and 4/4 | 58.33% | 100.00% | 0.0011 | 0.0011 |
| sample_clashes | 6/6 and 6/6 | 33.33% | 91.67% | 0.0064 | 1.0000 |
| congested | 12/12 and 12/12 | 61.11% | 66.67% | 0.0021 | 0.5807 |
| faculty_outage | 6/6 and 6/6 | 19.44% | 80.56% | 0.0066 | 1.0000 |
| capacity_limited | 1/3 and 1/3 | 33.33% | 33.33% | 0.0000 | 0.0001 |

All displayed output conflict counts were zero. Four cases completed in all three runs of each algorithm; the fifth was deliberately incomplete (zero complete runs, two sessions unassigned). CSP improved the observed preference score in the first four scenarios and tied in the capacity-limited case. It was slower in most cases. Search limits and timing vary. These synthetic results do not prove dominance, optimality or institutional-scale feasibility.

## Final integrated regression

On 24 December 2026, the Windows developer ran the full suite on clean, synchronized main: 79 passed in 52.98 seconds, with no skipped or failed tests. The main history contained 24 non-merge commits before this final documentation update. See [final_verification.md](final_verification.md). This is separate from the 30-trial benchmark and is not a live-model accuracy result.

## Files and CI

- runs/benchmark_trials.csv: one row per actual run, including validation issues and completeness.
- runs/benchmark_summary.csv: grouped trial statistics.
- runs/benchmark_config.json: case inputs, policy, machine information and limits.
- Earlier benchmark.csv, greedy_schedule.csv, optimized_schedule.csv and test_results.txt, if retained, are historical initial-development evidence, not results for the current benchmark suite.
- The dedicated benchmark.yml GitHub Actions workflow generates fresh synthetic reports and uploads them as downloadable artifacts. The general CI workflow runs automated tests.

Do not overwrite or cherry-pick benchmark numbers to make the optimizer look better. Rerun the full suite, retain real output and explain limitations. Do not use confidential university timetable data in public benchmark artifacts.
