import csv
import io
import sqlite3

import pytest
from openpyxl import load_workbook
from src.engine import Lesson, COLUMNS
from src.storage import save_timetable, load_timetable, list_timetables, delete_timetable, DuplicateTimetableError
from src.exports import csv_bytes, xlsx_bytes


def lesson(course="AI", day="Monday", start="09:00", end="10:15"):
    return Lesson(course,"A8","Instructor","R101",day,start,end)


def test_save_load_list_and_delete(tmp_path):
    path=tmp_path/"store"/"test.sqlite3"
    rows=[lesson(),lesson("CV",day="Tuesday")]
    a=save_timetable("Fall A8",rows,path=path)
    b=save_timetable("Spring A8",[rows[0]],path=path)
    records={r.id:r for r in list_timetables(path=path)}
    assert records[a].session_count==2 and records[b].session_count==1
    assert load_timetable(a,path=path)==rows
    assert delete_timetable(a,path=path)
    assert not delete_timetable(a,path=path)
    with pytest.raises(ValueError,match="not found"):
        load_timetable(a,path=path)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT count(*) FROM sessions WHERE timetable_id=?",(a,)).fetchone()[0]==0


def test_case_insensitive_duplicate_and_explicit_overwrite(tmp_path):
    path=tmp_path/"test.sqlite3"
    key=save_timetable("Semester 5",[lesson()],path=path)
    with pytest.raises(DuplicateTimetableError):
        save_timetable(" semester 5 ",[lesson("CV")],path=path)
    assert load_timetable(key,path=path)==[lesson()]
    assert save_timetable("SEMESTER 5",[lesson("CV")],path=path,overwrite=True)==key
    assert load_timetable(key,path=path)==[lesson("CV")]


def test_invalid_save_preserves_existing(tmp_path):
    path=tmp_path/"test.sqlite3"
    key=save_timetable("A8",[lesson()],path=path)
    with pytest.raises(ValueError):
        save_timetable("A8",[lesson(start="11:00",end="09:00")],path=path,overwrite=True)
    assert load_timetable(key,path=path)==[lesson()]
    with pytest.raises(ValueError):
        save_timetable("",[lesson()],path=path)
    with pytest.raises(ValueError):
        save_timetable("Empty",[],path=path)


def test_quoted_names_stored_as_data(tmp_path):
    path=tmp_path/"test.sqlite3"
    name="Fall '26; SELECT * FROM sessions"
    key=save_timetable(name,[lesson()],path=path)
    assert list_timetables(path=path)[0].name==name
    assert load_timetable(key,path=path)==[lesson()]


def test_csv_export_escapes_formulas():
    rows=[lesson("=SUM(1,2)"),lesson("Cloud, Computing")]
    records=list(csv.DictReader(io.StringIO(csv_bytes(rows).decode("utf-8-sig"))))
    assert list(records[0])==COLUMNS
    assert records[0]["course"]=="'=SUM(1,2)"
    assert records[1]["course"]=="Cloud, Computing"


def test_excel_export_weekly_view_and_literal_text():
    rows=[lesson("=SUM(1,2)",day="Tuesday"),lesson("CV",day="Monday")]
    wb=load_workbook(io.BytesIO(xlsx_bytes(rows)))
    assert wb.sheetnames==["Class sessions","Weekly view"]
    assert wb["Class sessions"]["A2"].value=="=SUM(1,2)"
    assert wb["Class sessions"]["A2"].data_type=="s"
    assert wb["Class sessions"]["A3"].value=="CV"
    assert "CV" in wb["Weekly view"]["A2"].value
    assert "09:00" in wb["Weekly view"]["B2"].value
