import pytest
from src.engine import Lesson, ResourceBlock, SchedulePolicy, repair_schedule, repair_affected, conflicts, minutes


def lesson(course, section="A1", teacher="T1", room="R1", start="09:00", end="10:00", day="Monday"):
    return Lesson(course,section,teacher,room,day,start,end)


def test_partial_day_boundaries():
    block=ResourceBlock("room","r1","Monday","10:00","11:00")
    assert not block.matches(lesson("AI",start="09:00",end="10:00"))
    assert block.matches(lesson("AI",start="09:30",end="10:30"))
    assert not block.matches(lesson("AI",start="11:00",end="12:00"))
    assert not block.matches(lesson("AI",day="Tuesday"))


def test_room_repair_preserves_unaffected_and_time():
    rows=[lesson("AI"),lesson("CV",teacher="T2",start="11:00",end="12:00")]
    block=ResourceBlock("room","R1","Monday","09:00","10:00")
    out,m=repair_schedule(rows,["R1","R2"],["Monday"],[block])
    assert m["complete"] and m["blocked_assignments"]==0 and not conflicts(out)
    assert out[0].room=="R2" and out[0].start=="09:00"
    assert out[1]==rows[1] and m["locked_count"]==1
    assert m["changed_count"]==1 and m["unchanged_count"]==1
    assert m["changes"][0]["session_id"]==1


def test_teacher_and_multiple_blocks():
    rows=[lesson("AI")]
    blocks=[ResourceBlock("faculty","T1","Monday"),ResourceBlock("room","R1","Tuesday")]
    out,m=repair_schedule(rows,["R1","R2"],["Monday","Tuesday"],blocks)
    assert m["complete"] and out[0].day=="Tuesday" and out[0].room=="R2"
    assert out[0].faculty=="T1"
    assert minutes(out[0].end)-minutes(out[0].start)==60
    assert not any(b.matches(x) for b in blocks for x in out)


def test_locked_unaffected_and_explicit_unlock():
    rows=[lesson("AI"),lesson("CV",teacher="T2",start="10:00",end="11:00")]
    policy=SchedulePolicy(earliest="09:00",latest="11:00",slot_minutes=60)
    blocks=[ResourceBlock("faculty","T1","Monday","09:00","10:00")]
    strict,m=repair_schedule(rows,["R1"],["Monday"],blocks,policy=policy)
    assert not m["complete"] and strict==[rows[1]] and m["unscheduled_ids"]==[1]
    flexible,m=repair_schedule(rows,["R1"],["Monday"],blocks,policy=policy,allow_move_unaffected=True)
    assert m["complete"] and m["changed_count"]==2 and m["unaffected_moved"]==1
    assert not conflicts(flexible)


def test_original_conflicts_are_both_flagged_but_one_move_suffices():
    rows=[lesson("AI"),lesson("CV")]
    reasons=repair_affected(rows,["R1"],["Monday"],[])
    assert set(reasons)=={0,1}
    out,m=repair_schedule(rows,["R1"],["Monday"],[])
    assert m["complete"] and m["affected_count"]==2 and m["changed_count"]==1
    assert not conflicts(out)


def test_non_matching_block_returns_unchanged_schedule():
    rows=[lesson("AI")]
    out,m=repair_schedule(rows,["R1"],["Monday"],[ResourceBlock("room","R1","Tuesday")])
    assert out==rows and m["changed_count"]==0 and m["affected_count"]==0
    assert m["optimality_proven"]


def test_no_feasible_repair_is_incomplete():
    rows=[lesson("AI")]
    out,m=repair_schedule(rows,["R1"],["Monday"],[ResourceBlock("room","R1","Monday")])
    assert not out and not m["complete"] and m["unscheduled_ids"]==[1]


@pytest.mark.parametrize("args",[
    ("room","R1","Monday","11:00","10:00"),
    ("room","R1","Monday","11:00",None),
    ("teacher","T1","Monday",None,None),
])
def test_invalid_blocks(args):
    with pytest.raises(ValueError):
        ResourceBlock(*args)
