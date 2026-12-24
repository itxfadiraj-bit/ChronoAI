"""SQLite storage for named local timetable snapshots.

The database belongs to the local user's machine, not to the Git repository.
No authentication or multi-user isolation is implied.
"""
from contextlib import contextmanager, closing
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
import os
import sqlite3

from src.engine import Lesson, COLUMNS

SCHEMA_VERSION = 1
DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / ".chronoai" / "timetables.sqlite3"
MAX_SESSIONS = 10000


class DuplicateTimetableError(ValueError):
    pass


@dataclass(frozen=True)
class TimetableSummary:
    id: int
    name: str
    session_count: int
    created_at: str
    updated_at: str


def database_path():
    return Path(os.environ.get("CHRONOAI_DB_PATH") or DEFAULT_DB_PATH).expanduser()


@contextmanager
def _connect(path=None):
    path = Path(path) if path is not None else database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=5)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS timetables (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        name_key TEXT NOT NULL UNIQUE,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                """)
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        timetable_id INTEGER NOT NULL REFERENCES timetables(id) ON DELETE CASCADE,
                        position INTEGER NOT NULL CHECK(position >= 0),
                        course TEXT NOT NULL,
                        section TEXT NOT NULL,
                        faculty TEXT NOT NULL,
                        room TEXT NOT NULL,
                        day TEXT NOT NULL,
                        start TEXT NOT NULL,
                        end TEXT NOT NULL,
                        PRIMARY KEY (timetable_id, position)
                    )
                """)
                connection.execute("PRAGMA user_version = 1")
            elif version != SCHEMA_VERSION:
                raise ValueError("Unsupported database version. Keep a backup before upgrading.")
            yield connection


def _clean_name(name):
    name = str(name).strip()
    if not 1 <= len(name) <= 100 or any(ord(c) < 32 for c in name):
        raise ValueError("Timetable name must contain 1–100 characters without control characters.")
    return name


def _validate_rows(rows):
    rows = list(rows)
    if not rows or len(rows) > MAX_SESSIONS:
        raise ValueError(f"Save between 1 and {MAX_SESSIONS} class sessions.")
    return [Lesson.from_row(asdict(row)) for row in rows]


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_timetable(name, rows, *, path=None, overwrite=False):
    """Save an independent ordered snapshot. Overwrite is explicit and atomic."""
    name = _clean_name(name)
    validated = _validate_rows(rows)
    stamp = _now()
    with _connect(path) as db:
        existing = db.execute("SELECT id FROM timetables WHERE name_key = ?", (name.casefold(),)).fetchone()
        if existing:
            if not overwrite:
                raise DuplicateTimetableError("A timetable with this name already exists. Choose a new name or confirm overwrite.")
            timetable_id = existing["id"]
            db.execute("UPDATE timetables SET name=?, updated_at=? WHERE id=?", (name, stamp, timetable_id))
            db.execute("DELETE FROM sessions WHERE timetable_id=?", (timetable_id,))
        else:
            cursor = db.execute(
                "INSERT INTO timetables(name,name_key,created_at,updated_at) VALUES (?,?,?,?)",
                (name, name.casefold(), stamp, stamp)
            )
            timetable_id = cursor.lastrowid
        db.executemany(
            "INSERT INTO sessions(timetable_id,position,course,section,faculty,room,day,start,end) VALUES (?,?,?,?,?,?,?,?,?)",
            [(timetable_id, i, *(getattr(row, k) for k in COLUMNS)) for i, row in enumerate(validated)]
        )
        return timetable_id


def list_timetables(*, path=None):
    with _connect(path) as db:
        return [TimetableSummary(**dict(r)) for r in db.execute("""
            SELECT t.id, t.name, count(s.position) AS session_count, t.created_at, t.updated_at
            FROM timetables t LEFT JOIN sessions s ON t.id = s.timetable_id
            GROUP BY t.id ORDER BY t.updated_at DESC, t.id DESC
        """)]


def load_timetable(timetable_id, *, path=None):
    """Load an ordered snapshot, independent of the currently active workspace."""
    with _connect(path) as db:
        if db.execute("SELECT 1 FROM timetables WHERE id=?", (timetable_id,)).fetchone() is None:
            raise ValueError("Saved timetable not found.")
        records = db.execute("""
            SELECT course,section,faculty,room,day,start,end
            FROM sessions WHERE timetable_id=? ORDER BY position
        """, (timetable_id,)).fetchall()
        return [Lesson.from_row(dict(record)) for record in records]


def delete_timetable(timetable_id, *, path=None):
    """Delete one named snapshot and its sessions, returning whether it existed."""
    with _connect(path) as db:
        cursor = db.execute("DELETE FROM timetables WHERE id=?", (timetable_id,))
        return cursor.rowcount == 1
