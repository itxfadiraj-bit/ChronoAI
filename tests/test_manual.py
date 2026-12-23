from datetime import time
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def manual():
    app = AppTest.from_file(APP.as_posix(), default_timeout=20).run()
    app.sidebar.radio[0].set_value("My timetable").run()
    assert not app.exception
    return app


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def fill(app, course, section, start, end):
    rev = app.session_state["rev"]
    prefix = f"add_{rev}"

    fields = [
        ("course", course),
        ("section", section),
        ("faculty", "Teacher 1"),
        ("room", "R101")
    ]

    for field, value in fields:
        app.text_input(key=prefix + "_" + field).set_value(value)

    app.time_input(key=prefix + "_start").set_value(start)
    app.time_input(key=prefix + "_end").set_value(end)

    click(app, "Add class")


def test_manual_add_and_conflict():
    app = manual()

    fill(app, "AI", "A8", time(9), time(10, 15))
    assert len(app.session_state["rows"]) == 1

    fill(app, "Big Data", "A8", time(10), time(11))
    assert len(app.session_state["rows"]) == 2
    assert app.metric[2].value == "1"


def test_manual_invalid_and_duplicate():
    app = manual()

    fill(app, "AI", "A8", time(11), time(10))
    assert len(app.session_state["rows"]) == 0

    fill(app, "AI", "A8", time(9), time(10))
    fill(app, "AI", "A8", time(9), time(10))

    assert len(app.session_state["rows"]) == 1


def test_manual_edit_delete():
    app = manual()

    fill(app, "AI", "A8", time(9), time(10))

    rev = app.session_state["rev"]

    app.text_input(
        key=f"edit_{rev}_0_course"
    ).set_value("Computer Vision")

    click(app, "Save changes")

    assert app.session_state["rows"][0].course == "Computer Vision"

    rev = app.session_state["rev"]

    app.checkbox(
        key=f"delete_confirm_{rev}_0"
    ).check().run()

    click(app, "Delete selected class")

    assert len(app.session_state["rows"]) == 0