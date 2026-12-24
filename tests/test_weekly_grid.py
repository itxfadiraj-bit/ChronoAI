import io
import pandas as pd
import pytest
from src.importer import extract, select

def test_headerless_week_grid_and_semester_filter():
    from src.importer import weekly_grid_rows
    matrix = [
        ["ARTIFICIAL INTELLIGENCE (F2026)"],
        ["Bacth-F2025376 3rd Semester"],
        ["CC112","Object Oriented Programming",3,"","A8","Instructor 1","8:00-9:15 (R101)","","","","",""],
        ["Bacth-F2024376 5th Semester"],
        ["CC371","Artificial Intelligence",3,"","A8","Instructor 2","3:30-4:45 (R102)","","","5:00-6:15 (R103)","",""],
        ["AI372L","Machine Learning Lab",1,"","A8","TBA","","","","","","11:00-1:30 (R104)"],
    ]
    file=io.BytesIO()
    pd.DataFrame(matrix).to_excel(file,index=False,header=False)
    raw,rows=extract(file.getvalue(),"week_grid.xlsx")
    assert len(rows)==4 and "Detected weekly grid" in raw
    with pytest.raises(ValueError,match="semesters 3, 5"):
        select(rows,"","A8")
    selected=select(rows,"Extract section A8 from 5th semester")
    assert len(selected)==3
    assert selected[0]["day"]=="Monday" and selected[0]["start"]=="15:30"
    assert selected[1]["day"]=="Thursday" and selected[1]["room"]=="R103"
    assert selected[2]["day"]=="Saturday" and selected[2]["end"]=="13:30"
