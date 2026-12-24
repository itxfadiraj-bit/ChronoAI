"""Spreadsheet exports that preserve timetable text and neutralize formulas."""
import csv
import io
from dataclasses import asdict

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.engine import COLUMNS, DAYS, Lesson, minutes

HEADERS = ["Course", "Section", "Instructor", "Room", "Day", "Start", "End"]
NAVY = "18233D"
PURPLE = "6356DC"
LIGHT = "F0EEFC"


def _validated(rows):
    return [Lesson.from_row(asdict(r)) for r in rows]


def _safe_csv(value):
    text = str(value)
    # Spreadsheet apps may execute a formula in CSV cells. Prefix risky text.
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text
    return text


def csv_bytes(rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(COLUMNS)
    for row in _validated(rows):
        writer.writerow([_safe_csv(getattr(row, k)) for k in COLUMNS])
    return output.getvalue().encode("utf-8-sig")


def _cell(sheet, row, col, value):
    cell = sheet.cell(row, col, str(value))
    # Force literal text even when an uploaded course begins with '='.
    cell.data_type = "s"
    return cell


def _header(sheet, labels):
    for i, label in enumerate(labels, 1):
        c = _cell(sheet, 1, i, label)
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.font = Font(color="FFFFFF", bold=True)
        c.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 28
    sheet.freeze_panes = "A2"
    sheet.sheet_view.showGridLines = False


def xlsx_bytes(rows):
    """Generate a two-sheet workbook with a class list and readable weekly view."""
    rows = _validated(rows)
    workbook = Workbook()
    sessions = workbook.active
    sessions.title = "Class sessions"
    _header(sessions, HEADERS)
    for i, row in enumerate(rows, 2):
        for j, k in enumerate(COLUMNS, 1):
            cell = _cell(sessions, i, j, getattr(row, k))
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if i % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="F4F6FB")
        sessions.row_dimensions[i].height = 34
    sessions.auto_filter.ref = f"A1:G{len(rows)+1}"
    for col, width in enumerate([36, 12, 27, 16, 15, 12, 12], 1):
        sessions.column_dimensions[get_column_letter(col)].width = width

    calendar = workbook.create_sheet("Weekly view")
    _header(calendar, DAYS)
    for j, day in enumerate(DAYS, 1):
        calendar.column_dimensions[get_column_letter(j)].width = 33
        items = sorted((r for r in rows if r.day == day), key=lambda r:(minutes(r.start),r.course.casefold()))
        for i, row in enumerate(items, 2):
            c = _cell(calendar, i, j, f"{row.start} – {row.end}\n{row.course}\n{row.section} · {row.room}\n{row.faculty}")
            c.alignment = Alignment(wrap_text=True, vertical="center")
            c.font = Font(color=NAVY, size=11)
            c.fill = PatternFill("solid", fgColor=LIGHT)
            c.border = Border(left=Side(style="medium",color=PURPLE))
            calendar.row_dimensions[i].height = 74
    calendar.sheet_properties.pageSetUpPr.fitToPage = True
    calendar.page_setup.orientation = "landscape"
    calendar.page_setup.fitToWidth = 1
    calendar.page_setup.fitToHeight = 0
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
