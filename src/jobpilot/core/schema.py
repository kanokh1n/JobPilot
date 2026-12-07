"""Schema of the shared database and the steps that bring an older file up to date.

The version lives in `PRAGMA user_version`. Each step runs once, in its own transaction,
and a copy of the file is saved next to it before the first step that changes existing data.
"""
from __future__ import annotations

import logging
import sqlite3
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from .stages import stage_for_status

log = logging.getLogger(__name__)

# v1: what the bot and the hh worker used before the site (tables settings, posts, hh_applications).
V1 = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hash TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL,
    url TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL,
    sent INTEGER NOT NULL DEFAULT 0,
    verdict INTEGER
);
CREATE TABLE IF NOT EXISTS hh_applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account TEXT NOT NULL,
    vacancy_id TEXT NOT NULL,
    name TEXT NOT NULL,
    employer TEXT NOT NULL,
    url TEXT NOT NULL,
    resume_lang TEXT,
    letter TEXT,
    status TEXT NOT NULL,
    applied_at TEXT NOT NULL,
    reminders INTEGER NOT NULL DEFAULT 0,
    last_reminder_at TEXT,
    UNIQUE (account, vacancy_id)
);
"""

# v2: the shared base the workers write and the site reads.
V2 = """
CREATE TABLE applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL DEFAULT 'hh',
    account TEXT NOT NULL,
    vacancy_id TEXT NOT NULL,
    name TEXT NOT NULL,
    employer TEXT NOT NULL,
    url TEXT NOT NULL,
    resume_lang TEXT,
    letter TEXT,
    status TEXT NOT NULL,                       -- what the worker did: applied, skipped, failed, answered:<hh tag>, ...
    hh_state TEXT,                              -- last tag seen on hh.ru/applicant/negotiations
    stage TEXT,                                 -- see core/stages.py, NULL when we did not apply
    stage_manual INTEGER NOT NULL DEFAULT 0,    -- 1 once the stage was set by hand: the system leaves it alone
    note TEXT NOT NULL DEFAULT '',
    applied_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    reminders INTEGER NOT NULL DEFAULT 0,
    last_reminder_at TEXT,
    UNIQUE (source, account, vacancy_id)
);
CREATE INDEX applications_vacancy ON applications (source, vacancy_id);
CREATE INDEX applications_stage ON applications (stage, applied_at);

CREATE TABLE stage_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL REFERENCES applications (id) ON DELETE CASCADE,
    stage TEXT NOT NULL,
    changed_by TEXT NOT NULL,                   -- system or user
    comment TEXT NOT NULL DEFAULT '',
    at TEXT NOT NULL
);
CREATE INDEX stage_history_application ON stage_history (application_id, at);

CREATE TABLE chats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL DEFAULT 'hh',
    account TEXT NOT NULL,
    external_id TEXT NOT NULL,
    application_id INTEGER REFERENCES applications (id) ON DELETE SET NULL,
    title TEXT NOT NULL DEFAULT '',
    last_message_at TEXT,
    unread INTEGER NOT NULL DEFAULT 0,
    UNIQUE (source, account, external_id)
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL REFERENCES chats (id) ON DELETE CASCADE,
    external_id TEXT NOT NULL,
    direction TEXT NOT NULL,                    -- in (employer) or out (us)
    author TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL,
    sent_at TEXT NOT NULL,
    UNIQUE (chat_id, external_id)
);

CREATE TABLE interviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER REFERENCES applications (id) ON DELETE SET NULL,
    starts_at TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    link TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX interviews_starts ON interviews (starts_at);

CREATE TABLE outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account TEXT NOT NULL,
    chat_id INTEGER NOT NULL REFERENCES chats (id),
    text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',     -- pending, sent, error
    error TEXT,
    created_at TEXT NOT NULL,
    sent_at TEXT
);

-- What happened, in order: the site follows it to refresh pages.
CREATE TABLE events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    account TEXT,
    ref_id INTEGER,
    payload TEXT NOT NULL DEFAULT '{}',
    at TEXT NOT NULL
);

ALTER TABLE posts RENAME TO tg_posts;
"""


# v3: what the chat reader needs to show a chat without an application of ours (a response sent by hand,
# an invitation from the employer) and to skip chats that did not change.
V3 = """
ALTER TABLE chats ADD COLUMN vacancy_id TEXT;
ALTER TABLE chats ADD COLUMN employer TEXT NOT NULL DEFAULT '';
ALTER TABLE chats ADD COLUMN last_text TEXT NOT NULL DEFAULT '';
ALTER TABLE chats ADD COLUMN synced_at TEXT;
CREATE INDEX chats_last ON chats (last_message_at);
CREATE INDEX chats_application ON chats (application_id);
CREATE INDEX messages_order ON messages (chat_id, sent_at);
"""


# v4: the negotiation state hh reports for a chat (RESPONSE, INVITATION, DISCARD, ...), for the status
# filter of the chat list, and where a reply typed on the site waits for the worker.
V4 = """
ALTER TABLE chats ADD COLUMN state TEXT;
CREATE INDEX outbox_status ON outbox (status, id);
"""


# v5: vacancies read from job-site feeds (RSS/Atom), per source and country; read-only, like tg_posts.
V5 = """
CREATE TABLE feed_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,                       -- feed key, see feeds/sources.py
    country TEXT NOT NULL DEFAULT '',
    external_id TEXT NOT NULL,                  -- guid of the item
    hash TEXT NOT NULL,                         -- title + company, to drop the same job from a second site
    title TEXT NOT NULL,
    company TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    categories TEXT NOT NULL DEFAULT '',
    published_at TEXT,
    created_at TEXT NOT NULL,
    matched INTEGER NOT NULL DEFAULT 0,         -- 1 = passed the feed words: goes to Telegram
    sent INTEGER NOT NULL DEFAULT 0,
    verdict INTEGER,
    UNIQUE (source, external_id)
);
CREATE INDEX feed_jobs_hash ON feed_jobs (hash, created_at);
CREATE INDEX feed_jobs_order ON feed_jobs (created_at);
CREATE INDEX feed_jobs_unsent ON feed_jobs (sent, matched)
"""


# v6: the budget, written by `python -m jobpilot.budget` and shown on /budget; amount is always AMD.
V6 = """
CREATE TABLE budget_tx (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL CHECK (type IN ('expense', 'income')),
    amount REAL NOT NULL,
    category TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    date TEXT NOT NULL,                         -- YYYY-MM-DD
    created_at TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT '',
    orig_amount REAL,
    orig_currency TEXT
);
CREATE INDEX budget_tx_date ON budget_tx (date);
CREATE TABLE budget_accounts (
    name TEXT PRIMARY KEY,
    amount REAL NOT NULL,
    currency TEXT NOT NULL,
    updated TEXT NOT NULL
);
CREATE TABLE budget_categories (
    type TEXT NOT NULL CHECK (type IN ('expense', 'income')),
    name TEXT NOT NULL,
    sort INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (type, name)
);
CREATE TABLE budget_recurring (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL CHECK (type IN ('expense', 'income')),
    amount REAL NOT NULL,
    currency TEXT NOT NULL,
    category TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    day INTEGER NOT NULL,
    start_month TEXT NOT NULL,                  -- YYYY-MM
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE budget_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL                         -- JSON
)
"""

# v7: mentoring (students, topics of the study plan, progress per topic, question bank, placement test).
V7 = """
CREATE TABLE mentor_topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL UNIQUE,
    stage INTEGER NOT NULL,
    sort INTEGER NOT NULL DEFAULT 0,
    title TEXT NOT NULL,
    level TEXT NOT NULL DEFAULT 'junior',      -- junior | middle
    practice TEXT NOT NULL DEFAULT ''
);
CREATE TABLE mentor_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL REFERENCES mentor_topics(id) ON DELETE CASCADE,
    level TEXT NOT NULL DEFAULT 'base',        -- base | deep | tricky
    kind TEXT NOT NULL DEFAULT 'theory',       -- theory | code | live | design
    text TEXT NOT NULL,
    code TEXT NOT NULL DEFAULT '',
    answer TEXT NOT NULL DEFAULT '',
    sort INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX mentor_questions_topic ON mentor_questions (topic_id);
CREATE TABLE mentor_students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    goal TEXT NOT NULL DEFAULT 'junior',       -- junior | middle
    contact TEXT NOT NULL DEFAULT '',
    started TEXT,                              -- YYYY-MM-DD
    note TEXT NOT NULL DEFAULT '',
    archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE mentor_progress (
    student_id INTEGER NOT NULL REFERENCES mentor_students(id) ON DELETE CASCADE,
    topic_id INTEGER NOT NULL REFERENCES mentor_topics(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'todo',       -- todo | learning | ready | done | repeat | known
    score INTEGER,                             -- 1..5 at the last check
    weak TEXT NOT NULL DEFAULT '',             -- where the student got lost
    checked_on TEXT,                           -- YYYY-MM-DD
    repeat_on TEXT,                            -- YYYY-MM-DD
    updated_at TEXT NOT NULL,
    PRIMARY KEY (student_id, topic_id)
);
CREATE TABLE mentor_asked (
    student_id INTEGER NOT NULL REFERENCES mentor_students(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES mentor_questions(id) ON DELETE CASCADE,
    result TEXT NOT NULL,                      -- ok | partial | no
    asked_on TEXT NOT NULL,                    -- YYYY-MM-DD
    PRIMARY KEY (student_id, question_id)
);
CREATE TABLE mentor_placement (
    student_id INTEGER PRIMARY KEY REFERENCES mentor_students(id) ON DELETE CASCADE,
    survey TEXT NOT NULL DEFAULT '{}',         -- JSON: answers to the questionnaire
    marks TEXT NOT NULL DEFAULT '{}',          -- JSON: question key -> ok | partial | no
    task TEXT NOT NULL DEFAULT '',             -- notes on the live-coding task
    start_stage INTEGER,
    updated_at TEXT NOT NULL
)
"""

# v8: mentoring sessions (what was discussed on a call; filled from the import page).
V8 = """
CREATE TABLE mentor_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES mentor_students(id) ON DELETE CASCADE,
    held_on TEXT NOT NULL,                     -- YYYY-MM-DD
    summary TEXT NOT NULL DEFAULT '',
    homework TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',           -- the imported JSON, kept as it was pasted
    created_at TEXT NOT NULL
);
CREATE INDEX mentor_sessions_student ON mentor_sessions (student_id, held_on);
ALTER TABLE mentor_questions ADD COLUMN freq INTEGER NOT NULL DEFAULT 0;      -- 3 often .. 1 rarely, 0 unknown
ALTER TABLE mentor_questions ADD COLUMN source TEXT NOT NULL DEFAULT ''
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run(conn: sqlite3.Connection, script: str) -> None:
    # Not executescript: it commits on its own and would break the step's transaction.
    for statement in script.split(";"):
        if statement.strip():
            conn.execute(statement)


def _v1(conn: sqlite3.Connection) -> None:
    _run(conn, V1)


def _v2(conn: sqlite3.Connection) -> None:
    _run(conn, V2)
    now = _now()
    old = conn.execute("SELECT * FROM hh_applications ORDER BY id").fetchall()
    for row in old:
        stage = stage_for_status(row["status"])
        hh_state = row["status"].removeprefix("answered:") if row["status"].startswith("answered:") else None
        cur = conn.execute(
            "INSERT INTO applications (source, account, vacancy_id, name, employer, url, resume_lang, letter,"
            " status, hh_state, stage, applied_at, updated_at, reminders, last_reminder_at)"
            " VALUES ('hh', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (row["account"], row["vacancy_id"], row["name"], row["employer"], row["url"], row["resume_lang"],
             row["letter"], row["status"], hh_state, stage, row["applied_at"], now, row["reminders"],
             row["last_reminder_at"]),
        )
        if stage:
            conn.execute(
                "INSERT INTO stage_history (application_id, stage, changed_by, comment, at)"
                " VALUES (?, ?, 'system', 'перенос из v1', ?)",
                (cur.lastrowid, stage, row["applied_at"]),
            )
    # Kept, not dropped, so nothing is lost if the copy above ever needs checking.
    conn.execute("ALTER TABLE hh_applications RENAME TO hh_applications_v1")
    log.info("database v2: moved %d hh applications", len(old))


def _v3(conn: sqlite3.Connection) -> None:
    _run(conn, V3)


def _v4(conn: sqlite3.Connection) -> None:
    _run(conn, V4)


def _v5(conn: sqlite3.Connection) -> None:
    _run(conn, V5)


def _v6(conn: sqlite3.Connection) -> None:
    _run(conn, V6)


def _v7(conn: sqlite3.Connection) -> None:
    _run(conn, V7)
    from ..mentoring import content, seed_v7  # plain data, imported here to keep schema.py free of it otherwise

    now = _now()
    ids = {}
    for sort, (key, stage, title, level, practice) in enumerate(content.TOPICS):
        cur = conn.execute("INSERT INTO mentor_topics (key, stage, sort, title, level, practice) VALUES (?, ?, ?, ?, ?, ?)",
                           (key, stage, sort, title, level, practice))
        ids[key] = cur.lastrowid
    for sort, q in enumerate(seed_v7.QUESTIONS_V7):
        conn.execute("INSERT INTO mentor_questions (topic_id, level, kind, text, code, answer, sort, created_at)"
                     " VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (ids[q.topic], q.level, q.kind, q.text, q.code, q.answer, sort, now))


def _v8(conn: sqlite3.Connection) -> None:
    """Sessions, plus the question bank rebuilt after the interview research: the first bank's questions go
    unless the mentor edited them or asked them already; three topics (live coding, code review, SQL tasks) come in."""
    _run(conn, V8)
    from ..mentoring import content, seed_v7

    order = [r["key"] for r in conn.execute("SELECT key FROM mentor_topics ORDER BY stage, sort, id")]
    for key, stage, title, level, practice, after in content.TOPICS_V8:
        if key in order:
            continue
        conn.execute("INSERT INTO mentor_topics (key, stage, sort, title, level, practice) VALUES (?, ?, 0, ?, ?, ?)",
                     (key, stage, title, level, practice))
        order.insert(order.index(after) + 1 if after in order else len(order), key)
    for sort, key in enumerate(order):
        conn.execute("UPDATE mentor_topics SET sort = ? WHERE key = ?", (sort, key))

    seeded = {(q.text, q.answer, q.code) for q in seed_v7.QUESTIONS_V7}
    asked = {r[0] for r in conn.execute("SELECT DISTINCT question_id FROM mentor_asked")}
    for r in conn.execute("SELECT id, text, answer, code FROM mentor_questions").fetchall():
        if (r["text"], r["answer"], r["code"]) in seeded and r["id"] not in asked:
            conn.execute("DELETE FROM mentor_questions WHERE id = ?", (r["id"],))
    ids = {r["key"]: r["id"] for r in conn.execute("SELECT id, key FROM mentor_topics")}
    now = _now()
    for sort, q in enumerate(content.QUESTIONS):
        conn.execute("INSERT INTO mentor_questions (topic_id, level, kind, text, code, answer, sort, created_at, freq,"
                     " source) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (ids[q.topic], q.level, q.kind, q.text, q.code, q.answer, sort, now, q.freq, q.source))


# Index + 1 is the version a step brings the file to.
STEPS: list[Callable[[sqlite3.Connection], None]] = [_v1, _v2, _v3, _v4, _v5, _v6, _v7, _v8]
VERSION = len(STEPS)


def _has_data(conn: sqlite3.Connection) -> bool:
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    return bool(tables & {"posts", "hh_applications", "tg_posts", "applications", "feed_jobs"})


def migrate(conn: sqlite3.Connection, path: Path | None = None) -> int:
    """Bring the file to VERSION; returns the version it had before."""
    start = conn.execute("PRAGMA user_version").fetchone()[0]
    if start > VERSION:
        raise RuntimeError(f"database {path} is version {start}, this code knows only up to {VERSION}")
    if start == VERSION:
        return start
    if path is not None and _has_data(conn):
        backup = path.with_name(f"{path.name}.v{start}.bak")
        if not backup.exists():
            with sqlite3.connect(backup) as copy:
                conn.backup(copy)
            log.info("database backup before migration: %s", backup)
    for version in range(start + 1, VERSION + 1):
        conn.execute("BEGIN")
        try:
            STEPS[version - 1](conn)
            conn.execute(f"PRAGMA user_version = {version}")
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    return start
