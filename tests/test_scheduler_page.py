from pathlib import Path
from datetime import time
from streamlit.testing.v1 import AppTest
from src.engine import Lesson

APP = Path(__file__).resolve().parents[1] / "app.py"


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def optimizer():
    app=AppTest.from_file(str(APP),default_timeout=25).run()
    click(app,"Load sample timetable")
    app.sidebar.radio[0].set_value("Schedule optimizer").run()
    assert not app.exception
    return app


def test_real_rooms_and_stale_results():
    app=optimizer()
    assert next(t for t in app.text_input if t.label=="Available rooms (comma-separated)").value=="R101, R102"
    click(app,"Find conflict-free schedule")
    assert app.metric[0].value=="6/6"
    assert app.metric[1].value=="0"
    assert not next(b for b in app.button if b.label=="Apply this schedule").disabled
    next(t for t in app.time_input if t.label=="Teaching starts").set_value(time(10)).run()
    assert not any(b.label=="Apply this schedule" for b in app.button)


def test_incomplete_result_cannot_replace_active_schedule():
    app=optimizer()
    next(t for t in app.time_input if t.label=="Teaching starts").set_value(time(8)).run()
    next(t for t in app.time_input if t.label=="Teaching ends").set_value(time(9)).run()
    click(app,"Find conflict-free schedule")
    assert app.metric[0].value=="0/6"
    assert next(b for b in app.button if b.label=="Apply this schedule").disabled
    assert len(app.session_state["rows"])==6


def test_unknown_details_prevent_optimization():
    app=optimizer()
    app.session_state["rows"]=[Lesson("ML","A8","TBA","R101","Monday","09:00","10:15")]
    app.session_state["rev"]+=1
    app.run()
    assert any("unknown instructor" in m.value for m in app.warning)
    assert next(b for b in app.button if b.label=="Find conflict-free schedule").disabled
