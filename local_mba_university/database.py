"""SQLite database connection and schema management for Local MBA University."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = Path(
    os.environ.get("MBA_DB_PATH", str(BASE_DIR / "mba_university.db"))
)
DEFAULT_CATALOG_PATH = BASE_DIR / "data" / "catalog_seed.json"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    track TEXT NOT NULL CHECK (track IN ('CORE', 'ENTREPRENEURSHIP')),
    credits INTEGER NOT NULL DEFAULT 3,
    description TEXT NOT NULL,
    oer_source_title TEXT NOT NULL,
    oer_url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS course_prerequisites (
    course_id INTEGER NOT NULL,
    required_course_id INTEGER NOT NULL,
    PRIMARY KEY (course_id, required_course_id),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (required_course_id) REFERENCES courses(id) ON DELETE CASCADE,
    CHECK (course_id != required_course_id)
);

CREATE TABLE IF NOT EXISTS units (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    unit_number INTEGER NOT NULL CHECK (unit_number BETWEEN 1 AND 6),
    title TEXT NOT NULL,
    reading_assignment TEXT NOT NULL,
    pdf_filename TEXT NOT NULL DEFAULT '',
    key_concepts TEXT NOT NULL,
    UNIQUE (course_id, unit_number),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_id INTEGER NOT NULL,
    question_type TEXT NOT NULL CHECK (question_type IN ('STATIC_MCQ', 'DYNAMIC_MATH')),
    generator_key TEXT,
    question_text TEXT NOT NULL,
    options_json TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    explanation TEXT NOT NULL,
    FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS exam_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    unit_id INTEGER,
    is_final_exam INTEGER NOT NULL DEFAULT 0 CHECK (is_final_exam IN (0, 1)),
    timestamp TEXT NOT NULL,
    score_percent REAL NOT NULL,
    passed INTEGER NOT NULL DEFAULT 0 CHECK (passed IN (0, 1)),
    answers_snapshot_json TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lesson_section_reads (
    unit_id INTEGER NOT NULL,
    section_index INTEGER NOT NULL,
    read_at TEXT NOT NULL,
    PRIMARY KEY (unit_id, section_index),
    FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quick_check_responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_id INTEGER NOT NULL,
    section_index INTEGER NOT NULL,
    answer_text TEXT NOT NULL,
    verdict TEXT NOT NULL,
    feedback TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE
);
"""


def get_connection(db_path: Optional[Path | str] = None) -> sqlite3.Connection:
    """Open a SQLite connection with Row factory and foreign keys enabled."""
    target_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Create all database tables if they do not already exist."""
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def seed_catalog(
    conn: sqlite3.Connection,
    catalog_path: Optional[Path | str] = None,
) -> None:
    """Idempotently load courses, prerequisites, and units from catalog_seed.json."""
    path = Path(catalog_path) if catalog_path is not None else DEFAULT_CATALOG_PATH
    data = json.loads(path.read_text(encoding="utf-8"))
    courses = data.get("courses", [])

    code_to_id: dict[str, int] = {}

    for course in courses:
        conn.execute(
            """
            INSERT OR IGNORE INTO courses
                (code, title, track, credits, description, oer_source_title, oer_url)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                course["code"],
                course["title"],
                course["track"],
                course.get("credits", 3),
                course["description"],
                course["oer_source_title"],
                course["oer_url"],
            ),
        )
        row = conn.execute(
            "SELECT id FROM courses WHERE code = ?", (course["code"],)
        ).fetchone()
        code_to_id[course["code"]] = int(row["id"])

    for course in courses:
        course_id = code_to_id[course["code"]]
        for req_code in course.get("prerequisites", []):
            req_id = code_to_id[req_code]
            conn.execute(
                """
                INSERT OR IGNORE INTO course_prerequisites (course_id, required_course_id)
                VALUES (?, ?)
                """,
                (course_id, req_id),
            )

        for unit in course.get("units", []):
            conn.execute(
                """
                INSERT OR IGNORE INTO units
                    (course_id, unit_number, title, reading_assignment, pdf_filename, key_concepts)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    course_id,
                    unit["unit_number"],
                    unit["title"],
                    unit["reading_assignment"],
                    unit.get("pdf_filename", ""),
                    unit["key_concepts"],
                ),
            )

    conn.commit()


def init_db(
    db_path: Optional[Path | str] = None,
    catalog_path: Optional[Path | str] = None,
) -> Path:
    """Initialize SQLite schema and idempotently seed the course catalog and question bank."""
    target = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    conn = get_connection(target)
    try:
        create_schema(conn)
        seed_catalog(conn, catalog_path=catalog_path)
        bank_path = BASE_DIR / "data" / "question_bank.json"
        if bank_path.is_file():
            existing_q = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            if existing_q == 0:
                import import_questions

                import_questions.import_question_bank(bank_path=bank_path, conn=conn)
    finally:
        conn.close()
    return target


if __name__ == "__main__":
    db_file = init_db()
    print(f"Database initialized and seeded at: {db_file}")
