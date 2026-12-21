import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from jobpilot.core.links import linkify
from jobpilot.db import Database
from jobpilot.hirify.client import HirifyError
from jobpilot.hirify.worker import Settings, hirify_pass

TZ = "Asia/Yerevan"
NOON = datetime(2026, 10, 23, 12, 0, tzinfo=ZoneInfo(TZ))


def card(i, title="Senior Go Developer", direct=True, applied=False, formats=("remote",)):
    return {"vacancy_id": i, "title": title, "slug": f"{i}-go", "can_apply_directly": direct, "has_applied": applied,
            "skills": ["go", "kafka"], "grades": ["senior"], "work_format": list(formats), "remote_type": "global"}


class FakeHirify:
    def __init__(self, cards, remaining=100, errors=None, relocating=()):
        self.cards, self.remaining, self.errors, self.applied = cards, remaining, errors or {}, []
        self.relocating = set(relocating)

    async def me(self):
        return {"quota": {"apply": {"remaining": self.remaining}}}

    async def search(self, filter_query, page=1, per_page=50):
        cards = self.cards if page == 1 else []
        if "any_relocation=true" in filter_query:
            cards = [c for c in cards if c["vacancy_id"] in self.relocating]
        return cards, {"last_page": 1}

    async def vacancy(self, vacancy_id):
        return {"company": f"Company {vacancy_id}"}

    async def reveal(self, vacancy_id):
        self.revealed = getattr(self, "revealed", 0) + 1
        return {"company": "Acme", "contacts": [{"type": "telegram", "value": "@hr_acme"},
                                                {"type": "email", "value": "hr@acme.io"}]}

    async def apply(self, slug, profile_id, cover_letter):
        if slug in self.errors:
            raise self.errors[slug]
        self.applied.append((slug, profile_id, cover_letter))
        return {}


def run(db, client, settings=None, now=NOON, live=True):
    async def no_sleep(_):
        pass

    settings = settings or Settings(profile_id=1, exclude=("junior",))
    return asyncio.run(hirify_pass(db, client, settings, "Hello {employer}, about {vacancy}", TZ, live=live,
                                   sleep=no_sleep, now=now))


def test_applies_to_direct_vacancies_and_lists_the_rest(tmp_path):
    db = Database(tmp_path / "t.db")
    client = FakeHirify([card(1), card(2, direct=False), card(3, "Junior Go Developer"), card(4, applied=True)])
    s = run(db, client)
    assert s.applied == 1 and [j.title for j in s.listed] == ["Senior Go Developer"] and s.skipped == 1
    assert client.applied == [("1-go", 1, "Hello Company 1, about Senior Go Developer")]
    app = db.conn.execute("SELECT * FROM applications WHERE source = 'hirify'").fetchone()
    assert app["status"] == "applied" and app["employer"] == "Company 1" and app["stage"] == "sent"
    assert app["url"] == "https://hirify.me/jobs/1-go"
    again = run(db, FakeHirify([card(1), card(2, direct=False)]))
    assert again.applied == 0 and again.listed == []  # nothing twice


def test_limits_hours_and_quota(tmp_path):
    db = Database(tmp_path / "t.db")
    s = run(db, FakeHirify([card(i) for i in range(1, 9)]), Settings(profile_id=1, per_pass=3))
    assert s.applied == 3 and len(s.listed) == 5  # the rest waits as listed vacancies
    db2 = Database(tmp_path / "t2.db")
    night = NOON.replace(hour=23)
    assert run(db2, FakeHirify([card(1)]), now=night).applied == 0
    db3 = Database(tmp_path / "t3.db")
    s = run(db3, FakeHirify([card(1)], remaining=0))
    assert s.applied == 0 and s.stopped == "hirify quota"
    db4 = Database(tmp_path / "t4.db")
    assert run(db4, FakeHirify([card(1)]), Settings(profile_id=None)).applied == 0  # no profile yet


def test_errors(tmp_path):
    db = Database(tmp_path / "t.db")
    client = FakeHirify([card(1), card(2), card(3)], errors={
        "1-go": HirifyError(409, "already", "conflict"), "2-go": HirifyError(422, "bad", "validation_failed"),
        "3-go": HirifyError(429, "slow down", "rate_limited")})
    s = run(db, client)
    statuses = dict(db.conn.execute("SELECT vacancy_id, status FROM applications WHERE source = 'hirify'").fetchall())
    assert statuses == {"1": "already", "2": "failed"} and s.failed == 1 and s.stopped == "rate_limited"


def test_contacts_of_the_rest_are_revealed(tmp_path):
    db = Database(tmp_path / "t.db")
    client = FakeHirify([card(1, direct=False), card(2, direct=False)])
    s = run(db, client, Settings(profile_id=1, reveals_per_pass=1))
    first, second = s.listed
    assert s.revealed == 1 and client.revealed == 1
    assert first.url == "https://t.me/hr_acme" and first.company == "Acme"
    assert "mailto:hr@acme.io" in first.summary and "https://hirify.me/jobs/1-go" in first.summary
    assert second.url == "https://hirify.me/jobs/2-go"  # no reveals left in this pass
    assert run(Database(tmp_path / "t2.db"), FakeHirify([card(3, direct=False)]), live=False).revealed == 0


def test_direct_vacancies_left_by_the_pass_limit_get_applied_later(tmp_path):
    db = Database(tmp_path / "t.db")
    cards = [card(1), card(2), card(3, "Junior Go Developer")]
    first = run(db, FakeHirify(cards), Settings(profile_id=1, per_pass=1, exclude=("junior",)))
    assert first.applied == 1 and [j.title for j in first.listed] == ["Senior Go Developer"]
    second = run(db, FakeHirify(cards), Settings(profile_id=1, per_pass=1, exclude=("junior",)))
    assert second.applied == 1 and second.listed == []
    apps = [r[0] for r in db.conn.execute("SELECT vacancy_id FROM applications WHERE source = 'hirify' ORDER BY 1")]
    assert apps == ["1", "2"]
    assert db.conn.execute("SELECT COUNT(*) FROM feed_jobs WHERE source = 'hirify' AND matched = 1").fetchone()[0] == 0
    assert run(db, FakeHirify(cards), Settings(profile_id=1, exclude=("junior",))).applied == 0  # junior stays out


def test_a_listed_vacancy_applied_to_by_hand_is_left_alone(tmp_path):
    db = Database(tmp_path / "t.db")
    run(db, FakeHirify([card(1)]), Settings(profile_id=1, per_pass=0))
    job_id = db.conn.execute("SELECT id FROM feed_jobs WHERE source = 'hirify'").fetchone()[0]
    db.add_manual_application("feed", "hirify", str(job_id), "Senior Go Developer", "", "u")
    assert run(db, FakeHirify([card(1)])).applied == 0


class PagedHirify(FakeHirify):
    def __init__(self, pages, **kw):
        super().__init__([], **kw)
        self.pages = pages

    async def search(self, filter_query, page=1, per_page=50):
        if "any_relocation=true" in filter_query:
            return [], {"last_page": 1}
        return self.pages[page - 1], {"last_page": len(self.pages)}


def test_vacancies_beyond_the_news_pages_are_listed_quietly(tmp_path):
    db = Database(tmp_path / "t.db")
    client = PagedHirify([[card(1, "Go 1", direct=False)], [card(2, "Go 2", direct=False)],
                          [card(3), card(4, "Go 4", direct=False)]])
    s = run(db, client, Settings(profile_id=1, news_pages=2))
    assert [j.title for j in s.listed] == ["Go 1", "Go 2"] and [j.title for j in s.archived] == ["Go 4"]
    assert s.applied == 1 and client.applied[0][0] == "3-go"  # direct vacancies deep in the list still get applied to


def test_links_in_a_summary_become_clickable():
    text = "Откликнуться: https://t.me/hr_anna, mailto:hr@acme.io\nGo <b>, Hirify: https://hirify.me/v/go-dev."
    out = linkify(text)
    assert '<a href="https://t.me/hr_anna" target="_blank" rel="noopener">https://t.me/hr_anna</a>, ' in out
    assert '<a href="mailto:hr@acme.io" target="_blank" rel="noopener">hr@acme.io</a>' in out
    assert "Go &lt;b&gt;" in out and out.endswith('">https://hirify.me/v/go-dev</a>.')
    assert linkify("https://x.io/a?b=1&c=2", new_tab=False) == '<a href="https://x.io/a?b=1&amp;c=2">https://x.io/a?b=1&amp;c=2</a>'


def test_office_and_hybrid_vacancies_need_relocation(tmp_path):
    db = Database(tmp_path / "t.db")
    cards = [card(1, "Go Onsite", formats=("onsite",)), card(2, "Go Hybrid", direct=False, formats=("hybrid",)),
             card(3, "Go Relocation", direct=False, formats=("onsite",)),
             card(4, "Go Mixed", direct=False, formats=("remote", "onsite")),
             card(5, "Go Unknown", direct=False, formats=())]
    client = FakeHirify(cards, relocating=[3])
    s = run(db, client, Settings(profile_id=1, reveals_per_pass=0))
    assert s.applied == 0 and client.applied == []  # no application to an office job either
    assert sorted(j.title for j in s.listed) == ["Go Mixed", "Go Relocation", "Go Unknown"] and s.skipped == 2
    again = run(db, FakeHirify(cards, relocating=[3]), Settings(profile_id=1, reveals_per_pass=0))
    assert again.listed == [] and again.skipped == 0  # skipped once, remembered
    off = run(Database(tmp_path / "t2.db"), FakeHirify(cards), Settings(profile_id=1, reveals_per_pass=0,
                                                                         remote_only=False))
    assert off.applied == 1 and len(off.listed) == 4
