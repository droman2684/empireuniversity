"""FastAPI web server and exam API for Local MBA University."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import database
from engines import answer_reviewer, grading_engine

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
LESSONS_PATH = BASE_DIR / "data" / "lessons.json"


def _load_lessons() -> dict[str, Any]:
    if not LESSONS_PATH.is_file():
        return {}
    return json.loads(LESSONS_PATH.read_text(encoding="utf-8"))


def _ensure_sessions_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS exam_sessions (
            session_id TEXT PRIMARY KEY,
            course_id INTEGER NOT NULL,
            unit_id INTEGER,
            is_final_exam INTEGER NOT NULL DEFAULT 0,
            exam_payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def create_exam_session(
    conn: sqlite3.Connection,
    unit_id: Optional[int] = None,
    is_final: bool = False,
    course_id: Optional[int] = None,
) -> dict[str, Any]:
    """Generate an exam, persist its answer key in exam_sessions, and return session info."""
    _ensure_sessions_table(conn)
    exam = grading_engine.generate_exam(
        unit_id=unit_id,
        is_final=is_final,
        course_id=course_id,
        conn=conn,
    )
    session_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO exam_sessions
            (session_id, course_id, unit_id, is_final_exam, exam_payload_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            session_id,
            exam["course_id"],
            exam["unit_id"],
            1 if exam["is_final_exam"] else 0,
            json.dumps(exam),
            now_iso,
        ),
    )
    conn.commit()
    exam["session_id"] = session_id
    return exam


def evaluate_exam_session(
    conn: sqlite3.Connection,
    session_id: str,
    submitted_answers: dict[str, str],
) -> dict[str, Any]:
    """Grade submitted answers against stored session answer key and record attempt."""
    _ensure_sessions_table(conn)
    row = conn.execute(
        "SELECT * FROM exam_sessions WHERE session_id = ?",
        (session_id,),
    ).fetchone()
    if row is None:
        raise KeyError(f"Exam session '{session_id}' not found.")

    exam = json.loads(row["exam_payload_json"])
    course_id = int(exam["course_id"])
    unit_id = exam["unit_id"]
    is_final = bool(exam["is_final_exam"])

    if grading_engine.get_course_status(course_id, conn=conn) == "LOCKED":
        missing = grading_engine.get_missing_prerequisites(course_id, conn=conn)
        codes = ", ".join(m["code"] for m in missing)
        raise grading_engine.PrerequisiteError(
            f"Course {exam['course_code']} is LOCKED. Complete prerequisites first: {codes}"
        )

    questions = exam["questions"]
    total = len(questions)
    correct_count = 0
    breakdown: list[dict[str, Any]] = []

    for q in questions:
        q_key = q["q_key"]
        selected = submitted_answers.get(q_key, "")
        correct = q["correct_answer"]
        is_correct = selected == correct
        if is_correct:
            correct_count += 1
        breakdown.append(
            {
                "q_key": q_key,
                "question_index": q["question_index"],
                "question_text": q["question_text"],
                "options": q["options"],
                "selected_answer": selected,
                "correct_answer": correct,
                "is_correct": is_correct,
                "explanation": q["explanation"],
            }
        )

    score_percent = round((correct_count / total) * 100.0, 1) if total > 0 else 0.0
    passed = score_percent >= grading_engine.PASSING_THRESHOLD
    now_iso = datetime.now(timezone.utc).isoformat()

    snapshot = {
        "session_id": session_id,
        "correct_count": correct_count,
        "total_questions": total,
        "answers": submitted_answers,
    }
    cursor = conn.execute(
        """
        INSERT INTO exam_attempts
            (course_id, unit_id, is_final_exam, timestamp, score_percent, passed, answers_snapshot_json)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            course_id,
            unit_id,
            1 if is_final else 0,
            now_iso,
            score_percent,
            1 if passed else 0,
            json.dumps(snapshot),
        ),
    )
    conn.commit()
    attempt_id = cursor.lastrowid

    course_progress = grading_engine.get_course_progress(course_id, conn=conn)
    degree_audit = grading_engine.get_degree_audit(conn=conn)

    return {
        "attempt_id": attempt_id,
        "session_id": session_id,
        "course_id": course_id,
        "course_code": exam["course_code"],
        "course_title": exam["course_title"],
        "unit_id": unit_id,
        "is_final_exam": is_final,
        "correct_count": correct_count,
        "total_questions": total,
        "score_percent": score_percent,
        "passed": passed,
        "passing_threshold": grading_engine.PASSING_THRESHOLD,
        "breakdown": breakdown,
        "course_progress": course_progress,
        "degree_audit": degree_audit,
    }


@asynccontextmanager
async def lifespan(_app: FastAPI):
    database.init_db()
    conn = database.get_connection()
    try:
        _ensure_sessions_table(conn)
    finally:
        conn.close()
    yield


app = FastAPI(title="Local MBA University", lifespan=lifespan)

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    """Render the academic dashboard & prerequisite skill tree."""
    conn = database.get_connection()
    try:
        audit = grading_engine.get_degree_audit(conn=conn)
        rows = conn.execute(
            "SELECT * FROM courses ORDER BY id"
        ).fetchall()

        core_courses = []
        ent_courses = []
        for row in rows:
            cid = int(row["id"])
            prog = grading_engine.get_course_progress(cid, conn=conn)
            item = {
                "id": cid,
                "code": row["code"],
                "title": row["title"],
                "track": row["track"],
                "credits": int(row["credits"]),
                "description": row["description"],
                "oer_source_title": row["oer_source_title"],
                "status": prog["status"],
                "units_passed": prog["units_passed"],
                "total_units": prog["total_units"],
                "missing_prerequisites": prog["missing_prerequisites"],
                "grade": audit["course_grades"].get(cid),
            }
            if row["track"] == "CORE":
                core_courses.append(item)
            else:
                ent_courses.append(item)

        return templates.TemplateResponse(
            request,
            "dashboard.html",
            {
                "audit": audit,
                "core_courses": core_courses,
                "ent_courses": ent_courses,
            },
        )
    finally:
        conn.close()


@app.get("/course/{course_code}", response_class=HTMLResponse)
def course_detail(request: Request, course_code: str):
    """Render course syllabus, local PDF links, unit exam triggers, and attempt history."""
    conn = database.get_connection()
    try:
        course = conn.execute(
            "SELECT * FROM courses WHERE code = ?",
            (course_code.upper(),),
        ).fetchone()
        if course is None:
            raise HTTPException(status_code=404, detail=f"Course '{course_code}' not found.")

        cid = int(course["id"])
        audit = grading_engine.get_degree_audit(conn=conn)
        progress = grading_engine.get_course_progress(cid, conn=conn)
        passed_set = set(progress["passed_unit_ids"])

        unit_rows = conn.execute(
            "SELECT * FROM units WHERE course_id = ? ORDER BY unit_number",
            (cid,),
        ).fetchall()

        textbooks_dir = STATIC_DIR / "textbooks"
        lessons_data = _load_lessons()
        course_lessons = lessons_data.get(course["code"], {})
        units = []
        for u in unit_rows:
            uid = int(u["id"])
            best_row = conn.execute(
                """
                SELECT MAX(score_percent) AS best_score
                FROM exam_attempts
                WHERE unit_id = ? AND is_final_exam = 0
                """,
                (uid,),
            ).fetchone()
            best_score = (
                round(float(best_row["best_score"]), 1)
                if best_row and best_row["best_score"] is not None
                else None
            )
            pdf_name = u["pdf_filename"] or ""
            pdf_available = bool(pdf_name and (textbooks_dir / pdf_name).is_file())
            unit_lesson = course_lessons.get(str(u["unit_number"]))
            units.append(
                {
                    "id": uid,
                    "unit_number": int(u["unit_number"]),
                    "title": u["title"],
                    "reading_assignment": u["reading_assignment"],
                    "pdf_filename": pdf_name,
                    "pdf_available": pdf_available,
                    "key_concepts": u["key_concepts"],
                    "has_lesson": unit_lesson is not None,
                    "is_self_contained": bool(
                        unit_lesson and unit_lesson.get("self_contained")
                    ),
                    "estimated_minutes": (
                        unit_lesson.get("estimated_minutes") if unit_lesson else None
                    ),
                    "passed": uid in passed_set,
                    "best_score": best_score,
                }
            )

        attempt_rows = conn.execute(
            """
            SELECT ea.*, u.unit_number, u.title AS unit_title
            FROM exam_attempts ea
            LEFT JOIN units u ON u.id = ea.unit_id
            WHERE ea.course_id = ?
            ORDER BY ea.id DESC
            LIMIT 25
            """,
            (cid,),
        ).fetchall()
        attempts = []
        for a in attempt_rows:
            label = (
                "Comprehensive Course Final"
                if a["is_final_exam"]
                else f"Unit {a['unit_number']}: {a['unit_title']}"
            )
            attempts.append(
                {
                    "timestamp": a["timestamp"],
                    "exam_label": label,
                    "score_percent": float(a["score_percent"]),
                    "passed": bool(a["passed"]),
                }
            )

        return templates.TemplateResponse(
            request,
            "course_detail.html",
            {
                "audit": audit,
                "course": dict(course),
                "progress": progress,
                "units": units,
                "attempts": attempts,
            },
        )
    finally:
        conn.close()


@app.get("/lesson/{unit_id}", response_class=HTMLResponse)
def unit_lesson_page(request: Request, unit_id: int):
    """Render the guided lesson summary and step-by-step walkthrough for a unit."""
    conn = database.get_connection()
    try:
        unit = conn.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
        if unit is None:
            raise HTTPException(status_code=404, detail=f"Unit {unit_id} not found.")

        course = conn.execute(
            "SELECT * FROM courses WHERE id = ?", (int(unit["course_id"]),)
        ).fetchone()
        assert course is not None

        lessons_data = _load_lessons()
        lesson = lessons_data.get(course["code"], {}).get(str(unit["unit_number"]))
        if lesson is None:
            raise HTTPException(
                status_code=404,
                detail=f"Lesson not yet authored for {course['code']} Unit {unit['unit_number']}.",
            )

        sibling_units = conn.execute(
            "SELECT id, unit_number FROM units WHERE course_id = ? ORDER BY unit_number",
            (int(course["id"]),),
        ).fetchall()
        unit_ids = [int(r["id"]) for r in sibling_units]
        idx = unit_ids.index(unit_id)
        prev_id = unit_ids[idx - 1] if idx > 0 else None
        next_id = unit_ids[idx + 1] if idx + 1 < len(unit_ids) else None

        audit = grading_engine.get_degree_audit(conn=conn)
        progress = grading_engine.get_course_progress(int(course["id"]), conn=conn)

        read_sections = {
            int(r["section_index"])
            for r in conn.execute(
                "SELECT section_index FROM lesson_section_reads WHERE unit_id = ?",
                (unit_id,),
            )
        }
        # Latest Claude review for each section's Pause & Think question.
        quick_check_reviews: dict[int, dict[str, str]] = {}
        for r in conn.execute(
            "SELECT section_index, answer_text, verdict, feedback FROM quick_check_responses "
            "WHERE unit_id = ? ORDER BY id",
            (unit_id,),
        ):
            quick_check_reviews[int(r["section_index"])] = {
                "answer": r["answer_text"],
                "verdict": r["verdict"],
                "feedback": r["feedback"],
            }

        return templates.TemplateResponse(
            request,
            "lesson.html",
            {
                "audit": audit,
                "course": dict(course),
                "unit": dict(unit),
                "lesson": lesson,
                "progress": progress,
                "prev_unit_id": prev_id,
                "next_unit_id": next_id,
                "read_sections": read_sections,
                "quick_check_reviews": quick_check_reviews,
            },
        )
    finally:
        conn.close()


def _get_lesson_section(conn: sqlite3.Connection, unit_id: int, section_index: int) -> dict[str, Any]:
    unit = conn.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
    if unit is None:
        raise HTTPException(status_code=404, detail=f"Unit {unit_id} not found.")
    course = conn.execute(
        "SELECT code FROM courses WHERE id = ?", (int(unit["course_id"]),)
    ).fetchone()
    lesson = _load_lessons().get(course["code"], {}).get(str(unit["unit_number"])) or {}
    sections = lesson.get("sections") or []
    if not 0 <= section_index < len(sections):
        raise HTTPException(status_code=404, detail="Lesson section not found.")
    return sections[section_index]


@app.post("/api/lesson/{unit_id}/sections/{section_index}/read")
async def api_mark_section_read(unit_id: int, section_index: int, request: Request) -> JSONResponse:
    """Mark (or unmark) a single lecture section as read."""
    payload = await request.json()
    is_read = bool(payload.get("read", True))
    conn = database.get_connection()
    try:
        _get_lesson_section(conn, unit_id, section_index)
        if is_read:
            conn.execute(
                "INSERT OR REPLACE INTO lesson_section_reads (unit_id, section_index, read_at) "
                "VALUES (?, ?, ?)",
                (unit_id, section_index, datetime.now(timezone.utc).isoformat()),
            )
        else:
            conn.execute(
                "DELETE FROM lesson_section_reads WHERE unit_id = ? AND section_index = ?",
                (unit_id, section_index),
            )
        conn.commit()
        read_count = conn.execute(
            "SELECT COUNT(*) FROM lesson_section_reads WHERE unit_id = ?", (unit_id,)
        ).fetchone()[0]
    finally:
        conn.close()
    return JSONResponse({"unit_id": unit_id, "section_index": section_index, "read": is_read, "read_count": read_count})


MAX_QUICK_CHECK_ANSWER_CHARS = 4000


@app.post("/api/lesson/{unit_id}/sections/{section_index}/quick-check")
def api_review_quick_check(unit_id: int, section_index: int, payload: dict[str, Any]) -> JSONResponse:
    """Have the Claude CLI grade a typed answer to a section's Pause & Think question."""
    answer = str(payload.get("answer", "")).strip()
    if not answer:
        raise HTTPException(status_code=400, detail="Type an answer first.")
    if len(answer) > MAX_QUICK_CHECK_ANSWER_CHARS:
        raise HTTPException(status_code=400, detail="Answer is too long (4,000 characters max).")

    conn = database.get_connection()
    try:
        section = _get_lesson_section(conn, unit_id, section_index)
    finally:
        conn.close()
    quick_check = section.get("quick_check")
    if not quick_check:
        raise HTTPException(status_code=404, detail="This section has no Pause & Think question.")

    context = "\n\n".join(
        [section.get("heading", "")] + list(section.get("paragraphs", []))
    )
    try:
        review = answer_reviewer.review_answer(
            question=quick_check["question"],
            model_answer=quick_check["answer"],
            student_answer=answer,
            context=context,
        )
    except answer_reviewer.ReviewerUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    conn = database.get_connection()
    try:
        conn.execute(
            "INSERT INTO quick_check_responses "
            "(unit_id, section_index, answer_text, verdict, feedback, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (unit_id, section_index, answer, review["verdict"], review["feedback"],
             datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
    finally:
        conn.close()
    return JSONResponse(review)


@app.get("/exam/unit/{unit_id}", response_class=HTMLResponse)
def start_unit_exam_page(request: Request, unit_id: int):
    """Render the interactive exam runner for a single unit."""
    conn = database.get_connection()
    try:
        audit = grading_engine.get_degree_audit(conn=conn)
        exam = create_exam_session(conn, unit_id=unit_id, is_final=False)
        return templates.TemplateResponse(
            request,
            "exam_runner.html",
            {
                "mode": "take",
                "exam": exam,
                "audit": audit,
            },
        )
    except grading_engine.PrerequisiteError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    finally:
        conn.close()


@app.get("/exam/course/{course_code}/final", response_class=HTMLResponse)
def start_final_exam_page(request: Request, course_code: str):
    """Render the interactive exam runner for a comprehensive course final."""
    conn = database.get_connection()
    try:
        course = conn.execute(
            "SELECT id FROM courses WHERE code = ?",
            (course_code.upper(),),
        ).fetchone()
        if course is None:
            raise HTTPException(status_code=404, detail=f"Course '{course_code}' not found.")

        cid = int(course["id"])
        prog = grading_engine.get_course_progress(cid, conn=conn)
        if prog["status"] == "LOCKED":
            raise HTTPException(status_code=403, detail="Course is locked by prerequisites.")
        if not prog["can_take_final"]:
            raise HTTPException(
                status_code=403,
                detail="Pass all 6 unit exams (>= 80%) before taking the comprehensive final.",
            )

        audit = grading_engine.get_degree_audit(conn=conn)
        exam = create_exam_session(conn, is_final=True, course_id=cid)
        return templates.TemplateResponse(
            request,
            "exam_runner.html",
            {
                "mode": "take",
                "exam": exam,
                "audit": audit,
            },
        )
    finally:
        conn.close()


@app.get("/diploma", response_class=HTMLResponse)
def diploma_page(request: Request):
    """Render the printable MBA diploma once all 36 credits are earned."""
    conn = database.get_connection()
    try:
        audit = grading_engine.get_degree_audit(conn=conn)
        courses = conn.execute("SELECT * FROM courses ORDER BY id").fetchall()
        transcript = []
        for c in courses:
            cid = int(c["id"])
            grade = audit["course_grades"].get(cid)
            if grade:
                transcript.append(
                    {
                        "code": c["code"],
                        "title": c["title"],
                        "track": c["track"],
                        "credits": int(c["credits"]),
                        "score_percent": grade["score_percent"],
                        "letter_grade": grade["letter_grade"],
                    }
                )
        return templates.TemplateResponse(
            request,
            "diploma.html",
            {
                "audit": audit,
                "transcript": transcript,
                "conferred_date": datetime.now(timezone.utc).strftime("%B %d, %Y"),
            },
        )
    finally:
        conn.close()


@app.post("/api/exam/start")
async def api_start_exam(request: Request) -> JSONResponse:
    payload = await request.json()
    unit_id = payload.get("unit_id")
    course_id = payload.get("course_id")
    is_final = bool(payload.get("is_final", False))

    conn = database.get_connection()
    try:
        exam = create_exam_session(
            conn,
            unit_id=unit_id,
            is_final=is_final,
            course_id=course_id,
        )
        # Strip answer keys before sending to client
        public_questions = [
            {
                "q_key": q["q_key"],
                "question_index": q["question_index"],
                "question_type": q["question_type"],
                "question_text": q["question_text"],
                "options": q["options"],
            }
            for q in exam["questions"]
        ]
        return JSONResponse(
            {
                "session_id": exam["session_id"],
                "course_id": exam["course_id"],
                "course_code": exam["course_code"],
                "course_title": exam["course_title"],
                "unit_id": exam["unit_id"],
                "is_final_exam": exam["is_final_exam"],
                "total_questions": exam["total_questions"],
                "questions": public_questions,
            }
        )
    except grading_engine.PrerequisiteError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        conn.close()


@app.post("/exam/submit")
async def submit_exam(request: Request):
    """Evaluate user answers against stored session answer keys and record attempt."""
    content_type = request.headers.get("content-type", "")
    is_json = "application/json" in content_type

    if is_json:
        payload = await request.json()
        session_id = str(payload.get("session_id", ""))
        submitted_answers = {
            str(k): str(v) for k, v in dict(payload.get("answers", {})).items()
        }
    else:
        form = await request.form()
        session_id = str(form.get("session_id", ""))
        submitted_answers = {
            str(k): str(v) for k, v in form.items() if str(k).startswith("q_")
        }

    if not session_id:
        raise HTTPException(status_code=400, detail="Missing session_id.")

    conn = database.get_connection()
    try:
        result = evaluate_exam_session(conn, session_id, submitted_answers)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except grading_engine.PrerequisiteError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    finally:
        conn.close()

    if is_json or not (TEMPLATES_DIR / "exam_runner.html").is_file():
        return JSONResponse(result)

    return templates.TemplateResponse(
        request,
        "exam_runner.html",
        {
            "mode": "results",
            "result": result,
            "audit": result["degree_audit"],
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
