"""CLI utility to bulk-import JSON question banks into Local MBA University."""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
from typing import Optional

import database

DEFAULT_BANK_PATH = database.BASE_DIR / "data" / "question_bank.json"


def import_question_bank(
    bank_path: Path | str = DEFAULT_BANK_PATH,
    db_path: Optional[Path | str] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> dict[str, int]:
    """Idempotently import STATIC_MCQ and DYNAMIC_MATH questions from JSON."""
    path = Path(bank_path)
    if not path.is_file():
        raise FileNotFoundError(f"Question bank file not found: {path}")

    payload = json.loads(path.read_text(encoding="utf-8"))
    items = payload.get("questions", [])

    own_conn = conn is None
    active_conn = database.get_connection(db_path) if own_conn else conn
    assert active_conn is not None

    inserted = 0
    skipped = 0
    try:
        unit_lookup: dict[tuple[str, int], int] = {}
        for row in active_conn.execute(
            """
            SELECT u.id, c.code, u.unit_number
            FROM units u
            JOIN courses c ON c.id = u.course_id
            """
        ).fetchall():
            unit_lookup[(row["code"], int(row["unit_number"]))] = int(row["id"])

        existing_static = {
            (int(r["unit_id"]), r["question_text"])
            for r in active_conn.execute(
                "SELECT unit_id, question_text FROM questions WHERE question_type = 'STATIC_MCQ'"
            ).fetchall()
        }
        existing_dynamic = {
            (int(r["unit_id"]), r["generator_key"])
            for r in active_conn.execute(
                "SELECT unit_id, generator_key FROM questions WHERE question_type = 'DYNAMIC_MATH'"
            ).fetchall()
        }

        for q in items:
            if "unit_id" in q and q["unit_id"] is not None:
                unit_id = int(q["unit_id"])
            else:
                key = (str(q["course_code"]).upper(), int(q["unit_number"]))
                if key not in unit_lookup:
                    raise ValueError(f"Unknown course/unit reference: {key}")
                unit_id = unit_lookup[key]

            q_type = q.get("question_type", "STATIC_MCQ")
            gen_key = q.get("generator_key")

            if q_type == "DYNAMIC_MATH":
                if (unit_id, gen_key) in existing_dynamic:
                    skipped += 1
                    continue
                existing_dynamic.add((unit_id, gen_key))
            else:
                if (unit_id, q["question_text"]) in existing_static:
                    skipped += 1
                    continue
                existing_static.add((unit_id, q["question_text"]))

            active_conn.execute(
                """
                INSERT INTO questions
                    (unit_id, question_type, generator_key, question_text, options_json, correct_answer, explanation)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    unit_id,
                    q_type,
                    gen_key,
                    q.get("question_text", ""),
                    json.dumps(q.get("options", [])),
                    q.get("correct_answer", ""),
                    q.get("explanation", ""),
                ),
            )
            inserted += 1

        active_conn.commit()
    finally:
        if own_conn:
            active_conn.close()

    return {"inserted": inserted, "skipped": skipped, "total_in_file": len(items)}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bulk-import JSON question banks into Local MBA University."
    )
    parser.add_argument(
        "json_path",
        nargs="?",
        default=str(DEFAULT_BANK_PATH),
        help="Path to the JSON question bank file (default: data/question_bank.json)",
    )
    parser.add_argument(
        "--db",
        default=None,
        help="Optional SQLite database path (default: mba_university.db)",
    )
    args = parser.parse_args()

    database.init_db(db_path=args.db)
    stats = import_question_bank(bank_path=args.json_path, db_path=args.db)
    print(
        f"Import complete: inserted={stats['inserted']}, "
        f"skipped={stats['skipped']}, total_in_file={stats['total_in_file']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
