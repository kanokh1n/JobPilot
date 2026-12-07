import asyncio
from datetime import date

from aiohttp.test_utils import TestClient, TestServer

from jobpilot.db import Database
from jobpilot.mentoring import content, store
from jobpilot.web.app import Site, build_app

PASSWORD = "correct horse"


def _marks(block_key: str, value: str) -> dict:
    block = next(b for b in content.PLACEMENT if b.key == block_key)
    return {q.key: value for q in block.questions}


def test_start_stage():
    assert content.start_stage({}) == 0
    assert content.start_stage(_marks("B", "ok")) == 1
    # partial counts as half a point, so a block of partials is not passed
    assert content.start_stage({**_marks("B", "ok"), **_marks("C", "partial")}) == 1
    passed = {**_marks("B", "ok"), **_marks("C", "ok"), **_marks("D", "ok")}
    assert content.start_stage(passed) == 3
    # an easy block that was skipped counts when a later one passed
    assert content.start_stage({**_marks("C", "ok"), **_marks("D", "ok")}) == 3
    everything = {k: v for b in content.PLACEMENT for k, v in _marks(b.key, "ok").items()}
    assert content.start_stage(everything) == content.ALL_PASSED_STAGE


def test_seeded_content_is_consistent(tmp_path):
    db = Database(tmp_path / "t.db")
    conn = db.conn
    topics = store.topics(conn)
    assert len(topics) == len(content.TOPICS) + len(content.TOPICS_V8)
    keys = [t["key"] for t in topics]
    assert keys.index("livecoding") == keys.index("patterns") + 1 and keys.index("sql-tasks") == keys.index("sql") + 1
    assert {t["stage"] for t in topics} <= set(content.STAGE_BY_N)
    assert len(store.questions(conn)) == len(content.QUESTIONS)
    assert len(store.questions(conn, freq=3)) >= 20
    assert all(t["level"] == "junior" for t in store.topics(conn, "junior"))
    assert len(store.topics(conn, "junior")) < len(topics)


def test_progress_checks_and_placement(tmp_path):
    db = Database(tmp_path / "t.db")
    conn = db.conn
    sid = store.save_student(conn, None, name="Аня", goal="junior", started="2026-12-01")
    first = store.topics(conn, "junior")[0]
    s = store.summary(conn, store.student(conn, sid))
    assert s["done"] == 0 and s["stage"] == 0 and s["by_status"]["todo"] == s["total"]

    store.set_progress(conn, sid, first["id"], status="ready")
    today = date(2026, 12, 7)
    assert [r["title"] for r in store.queue(conn, today)["ready"]] == [first["title"]]

    row = store.finish_check(conn, sid, first["id"], 3, "конфликты", today)
    assert row["status"] == "repeat" and row["repeat_on"] == "2026-12-21" and row["weak"] == "конфликты"
    assert store.queue(conn, today)["due"] == [] and len(store.queue(conn, today, days=14)["due"]) == 1
    row = store.finish_check(conn, sid, first["id"], 5, "", today)
    assert row["status"] == "done" and row["repeat_on"] is None

    q = store.questions(conn)[0]
    store.mark_asked(conn, sid, q["id"], "partial", today)
    assert store.asked(conn, sid)[q["id"]]["result"] == "partial"
    store.mark_asked(conn, sid, q["id"], None, today)
    assert store.asked(conn, sid) == {}

    stage = store.save_placement(conn, sid, {"experience": "Python 1 год", "junk": "x"},
                                 {**_marks("B", "ok"), "C1": "ok", "zz": "ok", "C2": "maybe"}, "ok")
    assert stage == 1
    saved = store.placement(conn, sid)
    assert saved["survey"] == {"experience": "Python 1 год"} and "zz" not in saved["marks"] and "C2" not in saved["marks"]
    marked = store.apply_start(conn, sid, 2)
    prog = store.progress(conn, sid)
    assert prog[first["id"]]["status"] == "done"  # a status already set is kept
    assert marked == sum(1 for t in store.topics(conn) if t["stage"] < 2) - 1
    assert store.summary(conn, store.student(conn, sid))["stage"] == 2


def _run(tmp_path, scenario):
    db = Database(tmp_path / "t.db")
    site = Site(db=db, password=PASSWORD, secret=b"s" * 32, tz="Asia/Yerevan", accounts_path=tmp_path / "none.toml")

    async def main():
        async with TestClient(TestServer(build_app(site))) as client:
            r = await client.post("/login", data={"password": PASSWORD, "next": "/mentoring"}, allow_redirects=False)
            assert r.status == 302
            await scenario(client, db)

    asyncio.run(main())


def test_sections_have_their_own_nav(tmp_path):
    async def scenario(client, db):
        page = await (await client.get("/mentoring")).text()
        assert "Ученики" in page and "/mentoring/questions" in page and 'href="/learn"' in page
        assert 'href="/jobs"' not in page and 'href="/chats"' not in page and "Поиск работы →" in page
        assert 'data-last-event="-1"' in page
        jobs = await (await client.get("/jobs")).text()
        assert 'href="/jobs"' in jobs and "Менторинг →" in jobs
        assert 'href="/learn"' not in jobs and "/mentoring/questions" not in jobs

    _run(tmp_path, scenario)


def test_mentoring_pages_and_api(tmp_path):
    async def scenario(client, db):
        conn = db.conn
        r = await client.post("/api/mentoring/students", data="name=x")
        assert r.status == 415
        r = await client.post("/api/mentoring/students", json={"name": " "})
        assert r.status == 400
        r = await client.post("/api/mentoring/students", json={"name": "Боря <b>", "goal": "middle", "started": "2026-12-07"})
        sid = (await r.json())["id"]
        overview = await (await client.get("/mentoring")).text()
        assert "Боря &lt;b&gt;" in overview and "входной тест не пройден" in overview

        q = store.questions(conn)[0]
        topic = store.topic(conn, q["topic_id"])
        r = await client.post(f"/api/mentoring/students/{sid}/progress/{topic['id']}", json={"status": "ready"})
        assert (await r.json())["status"] == "ready"
        r = await client.post(f"/api/mentoring/students/{sid}/progress/{topic['id']}", json={"status": "nope"})
        assert r.status == 400
        assert "проверить →" in await (await client.get("/mentoring")).text()

        card = await (await client.get(f"/mentoring/students/{sid}")).text()
        assert topic["title"] in card and "Провести входной тест" in card

        check = await (await client.get(f"/mentoring/students/{sid}/check/{topic['id']}")).text()
        assert q["text"].split("\n")[0][:20].replace("<", "&lt;").replace(">", "&gt;") in check
        r = await client.post(f"/api/mentoring/students/{sid}/asked/{q['id']}", json={"result": "ok"})
        assert r.status == 200 and store.asked(conn, sid)[q["id"]]["result"] == "ok"
        r = await client.post(f"/api/mentoring/students/{sid}/check/{topic['id']}", json={"score": "", "weak": ""})
        assert r.status == 400
        r = await client.post(f"/api/mentoring/students/{sid}/check/{topic['id']}", json={"score": "4", "weak": ""})
        assert (await r.json())["status"] == "done"

        body = {"survey:experience": "PHP 2 года", "task": "норм", **{f"mark:{k}": v for k, v in _marks("B", "ok").items()},
                "mark:C1": ""}
        r = await client.post(f"/api/mentoring/students/{sid}/placement", json=body)
        assert (await r.json())["start_stage"] == 1
        page = await (await client.get(f"/mentoring/students/{sid}/placement")).text()
        assert "PHP 2 года" in page and "Начать с этапа 1" in page
        r = await client.post(f"/api/mentoring/students/{sid}/placement/apply", json={"stage": 1})
        assert (await r.json())["marked"] == sum(1 for t in store.topics(conn) if t["stage"] < 1) - (topic["stage"] < 1)

        r = await client.post("/api/mentoring/questions", json={"topic_id": topic["id"], "level": "deep", "kind": "code",
                                                                "text": "Что выведет?", "code": "fmt.Println(1)", "answer": "1"})
        qid = (await r.json())["id"]
        bank = await (await client.get(f"/mentoring/questions?topic={topic['id']}")).text()
        assert "fmt.Println(1)" in bank
        assert "Что выведет?" in await (await client.get("/mentoring/questions?q=fmt.Println(1)")).text()
        assert "Ничего не нашлось" in await (await client.get("/mentoring/questions?q=zzzzzz")).text()
        assert (await client.get(f"/mentoring/questions/{qid}")).status == 200
        assert (await client.get("/mentoring/questions/new")).status == 200
        r = await client.post("/api/mentoring/questions", json={"topic_id": topic["id"], "level": "hard", "text": "x"})
        assert r.status == 400
        r = await client.post(f"/api/mentoring/questions/{qid}/delete", json={})
        assert r.status == 200 and store.question(conn, qid) is None

        plan = await (await client.get("/mentoring/plan")).text()
        assert all(s.title in plan for s in content.STAGES)
        assert (await client.get("/mentoring/questions?stage=4")).status == 200

        r = await client.post(f"/api/mentoring/students/{sid}", json={"name": "Боря", "goal": "junior", "archived": True})
        assert r.status == 200
        assert "Боря" not in await (await client.get("/mentoring")).text()
        assert "Боря" in await (await client.get("/mentoring?archived=1")).text()
        r = await client.post(f"/api/mentoring/students/{sid}/delete", json={})
        assert r.status == 200 and store.student(conn, sid) is None
        assert (await client.get(f"/mentoring/students/{sid}")).status == 404
        assert (await client.post("/api/mentoring/students/999/delete", json={})).status == 404

    _run(tmp_path, scenario)


def test_import_checks_then_writes(tmp_path):
    from jobpilot.mentoring import importer

    db = Database(tmp_path / "t.db")
    conn = db.conn
    sid = store.save_student(conn, None, name="Аня")
    q = store.questions(conn)[0]
    text = """Вот итог:
```json
{"student": "аня", "date": "2026-12-05", "summary": "Слайсы", "homework": "worker pool", "note": "хочет в финтех",
 "topics": [{"topic": "slices-inside", "score": 3, "weak": "len и cap"}, {"topic": "Каналы и select", "status": "learning"}],
 "questions": [{"id": %d, "result": "ok"},
               {"topic": "channels", "text": "Чтение из закрытого канала?", "answer": "zero value", "result": "partial"}]}
```""" % q["id"]
    today = date(2026, 12, 7)
    preview = importer.run(conn, text, today, apply=False)
    assert preview["errors"] == [] and not preview["applied"] and len(preview["changes"]) == 7
    assert store.progress(conn, sid) == {} and importer.sessions(conn, sid) == []

    done = importer.run(conn, text, today, apply=True)
    assert done["applied"]
    prog = store.progress(conn, sid)
    slices = next(t for t in store.topics(conn) if t["key"] == "slices-inside")
    assert prog[slices["id"]]["status"] == "repeat" and prog[slices["id"]]["repeat_on"] == "2026-12-19"
    assert len(store.asked(conn, sid)) == 2
    assert importer.sessions(conn, sid)[0]["homework"] == "worker pool"
    assert "05.12: хочет в финтех" in store.student(conn, sid)["note"]
    # the same question is found by its text the second time, not added again
    n = len(store.questions(conn))
    importer.run(conn, text, today, apply=True)
    assert len(store.questions(conn)) == n

    bad = importer.run(conn, '{"student": "Аня", "topics": [{"topic": "nope", "status": "done"}],'
                             ' "summary": "x"}', today, apply=True)
    assert not bad["applied"] and "nope" in bad["errors"][0] and len(importer.sessions(conn, sid)) == 2
    try:
        importer.run(conn, '{"student": "Вася"}', today, apply=False)
        assert False
    except importer.ImportProblem as err:
        assert "Аня" in str(err)


def test_import_page(tmp_path):
    async def scenario(client, db):
        store.save_student(db.conn, None, name="Аня")
        page = await (await client.get("/mentoring/import")).text()
        assert "slices-inside" in page and "Аня (id 1)" in page
        r = await client.post("/api/mentoring/import", json={"text": "{oops", "apply": True})
        assert (await r.json())["errors"]
        r = await client.post("/api/mentoring/import", json={"text": '{"student": 1, "summary": "Первое занятие"}',
                                                            "apply": True})
        assert (await r.json())["applied"]
        assert "Первое занятие" in await (await client.get("/mentoring/students/1")).text()

    _run(tmp_path, scenario)


def test_v8_rebuilds_the_bank_but_keeps_the_mentors_questions():
    import sqlite3

    from jobpilot.core.schema import STEPS
    from jobpilot.mentoring import seed_v7

    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.row_factory = sqlite3.Row
    for step in STEPS[:7]:
        step(conn)
    first, second, third = (r["id"] for r in conn.execute("SELECT id FROM mentor_questions ORDER BY id LIMIT 3"))
    conn.execute("INSERT INTO mentor_students (name, created_at) VALUES ('Аня', 'x')")
    conn.execute("INSERT INTO mentor_asked VALUES (1, ?, 'ok', '2026-12-01')", (first,))
    conn.execute("UPDATE mentor_questions SET answer = 'мой ответ' WHERE id = ?", (second,))
    STEPS[7](conn)
    left = {r["id"] for r in conn.execute("SELECT id FROM mentor_questions")}
    assert first in left and second in left and third not in left
    assert len(left) == len(content.QUESTIONS) + 2
    assert len(seed_v7.QUESTIONS_V7) > 2
