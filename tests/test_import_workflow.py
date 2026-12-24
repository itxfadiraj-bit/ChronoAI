from pathlib import Path
import pytest
from src.engine import Lesson
from src.import_workflow import document_token, semesters_for, sections_for, filter_document, unique_import


def example(semester, section, course="AI"):
    return dict(course=course, section=section, faculty="Instructor", room="R101",
                day="Monday", start="09:00", end="10:15", _semester=semester)


def test_document_identity_and_scopes():
    assert document_token(b"A", "a.xlsx") == document_token(b"A", "a.xlsx")
    assert document_token(b"A", "a.xlsx") != document_token(b"B", "a.xlsx")
    assert document_token(b"A", "a.xlsx") != document_token(b"A", "b.xlsx")
    rows=[example("3","A8"),example("5","A8"),example("5","A3","CV")]
    assert semesters_for(rows)==["3","5"]
    assert sections_for(rows,"5")==["A3","A8"]
    assert len(filter_document(rows,"5","A8"))==1
    with pytest.raises(ValueError,match="semesters 3, 5"):
        filter_document(rows,section="A8")


def test_dedup_append_and_replace():
    old=Lesson.from_row(example("5","A8"))
    dupe=Lesson.from_row(dict(example("5","a8"),course="ai",start="9:00"))
    new=Lesson.from_row(example("5","A3","CV"))
    output,added,skipped=unique_import([old],[dupe,new,new],True)
    assert output==[old,new] and (added,skipped)==(1,2)
    output,added,skipped=unique_import([old],[new,new],False)
    assert output==[new] and (added,skipped)==(1,1)


def test_read_preview_save_and_stale_file(monkeypatch):
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    class Upload:
        name="test.csv"
        def __init__(self, text): self.text=text
        def getvalue(self): return self.text.encode()

    header="course,section,faculty,room,day,start,end\n"
    first=Upload(header+"AI,A8,Teacher,R101,Monday,09:00,10:15\n")
    second=Upload(header+"CV,A1,Teacher,R102,Tuesday,11:00,12:15\n")
    current=[first]
    monkeypatch.setattr(st,"file_uploader",lambda *args,**kwargs:current[0])
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=20).run()
    app.sidebar.radio[0].set_value("AI document import").run()

    def click(label):
        next(b for b in app.button if b.label==label).click().run()
        assert not app.exception

    click("Read document")
    assert app.metric[0].value=="1"
    click("Prepare preview")
    assert any(m.label=="Valid sessions" and m.value=="1" for m in app.metric)
    click("Confirm and save")
    assert len(app.session_state["rows"])==1
    assert app.session_state["rows"][0].course=="AI"
    click("Prepare preview")
    current[0]=second
    app.run()
    assert not app.exception
    assert not any(b.label=="Confirm and save" for b in app.button)
    click("Read document")
    click("Prepare preview")
    button=next(b for b in app.button if b.label=="Confirm and save")
    assert button.disabled
    app.checkbox[0].check().run()
    click("Confirm and save")
    assert len(app.session_state["rows"])==1
    assert app.session_state["rows"][0].course=="CV"
