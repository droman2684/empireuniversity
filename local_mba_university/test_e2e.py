"""Automated End-to-End Verification Suite for Local MBA University."""

from __future__ import annotations

import tempfile
from pathlib import Path

from starlette.requests import Request

import app as mba_app
import database
from engines import grading_engine, math_generators


def test_1_db_initialization_and_seeding(db_path: Path) -> None:
    database.init_db(db_path=db_path)
    conn = database.get_connection(db_path)
    try:
        courses = conn.execute("SELECT * FROM courses").fetchall()
        units = conn.execute("SELECT * FROM units").fetchall()
        questions = conn.execute("SELECT * FROM questions").fetchall()
        assert len(courses) == 12, f"Expected 12 courses, got {len(courses)}"
        assert len(units) == 72, f"Expected 72 units, got {len(units)}"
        assert len(questions) == 730, f"Expected 730 questions, got {len(questions)}"

        core_credits = sum(int(c["credits"]) for c in courses if c["track"] == "CORE")
        ent_credits = sum(
            int(c["credits"]) for c in courses if c["track"] == "ENTREPRENEURSHIP"
        )
        assert core_credits == 27
        assert ent_credits == 9
    finally:
        conn.close()


def test_2_open_enrollment_unlocked(db_path: Path) -> None:
    conn = database.get_connection(db_path)
    try:
        courses = conn.execute("SELECT id, code FROM courses").fetchall()
        assert len(courses) == 12
        for c in courses:
            assert grading_engine.get_course_status(int(c["id"]), conn=conn) == "AVAILABLE", (
                f"Expected {c['code']} to be unlocked (AVAILABLE)"
            )

        ent_602 = conn.execute(
            "SELECT id FROM courses WHERE code = 'ENT-602'"
        ).fetchone()
        assert ent_602 is not None
        unit_row = conn.execute(
            "SELECT id FROM units WHERE course_id = ? LIMIT 1", (int(ent_602["id"]),)
        ).fetchone()
        assert unit_row is not None
        session = mba_app.create_exam_session(
            conn, unit_id=int(unit_row["id"]), is_final=False
        )
        assert len(session["questions"]) > 0
    finally:
        conn.close()


def test_3_dynamic_math_generators() -> None:
    assert len(math_generators.GENERATOR_REGISTRY) == 10
    for key in math_generators.GENERATOR_REGISTRY:
        for _ in range(100):
            q = math_generators.generate_by_key(key)
            assert len(q["options"]) == 4, f"{key} did not return 4 options"
            assert len(set(q["options"])) == 4, f"{key} returned duplicate options"
            assert q["correct_answer"] in q["options"], f"{key} answer missing from options"
            assert q["question_text"] and q["explanation"]


def test_4_full_course_progression_and_gpa(db_path: Path) -> None:
    conn = database.get_connection(db_path)
    try:
        mba_501 = conn.execute(
            "SELECT id FROM courses WHERE code = 'MBA-501'"
        ).fetchone()
        assert mba_501 is not None
        cid = int(mba_501["id"])

        units = conn.execute(
            "SELECT id FROM units WHERE course_id = ? ORDER BY unit_number", (cid,)
        ).fetchall()
        assert len(units) == 6

        for u in units:
            exam = mba_app.create_exam_session(conn, unit_id=int(u["id"]), is_final=False)
            assert exam["total_questions"] >= 10
            answers = {q["q_key"]: q["correct_answer"] for q in exam["questions"]}
            res = mba_app.evaluate_exam_session(conn, exam["session_id"], answers)
            assert res["score_percent"] == 100.0
            assert res["passed"] is True

        prog = grading_engine.get_course_progress(cid, conn=conn)
        assert prog["units_passed"] == 6
        assert prog["can_take_final"] is True
        assert prog["status"] == "AVAILABLE"

        # Take comprehensive final (score 93.3% -> 4.0 GPA)
        final_exam = mba_app.create_exam_session(conn, is_final=True, course_id=cid)
        assert final_exam["total_questions"] == 30
        final_answers = {
            q["q_key"]: (q["correct_answer"] if idx < 28 else "__WRONG__")
            for idx, q in enumerate(final_exam["questions"])
        }
        final_res = mba_app.evaluate_exam_session(
            conn, final_exam["session_id"], final_answers
        )
        assert final_res["score_percent"] == 93.3
        assert final_res["passed"] is True
        assert grading_engine.get_course_status(cid, conn=conn) == "PASSED"

        audit = final_res["degree_audit"]
        assert audit["core_credits_earned"] == 3
        assert audit["total_credits_earned"] == 3
        assert audit["cumulative_gpa"] == 4.0

        # MBA-504 (requires MBA-501) should now be AVAILABLE
        mba_504 = conn.execute(
            "SELECT id FROM courses WHERE code = 'MBA-504'"
        ).fetchone()
        assert grading_engine.get_course_status(int(mba_504["id"]), conn=conn) == "AVAILABLE"

        # Verify UI dashboard renders cleanly against the temporary test DB
        orig_db = database.DEFAULT_DB_PATH
        database.DEFAULT_DB_PATH = db_path
        try:
            req = Request({"type": "http", "method": "GET", "path": "/", "headers": []})
            resp = mba_app.dashboard(req)
            assert resp.status_code == 200
        finally:
            database.DEFAULT_DB_PATH = orig_db
    finally:
        conn.close()


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_db = Path(tmp) / "e2e_test.db"
        test_1_db_initialization_and_seeding(tmp_db)
        print("[PASS] 1. Database initialization & 12-course / 72-unit / 730-question seeding")
        test_2_open_enrollment_unlocked(tmp_db)
        print("[PASS] 2. Open enrollment (all 12 courses unlocked & exam-ready)")
        test_3_dynamic_math_generators()
        print("[PASS] 3. Dynamic math generator accuracy (100 iterations x 10 generators)")
        test_4_full_course_progression_and_gpa(tmp_db)
        print("[PASS] 4. Full simulated course progression, GPA (4.0), and credit updates")
    print("ALL E2E TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
