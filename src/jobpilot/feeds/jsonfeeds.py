"""Job boards that have no RSS: the Remote OK JSON API and pages with schema.org JSON-LD (RemoteBoard).

`parse_any` looks at the answer itself, so the poller, `feeds-check` and the feeds added on the site read
all three kinds the same way. Remote OK ignores ?tag= and returns all its jobs, so of their tags only "golang"/"go" is passed on as a
category, and the feed takes only developer titles (Source.dev_only). Descriptions are not searched: in
English text "Go" starts sentences.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from .parse import MAX_BYTES, SUMMARY_CHARS, Feed, FeedError, FeedItem, clean, parse

_LD = re.compile(rb"<script[^>]*type\s*=\s*[\"']application/ld\+json[\"'][^>]*>(.*?)</script>", re.I | re.S)


def parse_any(data: bytes) -> Feed:
    """RSS/Atom, a Remote OK style JSON list, or an HTML page with JSON-LD job postings."""
    if len(data) > MAX_BYTES:
        raise FeedError("ответ больше 2 МБ")
    head = data[:512].lstrip().lower()
    if head[:1] in (b"[", b"{"):
        return parse_remoteok(data)
    if head.startswith((b"<!doctype html", b"<html")) or b"<html" in head:
        return parse_jsonld(data)
    return parse(data)


def _str(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _iso(value) -> str | None:
    if isinstance(value, (int, float)) and value > 0:
        return datetime.fromtimestamp(value, timezone.utc).isoformat()
    text = _str(value)
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()


def _summary(description: str, tags: list[str]) -> str:
    text = clean(description)
    if tags:
        text = f"Теги: {', '.join(tags)}\n{text}".strip()
    return text[:SUMMARY_CHARS].rstrip() + "…" if len(text) > SUMMARY_CHARS else text


_GO_TAGS = {"go", "golang", "go lang"}


def _role_at_company(name: str) -> tuple[str, str]:
    """RemoteBoard: "Senior/Staff Engineer | Agent Shield at Twilio" -> the role and Twilio (the last " at ")."""
    role, sep, company = name.rpartition(" at ")
    if sep and role.strip() and 1 < len(company.strip()) <= 80:
        return role.strip(), company.strip()
    return name, ""


def parse_remoteok(data: bytes) -> Feed:
    """remoteok.com/api: a JSON list, the first element is their legal notice, the rest are jobs.
    Their terms ask to link back to the job on Remote OK and to name them: `url` is their page."""
    try:
        rows = json.loads(data)
    except ValueError as e:
        raise FeedError(f"не JSON ({e})") from None
    if isinstance(rows, dict):
        rows = rows.get("jobs") or rows.get("data") or []
    if not isinstance(rows, list):
        raise FeedError("в JSON нет списка вакансий")
    items = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        title = clean(_str(row.get("position")) or _str(row.get("title")))
        url = _str(row.get("url"))
        if not url and _str(row.get("slug")):
            url = f"https://remoteok.com/remote-jobs/{row['slug']}"
        job_id = str(row.get("id") or "").strip()
        if not title or not (url or job_id):   # the legal notice has neither
            continue
        location = clean(_str(row.get("location")))[:120]   # where they hire: "Worldwide", "USA", "Europe"
        tags = [clean(str(t))[:60] for t in row.get("tags") or [] if isinstance(t, str) and t.strip()][:15]
        items.append(FeedItem(
            external_id=(f"remoteok-{job_id}" if job_id else url)[:300], title=title[:300], url=(url or job_id)[:500],
            company=clean(_str(row.get("company")))[:120], location=location, hiring_in=location,
            summary=_summary(_str(row.get("description")), tags),
            categories=[t for t in tags if t.lower() in _GO_TAGS],   # only the Go tag counts for the words
            published_at=_iso(row.get("date")) or _iso(row.get("epoch")),
        ))
    return Feed("Remote OK", None, items)


def _nodes(value):
    """Every dict in a JSON-LD tree (lists, @graph, ItemList elements and their `item`)."""
    if isinstance(value, list):
        for v in value:
            yield from _nodes(v)
    elif isinstance(value, dict):
        yield value
        for key in ("@graph", "itemListElement", "item", "mainEntity"):
            if key in value:
                yield from _nodes(value[key])


def _types(node: dict) -> set[str]:
    kind = node.get("@type")
    return {k for k in (kind if isinstance(kind, list) else [kind]) if isinstance(k, str)}


def _name(value) -> str:
    if isinstance(value, list):
        return ", ".join(n for n in (_name(v) for v in value) if n)
    if isinstance(value, dict):
        address = value.get("address")
        if isinstance(address, dict):
            parts = [_name(address.get(k)) for k in ("addressLocality", "addressRegion", "addressCountry")]
            if any(parts):
                return ", ".join(p for p in parts if p)
        return _str(value.get("name"))
    return _str(value)


def _location(job: dict) -> tuple[str, str]:
    """(place to show, where they hire). applicantLocationRequirements is the hiring list of a remote job."""
    place = _name(job.get("jobLocation"))
    allowed = _name(job.get("applicantLocationRequirements"))
    remote = "Remote" if _str(job.get("jobLocationType")).upper() == "TELECOMMUTE" else ""
    return ", ".join(dict.fromkeys(p for p in (remote, allowed, place) if p)), allowed


def parse_jsonld(data: bytes) -> Feed:
    """An HTML job list with schema.org JSON-LD: JobPosting objects, or an ItemList of ListItem links."""
    items: list[FeedItem] = []
    seen: set[str] = set()
    title = ""
    for block in _LD.findall(data):
        try:
            tree = json.loads(block.decode("utf-8", "replace"), strict=False)
        except ValueError:
            continue
        for node in _nodes(tree):
            kinds = _types(node)
            if "ItemList" in kinds and not title:
                title = _str(node.get("name"))
            if "JobPosting" in kinds:
                name = clean(_str(node.get("title")) or _str(node.get("name")))
                url = _str(node.get("url"))
                ident = node.get("identifier")
                ident = _str(ident.get("value")) if isinstance(ident, dict) else _str(ident)
                company = _name(node.get("hiringOrganization"))
                location, hiring = _location(node)
                summary = _summary(_str(node.get("description")), [])
                published = _iso(node.get("datePosted"))
            elif "ListItem" in kinds and isinstance(node.get("url"), str) and not isinstance(node.get("item"), dict):
                name, url, ident = clean(_str(node.get("name"))), _str(node.get("url")), ""
                name, company = _role_at_company(name)
                location = hiring = summary = ""
                published = None
            else:
                continue
            key = url or ident
            if not name or not key or key in seen:
                continue
            seen.add(key)
            items.append(FeedItem(external_id=key[:300], title=name[:300], url=key[:500], company=clean(company)[:120],
                                  location=clean(location)[:120], hiring_in=clean(hiring)[:120], summary=summary,
                                  published_at=published))
    if not items and not _LD.search(data):
        raise FeedError("это не RSS и не Atom, а HTML-страница без вакансий в разметке JSON-LD")
    return Feed(clean(title), None, items)
