import csv
import json
from dataclasses import replace

import pytest
from src.benchmark import demo_cases, run_suite, summarize, validate_output, save_reports


def get_case(name):
    return next(c for c in demo_cases() if c.name == name)


def test_synthetic_scenarios_include_impossible_and_outage():
    cases = demo_cases()
    assert len(cases) == 5
    assert len({c.name for c in cases}) == 5
    assert get_case("faculty_outage").blocked
    assert len(get_case("congested").rows) == 12


def test_paired_trials_with_incomplete_valid_result():
    records = run_suite([get_case("capacity_limited")], repeats=2)
    assert len(records) == 4
    assert {(r["trial"], r["algorithm"]) for r in records} == {
        (1,"greedy"), (1,"optimized"), (2,"greedy"), (2,"optimized")}
    assert all(r["requested"] == 3 and r["scheduled"] == 1 and r["unassigned"] == 2 for r in records)
    assert all(r["conflicts"] == 0 and r["valid"] and not r["complete"] for r in records)
    assert all(r["preference_pct"] <= 33.34 for r in records)
    assert all(r["max_possible_score"] == 36 for r in records)


def test_clean_schedule_retains_preferences():
    records = run_suite([get_case("clean")], repeats=1)
    optimized = next(r for r in records if r["algorithm"] == "optimized")
    assert optimized["valid"] and optimized["complete"] and optimized["preference_pct"] == 100
    assert optimized["initial_conflicts"] == optimized["conflicts"] == 0
    assert optimized["optimality_proven"]


def test_independent_validation_rejects_invalid_output():
    case = get_case("faculty_outage")
    first = case.rows[0]
    assert any("unavailable" in x for x in validate_output(case,[first]))
    assert any("unknown room" in x for x in validate_output(case,[replace(first,room="Fake")]))
    assert any("duration-altered" in x for x in validate_output(case,[replace(first,end="11:15")]))
    assert any("Overlapping" in x for x in validate_output(case,list(case.rows)))
    assert any("invalid fields" in x for x in validate_output(case,[replace(first,start="invalid")]))
    assert validate_output(case,[]) == []


def test_summary_and_reports_preserve_trial_counts(tmp_path):
    case = get_case("capacity_limited")
    records = run_suite([case], repeats=2)
    summary = summarize(records)
    assert len(summary) == 2
    assert all(r["trials"]==2 and r["valid_runs"]==2 and r["complete_runs"]==0 for r in summary)
    save_reports(records,[case],tmp_path,repeats=2,seconds_limit=1.0,node_limit=15000)
    with (tmp_path/"benchmark_trials.csv").open() as f:
        assert len(list(csv.DictReader(f))) == 4
    with (tmp_path/"benchmark_summary.csv").open() as f:
        assert len(list(csv.DictReader(f))) == 2
    config=json.loads((tmp_path/"benchmark_config.json").read_text())
    assert config["repeats"]==2 and config["cases"][0]["name"]=="capacity_limited"


@pytest.mark.parametrize("kwargs",[{"repeats":0},{"repeats":11},{"seconds_limit":0}])
def test_reject_invalid_budgets(kwargs):
    with pytest.raises(ValueError):
        run_suite([get_case("clean")],**kwargs)
