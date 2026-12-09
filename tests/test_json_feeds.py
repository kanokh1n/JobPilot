"""Remote OK (JSON API) and RemoteBoard (JSON-LD on an HTML page). Remote OK shape as documented on their
/api; the RemoteBoard markup was not read from here, so both JSON-LD forms of an ItemList are covered."""
import asyncio
import json

import httpx
import pytest

from jobpilot.db import Database
from jobpilot.feeds import region, sources
from jobpilot.feeds.jsonfeeds import parse_any, parse_jsonld, parse_remoteok
from jobpilot.feeds.parse import FeedError
from jobpilot.feeds.poll import FeedPoller, feed_filters, is_dev_role, matches, prepare

REMOTEOK = json.dumps([
    {"last_updated": 1796716800, "legal": "API Terms of Service: link back to Remote OK and mention it as a source."},
    {"slug": "remote-senior-golang-engineer-acme-1001", "id": "1001", "epoch": 1796716800,
     "date": "2026-12-08T08:00:00+00:00", "company": "Acme", "position": "Senior Golang Engineer",
     "tags": ["golang", "backend", "senior"], "description": "<p>We use <b>Go</b> &amp; Postgres.</p>",
     "location": "Worldwide", "apply_url": "https://acme.example/apply",
     "url": "https://remoteOK.com/remote-jobs/remote-senior-golang-engineer-acme-1001"},
    {"id": "1002", "epoch": 1796630400, "company": "Beta", "position": "HR Business Partner",
     "tags": ["golang", "hr"], "description": "People team.", "location": "Worldwide",
     "url": "https://remoteOK.com/remote-jobs/1002"},
    {"id": "1003", "epoch": 1796630400, "company": "Gamma", "position": "Backend Engineer (Go)",
     "tags": ["golang"], "description": "", "location": "USA",
     "url": "https://remoteOK.com/remote-jobs/1003"},
    {"id": "1005", "company": "Buoyant", "position": "Senior Software Engineer, Kubernetes Control Plane",
     "tags": ["golang", "kubernetes"], "description": "<p>Our control plane is written in Go.</p>", "location": "Remote",
     "url": "https://remoteOK.com/remote-jobs/1005"},
    {"id": "1006", "company": "Epsilon", "position": "Interpreters, All Languages", "tags": ["translation"],
     "description": "Go beyond words. Go global with us.", "location": "Worldwide",
     "url": "https://remoteOK.com/remote-jobs/1006"},
    {"id": "1004", "slug": "remote-junior-go-developer-delta-1004", "company": "Delta",
     "position": "Junior Go Developer", "tags": [], "location": ""},
]).encode()

# Form 1: an ItemList whose elements carry whole JobPosting objects.
REMOTEBOARD_FULL = b"""<!DOCTYPE html><html><head><title>Remote Golang Jobs</title>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[]}</script>
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"ItemList","name":"Remote Golang Jobs","numberOfItems":2,
 "itemListElement":[
  {"@type":"ListItem","position":1,"item":{"@type":"JobPosting","title":"Senior Go Engineer",
   "url":"https://remoteboard.com/job/senior-go-engineer-zeta","datePosted":"2026-12-07",
   "hiringOrganization":{"@type":"Organization","name":"Zeta"},"jobLocationType":"TELECOMMUTE",
   "applicantLocationRequirements":[{"@type":"Country","name":"United States"},{"@type":"Country","name":"Canada"}],
   "description":"&lt;p&gt;Go, gRPC&lt;/p&gt;"}},
  {"@type":"ListItem","position":2,"item":{"@type":"JobPosting","title":"Golang Developer",
   "url":"https://remoteboard.com/job/golang-developer-eta","datePosted":"2026-12-06T10:00:00Z",
   "hiringOrganization":{"@type":"Organization","name":"Eta"},"jobLocationType":"TELECOMMUTE",
   "applicantLocationRequirements":{"@type":"Place","name":"Worldwide"}}}
 ]}
</script></head><body>...</body></html>"""

# Form 2: an ItemList of plain links (name + url only).
REMOTEBOARD_LINKS = b"""<html><head><script type='application/ld+json'>
{"@type":"ItemList","itemListElement":[
 {"@type":"ListItem","position":1,"name":"Associate Backend Engineer at GitLab","url":"https://remoteboard.com/job/go-1"},
 {"@type":"ListItem","position":2,"name":"Associate Backend Engineer at GitLab","url":"https://remoteboard.com/job/go-1"},
 {"@type":"ListItem","position":3,"name":"Product Growth Engineer at Tailscale","url":"https://remoteboard.com/job/staff-2"},
 {"@type":"ListItem","position":4,"name":"Junior Engineer at Bestow","url":"https://remoteboard.com/job/jr-3"},
 {"@type":"ListItem","position":5,"name":"Senior Corporate Counsel at Docker","url":"https://remoteboard.com/job/law-4"},
 {"@type":"ListItem","position":6,"name":"Senior/Staff Engineer | Agent Shield at Twilio","url":"https://remoteboard.com/job/tw-5"}]}
</script></head></html>"""


def _source(key):
    return next(s for s in sources.BUILTIN if s.key == key)


def test_builtin_json_sources():
    ok, board = _source("remoteok"), _source("remoteboard")
    assert ok.url == "https://remoteok.com/api?tag=golang" and ok.remote and ok.dev_only and not ok.match_summary
    assert board.url == "https://remoteboard.com/remote-jobs-golang" and board.interval >= 360 and board.topic_only
    assert ok.country == board.country == "WW" and ok.enabled and board.enabled


def test_remoteok_parsed():
    feed = parse_remoteok(REMOTEOK)
    assert feed.title == "Remote OK" and len(feed.items) == 6      # the legal notice is skipped
    acme, beta, gamma, buoyant, epsilon, delta = feed.items
    assert (acme.title, acme.company, acme.external_id) == ("Senior Golang Engineer", "Acme", "remoteok-1001")
    assert acme.url.startswith("https://remoteOK.com/remote-jobs/")   # link back to Remote OK
    assert acme.published_at == "2026-12-08T08:00:00+00:00"
    assert acme.summary == "Теги: golang, backend, senior\nWe use Go & Postgres."
    assert acme.categories == ["golang"] and beta.categories == ["golang"]   # only the Go tag is kept
    assert gamma.published_at == "2026-12-07T08:00:00+00:00"
    assert delta.url == "https://remoteok.com/remote-jobs/remote-junior-go-developer-delta-1004"


def test_remoteok_words_on_title_and_description_and_region(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    filters, ok = feed_filters(db), _source("remoteok")
    acme, beta, gamma, buoyant, epsilon, delta = (prepare(i, ok) for i in parse_remoteok(REMOTEOK).items)
    assert matches(filters, acme, ok)
    assert not matches(filters, beta, ok)        # HR job with the golang tag
    assert matches(filters, buoyant, ok)         # Go only in the tag, developer title
    assert not matches(filters, epsilon, ok)     # "Go" in the description does not count
    assert matches(filters, gamma, ok)
    assert not matches(filters, delta, ok)       # junior
    assert acme.location == "Worldwide"
    assert gamma.location == f"USA · {region.MARK}"


def test_remoteboard_job_postings():
    feed = parse_jsonld(REMOTEBOARD_FULL)
    assert feed.title == "Remote Golang Jobs"
    zeta, eta = feed.items
    assert (zeta.title, zeta.company, zeta.url) == (
        "Senior Go Engineer", "Zeta", "https://remoteboard.com/job/senior-go-engineer-zeta")
    assert zeta.hiring_in == "United States, Canada" and zeta.summary == "Go, gRPC"
    assert zeta.published_at == "2026-12-07T00:00:00+00:00"
    board = _source("remoteboard")
    assert prepare(zeta, board).location.endswith(region.MARK)
    assert region.MARK not in prepare(eta, board).location


def test_remoteboard_plain_links_deduped_and_all_on_topic(tmp_path):
    items = parse_jsonld(REMOTEBOARD_LINKS).items
    assert [(i.title, i.company, i.url) for i in items] == [
        ("Associate Backend Engineer", "GitLab", "https://remoteboard.com/job/go-1"),
        ("Product Growth Engineer", "Tailscale", "https://remoteboard.com/job/staff-2"),
        ("Junior Engineer", "Bestow", "https://remoteboard.com/job/jr-3"),
        ("Senior Corporate Counsel", "Docker", "https://remoteboard.com/job/law-4"),
        ("Senior/Staff Engineer | Agent Shield", "Twilio", "https://remoteboard.com/job/tw-5")]
    filters, board = feed_filters(Database(tmp_path / "db.sqlite")), _source("remoteboard")
    # no "Go" needed; junior and non-developer jobs stay out
    assert [matches(filters, i, board) for i in items] == [True, True, False, False, True]
    assert not matches(filters, items[0], _source("helloworld"))


def test_parse_any_dispatch():
    assert parse_any(REMOTEOK).title == "Remote OK"
    assert len(parse_any(REMOTEBOARD_FULL).items) == 2
    assert parse_any(b'<?xml version="1.0"?><rss><channel><title>x</title></channel></rss>').title == "x"
    with pytest.raises(FeedError):
        parse_any(b"<!DOCTYPE html><html><body>Just a moment...</body></html>")   # e.g. a bot check page
    with pytest.raises(FeedError):
        parse_any(b"{not json")


def test_poll_reads_remoteok(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    seen = {}

    def handler(request):
        seen["accept"] = request.headers["Accept"]
        return httpx.Response(200, content=REMOTEOK, headers={"Content-Type": "application/json"})

    async def run():
        poller = FeedPoller(db, httpx.AsyncClient(transport=httpx.MockTransport(handler)))
        result = await poller.poll(_source("remoteok"))
        await poller.aclose()
        return result

    result = asyncio.run(run())
    assert result.status == "ok" and result.items == 6 and result.stored == 6
    assert [j.company for j in result.new] == ["Acme", "Gamma", "Buoyant"]
    assert "application/json" in seen["accept"]


def test_dev_role_titles():
    for title in ("Associate Backend Engineer", "Senior Golang Developer", "SRE", "Full-Stack Engineer (Go)",
                  "Product Growth Engineer", "Software Engineer, Infrastructure"):
        assert is_dev_role(title), title
    for title in ("Head of Developer GTM", "Senior Product Manager", "Senior Corporate Counsel",
                  "Developer Relations Engineer", "Solutions Engineer", "Interpreters, All Languages"):
        assert not is_dev_role(title), title
