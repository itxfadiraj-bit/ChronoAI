from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest
from src import ai_assistant as ai


class Upload:
    name = "demo.csv"
    def getvalue(self):
        return (
            "course,section,faculty,room,day,start,end\n"
            "AI,A8,Teacher,R101,Monday,09:00,10:15\n"
            "CV,A8,Teacher,R102,Tuesday,11:00,12:15\n"
        ).encode()


def ai_page(monkeypatch):
    monkeypatch.setattr(st, "file_uploader", lambda *a, **kw: Upload())
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20).run()
    app.sidebar.radio[0].set_value("AI document import").run()
    click(app, "Read document")
    next(r for r in app.radio if r.label == "Extraction mode").set_value("AI prompt (local Ollama)").run()
    assert not app.exception
    return app


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def test_connection_selection_confirmation_and_stale_prompt(monkeypatch):
    monkeypatch.setattr(ai, "installed_models", lambda: [ai.DEFAULT_MODEL])
    monkeypatch.setattr(ai, "select_with_ai", lambda rows, prompt, model, semester, section: ai.AISelection([rows[1]], 2))
    app = ai_page(monkeypatch)
    assert next(b for b in app.button if b.label == "Prepare preview").disabled
    click(app, "Check AI connection")
    prompt = next(t for t in app.text_area if t.label == "Tell AI what to extract")
    prompt.set_value("Extract Section A8 Tuesday").run()
    click(app, "Prepare preview")
    assert any("AI selected 1 of 2" in m.value for m in app.info)
    assert next(b for b in app.button if b.label == "Confirm and save").disabled
    next(c for c in app.checkbox if "original document" in c.label).check().run()
    click(app, "Confirm and save")
    assert app.session_state["rows"][0].course == "CV"
    click(app, "Prepare preview")
    next(t for t in app.text_area if t.label == "Tell AI what to extract").set_value("Monday").run()
    assert not any(b.label == "Confirm and save" for b in app.button)


def test_connection_failure_leaves_structured_import_available(monkeypatch):
    def fail():
        raise ai.AIError("Cannot connect to local Ollama.")
    monkeypatch.setattr(ai, "installed_models", fail)
    app = ai_page(monkeypatch)
    click(app, "Check AI connection")
    assert any("Cannot connect" in e.value for e in app.error)
    assert next(b for b in app.button if b.label == "Prepare preview").disabled
    next(r for r in app.radio if r.label == "Extraction mode").set_value("Structured filters").run()
    click(app, "Prepare preview")
    assert any(m.label == "Valid sessions" and m.value == "2" for m in app.metric)
