"""Reads and writes of the mentoring tables. Every function takes the shared database connection."""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta, timezone

from . import content

STATUSES = {
    "todo": "не начато",
    "learning": "изучает",
    "ready": "готов к проверке",
    "done": "сдано",
    "repeat": "повторить",
    "known": "знает (входной тест)",
}
DONE = ("done", "known")
GOALS = {"junior": "junior", "middle": "middle"}
REPEAT_AFTER_DAYS = 14


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _day(value) -> str | None:
    """YYYY-MM-DD or None; anything else is refused."""
    if value in (None, ""):
        return None
    return date.fromisoformat(str(value)).isoformat()


# --- topics and questions ---

def topics(conn: sqlite3.Connection, goal: str | None = None) -> list[sqlite3.Row]:
    """Topics in plan order; a junior goal leaves out the middle-only ones."""
    sql = "SELECT * FROM mentor_topics"
    if goal == "junior":
        sql += " WHERE level = 'junior'"
    return conn.execute(sql + " ORDER BY stage, sort, id").fetchall()


def topic(conn: sqlite3.Connection, topic_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM mentor_topics WHERE id = ?", (topic_id,)).fetchone()


def questions(conn: sqlite3.Connection, topic_id: int | None = None, stage: int | None = None,
              text: str = "", freq: int | None = None) -> list[sqlite3.Row]:
    sql = ("SELECT q.*, t.title AS topic_title, t.stage FROM mentor_questions q JOIN mentor_topics t ON t.id = q.topic_id"
           " WHERE 1=1")
    args: list = []
    if topic_id is not None:
        sql += " AND q.topic_id = ?"
        args.append(topic_id)
    if stage is not None:
        sql += " AND t.stage = ?"
        args.append(stage)
    if freq is not None:
        sql += " AND q.freq >= ?"
        args.append(freq)
    if text:
        sql += " AND (q.text LIKE ? OR q.answer LIKE ? OR q.code LIKE ?)"
        args += [f"%{text}%"] * 3
    order = "CASE q.level WHEN 'base' THEN 0 WHEN 'deep' THEN 1 ELSE 2 END"
    return conn.execute(sql + f" ORDER BY t.stage, t.sort, q.freq DESC, {order}, q.sort, q.id", args).fetchall()


def question(conn: sqlite3.Connection, question_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM mentor_questions WHERE id = ?", (question_id,)).fetchone()


def question_counts(conn: sqlite3.Connection) -> dict[int, int]:
    rows = conn.execute("SELECT topic_id, COUNT(*) AS n FROM mentor_questions GROUP BY topic_id")
    return {r["topic_id"]: r["n"] for r in rows}


def save_question(conn: sqlite3.Connection, question_id: int | None, *, topic_id: int, level: str, kind: str,
                  text: str, code: str, answer: str, freq: int | None = None) -> int:
    if topic(conn, topic_id) is None:
        raise ValueError("нет такой темы")
    if level not in content.LEVELS or kind not in content.KINDS:
        raise ValueError("неизвестный уровень или формат")
    if not text.strip():
        raise ValueError("нужен текст вопроса")
    if freq not in (None, 0, 1, 2, 3):
        raise ValueError("частота от 0 до 3")
    values = (topic_id, level, kind, text.strip()[:2000], code.rstrip()[:4000], answer.strip()[:4000])
    if question_id is None:
        sort = conn.execute("SELECT COALESCE(MAX(sort), 0) + 1 FROM mentor_questions").fetchone()[0]
        cur = conn.execute("INSERT INTO mentor_questions (topic_id, level, kind, text, code, answer, sort, created_at,"
                           " freq) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (*values, sort, _now(), freq or 0))
        return cur.lastrowid
    cur = conn.execute("UPDATE mentor_questions SET topic_id = ?, level = ?, kind = ?, text = ?, code = ?, answer = ?,"
                       " freq = COALESCE(?, freq) WHERE id = ?", (*values, freq, question_id))
    if not cur.rowcount:
        raise LookupError("нет такого вопроса")
    return question_id


def delete_question(conn: sqlite3.Connection, question_id: int) -> bool:
    return bool(conn.execute("DELETE FROM mentor_questions WHERE id = ?", (question_id,)).rowcount)


# --- students ---

def students(conn: sqlite3.Connection, archived: bool = False) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM mentor_students WHERE archived = ? ORDER BY created_at, id",
                        (1 if archived else 0,)).fetchall()


def student(conn: sqlite3.Connection, student_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM mentor_students WHERE id = ?", (student_id,)).fetchone()


def save_student(conn: sqlite3.Connection, student_id: int | None, *, name: str, goal: str = "junior",
                 contact: str = "", started=None, note: str = "", archived: bool = False) -> int:
    name = name.strip()[:120]
    if not name:
        raise ValueError("нужно имя")
    if goal not in GOALS:
        raise ValueError("цель: junior или middle")
    values = (name, goal, contact.strip()[:200], _day(started), note.strip()[:4000], 1 if archived else 0)
    if student_id is None:
        cur = conn.execute("INSERT INTO mentor_students (name, goal, contact, started, note, archived, created_at)"
                           " VALUES (?, ?, ?, ?, ?, ?, ?)", (*values, _now()))
        return cur.lastrowid
    cur = conn.execute("UPDATE mentor_students SET name = ?, goal = ?, contact = ?, started = ?, note = ?, archived = ?"
                       " WHERE id = ?", (*values, student_id))
    if not cur.rowcount:
        raise LookupError("нет такого ученика")
    return student_id


def delete_student(conn: sqlite3.Connection, student_id: int) -> bool:
    return bool(conn.execute("DELETE FROM mentor_students WHERE id = ?", (student_id,)).rowcount)


# --- progress ---

def progress(conn: sqlite3.Connection, student_id: int) -> dict[int, sqlite3.Row]:
    rows = conn.execute("SELECT * FROM mentor_progress WHERE student_id = ?", (student_id,))
    return {r["topic_id"]: r for r in rows}


def set_progress(conn: sqlite3.Connection, student_id: int, topic_id: int, **fields) -> sqlite3.Row:
    """Change some of status, score, weak, checked_on, repeat_on; the row is made on the first change."""
    if student(conn, student_id) is None or topic(conn, topic_id) is None:
        raise LookupError("нет такого ученика или темы")
    clean: dict = {}
    if "status" in fields:
        if fields["status"] not in STATUSES:
            raise ValueError("неизвестный статус")
        clean["status"] = fields["status"]
    if "score" in fields:
        score = fields["score"]
        if score in (None, ""):
            clean["score"] = None
        else:
            score = int(score)
            if not 1 <= score <= 5:
                raise ValueError("оценка от 1 до 5")
            clean["score"] = score
    if "weak" in fields:
        clean["weak"] = str(fields["weak"] or "").strip()[:2000]
    for key in ("checked_on", "repeat_on"):
        if key in fields:
            clean[key] = _day(fields[key])
    conn.execute("INSERT OR IGNORE INTO mentor_progress (student_id, topic_id, updated_at) VALUES (?, ?, ?)",
                 (student_id, topic_id, _now()))
    if clean:
        sets = ", ".join(f"{k} = ?" for k in clean)
        conn.execute(f"UPDATE mentor_progress SET {sets}, updated_at = ? WHERE student_id = ? AND topic_id = ?",
                     (*clean.values(), _now(), student_id, topic_id))
    return conn.execute("SELECT * FROM mentor_progress WHERE student_id = ? AND topic_id = ?",
                        (student_id, topic_id)).fetchone()


def finish_check(conn: sqlite3.Connection, student_id: int, topic_id: int, score: int, weak: str,
                 today: date) -> sqlite3.Row:
    """After a check: 4-5 is passed; 3 and lower comes back for a repeat in two weeks."""
    passed = int(score) >= 4
    return set_progress(conn, student_id, topic_id, score=score, weak=weak, checked_on=today.isoformat(),
                        status="done" if passed else "repeat",
                        repeat_on=None if passed else (today + timedelta(days=REPEAT_AFTER_DAYS)).isoformat())


def asked(conn: sqlite3.Connection, student_id: int) -> dict[int, sqlite3.Row]:
    rows = conn.execute("SELECT * FROM mentor_asked WHERE student_id = ?", (student_id,))
    return {r["question_id"]: r for r in rows}


def mark_asked(conn: sqlite3.Connection, student_id: int, question_id: int, result: str | None, today: date) -> None:
    """Remember how a question went (ok, partial, no); None forgets it."""
    if student(conn, student_id) is None or question(conn, question_id) is None:
        raise LookupError("нет такого ученика или вопроса")
    if result is None:
        conn.execute("DELETE FROM mentor_asked WHERE student_id = ? AND question_id = ?", (student_id, question_id))
        return
    if result not in content.MARKS:
        raise ValueError("результат: ok, partial или no")
    conn.execute("INSERT OR REPLACE INTO mentor_asked (student_id, question_id, result, asked_on) VALUES (?, ?, ?, ?)",
                 (student_id, question_id, result, today.isoformat()))


def summary(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    """Done share, current stage (the first one with a topic not done) and what waits on the mentor."""
    plan = topics(conn, row["goal"])
    prog = progress(conn, row["id"])
    done = [t for t in plan if prog.get(t["id"]) and prog[t["id"]]["status"] in DONE]
    current = next((t["stage"] for t in plan if not (prog.get(t["id"]) and prog[t["id"]]["status"] in DONE)), None)
    by_status = {s: 0 for s in STATUSES}
    for t in plan:
        by_status[prog[t["id"]]["status"] if t["id"] in prog else "todo"] += 1
    return {"total": len(plan), "done": len(done), "share": round(100 * len(done) / len(plan)) if plan else 0,
            "stage": current, "by_status": by_status}


def queue(conn: sqlite3.Connection, today: date, days: int = 7) -> dict[str, list[sqlite3.Row]]:
    """Topics students said they are ready on, and repeats due within `days`."""
    base = ("SELECT p.*, s.name AS student, t.title, t.stage FROM mentor_progress p"
            " JOIN mentor_students s ON s.id = p.student_id AND s.archived = 0"
            " JOIN mentor_topics t ON t.id = p.topic_id")
    ready = conn.execute(base + " WHERE p.status = 'ready' ORDER BY p.updated_at").fetchall()
    due = conn.execute(base + " WHERE p.status = 'repeat' AND p.repeat_on IS NOT NULL AND p.repeat_on <= ?"
                              " ORDER BY p.repeat_on", ((today + timedelta(days=days)).isoformat(),)).fetchall()
    return {"ready": ready, "due": due}


# --- placement test ---

def placement(conn: sqlite3.Connection, student_id: int) -> dict:
    row = conn.execute("SELECT * FROM mentor_placement WHERE student_id = ?", (student_id,)).fetchone()
    if row is None:
        return {"survey": {}, "marks": {}, "task": "", "start_stage": None, "updated_at": None}
    return {"survey": json.loads(row["survey"]), "marks": json.loads(row["marks"]), "task": row["task"],
            "start_stage": row["start_stage"], "updated_at": row["updated_at"]}


def save_placement(conn: sqlite3.Connection, student_id: int, survey: dict, marks: dict, task: str) -> int:
    """Store the test and return the stage to start from."""
    if student(conn, student_id) is None:
        raise LookupError("нет такого ученика")
    keys = {k for k, _ in content.SURVEY}
    survey = {k: str(v).strip()[:1000] for k, v in survey.items() if k in keys and str(v).strip()}
    known = {q.key for b in content.PLACEMENT for q in b.questions}
    marks = {k: v for k, v in marks.items() if k in known and v in content.MARKS}
    stage = content.start_stage(marks)
    conn.execute("INSERT OR REPLACE INTO mentor_placement (student_id, survey, marks, task, start_stage, updated_at)"
                 " VALUES (?, ?, ?, ?, ?, ?)",
                 (student_id, json.dumps(survey, ensure_ascii=False), json.dumps(marks), task.strip()[:4000], stage,
                  _now()))
    return stage


def apply_start(conn: sqlite3.Connection, student_id: int, stage: int) -> int:
    """Mark topics of the stages before `stage` as known, unless they already have a status; returns how many."""
    prog = progress(conn, student_id)
    n = 0
    for t in topics(conn):
        if t["stage"] < stage and (t["id"] not in prog or prog[t["id"]]["status"] == "todo"):
            set_progress(conn, student_id, t["id"], status="known")
            n += 1
    return n
