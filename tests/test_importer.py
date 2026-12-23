import io
import pandas as pd
import pytest
from src.importer import extract, normalize_time, select, split_time_range

def test_titled_csv_and_time_range():
    data = b"Weekly timetable\nSection A8\nSubject Name,Weekday,Time Slot,Teacher Name,Room No.\nAI,Mon,9:00 AM - 10:15 AM,Maryam,R101\n"
    raw, rows = extract(data, "schedule.csv")
    assert len(rows) == 1
    assert rows[0] == {"course":"AI","section":"A8","faculty":"Maryam","room":"R101","day":"Monday","start":"09:00","end":"10:15"}
    assert "Weekly timetable" in raw

def test_excel_title_and_sheet_section():
    file = io.BytesIO()
    with pd.ExcelWriter(file, engine="openpyxl") as writer:
        pd.DataFrame([
            ["University Timetable",None,None,None,None],
            ["Subject","Day","Time","Teacher","Room"],
            ["AI","Tue","09:00 - 10:15","Instructor","R101"]
        ]).to_excel(writer,sheet_name="Section A8",header=False,index=False)
        pd.DataFrame([
            ["Course","Day","From","To","Room"],
            ["CV","Thu","13:00","14:00","R102"]
        ]).to_excel(writer,sheet_name="A1",header=False,index=False)
    raw, rows = extract(file.getvalue(), "schedule.xlsx")
    assert len(rows) == 2
    assert len(select(rows,"Extract section A8")) == 1
    assert rows[1]["section"] == "A1"
    assert "Sheet: Section A8" in raw

def test_text_table_and_duplicate():
    data = b"Section A8\nSubject | Day | Time Slot | Room\nAI | Mon | 09:00 - 10:15 | R101\nAI | Mon | 09:00 - 10:15 | R101\n"
    raw, rows = extract(data,"schedule.txt")
    assert len(rows) == 1 and rows[0]["section"] == "A8"

def test_word_title_time_range():
    from docx import Document
    doc=Document()
    doc.add_paragraph("Section A8")
    t=doc.add_table(rows=2,cols=4)
    for r,values in zip(t.rows,[["Course","Day","Time","Room"],["AI","Wed","09:00 - 10:15","R101"]]):
        for cell,value in zip(r.cells,values): cell.text=value
    buf=io.BytesIO(); doc.save(buf)
    _,rows=extract(buf.getvalue(),"schedule.docx")
    assert len(rows)==1 and rows[0]["section"]=="A8"

def test_pdf_table_columns():
    import fitz
    doc=fitz.open(); page=doc.new_page()
    page.insert_text((50,30),"Section A8")
    xs=[50,170,290,420,540]; ys=[45,75,105]
    for x in xs: page.draw_line((x,ys[0]),(x,ys[-1]))
    for y in ys: page.draw_line((xs[0],y),(xs[-1],y))
    for i,values in enumerate([["Course","Day","Time","Room"],["AI","Mon","09:00 - 10:15","R101"]]):
        for j,v in enumerate(values): page.insert_text((xs[j]+4,ys[i]+19),v,fontsize=10)
    raw,rows=extract(doc.tobytes(),"schedule.pdf")
    assert len(rows)==1 and rows[0]["start"]=="09:00" and rows[0]["section"]=="A8"
    assert "Page 1" in raw

def test_unknown_layout_and_empty_validation():
    raw,rows=extract(b"Unstructured paragraph, no table","schedule.txt")
    assert raw and rows==[]
    with pytest.raises(ValueError,match="empty"):
        extract(b"","schedule.csv")
    assert normalize_time(.5)=="12:00"


def test_shorthand_time_range():
    assert split_time_range("2:00 - 3:15 PM") == ("14:00", "15:15")
    assert split_time_range("11:00 - 1:00 PM") == ("11:00", "13:00")
    assert split_time_range("11:00 PM - 1:00") == ("23:00", "")
