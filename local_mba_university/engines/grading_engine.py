"""Grading, prerequisite unlocking, GPA audit, and exam assembly engine."""

from __future__ import annotations

import json
import random
import sqlite3
from typing import Any, Optional

import database

PASSING_THRESHOLD = 80.0
UNIT_EXAM_SIZE = 15
FINAL_EXAM_SIZE = 30
OPEN_ENROLLMENT = True


class PrerequisiteError(ValueError):
    """Raised when a student attempts an exam for a LOCKED course."""


def _with_conn(conn: Optional[sqlite3.Connection]) -> tuple[sqlite3.Connection, bool]:
    if conn is not None:
        return conn, False
    return database.get_connection(), True


def get_missing_prerequisites(
    course_id: int,
    conn: Optional[sqlite3.Connection] = None,
    _visited: Optional[set[int]] = None,
) -> list[dict[str, Any]]:
    """Return list of prerequisite courses (id, code, title) not yet PASSED."""
    active_conn, should_close = _with_conn(conn)
    visited = _visited if _visited is not None else set()
    if course_id in visited:
        return []
    visited.add(course_id)

    try:
        rows = active_conn.execute(
            """
            SELECT c.id, c.code, c.title
            FROM course_prerequisites cp
            JOIN courses c ON c.id = cp.required_course_id
            WHERE cp.course_id = ?
            ORDER BY c.code
            """,
            (course_id,),
        ).fetchall()

        missing: list[dict[str, Any]] = []
        for row in rows:
            req_id = int(row["id"])
            if get_course_status(req_id, conn=active_conn, _visited=visited.copy()) != "PASSED":
                missing.append(
                    {"id": req_id, "code": row["code"], "title": row["title"]}
                )
        return missing
    finally:
        if should_close:
            active_conn.close()


def get_passed_unit_ids(
    course_id: int,
    conn: Optional[sqlite3.Connection] = None,
) -> set[int]:
    """Return the set of unit IDs in a course that have achieved >= 80%."""
    active_conn, should_close = _with_conn(conn)
    try:
        rows = active_conn.execute(
            """
            SELECT DISTINCT ea.unit_id
            FROM exam_attempts ea
            JOIN units u ON u.id = ea.unit_id
            WHERE u.course_id = ?
              AND ea.is_final_exam = 0
              AND ea.score_percent >= ?
            """,
            (course_id, PASSING_THRESHOLD),
        ).fetchall()
        return {int(r["unit_id"]) for r in rows if r["unit_id"] is not None}
    finally:
        if should_close:
            active_conn.close()


def has_passed_course_final(
    course_id: int,
    conn: Optional[sqlite3.Connection] = None,
) -> bool:
    """Return True if the course comprehensive final exam has a score >= 80%."""
    active_conn, should_close = _with_conn(conn)
    try:
        row = active_conn.execute(
            """
            SELECT 1
            FROM exam_attempts
            WHERE course_id = ?
              AND is_final_exam = 1
              AND score_percent >= ?
            LIMIT 1
            """,
            (course_id, PASSING_THRESHOLD),
        ).fetchone()
        return row is not None
    finally:
        if should_close:
            active_conn.close()


def get_course_status(
    course_id: int,
    conn: Optional[sqlite3.Connection] = None,
    _visited: Optional[set[int]] = None,
) -> str:
    """Determine course status: 'LOCKED', 'AVAILABLE', or 'PASSED'."""
    active_conn, should_close = _with_conn(conn)
    try:
        missing = get_missing_prerequisites(
            course_id, conn=active_conn, _visited=_visited
        )
        if not OPEN_ENROLLMENT and missing:
            return "LOCKED"

        total_units_row = active_conn.execute(
            "SELECT COUNT(*) AS cnt FROM units WHERE course_id = ?", (course_id,)
        ).fetchone()
        total_units = int(total_units_row["cnt"]) if total_units_row else 6

        passed_units = get_passed_unit_ids(course_id, conn=active_conn)
        if len(passed_units) >= total_units and has_passed_course_final(
            course_id, conn=active_conn
        ):
            return "PASSED"

        return "AVAILABLE"
    finally:
        if should_close:
            active_conn.close()


def get_course_progress(
    course_id: int,
    conn: Optional[sqlite3.Connection] = None,
) -> dict[str, Any]:
    """Return detailed unlock and completion metrics for a course."""
    active_conn, should_close = _with_conn(conn)
    try:
        missing = get_missing_prerequisites(course_id, conn=active_conn)
        total_units_row = active_conn.execute(
            "SELECT COUNT(*) AS cnt FROM units WHERE course_id = ?", (course_id,)
        ).fetchone()
        total_units = int(total_units_row["cnt"]) if total_units_row else 6
        passed_unit_ids = get_passed_unit_ids(course_id, conn=active_conn)
        final_passed = has_passed_course_final(course_id, conn=active_conn)

        if missing:
            status = "LOCKED"
        elif len(passed_unit_ids) >= total_units and final_passed:
            status = "PASSED"
        else:
            status = "AVAILABLE"

        return {
            "course_id": course_id,
            "status": status,
            "missing_prerequisites": missing,
            "units_passed": len(passed_unit_ids),
            "total_units": total_units,
            "passed_unit_ids": sorted(passed_unit_ids),
            "can_take_final": (not missing) and (len(passed_unit_ids) >= total_units),
            "final_passed": final_passed,
        }
    finally:
        if should_close:
            active_conn.close()


def percent_to_gpa(score_percent: float) -> float:
    """Convert a passing percentage (>= 80%) to the 4.0 GPA scale."""
    if score_percent >= 93.0:
        return 4.0
    if score_percent >= 90.0:
        return 3.7
    if score_percent >= 87.0:
        return 3.3
    if score_percent >= 83.0:
        return 3.0
    if score_percent >= 80.0:
        return 2.7
    return 0.0


def percent_to_letter(score_percent: float) -> str:
    """Convert a percentage score to a letter grade."""
    if score_percent >= 93.0:
        return "A"
    if score_percent >= 90.0:
        return "A-"
    if score_percent >= 87.0:
        return "B+"
    if score_percent >= 83.0:
        return "B"
    if score_percent >= 80.0:
        return "B-"
    return "NC"


def get_degree_audit(conn: Optional[sqlite3.Connection] = None) -> dict[str, Any]:
    """Compute cumulative GPA, track credit tallies, and overall degree completion."""
    active_conn, should_close = _with_conn(conn)
    try:
        courses = active_conn.execute(
            "SELECT id, code, title, track, credits FROM courses ORDER BY id"
        ).fetchall()

        core_earned = 0
        ent_earned = 0
        total_quality_points = 0.0
        total_graded_credits = 0
        courses_passed = 0
        course_grades: dict[int, dict[str, Any]] = {}

        for course in courses:
            cid = int(course["id"])
            credits = int(course["credits"])
            if get_course_status(cid, conn=active_conn) != "PASSED":
                continue

            row = active_conn.execute(
                """
                SELECT MAX(score_percent) AS best_score
                FROM exam_attempts
                WHERE course_id = ?
                  AND is_final_exam = 1
                  AND score_percent >= ?
                """,
                (cid, PASSING_THRESHOLD),
            ).fetchone()
            best_score = float(row["best_score"]) if row and row["best_score"] is not None else 0.0
            gpa_pts = percent_to_gpa(best_score)

            courses_passed += 1
            if course["track"] == "CORE":
                core_earned += credits
            else:
                ent_earned += credits

            total_quality_points += gpa_pts * credits
            total_graded_credits += credits
            course_grades[cid] = {
                "code": course["code"],
                "score_percent": round(best_score, 1),
                "gpa_points": gpa_pts,
                "letter_grade": percent_to_letter(best_score),
            }

        total_earned = core_earned + ent_earned
        cumulative_gpa = (
            round(total_quality_points / total_graded_credits, 2)
            if total_graded_credits > 0
            else 0.0
        )
        completion_percent = round((total_earned / 36.0) * 100.0, 1)

        return {
            "cumulative_gpa": cumulative_gpa,
            "total_credits_earned": total_earned,
            "total_credits_required": 36,
            "core_credits_earned": core_earned,
            "core_credits_required": 27,
            "entrepreneurship_credits_earned": ent_earned,
            "entrepreneurship_credits_required": 9,
            "completion_percent": completion_percent,
            "courses_passed": courses_passed,
            "total_courses": len(courses),
            "diploma_unlocked": total_earned >= 36,
            "course_grades": course_grades,
        }
    finally:
        if should_close:
            active_conn.close()


def _materialize_question(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a DB question row into a concrete exam question dict."""
    q_type = row["question_type"]
    gen_key = row["generator_key"]

    if q_type == "DYNAMIC_MATH" and gen_key:
        try:
            from engines import math_generators

            if hasattr(math_generators, "generate_by_key"):
                generated = math_generators.generate_by_key(gen_key)
                return {
                    "source_question_id": int(row["id"]),
                    "unit_id": int(row["unit_id"]),
                    "question_type": "DYNAMIC_MATH",
                    "generator_key": gen_key,
                    "question_text": generated["question_text"],
                    "options": list(generated["options"]),
                    "correct_answer": generated["correct_answer"],
                    "explanation": generated["explanation"],
                }
        except ImportError:
            pass

    options = json.loads(row["options_json"])
    return {
        "source_question_id": int(row["id"]),
        "unit_id": int(row["unit_id"]),
        "question_type": q_type,
        "generator_key": gen_key,
        "question_text": row["question_text"],
        "options": list(options),
        "correct_answer": row["correct_answer"],
        "explanation": row["explanation"],
    }


def _draw_unit_questions(
    unit_id: int,
    target_count: int,
    conn: sqlite3.Connection,
) -> list[dict[str, Any]]:
    """Draw up to target_count questions for a single unit, mixing static and dynamic."""
    rows = conn.execute(
        "SELECT * FROM questions WHERE unit_id = ?",
        (unit_id,),
    ).fetchall()
    if not rows:
        return []

    static_rows = [r for r in rows if r["question_type"] == "STATIC_MCQ"]
    dynamic_rows = [r for r in rows if r["question_type"] == "DYNAMIC_MATH"]

    random.shuffle(static_rows)
    selected: list[dict[str, Any]] = []

    # Include dynamic math questions (up to ~1/3 of target_count, or more if static is short)
    if dynamic_rows:
        dyn_quota = min(max(2, target_count // 3), target_count)
        for i in range(dyn_quota):
            tpl = dynamic_rows[i % len(dynamic_rows)]
            selected.append(_materialize_question(tpl))

    remaining = target_count - len(selected)
    for r in static_rows[:remaining]:
        selected.append(_materialize_question(r))

    # If still short and dynamic generators exist, top up with fresh dynamic instances
    while len(selected) < target_count and dynamic_rows:
        tpl = random.choice(dynamic_rows)
        selected.append(_materialize_question(tpl))

    random.shuffle(selected)
    return selected


def generate_exam(
    unit_id: Optional[int] = None,
    is_final: bool = False,
    course_id: Optional[int] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> dict[str, Any]:
    """Assemble a 15-question Unit Exam or 30-question Comprehensive Course Final."""
    active_conn, should_close = _with_conn(conn)
    try:
        if course_id is None:
            if unit_id is None:
                raise ValueError("Either unit_id or course_id must be provided.")
            unit_row = active_conn.execute(
                "SELECT course_id FROM units WHERE id = ?", (unit_id,)
            ).fetchone()
            if unit_row is None:
                raise ValueError(f"Unit {unit_id} not found.")
            course_id = int(unit_row["course_id"])

        course_row = active_conn.execute(
            "SELECT id, code, title FROM courses WHERE id = ?", (course_id,)
        ).fetchone()
        if course_row is None:
            raise ValueError(f"Course {course_id} not found.")

        if get_course_status(course_id, conn=active_conn) == "LOCKED":
            missing = get_missing_prerequisites(course_id, conn=active_conn)
            codes = ", ".join(m["code"] for m in missing)
            raise PrerequisiteError(
                f"Course {course_row['code']} is LOCKED. Complete prerequisites first: {codes}"
            )

        questions: list[dict[str, Any]] = []
        if is_final:
            unit_rows = active_conn.execute(
                "SELECT id FROM units WHERE course_id = ? ORDER BY unit_number",
                (course_id,),
            ).fetchall()
            per_unit = FINAL_EXAM_SIZE // max(len(unit_rows), 1)
            for u in unit_rows:
                questions.extend(
                    _draw_unit_questions(int(u["id"]), per_unit, active_conn)
                )
            random.shuffle(questions)
            unit_id = None
        else:
            if unit_id is None:
                raise ValueError("unit_id is required for a unit exam.")
            questions = _draw_unit_questions(unit_id, UNIT_EXAM_SIZE, active_conn)

        for idx, q in enumerate(questions, start=1):
            q["question_index"] = idx
            q["q_key"] = f"q_{idx}"

        return {
            "course_id": course_id,
            "course_code": course_row["code"],
            "course_title": course_row["title"],
            "unit_id": unit_id,
            "is_final_exam": is_final,
            "total_questions": len(questions),
            "questions": questions,
        }
    finally:
        if should_close:
            active_conn.close()
