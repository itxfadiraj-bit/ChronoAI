import pytest
from src.engine import Lesson, SchedulePolicy, solve, conflicts, minutes, preference, domains


def lesson(course, section="A8", faculty="Teacher 1", room="R1",
           day="Monday", start="09:00", end="10:15"):
    return Lesson(course, section, faculty, room, day, start, end)


def test_custom_window_slots_and_duration():
    rows = [lesson("AI"), lesson("CV", faculty="Teacher 2")]
    policy = SchedulePolicy(earliest="10:00", latest="13:00", slot_minutes=15)
    output, metrics = solve(rows, ["R1", "R2"], ["Monday"], policy=policy)
    assert metrics["complete"] and not conflicts(output)
    assert all(minutes(x.start) >= 600 and minutes(x.end) <= 780 for x in output)
    assert all(minutes(x.end) - minutes(x.start) == 75 for x in output)
    assert all(x.room in {"R1", "R2"} for x in output)


def test_room_lock_and_no_invented_rooms():
    rows = [lesson("AI", room="R1")]
    policy = SchedulePolicy(allow_room_changes=False)
    result, m = solve(rows, ["R2"], ["Monday"], policy=policy)
    assert not result and not m["complete"]
    result, m = solve(rows, ["R1", "R2"], ["Monday"], policy=policy)
    assert result[0].room == "R1" and m["preference_pct"] == 100


def test_preference_weights_are_effective():
    a = lesson("AI")
    b = lesson("AI", day="Tuesday")
    c = lesson("AI", start="10:00", end="11:15")
    policy = SchedulePolicy(day_weight=1, time_weight=9, room_weight=0)
    assert preference(a, b, policy) == 9
    assert preference(a, c, policy) == 1


def test_blocked_resources_and_incomplete_result():
    rows = [lesson("AI"), lesson("CV")]
    policy = SchedulePolicy(earliest="09:00", latest="10:15")
    output, m = solve(rows, ["R1"], ["Monday"], policy=policy)
    assert len(output) == 1 and m["optimality_proven"]
    assert not m["complete"] and len(m["unscheduled"]) == 1
    output, m = solve(rows, ["R1"], ["Monday"], blocked=[("faculty", "Teacher 1", "Monday")], policy=policy)
    assert not output and m["scheduled"] == 0


def test_unknown_resources_are_not_verified():
    with pytest.raises(ValueError, match="TBA"):
        solve([lesson("AI", faculty="TBA")], ["R1"])


def test_all_resource_collisions_and_adjacent_classes():
    rows = [
        lesson("A", section="A1", faculty="T1"),
        lesson("B", section="A2", faculty="T1"),
        lesson("C", section="A1", faculty="T2"),
    ]
    opts, m = solve(rows, ["R1", "R2"], ["Monday"])
    assert m["complete"] and m["conflicts"] == 0 and not conflicts(opts)
    assert not conflicts([lesson("X", end="10:15"), lesson("Y", start="10:15", end="11:30")])


def test_search_budget_and_greedy_use_same_policy():
    rows = [lesson("AI"), lesson("CV"), lesson("ML")]
    policy = SchedulePolicy(earliest="09:00", latest="15:00", slot_minutes=15)
    output, m = solve(rows, ["R1"], ["Monday"], limit=1, policy=policy)
    assert not conflicts(output)
    assert m["search_limited"] or m["optimality_proven"]
    assert m["scheduled"] + len(m["unscheduled"]) == len(rows)
    _, greedy = solve(rows, ["R1"], ["Monday"], mode="greedy", policy=policy)
    assert greedy["max_possible_score"] == m["max_possible_score"]
    assert not greedy["optimality_proven"]


@pytest.mark.parametrize("kwargs", [
    {"earliest": "16:00", "latest": "08:00"},
    {"slot_minutes": 0},
    {"day_weight": 0, "time_weight": 0, "room_weight": 0},
])
def test_invalid_policy(kwargs):
    with pytest.raises(ValueError):
        SchedulePolicy(**kwargs)
