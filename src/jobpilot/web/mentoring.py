"""The Менторинг section: students, their progress by topic, checks, the placement test and the question bank.

Lives on its own nav (see base.html); its pages pass last_event=-1, so the "new data" banner of the job search
never shows here.
"""
from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from aiohttp import web

from ..mentoring import content, importer, store
from .app import SITE, Site, _json_body, _render


def _today(request: web.Request) -> date:
    site: Site = request.app[SITE]
    return datetime.now(ZoneInfo(site.tz)).date()


def _conn(request: web.Request):
    return request.app[SITE].db.conn


def _id(request: web.Request, key: str = "id") -> int:
    return int(request.match_info[key])


def _page(request: web.Request, template: str, **context) -> web.Response:
    context.setdefault("last_event", -1)
    context.setdefault("STAGES", content.STAGES)
    context.setdefault("STAGE_BY_N", content.STAGE_BY_N)
    context.setdefault("STATUSES", store.STATUSES)
    context.setdefault("LEVELS", content.LEVELS)
    context.setdefault("KINDS", content.KINDS)
    context.setdefault("MARKS", content.MARKS)
    context.setdefault("FREQ", content.FREQ)
    return _render(request, template, **context)


def _student_or_404(request: web.Request, key: str = "id"):
    row = store.student(_conn(request), _id(request, key))
    if row is None:
        raise web.HTTPNotFound(text="нет такого ученика")
    return row


def _bad(err: Exception) -> web.HTTPException:
    if isinstance(err, LookupError):
        return web.HTTPNotFound(text=str(err) or "не найдено")
    return web.HTTPBadRequest(text=str(err) or "неверные данные")


def _int_or_none(value) -> int | None:
    if value in (None, ""):
        return None
    if not str(value).lstrip("-").isdigit():
        raise web.HTTPBadRequest(text="ожидалось число")
    return int(value)


# --- pages ---

async def overview(request: web.Request) -> web.Response:
    conn = _conn(request)
    archived = request.query.get("archived") == "1"
    rows = store.students(conn, archived=archived)
    cards = [{"row": r, "sum": store.summary(conn, r), "placement": store.placement(conn, r["id"])} for r in rows]
    today = _today(request)
    return _page(request, "m_overview.html", cards=cards, archived=archived, queue=store.queue(conn, today),
                 today=today.isoformat(), GOALS=store.GOALS,
                 archived_count=len(store.students(conn, archived=True)))


async def student_page(request: web.Request) -> web.Response:
    conn = _conn(request)
    row = _student_or_404(request)
    plan = store.topics(conn, row["goal"])
    prog = store.progress(conn, row["id"])
    counts = store.question_counts(conn)
    stages: list[dict] = []
    for t in plan:
        if not stages or stages[-1]["n"] != t["stage"]:
            stages.append({"n": t["stage"], "stage": content.STAGE_BY_N.get(t["stage"]), "topics": []})
        stages[-1]["topics"].append({"t": t, "p": prog.get(t["id"]), "questions": counts.get(t["id"], 0)})
    for s in stages:
        s["done"] = sum(1 for x in s["topics"] if x["p"] and x["p"]["status"] in store.DONE)
    return _page(request, "m_student.html", row=row, stages=stages, sum=store.summary(conn, row),
                 sessions=importer.sessions(conn, row["id"]),
                 placement=store.placement(conn, row["id"]), GOALS=store.GOALS, today=_today(request).isoformat())


async def check_page(request: web.Request) -> web.Response:
    conn = _conn(request)
    row = _student_or_404(request)
    topic = store.topic(conn, _id(request, "topic"))
    if topic is None:
        raise web.HTTPNotFound(text="нет такой темы")
    asked = store.asked(conn, row["id"])
    items = [{"q": q, "a": asked.get(q["id"])} for q in store.questions(conn, topic_id=topic["id"])]
    tally = {m: sum(1 for i in items if i["a"] and i["a"]["result"] == m) for m in content.MARKS}
    return _page(request, "m_check.html", row=row, topic=topic, items=items, tally=tally,
                 p=store.progress(conn, row["id"]).get(topic["id"]), stage=content.STAGE_BY_N.get(topic["stage"]))


async def placement_page(request: web.Request) -> web.Response:
    conn = _conn(request)
    row = _student_or_404(request)
    data = store.placement(conn, row["id"])
    scores = {b.key: content.block_score(b, data["marks"]) for b in content.PLACEMENT}
    return _page(request, "m_placement.html", row=row, data=data, scores=scores, SURVEY=content.SURVEY,
                 PLACEMENT=content.PLACEMENT, PASS=round(content.PASS_SHARE * 100),
                 ALL_PASSED_STAGE=content.ALL_PASSED_STAGE)


async def questions_page(request: web.Request) -> web.Response:
    conn = _conn(request)
    q = request.query
    stage = _int_or_none(q.get("stage"))
    topic_id = _int_or_none(q.get("topic"))
    text = q.get("q", "").strip()[:100]
    freq = _int_or_none(q.get("freq"))
    rows = store.questions(conn, topic_id=topic_id, stage=stage, text=text, freq=freq)
    all_topics = store.topics(conn)
    stage_counts: dict[int, int] = {}
    for r in store.questions(conn):
        stage_counts[r["stage"]] = stage_counts.get(r["stage"], 0) + 1
    return _page(request, "m_questions.html", rows=rows, topics=all_topics, stage=stage, topic_id=topic_id, text=text,
                 freq=freq,
                 stage_counts=stage_counts, total=sum(stage_counts.values()))


async def question_page(request: web.Request) -> web.Response:
    conn = _conn(request)
    if "id" in request.match_info:
        row = store.question(conn, _id(request))
        if row is None:
            raise web.HTTPNotFound(text="нет такого вопроса")
    else:
        row = None
    topic_id = row["topic_id"] if row else _int_or_none(request.query.get("topic"))
    return _page(request, "m_question.html", row=row, topics=store.topics(conn), topic_id=topic_id,
                 back=request.headers.get("Referer") or "/mentoring/questions")


async def plan_page(request: web.Request) -> web.Response:
    conn = _conn(request)
    counts = store.question_counts(conn)
    by_stage: dict[int, list] = {}
    for t in store.topics(conn):
        by_stage.setdefault(t["stage"], []).append(t)
    return _page(request, "m_plan.html", by_stage=by_stage, counts=counts)


async def import_page(request: web.Request) -> web.Response:
    conn = _conn(request)
    return _page(request, "m_import.html", topics=store.topics(conn), students=store.students(conn),
                 today=_today(request).isoformat())


# --- api ---

async def api_import(request: web.Request) -> web.Response:
    body = await _json_body(request)
    try:
        result = importer.run(_conn(request), str(body.get("text", ""))[:200_000], _today(request),
                              apply=body.get("apply") is True)
    except importer.ImportProblem as err:
        return web.json_response({"changes": [], "errors": [str(err)], "applied": False})
    return web.json_response(result)


def _student_fields(body: dict) -> dict:
    return {"name": str(body.get("name", "")), "goal": str(body.get("goal", "junior")),
            "contact": str(body.get("contact", "")), "started": body.get("started") or None,
            "note": str(body.get("note", "")), "archived": body.get("archived") in (True, 1, "1", "on", "true")}


async def api_student_save(request: web.Request) -> web.Response:
    body = await _json_body(request)
    student_id = _id(request) if "id" in request.match_info else None
    try:
        new_id = store.save_student(_conn(request), student_id, **_student_fields(body))
    except (ValueError, LookupError) as err:
        raise _bad(err)
    return web.json_response({"id": new_id})


async def api_student_delete(request: web.Request) -> web.Response:
    await _json_body(request)
    if not store.delete_student(_conn(request), _id(request)):
        raise web.HTTPNotFound()
    return web.json_response({"ok": True})


async def api_progress(request: web.Request) -> web.Response:
    body = await _json_body(request)
    fields = {k: body[k] for k in ("status", "score", "weak", "checked_on", "repeat_on") if k in body}
    try:
        row = store.set_progress(_conn(request), _id(request), _id(request, "topic"), **fields)
    except (ValueError, LookupError) as err:
        raise _bad(err)
    return web.json_response({k: row[k] for k in ("status", "score", "weak", "checked_on", "repeat_on")})


async def api_check(request: web.Request) -> web.Response:
    body = await _json_body(request)
    score = _int_or_none(body.get("score"))
    if score is None:
        raise web.HTTPBadRequest(text="поставь оценку от 1 до 5")
    try:
        row = store.finish_check(_conn(request), _id(request), _id(request, "topic"), score,
                                 str(body.get("weak", "")), _today(request))
    except (ValueError, LookupError) as err:
        raise _bad(err)
    return web.json_response({"status": row["status"], "repeat_on": row["repeat_on"]})


async def api_asked(request: web.Request) -> web.Response:
    body = await _json_body(request)
    result = body.get("result")
    try:
        store.mark_asked(_conn(request), _id(request), _id(request, "question"), result, _today(request))
    except (ValueError, LookupError) as err:
        raise _bad(err)
    return web.json_response({"result": result})


async def api_placement(request: web.Request) -> web.Response:
    body = await _json_body(request)
    survey = {k.split(":", 1)[1]: v for k, v in body.items() if k.startswith("survey:")}
    marks = {k.split(":", 1)[1]: v for k, v in body.items() if k.startswith("mark:") and v}
    try:
        stage = store.save_placement(_conn(request), _id(request), survey, marks, str(body.get("task", "")))
    except (ValueError, LookupError) as err:
        raise _bad(err)
    return web.json_response({"start_stage": stage})


async def api_placement_apply(request: web.Request) -> web.Response:
    body = await _json_body(request)
    stage = _int_or_none(body.get("stage"))
    if stage is None or stage not in content.STAGE_BY_N:
        raise web.HTTPBadRequest(text="нет такого этапа")
    _student_or_404(request)
    return web.json_response({"marked": store.apply_start(_conn(request), _id(request), stage)})


async def api_question_save(request: web.Request) -> web.Response:
    body = await _json_body(request)
    topic_id = _int_or_none(body.get("topic_id"))
    if topic_id is None:
        raise web.HTTPBadRequest(text="выбери тему")
    question_id = _id(request) if "id" in request.match_info else None
    try:
        new_id = store.save_question(_conn(request), question_id, topic_id=topic_id,
                                     level=str(body.get("level", "base")), kind=str(body.get("kind", "theory")),
                                     text=str(body.get("text", "")), code=str(body.get("code", "")),
                                     answer=str(body.get("answer", "")), freq=_int_or_none(body.get("freq")))
    except (ValueError, LookupError) as err:
        raise _bad(err)
    return web.json_response({"id": new_id})


async def api_question_delete(request: web.Request) -> web.Response:
    await _json_body(request)
    if not store.delete_question(_conn(request), _id(request)):
        raise web.HTTPNotFound()
    return web.json_response({"ok": True})


def routes() -> list[web.RouteDef]:
    n = r"{id:\d+}"
    return [
        web.get("/mentoring", overview),
        web.get("/mentoring/plan", plan_page),
        web.get("/mentoring/import", import_page),
        web.post("/api/mentoring/import", api_import),
        web.get("/mentoring/questions", questions_page),
        web.get("/mentoring/questions/new", question_page),
        web.get(f"/mentoring/questions/{n}", question_page),
        web.get(f"/mentoring/students/{n}", student_page),
        web.get(f"/mentoring/students/{n}/placement", placement_page),
        web.get(rf"/mentoring/students/{n}/check/{{topic:\d+}}", check_page),
        web.post("/api/mentoring/students", api_student_save),
        web.post(f"/api/mentoring/students/{n}", api_student_save),
        web.post(f"/api/mentoring/students/{n}/delete", api_student_delete),
        web.post(rf"/api/mentoring/students/{n}/progress/{{topic:\d+}}", api_progress),
        web.post(rf"/api/mentoring/students/{n}/check/{{topic:\d+}}", api_check),
        web.post(rf"/api/mentoring/students/{n}/asked/{{question:\d+}}", api_asked),
        web.post(f"/api/mentoring/students/{n}/placement", api_placement),
        web.post(f"/api/mentoring/students/{n}/placement/apply", api_placement_apply),
        web.post("/api/mentoring/questions", api_question_save),
        web.post(f"/api/mentoring/questions/{n}", api_question_save),
        web.post(f"/api/mentoring/questions/{n}/delete", api_question_delete),
    ]
