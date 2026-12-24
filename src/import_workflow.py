"""Pure helpers for safe, reviewable document imports."""
from hashlib import sha256
from src.engine import Lesson, minutes
from src.importer import select


def document_token(data, name):
    """Invalidate previews when the file contents or name change."""
    return sha256(name.encode("utf-8") + b"\0" + data).hexdigest()


def semesters_for(rows):
    return sorted({str(r["_semester"]) for r in rows if r.get("_semester")}, key=int)


def sections_for(rows, semester=""):
    return sorted({
        str(r["section"]).strip() for r in rows
        if r.get("section") and (not semester or str(r.get("_semester", "")) == semester)
    }, key=str.casefold)


def filter_document(rows, semester="", section=""):
    """Do not silently combine repeated section labels across semesters."""
    prompt = f"semester {semester}" if semester else ""
    return select(rows, prompt, section)


def lesson_key(lesson: Lesson):
    """Compare exact class identity, ignoring capitalization and time padding."""
    return (
        lesson.course.strip().casefold(), lesson.section.strip().casefold(),
        lesson.faculty.strip().casefold(), lesson.room.strip().casefold(),
        lesson.day.casefold(), minutes(lesson.start), minutes(lesson.end),
    )


def unique_import(existing, incoming, append):
    """Preserve existing rows on append; skip exact duplicate incoming sessions."""
    output = list(existing) if append else []
    known = {lesson_key(r) for r in output}
    added, skipped = 0, 0
    for row in incoming:
        key = lesson_key(row)
        if key in known:
            skipped += 1
        else:
            output.append(row)
            known.add(key)
            added += 1
    return output, added, skipped
