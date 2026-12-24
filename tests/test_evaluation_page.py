from pathlib import Path

from streamlit.testing.v1 import AppTest
from src.engine import Lesson

APP=Path(__file__).resolve().parents[1]/"app.py"


def evaluation():
    app=AppTest.from_file(str(APP),default_timeout=30).run()
    app.sidebar.radio[0].set_value("Evaluation").run()
    assert not app.exception
    return app


def run(app):
    next(b for b in app.button if b.label=="Run baseline comparison").click().run()
    assert not app.exception


def metric(app,label):
    return next(m for m in app.metric if m.label==label).value


def test_limited_capacity_clearly_reported_and_results_persist():
    app=evaluation()
    app.selectbox(key="eval_case").set_value("capacity_limited").run()
    run(app)
    assert metric(app,"Valid trials")=="2/2"
    assert metric(app,"Complete trials")=="0/2"
    assert metric(app,"Worst output conflicts")=="0"
    assert any("incomplete" in w.value for w in app.warning)
    assert len(app.session_state["evaluation_result"]["trials"])==2
    assert not app.session_state["rows"]
    app.run()
    assert not app.exception
    assert metric(app,"Complete trials")=="0/2"
    app.selectbox(key="eval_case").set_value("clean").run()
    assert "evaluation_result" not in app.session_state
    assert not app.metric


def test_active_case_uses_workspace_without_mutating_it():
    app=evaluation()
    app.selectbox(key="eval_case").set_value("active").run()
    assert next(b for b in app.button if b.label=="Run baseline comparison").disabled
    rows=[Lesson("AI","S1","T1","R1","Monday","09:00","10:00")]
    app.session_state["rows"]=rows
    app.session_state["rev"]+=1
    app.run()
    run(app)
    assert metric(app,"Complete trials")=="2/2"
    assert app.session_state["rows"]==rows
    app.session_state["rev"]+=1
    app.run()
    assert "evaluation_result" not in app.session_state


def test_active_missing_resources_is_blocked():
    app=evaluation()
    app.selectbox(key="eval_case").set_value("active").run()
    app.session_state["rows"]=[Lesson("AI","S1","TBA","R1","Monday","09:00","10:00")]
    app.session_state["rev"]+=1
    app.run()
    assert not app.exception
    assert next(b for b in app.button if b.label=="Run baseline comparison").disabled
