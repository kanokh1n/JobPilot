"""GolangProjects and We Work Remotely: shapes as seen on the live feeds on 08.12.2026."""
import asyncio

import httpx

from jobpilot.db import Database
from jobpilot.feeds import region, sources
from jobpilot.feeds.parse import parse
from jobpilot.feeds.poll import FeedPoller, feed_filters, matches, prepare

GOLANGPROJECTS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>Golangprojects.com</title>
<link>https://www.golangprojects.com</link>
<description>#golang #jobs only.</description>
<atom:link href="https://www.golangprojects.com/rss.xml" rel="self" type="application/rss+xml"/>
<item><title>Senior Software Engineer \xe2\x80\x94 Kubernetes Control Plane (Go / Golang) @ Buoyant</title>
<link>https://www.golangprojects.com/golang-go-job-1-buoyant.html</link>
<guid>https://www.golangprojects.com/golang-go-job-1-buoyant.html</guid>
<description>San Francisco, United States - Remote for the United States, Canada, or South America only. 7+ years...</description></item>
<item><title>Senior Software Engineer @ Sotheby's</title>
<link>https://www.golangprojects.com/golang-go-job-2-sothebys.html</link>
<guid>https://www.golangprojects.com/golang-go-job-2-sothebys.html</guid>
<description>Remote. Sotheby's was founded in 1744 and runs auctions...</description></item>
<item><title>Senior Backend Engineer @ Rain</title>
<link>https://www.golangprojects.com/golang-go-job-3-rain-remote-europe.html</link>
<guid>https://www.golangprojects.com/golang-go-job-3-rain-remote-europe.html</guid>
<description>Remote, Europe - Rain is an AI financial health platform serving about 3.5 million employees...</description></item>
</channel></rss>"""

WWR = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel><title>We Work Remotely: Back-End</title>
<item><title>Sezzle: Senior Software Engineer (Brazil)</title>
<region>Anywhere in the World</region><country>\U0001F1E7\U0001F1F7 Brazil</country><state></state><skills></skills>
<category>Back-End Programming</category><type>Full-Time</type>
<description>&lt;p&gt;We build in &lt;strong&gt;Go&lt;/strong&gt; and React.&lt;/p&gt;</description>
<pubDate>Mon, 07 Dec 2026 18:34:27 +0000</pubDate>
<guid>https://weworkremotely.com/remote-jobs/sezzle-senior-software-engineer-brazil</guid>
<link>https://weworkremotely.com/remote-jobs/sezzle-senior-software-engineer-brazil</link></item>
<item><title>GitLab: Engineering Manager, SSCS: Supply Chain</title>
<region>Anywhere in the World</region>
<country>\U0001F1EE\U0001F1F3 India, \U0001F1E8\U0001F1E6 Canada, \U0001F1EC\U0001F1E7 United Kingdom</country>
<category>Back-End Programming</category>
<description>Golang services at scale.</description>
<guid>https://weworkremotely.com/remote-jobs/gitlab-em</guid>
<link>https://weworkremotely.com/remote-jobs/gitlab-em</link></item>
<item><title>Acme: Backend Engineer</title>
<region>Anywhere in the World</region><country></country><skills>Go, PostgreSQL</skills>
<category>Back-End Programming</category><description>Ready to go to market fast.</description>
<guid>https://weworkremotely.com/remote-jobs/acme-backend</guid>
<link>https://weworkremotely.com/remote-jobs/acme-backend</link></item>
<item><title>Pinterest: Senior Backend Engineer</title>
<region>Anywhere in the World</region><country></country>
<category>Back-End Programming</category><description>Python and Java. Let's go!</description>
<guid>https://weworkremotely.com/remote-jobs/pinterest</guid>
<link>https://weworkremotely.com/remote-jobs/pinterest</link></item>
<item><title>Bolt: Junior Backend Engineer</title>
<region>Anywhere in the World</region><country>\U0001F1E6\U0001F1F2 Armenia, \U0001F1EA\U0001F1EA Estonia</country>
<category>Back-End Programming</category><description>Go and Kafka.</description>
<guid>https://weworkremotely.com/remote-jobs/bolt</guid>
<link>https://weworkremotely.com/remote-jobs/bolt</link></item>
</channel></rss>""".encode()


def _source(key):
    return next(s for s in sources.BUILTIN if s.key == key)


def test_builtin_remote_sources():
    gp, wwr = _source("golangprojects"), _source("wwr-backend")
    assert gp.enabled and gp.remote and not gp.match_summary and gp.country == "WW"
    assert wwr.enabled and wwr.remote and wwr.match_summary
    assert sources.country_name("WW") == "Удалёнка"
    # The Serbian feeds keep matching on the title only.
    assert not any(s.match_summary or s.remote for s in sources.BUILTIN if s.country == "RS")


def test_region_rules():
    assert region.fits_armenia("Anywhere in the World") is True
    assert region.fits_armenia("\U0001F1E7\U0001F1F7 Brazil") is False
    assert region.fits_armenia("Armenia, Estonia") is True
    assert region.fits_armenia("Remote, Europe") is True
    assert region.fits_armenia("Remote") is None and region.fits_armenia("") is None
    assert region.clean_place("\U0001F1E7\U0001F1F7 Brazil, \U0001F1E8\U0001F1E6 Canada") == "Brazil, Canada"
    assert region.region_note("USA Only") == region.MARK
    # A guessed place is marked only when it clearly names a foreign country.
    assert region.guessed_fits("Sotheby's was founded in 1744") is None
    assert region.guessed_fits("San Francisco, United States") is False


def test_golangprojects_parsed_and_marked():
    gp = _source("golangprojects")
    buoyant, sothebys, rain = (prepare(i, gp) for i in parse(GOLANGPROJECTS).items)
    assert (buoyant.title, buoyant.company) == (
        "Senior Software Engineer — Kubernetes Control Plane (Go / Golang)", "Buoyant")
    assert buoyant.published_at is None
    assert buoyant.location == f"San Francisco, United States · {region.MARK}"
    assert (sothebys.company, sothebys.location) == ("Sotheby's", "Remote")
    assert (rain.company, rain.location) == ("Rain", "Remote, Europe")


def test_wwr_parsed_and_marked():
    wwr = _source("wwr-backend")
    items = [prepare(i, wwr) for i in parse(WWR).items]
    sezzle, gitlab, acme, pinterest, bolt = items
    assert (sezzle.company, sezzle.title) == ("Sezzle", "Senior Software Engineer (Brazil)")
    assert (gitlab.company, gitlab.title) == ("GitLab", "Engineering Manager, SSCS: Supply Chain")
    assert sezzle.location == f"Brazil · {region.MARK}"
    assert gitlab.location == f"India, Canada, United Kingdom · {region.MARK}"
    assert acme.location == "Anywhere in the World"
    assert bolt.location == "Armenia, Estonia"
    assert acme.categories == ["Back-End Programming", "Go", "PostgreSQL"]
    assert sezzle.published_at == "2026-12-07T18:34:27+00:00"


def test_words_in_description_only_for_flagged_feeds(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    filters = feed_filters(db)          # default: go, golang, go lang; junior excluded
    wwr, serbian = _source("wwr-backend"), _source("helloworld")
    sezzle, gitlab, acme, pinterest, bolt = parse(WWR).items
    assert matches(filters, sezzle, wwr)          # "Go" in the description
    assert matches(filters, gitlab, wwr)          # "Golang" in the description
    assert matches(filters, acme, wwr)            # "Go" in skills
    assert not matches(filters, pinterest, wwr)   # "go" the verb
    assert not matches(filters, bolt, wwr)        # junior in the title
    assert not matches(filters, sezzle, serbian)  # title-only feeds unchanged
    assert not matches(filters, sezzle)


def test_poll_stores_marked_jobs(tmp_path):
    db = Database(tmp_path / "db.sqlite")

    def handler(request):
        return httpx.Response(200, content=WWR)

    async def run():
        poller = FeedPoller(db, httpx.AsyncClient(transport=httpx.MockTransport(handler)))
        result = await poller.poll(_source("wwr-backend"))
        await poller.aclose()
        return result

    result = asyncio.run(run())
    assert result.status == "ok" and result.stored == 5
    assert [j.company for j in result.new] == ["Sezzle", "GitLab", "Acme"]
    rows = db.conn.execute("SELECT company, location, matched, country FROM feed_jobs ORDER BY id").fetchall()
    assert rows[0]["location"].endswith(region.MARK) and rows[0]["country"] == "WW"
    assert rows[3]["matched"] == 0
