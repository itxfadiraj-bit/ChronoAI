"""Reproducible, paired evaluation of greedy scheduling and heuristic CSP.

Run from the project root:
    python -m src.benchmark --repeats 3 --output-dir evaluation/runs
Default scenarios are synthetic and contain no student data.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import median

from src.engine import (
    DAYS, Lesson, SchedulePolicy, DEFAULT_POLICY, conflicts, minutes, solve,
)

ROOT = Path(__file__).resolve().parents[1]
ALGORITHMS = ("greedy", "optimized")


@dataclass(frozen=True)
class BenchmarkCase:
    name: str
    description: str
    rows: tuple[Lesson, ...]
    rooms: tuple[str, ...]
    days: tuple[str, ...]
    policy: SchedulePolicy = DEFAULT_POLICY
    blocked: tuple[tuple[str, str, str], ...] = ()


def _lesson(course, section, faculty, room, day="Monday",
            start="09:00", end="10:00"):
    return Lesson(course, section, faculty, room, day, start, end)


def demo_cases():
    """Fixed inputs: normal, overlapping, dense, outage and impossible cases."""
    clean = (
        _lesson("AI", "S1", "T1", "R1"),
        _lesson("CV", "S2", "T2", "R2"),
        _lesson("Algorithms", "S1", "T2", "R1", "Tuesday"),
        _lesson("Databases", "S2", "T1", "R2", "Tuesday"),
    )
    with (ROOT / "samples" / "timetable.csv").open(encoding="utf-8-sig", newline="") as f:
        sample = tuple(Lesson.from_row(row) for row in csv.DictReader(f))
    dense = tuple(
        _lesson(f"Course {i+1}", f"S{i%3+1}", f"T{i%4+1}", f"R{i%2+1}")
        for i in range(12)
    )
    impossible = tuple(_lesson(f"Course {i+1}", "S1", "T1", "R1") for i in range(3))
    return (
        BenchmarkCase("clean", "Four already feasible sessions", clean, ("R1", "R2"), ("Monday", "Tuesday")),
        BenchmarkCase("sample_clashes", "Built-in six-session sample with overlapping resources",
                      sample, ("R101", "R102", "R103"), tuple(DAYS[:6])),
        BenchmarkCase("congested", "Twelve sessions competing for two rooms",
                      dense, ("R1", "R2"), ("Monday", "Tuesday", "Wednesday"),
                      SchedulePolicy(earliest="08:00", latest="12:00")),
        BenchmarkCase("faculty_outage", "Instructor 1 unavailable on Monday",
                      sample, ("R101", "R102", "R103"), tuple(DAYS[:6]),
                      blocked=(("faculty", "Instructor 1", "Monday"),)),
        BenchmarkCase("capacity_limited", "Three one-hour sessions but only one room and one slot",
                      impossible, ("R1",), ("Monday",),
                      SchedulePolicy(earliest="09:00", latest="10:00", slot_minutes=60)),
    )


def workspace_case(rows):
    """Benchmark an active timetable using only its stated rooms and days."""
    rows = tuple(rows)
    rooms = tuple(sorted({r.room for r in rows if r.room.strip()}))
    days = tuple(d for d in DAYS if any(r.day == d for r in rows))
    return BenchmarkCase("active_workspace", "Current timetable, existing rooms and teaching days",
                         rows, rooms, days)


def _identity(row, locked_room):
    values = (row.course, row.section, row.faculty, minutes(row.end)-minutes(row.start))
    if locked_room:
        values += (row.room.casefold(),)
    return values


def validate_output(case, result):
    """Independently verify output against original demand and hard constraints.

    A partial schedule can be valid, but is not a complete solution.
    No missing or synthetic class is silently counted as scheduled.
    """
    issues = []
    result = list(result)
    locked = not case.policy.allow_room_changes
    demand = Counter(_identity(r, locked) for r in case.rows)
    checked = []
    allowed = {r.casefold() for r in case.rooms}
    low, high = minutes(case.policy.earliest), minutes(case.policy.latest)
    for i, row in enumerate(result, 1):
        try:
            row = Lesson.from_row(asdict(row))
            start, end = minutes(row.start), minutes(row.end)
        except (ValueError, TypeError):
            issues.append(f"Session {i}: invalid fields")
            continue
        checked.append(row)
        if row.day not in case.days:
            issues.append(f"Session {i}: teaching day outside allowed set")
        if row.room.casefold() not in allowed:
            issues.append(f"Session {i}: unknown room")
        if not low <= start < end <= high:
            issues.append(f"Session {i}: outside teaching hours")
        original_starts = {minutes(r.start) for r in case.rows
                           if _identity(r, locked) == _identity(row, locked)}
        if (start-low) % case.policy.slot_minutes and start not in original_starts:
            issues.append(f"Session {i}: outside permitted start slots")
        if any(row.day == day and getattr(row, kind).casefold() == name.casefold()
               for kind, name, day in case.blocked):
            issues.append(f"Session {i}: unavailable resource")
    found = Counter(_identity(r, locked) for r in checked)
    if found - demand:
        issues.append("Unexpected, duplicated or duration-altered sessions")
    if conflicts(checked):
        issues.append("Overlapping room, faculty or section assignments")
    return issues


def run_suite(cases=None, *, repeats=3, seconds_limit=1.0, node_limit=15000):
    """Both algorithms see identical cases, constraints, weights and time budgets.

    Trial order alternates to reduce order effects; node limit bounds CSP search.
    No test asserts that the optimizer always outperforms greedy.
    """
    if type(repeats) is not int or not 1 <= repeats <= 10:
        raise ValueError("Repeats must be between 1 and 10.")
    if not 0 < seconds_limit <= 10 or type(node_limit) is not int or node_limit < 1:
        raise ValueError("Use a positive search budget of at most 10 seconds.")
    if cases is None:
        cases = demo_cases()
    cases = tuple(cases)
    if not cases or len({c.name for c in cases}) != len(cases):
        raise ValueError("Choose at least one case with a unique name.")
    records = []
    for case in cases:
        if not case.rows:
            raise ValueError(f"{case.name}: no class sessions to evaluate.")
        initial_conflicts = len(conflicts(case.rows))
        for trial in range(1, repeats+1):
            order = ALGORITHMS if trial % 2 else ALGORITHMS[::-1]
            for algorithm in order:
                result, m = solve(
                    list(case.rows), case.rooms, case.days, blocked=case.blocked,
                    mode=algorithm, policy=case.policy, seconds_limit=seconds_limit,
                    limit=node_limit,
                )
                problems = validate_output(case, result)
                count = len(result)
                valid = not problems
                complete = valid and count == len(case.rows)
                records.append({
                    "scenario": case.name, "algorithm": algorithm, "trial": trial,
                    "requested": len(case.rows), "scheduled": count,
                    "unassigned": len(case.rows)-count,
                    "initial_conflicts": initial_conflicts,
                    "conflicts": len(conflicts(result)),
                    "completion_pct": round(100*count/len(case.rows), 2),
                    "preference_pct": m["preference_pct"],
                    "objective_score": m["objective_score"],
                    "max_possible_score": m["max_possible_score"],
                    "seconds": m["seconds"], "search_states": m["nodes"],
                    "constraint_checks": m["constraint_checks"],
                    "valid": valid, "complete": complete,
                    "search_limited": m["search_limited"],
                    "optimality_proven": algorithm == "optimized" and valid and m["optimality_proven"],
                    "validation_issues": "; ".join(problems),
                })
    return records


def summarize(records):
    """Report median quality/runtime, worst coverage and complete/valid run counts."""
    groups = defaultdict(list)
    for row in records:
        groups[(row["scenario"], row["algorithm"])].append(row)
    result = []
    for (scenario, algorithm), items in groups.items():
        def med(key):
            return median(r[key] for r in items)
        result.append({
            "scenario": scenario, "algorithm": algorithm, "trials": len(items),
            "requested": items[0]["requested"],
            "initial_conflicts": items[0]["initial_conflicts"],
            "median_scheduled": med("scheduled"),
            "min_scheduled": min(r["scheduled"] for r in items),
            "max_unassigned": max(r["unassigned"] for r in items),
            "max_conflicts": max(r["conflicts"] for r in items),
            "median_completion_pct": med("completion_pct"),
            "median_preference_pct": med("preference_pct"),
            "median_seconds": med("seconds"),
            "min_seconds": min(r["seconds"] for r in items),
            "max_seconds": max(r["seconds"] for r in items),
            "median_constraint_checks": med("constraint_checks"),
            "valid_runs": sum(r["valid"] for r in items),
            "complete_runs": sum(r["complete"] for r in items),
            "limited_runs": sum(r["search_limited"] for r in items),
            "proven_runs": sum(r["optimality_proven"] for r in items),
        })
    return result


def _write_csv(path, rows):
    if not rows:
        raise ValueError("No benchmark records to export.")
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save_reports(records, cases, output_dir, *, repeats, seconds_limit, node_limit):
    """Write measured trials, grouped summary and reproducible configuration."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    _write_csv(target / "benchmark_trials.csv", records)
    _write_csv(target / "benchmark_summary.csv", summarize(records))
    config = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "repeats": repeats,
        "seconds_limit": seconds_limit,
        "csp_node_limit": node_limit,
        "cases": [asdict(case) for case in cases],
        "notes": [
            "The chronological first-fit greedy baseline and CSP use the same constraints and utility weights.",
            "Preference denominator includes all requested sessions; unassigned sessions earn zero utility.",
            "Zero conflicts does not imply a complete solution.",
            "Times vary with hardware, load and search budget; heuristics need not dominate greedy on every input.",
            "Search-state counts have different meanings for greedy and CSP; candidate checks and wall time are also shown.",
        ],
    }
    (target / "benchmark_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seconds-limit", type=float, default=1.0)
    parser.add_argument("--node-limit", type=int, default=15000)
    parser.add_argument("--output-dir", default="evaluation/runs")
    args = parser.parse_args(argv)
    cases = demo_cases()
    records = run_suite(cases, repeats=args.repeats, seconds_limit=args.seconds_limit, node_limit=args.node_limit)
    target = save_reports(records, cases, args.output_dir, repeats=args.repeats,
                          seconds_limit=args.seconds_limit, node_limit=args.node_limit)
    print(f"Completed {len(records)} measured trials across {len(cases)} scenarios.")
    for row in summarize(records):
        print(f"{row['scenario']:18} {row['algorithm']:9} "
              f"scheduled {row['median_scheduled']:g}/{row['requested']} | "
              f"conflicts {row['max_conflicts']} | preference {row['median_preference_pct']:6.2f}% | "
              f"median {row['median_seconds']:.4f}s | "
              f"complete {row['complete_runs']}/{row['trials']}")
    print(f"Reports: {target.resolve()}")
    if any(not row["valid"] for row in records):
        print("ERROR: A generated schedule violated constraints. Inspect benchmark_trials.csv.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
