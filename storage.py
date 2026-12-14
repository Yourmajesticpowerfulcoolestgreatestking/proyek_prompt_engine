import json
import os
import sqlite3
import uuid
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eduquiz.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS published_quizzes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                source_file TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                quiz_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_published_quiz(quiz: dict) -> str:
    init_db()
    quiz_id = uuid.uuid4().hex[:8]
    title = quiz.get("judul_materi", "Kuis Tanpa Judul")
    source_file = quiz.get("sumber_file", "-")
    total_questions = len(quiz.get("daftar_soal", []))
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO published_quizzes (id, title, source_file, total_questions, quiz_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (quiz_id, title, source_file, total_questions, json.dumps(quiz, ensure_ascii=False), created_at),
        )
        conn.commit()
    return quiz_id


def get_published_quiz(quiz_id: str):
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM published_quizzes WHERE id = ?", (quiz_id,)
        ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "title": row["title"],
            "source_file": row["source_file"],
            "total_questions": row["total_questions"],
            "quiz": json.loads(row["quiz_json"]),
            "created_at": row["created_at"],
        }


def list_published_quizzes(limit: int = 50):
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, title, source_file, total_questions, created_at
            FROM published_quizzes
            ORDER BY created_at DESC, rowid DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def delete_published_quiz(quiz_id: str) -> bool:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("DELETE FROM published_quizzes WHERE id = ?", (quiz_id,))
        conn.commit()
        return cur.rowcount > 0
