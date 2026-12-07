"""Import of a call summary: Claude turns the recording of a call into JSON, the mentor pastes it on the site.

The format (every key but "student" is optional):

    {
      "student": "Аня",                    # name (any case) or id
      "date": "2026-12-07",                # the day of the call, today if left out
      "summary": "Разобрали слайсы и мапы", # stored as a session
      "homework": "Worker pool с context",
      "note": "Хочет в финтех",            # appended to the student's notes
      "topics": [
        {"topic": "slices-inside", "score": 3, "weak": "путает len и cap"},   # a check: 4-5 done, else repeat
        {"topic": "channels", "status": "learning"}                          # or just a status
      ],
      "questions": [
        {"id": 12, "result": "ok"},                                          # a question of the bank
        {"topic": "channels", "text": "Что будет при чтении из закрытого канала?",
         "answer": "...", "level": "base", "kind": "theory", "result": "partial"}  # found by text or added
      ]
    }

A topic is its key (see the plan page) or its title. Nothing is written while anything in the import is wrong.
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import date

from . import content, store


class ImportProblem(ValueError):
    pass


def parse(text: str) -> dict:
    """The JSON object out of the pasted text; a ```json fence and text around it are fine."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    elif not text.startswith("{"):
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise ImportProblem("не нашёл JSON: вставь блок, который дал Claude")
        text = text[start:end + 1]
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise ImportProblem(f"JSON не читается: {err.msg}, строка {err.lineno}") from None
    if not isinstance(data, dict):
        raise ImportProblem("ожидался объект { ... }")
    return data


def _find_student(conn: sqlite3.Connection, value) -> sqlite3.Row:
    if isinstance(value, int) or (isinstance(value, str) and value.strip().isdigit()):
        row = store.student(conn, int(value))
        if row:
            return row
    name = str(value or "").strip().lower()
    rows = [r for r in conn.execute("SELECT * FROM mentor_students") if r["name"].strip().lower() == name]
    if len(rows) == 1:
        return rows[0]
    names = ", ".join(r["name"] for r in store.students(conn)) or "нет ни одного"
    if not rows:
        raise ImportProblem(f"нет ученика «{value}». Есть: {names}")
    raise ImportProblem(f"учеников с именем «{value}» несколько, укажи id")


def _find_topic(conn: sqlite3.Connection, value) -> sqlite3.Row:
    key = str(value or "").strip().lower()
    for t in store.topics(conn):
        if t["key"] == key or t["title"].strip().lower() == key:
            return t
    raise ImportProblem(f"нет темы «{value}»")


def run(conn: sqlite3.Connection, text: str, today: date, apply: bool) -> dict:
    """Check the import and, with apply and no errors, write it. Returns what changes and what is wrong."""
    data = parse(text)
    changes: list[str] = []
    errors: list[str] = []
    student = _find_student(conn, data.get("student"))
    sid = student["id"]
    try:
        day = date.fromisoformat(str(data["date"])) if data.get("date") else today
    except ValueError:
        raise ImportProblem("дата нужна в виде 2026-12-07") from None

    conn.execute("BEGIN")
    try:
        summary = str(data.get("summary") or "").strip()[:8000]
        homework = str(data.get("homework") or "").strip()[:4000]
        if summary or homework:
            conn.execute("INSERT INTO mentor_sessions (student_id, held_on, summary, homework, source, created_at)"
                         " VALUES (?, ?, ?, ?, ?, ?)",
                         (sid, day.isoformat(), summary, homework, json.dumps(data, ensure_ascii=False)[:20000],
                          store._now()))
            changes.append(f"занятие {day:%d.%m}: {summary[:120] or homework[:120]}")
        note = str(data.get("note") or "").strip()
        if note:
            merged = (student["note"].rstrip() + "\n\n" if student["note"].strip() else "") + f"{day:%d.%m}: {note}"
            conn.execute("UPDATE mentor_students SET note = ? WHERE id = ?", (merged[:4000], sid))
            changes.append(f"в заметки: {note[:120]}")

        for i, item in enumerate(data.get("topics") or [], 1):
            try:
                if not isinstance(item, dict):
                    raise ImportProblem("ожидался объект")
                t = _find_topic(conn, item.get("topic"))
                if item.get("score") not in (None, "") and "status" not in item:
                    row = store.finish_check(conn, sid, t["id"], int(item["score"]), str(item.get("weak") or ""), day)
                    if item.get("repeat_on") and row["status"] == "repeat":
                        row = store.set_progress(conn, sid, t["id"], repeat_on=item["repeat_on"])
                else:
                    fields = {k: item[k] for k in ("status", "score", "weak", "repeat_on") if k in item}
                    if item.get("score") not in (None, ""):
                        fields["checked_on"] = day.isoformat()
                    row = store.set_progress(conn, sid, t["id"], **fields)
                line = f"тема «{t['title']}»: {store.STATUSES[row['status']]}"
                if row["score"]:
                    line += f", оценка {row['score']}"
                if row["status"] == "repeat" and row["repeat_on"]:
                    line += f", повтор {row['repeat_on'][8:10]}.{row['repeat_on'][5:7]}"
                if row["weak"]:
                    line += f" — {row['weak'][:80]}"
                changes.append(line)
            except (ValueError, LookupError, TypeError) as err:
                errors.append(f"topics[{i}] ({item.get('topic') if isinstance(item, dict) else item}): {err}")

        for i, item in enumerate(data.get("questions") or [], 1):
            try:
                if not isinstance(item, dict):
                    raise ImportProblem("ожидался объект")
                result = item.get("result")
                if result not in content.MARKS:
                    raise ImportProblem("result: ok, partial или no")
                if item.get("id") not in (None, ""):
                    q = store.question(conn, int(item["id"]))
                    if q is None:
                        raise ImportProblem(f"нет вопроса с id {item['id']}")
                    qid, label = q["id"], q["text"]
                else:
                    t = _find_topic(conn, item.get("topic"))
                    text = str(item.get("text") or "").strip()
                    if not text:
                        raise ImportProblem("нужен id вопроса или его текст")
                    # in Python: SQLite's lower() leaves Cyrillic as it is
                    found = next((r["id"] for r in conn.execute("SELECT id, text FROM mentor_questions WHERE topic_id = ?",
                                                                (t["id"],)) if r["text"].strip().lower() == text.lower()),
                                 None)
                    if found:
                        qid = found
                    else:
                        qid = store.save_question(conn, None, topic_id=t["id"], level=item.get("level") or "base",
                                                  kind=item.get("kind") or "theory", text=text,
                                                  code=str(item.get("code") or ""), answer=str(item.get("answer") or ""))
                        changes.append(f"новый вопрос в «{t['title']}»: {text[:100]}")
                    label = text
                store.mark_asked(conn, sid, qid, result, day)
                changes.append(f"вопрос «{label[:80]}»: {content.MARKS[result]}")
            except (ValueError, LookupError, TypeError) as err:
                errors.append(f"questions[{i}]: {err}")

        if not changes and not errors:
            errors.append("в импорте нечего записывать")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT" if apply and not errors else "ROLLBACK")
    return {"student": student["name"], "student_id": sid, "date": day.isoformat(), "changes": changes,
            "errors": errors, "applied": apply and not errors}


def sessions(conn: sqlite3.Connection, student_id: int, limit: int = 30) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM mentor_sessions WHERE student_id = ? ORDER BY held_on DESC, id DESC LIMIT ?",
                        (student_id, limit)).fetchall()
