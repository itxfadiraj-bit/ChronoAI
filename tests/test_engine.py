import pandas as pd
from pathlib import Path
from datetime import date
from src.engine import *
from src.importer import extract,select
ROOT=Path(__file__).resolve().parents[1]
def sample():
    return [Lesson.from_row(r) for r in pd.read_csv(ROOT/'samples/timetable.csv').to_dict('records')]
def test_overlap_and_conflicts():
    rows=sample()
    assert len(conflicts(rows))==2
    assert not overlap(rows[0],rows[1])
def test_optimizer():
    rows=sample()
    output,m=solve(rows,["R101","R102","R103"])
    assert len(output)==len(rows)
    assert not conflicts(output)
    assert m["preference_pct"]>=80
    _,g=solve(rows,["R101","R102","R103"],mode="greedy")
    assert m["preference_pct"]>=g["preference_pct"]
def test_repair():
    rows=sample()
    output,m=solve(rows,["R101","R102","R103"],blocked=[("faculty","Instructor 1","Monday")])
    assert len(output)==len(rows)
    assert not any(r.faculty=="Instructor 1" and r.day=="Monday" for r in output)
    assert not conflicts(output)
def test_impossible():
    rows=sample()
    output,m=solve(rows,["R101"],days=["Monday"],blocked=[("room","R101","Monday")])
    assert output==[] and m["scheduled"]==0 and len(m["unscheduled"])==len(rows)
def test_import():
    raw,rows=extract((ROOT/"samples/timetable.csv").read_bytes(),"timetable.csv")
    selected=select(rows,"Make timetable for section A8")
    assert len(selected)==2 and all(r["section"]=="A8" for r in selected)
def test_ics():
    assert "BEGIN:VEVENT" in ics(sample(),date(2026,12,21))
def test_excel_word_pdf_import():
    import io
    from docx import Document
    import fitz
    buf=io.BytesIO(); pd.read_csv(ROOT/'samples/timetable.csv').to_excel(buf,index=False)
    _,rows=extract(buf.getvalue(),"test.xlsx"); assert len(rows)==6
    doc=Document(); table=doc.add_table(rows=1,cols=7)
    for cell,value in zip(table.rows[0].cells,COLUMNS): cell.text=value
    for cell,value in zip(table.add_row().cells,asdict(sample()[0]).values()): cell.text=value
    buf=io.BytesIO(); doc.save(buf); _,rows=extract(buf.getvalue(),"test.docx"); assert len(rows)==1
    pdf=fitz.open(); p=pdf.new_page(); p.insert_text((50,50),"Section A8 timetable")
    raw,_=extract(pdf.tobytes(),"test.pdf"); assert "Section A8" in raw
def test_ocr():
    import io, shutil, pytest
    from PIL import Image,ImageDraw,ImageFont
    if not shutil.which("tesseract"): pytest.skip("Tesseract not installed")
    img=Image.new("RGB",(1000,180),"white")
    ImageDraw.Draw(img).text((20,30),"SECTION A8 TIMETABLE",font=ImageFont.truetype("DejaVuSans.ttf",40),fill="black")
    buf=io.BytesIO(); img.save(buf,format="PNG")
    raw,_=extract(buf.getvalue(),"test.png"); assert "SECTION" in raw.upper()
