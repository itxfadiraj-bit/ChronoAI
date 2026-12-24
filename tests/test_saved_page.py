from pathlib import Path

from streamlit.testing.v1 import AppTest
from src.engine import Lesson
from src.storage import list_timetables,load_timetable

APP=Path(__file__).resolve().parents[1]/"app.py"


def new_app():
    app=AppTest.from_file(str(APP),default_timeout=25).run()
    assert not app.exception
    return app


def click(app,label):
    next(b for b in app.button if b.label==label).click().run()
    assert not app.exception


def saved_page(app):
    app.sidebar.radio[0].set_value("Saved timetables").run()
    assert not app.exception
    return app


def button(app,label):
    return next(b for b in app.button if b.label==label)


def test_saved_snapshot_survives_new_session_and_loads(monkeypatch,tmp_path):
    monkeypatch.setenv("CHRONOAI_DB_PATH",str(tmp_path/"timetables.sqlite3"))
    app=new_app()
    click(app,"Load sample timetable")
    expected=list(app.session_state["rows"])
    saved_page(app)
    app.text_input(key="snapshot_name").set_value("Fall 2026 Demo").run()
    click(app,"Save timetable")
    assert app.metric[0].value=="1"
    assert list_timetables()[0].session_count==6
    fresh=saved_page(new_app())
    assert not fresh.session_state["rows"]
    assert fresh.metric[0].value=="1"
    assert not button(fresh,"Load saved timetable").disabled
    fresh.session_state["candidate"]={"stale":True}
    fresh.session_state["import_preview"]={"stale":True}
    click(fresh,"Load saved timetable")
    assert fresh.session_state["rows"]==expected
    assert fresh.session_state["candidate"] is None
    assert "import_preview" not in fresh.session_state


def test_overwrite_and_load_require_explicit_confirmation(monkeypatch,tmp_path):
    monkeypatch.setenv("CHRONOAI_DB_PATH",str(tmp_path/"timetables.sqlite3"))
    app=new_app()
    click(app,"Load sample timetable")
    original=list(app.session_state["rows"])
    saved_page(app)
    app.text_input(key="snapshot_name").set_value("Semester 5").run()
    click(app,"Save timetable")
    key=list_timetables()[0].id
    updated=[Lesson("CV","A8","Teacher","R1","Tuesday","09:00","10:00")]
    app.session_state["rows"]=updated
    app.session_state["rev"]+=1
    app.run()
    app.text_input(key="snapshot_name").set_value("semester 5").run()
    assert button(app,"Save timetable").disabled
    assert button(app,"Load saved timetable").disabled
    assert load_timetable(key)==original
    next(c for c in app.checkbox if c.key.startswith("snapshot_overwrite_")).check().run()
    click(app,"Save timetable")
    assert len(list_timetables())==1
    assert load_timetable(key)==updated
    next(c for c in app.checkbox if c.key.startswith("snapshot_load_")).check().run()
    click(app,"Load saved timetable")
    assert app.session_state["rows"]==updated


def test_delete_confirmed_snapshot_keeps_active_workspace(monkeypatch,tmp_path):
    monkeypatch.setenv("CHRONOAI_DB_PATH",str(tmp_path/"timetables.sqlite3"))
    app=new_app()
    click(app,"Load sample timetable")
    expected=list(app.session_state["rows"])
    saved_page(app)
    app.text_input(key="snapshot_name").set_value("Delete demo").run()
    click(app,"Save timetable")
    assert button(app,"Delete saved timetable").disabled
    next(c for c in app.checkbox if c.key.startswith("snapshot_delete_")).check().run()
    click(app,"Delete saved timetable")
    assert not list_timetables()
    assert app.session_state["rows"]==expected
    assert app.metric[0].value=="0"
