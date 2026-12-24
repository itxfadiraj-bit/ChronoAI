from datetime import time
from pathlib import Path
from streamlit.testing.v1 import AppTest
from src.engine import Lesson

APP=Path(__file__).resolve().parents[1]/"app.py"


def click(app,label):
    next(b for b in app.button if b.label==label).click().run()
    assert not app.exception


def repair_page(rows=None):
    app=AppTest.from_file(str(APP),default_timeout=25).run()
    if rows is None:
        click(app,"Load sample timetable")
    else:
        app.session_state["rows"]=rows
        app.session_state["rev"]+=1
        app.run()
    app.sidebar.radio[0].set_value("Repair schedule").run()
    assert not app.exception
    return app


def test_repair_multiple_blocks_and_stale_preview():
    app=repair_page()
    app.number_input[0].set_value(2).run()
    next(r for r in app.radio if r.key=="repair_block_1_kind").set_value("faculty").run()
    next(s for s in app.selectbox if s.key=="repair_block_1_target_faculty").set_value("Instructor 1").run()
    click(app,"Find conflict-free schedule")
    assert app.metric[0].value=="6/6" and app.metric[1].value=="0"
    assert next(m for m in app.metric if m.label=="Unavailable resource violations").value=="0"
    assert not next(b for b in app.button if b.label=="Apply this schedule").disabled
    next(c for c in app.checkbox if c.key=="repair_unlock").check().run()
    assert not any(b.label=="Apply this schedule" for b in app.button)


def test_partial_window_validation_and_incomplete_cannot_apply():
    rows=[Lesson("AI","A1","T1","R1","Monday","09:00","10:00")]
    app=repair_page(rows)
    next(m for m in app.multiselect if m.label=="Teaching days").set_value(["Monday"]).run()
    next(c for c in app.checkbox if c.key=="repair_block_0_full").uncheck().run()
    next(t for t in app.time_input if t.key=="repair_block_0_end").set_value(time(8)).run()
    assert next(b for b in app.button if b.label=="Find conflict-free schedule").disabled
    next(c for c in app.checkbox if c.key=="repair_block_0_full").check().run()
    click(app,"Find conflict-free schedule")
    assert app.metric[0].value=="0/1"
    assert next(b for b in app.button if b.label=="Apply this schedule").disabled
    assert app.session_state["rows"]==rows
