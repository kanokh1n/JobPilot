import asyncio
import io
import json
import sqlite3
from datetime import date

import pytest
from aiohttp.test_utils import TestClient, TestServer

from jobpilot.budget import store
from jobpilot.budget.__main__ import main
from jobpilot.budget.seed import seed
from jobpilot.core.schema import VERSION
from jobpilot.db import Database
from jobpilot.web.app import Site, build_app

PASSWORD = "correct horse"
OCT = date(2026, 10, 1)
TODAY = date(2026, 10, 30)


def _tx(**over):
    return {"id": "r1", "type": "expense", "amount": 3200, "category": "Продукты", "note": "SAS",
            "date": "2026-10-29", **over}


@pytest.fixture
def conn(tmp_path):
    db = Database(tmp_path / "t.db")
    seed(db.conn)
    return db.conn


@pytest.fixture
def cli(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("TZ", "Asia/Yerevan")

    def run(*argv, stdin=""):
        monkeypatch.setattr("sys.stdin", io.StringIO(stdin))
        code = main(list(argv))
        out = capsys.readouterr()
        return code, json.loads(out.out) if out.out else None, out.err

    assert run("seed")[0] == 0
    return run


def test_migration_adds_the_tables_to_an_older_file(tmp_path):
    path = tmp_path / "old.sqlite3"
    db = Database(path)
    for table in store.TABLES:
        db.conn.execute(f"DROP TABLE {table}")
    db.conn.execute(f"PRAGMA user_version = {VERSION - 1}")
    db.conn.close()
    conn = Database(path).conn
    assert conn.execute("PRAGMA user_version").fetchone()[0] == VERSION
    assert conn.execute("SELECT COUNT(*) FROM budget_tx").fetchone()[0] == 0


def test_seed_is_complete_and_keeps_later_edits(conn):
    assert conn.execute("SELECT COUNT(*) FROM budget_categories WHERE type = 'expense'").fetchone()[0] == 32
    assert conn.execute("SELECT COUNT(*) FROM budget_categories WHERE type = 'income'").fetchone()[0] == 7
    store.set_account(conn, "Карта (драмы)", 1000, None, "2026-10-31")
    seed(conn)
    row = conn.execute("SELECT * FROM budget_accounts WHERE name = 'Карта (драмы)'").fetchone()
    assert row["amount"] == 1000 and row["currency"] == "AMD"
    assert conn.execute("SELECT COUNT(*) FROM budget_tx").fetchone()[0] == 5
    assert conn.execute("SELECT COUNT(*) FROM budget_recurring").fetchone()[0] == 3


def test_same_id_updates_and_keeps_created_at(conn):
    store.upsert_tx(conn, [_tx()])
    created = conn.execute("SELECT created_at FROM budget_tx WHERE id = 'r1'").fetchone()[0]
    store.upsert_tx(conn, [_tx(amount=4000, orig_amount=11, orig_currency="usd")])
    row = conn.execute("SELECT * FROM budget_tx WHERE id = 'r1'").fetchone()
    assert (row["amount"], row["orig_currency"], row["created_at"]) == (4000, "USD", created)
    assert conn.execute("SELECT COUNT(*) FROM budget_tx WHERE id = 'r1'").fetchone()[0] == 1


@pytest.mark.parametrize("bad, message", [
    ({"category": "Нет такой"}, "unknown expense category"),
    ({"type": "income"}, "unknown income category"),
    ({"type": "transfer"}, "type"),
    ({"amount": 0}, "amount"),
    ({"amount": -5}, "amount"),
    ({"amount": True}, "amount"),
    ({"amount": "100"}, "amount"),
    ({"amount": float("nan")}, "amount"),
    ({"date": "30.10.2026"}, "date"),
    ({"date": "2026-02-30"}, "date"),
    ({"id": ""}, "id is required"),
    ({"orig_amount": 5}, "go together"),
])
def test_a_bad_operation_writes_nothing(conn, bad, message):
    with pytest.raises(store.BudgetError, match=message):
        store.upsert_tx(conn, [_tx(id="good"), _tx(**{"id": "bad", **bad})])
    assert conn.execute("SELECT COUNT(*) FROM budget_tx WHERE id IN ('good', 'bad')").fetchone()[0] == 0


def test_october_left_matches_the_card(conn):
    v = store.month_view(conn, OCT, TODAY)
    assert (v["income"], v["opening"], v["expense"], v["transfers"], v["left"]) == \
        (1441200, 181181, 715000, 400000, 507381)
    assert "Переводы на свои счета" not in [c["name"] for c in v["categories"]]
    assert v["days"][0]["spent"] == 715000


def test_month_totals_keep_the_plan_apart(conn):
    store.upsert_tx(conn, [
        _tx(),
        _tx(id="pay", type="income", amount=100000, category="Зарплата", date="2026-10-01"),
        _tx(id="next", date="2026-11-02"),
    ])
    v = store.month_view(conn, OCT, TODAY)
    assert (v["expense"], v["income"], v["left"]) == (718200, 1541200, 604181)
    assert [c["name"] for c in v["categories"]] == ["Обучение", "Другое", "Продукты"]
    assert v["categories"][0]["share"] == 97
    assert [d["date"].day for d in v["days"]] == [30, 29, 1]
    assert v["planned"] == []
    assert round(v["accounts_total"]) == round(507381 + 1102 * 362.83 + 203000 * 4.24)

    nov = store.month_view(conn, date(2026, 11, 1), TODAY)
    assert nov["expense"] == 3200 and nov["income"] == 0
    assert [(p["id"], p["date"].day) for p in nov["planned"]] == [("flat-income", 20), ("rent", 20)]
    assert nov["planned_income"] == pytest.approx(15000 * 4.24)
    dec = store.month_view(conn, date(2026, 12, 1), TODAY)
    assert dec["planned_income"] == pytest.approx(4000 * 362.83 + 15000 * 4.24)
    assert nov["planned_expense"] == 250000
    assert conn.execute("SELECT COUNT(*) FROM budget_tx WHERE date LIKE '2026-11-20%'").fetchone()[0] == 0


def test_planned_day_fits_a_short_month(conn):
    conn.execute("UPDATE budget_recurring SET day = 31 WHERE id = 'rent'")
    feb = store.month_view(conn, date(2027, 2, 1), TODAY)
    assert next(p for p in feb["planned"] if p["id"] == "rent")["date"] == date(2027, 2, 28)


def test_past_month_shows_no_plan(conn):
    assert store.month_view(conn, date(2026, 11, 1), date(2026, 12, 5))["planned"] == []


def test_cli_add_list_delete(cli):
    code, out, _ = cli("add", stdin=json.dumps([_tx()]))
    assert code == 0 and out == {"written": 1}
    _, rows, _ = cli("list", "--month", "2026-10")
    assert "r1" in [r["id"] for r in rows]
    assert cli("delete", "r1")[0] == 0
    code, _, err = cli("delete", "r1")
    assert code == 1 and "no operation" in err


def test_cli_reads_a_file(cli, tmp_path):
    path = tmp_path / "ops.json"
    path.write_text(json.dumps([_tx()]))
    assert cli("add", str(path))[1] == {"written": 1}


def test_cli_reports_bad_input(cli):
    code, out, err = cli("add", stdin="{oops")
    assert code == 1 and out is None and "bad JSON" in err
    code, _, err = cli("add", stdin='{"id": "r1"}')
    assert code == 1 and "array" in err
    code, _, err = cli("list", "--month", "октябрь")
    assert code == 1 and "YYYY-MM" in err


def test_cli_accounts_and_export(cli):
    assert cli("set-account", "Карта (драмы)", "400000")[0] == 0
    code, _, err = cli("set-account", "Новый", "5")
    assert code == 1 and "currency" in err
    assert cli("set-account", "Новый", "5", "--currency", "usd")[0] == 0
    _, out, _ = cli("export")
    balances = {a["name"]: (a["amount"], a["currency"]) for a in out["budget_accounts"]}
    assert balances["Карта (драмы)"] == (400000, "AMD") and balances["Новый"] == (5, "USD")
    assert out["budget_settings"]["rates"]["USD"] == 362.83


def _page(tmp_path, scenario):
    db = Database(tmp_path / "t.db")
    seed(db.conn)
    site = Site(db=db, password=PASSWORD, secret=b"s" * 32, tz="Asia/Yerevan", accounts_path=tmp_path / "none.toml")

    async def main_():
        async with TestClient(TestServer(build_app(site))) as client:
            await scenario(client, db)

    asyncio.run(main_())


def test_page_needs_the_password(tmp_path):
    async def scenario(client, db):
        r = await client.get("/budget", allow_redirects=False)
        assert r.status == 302 and r.headers["Location"].startswith("/login")

    _page(tmp_path, scenario)


def test_page_shows_the_month(tmp_path):
    async def scenario(client, db):
        store.upsert_tx(db.conn, [_tx(note="<b>SAS</b>", orig_amount=9, orig_currency="USD")])
        await client.post("/login", data={"password": PASSWORD, "next": "/"})
        text = await (await client.get("/budget?month=2026-10")).text()
        for part in ("октябрь 2026", "Оплата ментору", "на свои счета", "718 200", "Карта (драмы)", "&lt;b&gt;SAS", "9 USD"):
            assert part in text
        assert "По плану" not in text
        text = await (await client.get("/budget?month=2099-01")).text()
        assert "По плану" in text and "Аренда" in text and "операций нет" in text
        assert "Бюджет" in await (await client.get("/")).text()

    _page(tmp_path, scenario)


def test_money():
    assert store.money(1234567) == "1 234 567"
    assert store.money(1102.5) == "1 102.50"


def test_budget_tx_refuses_a_wrong_type_at_the_database_too(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO budget_tx (id, type, amount, category, date, created_at)"
                     " VALUES ('x', 'nope', 1, 'c', '2026-10-30', 'now')")


def _form(**over):
    return {"type": "expense", "amount": 1500, "currency": "AMD", "category": "Продукты", "note": "вода",
            "date": "2026-10-30", **over}


def test_form_converts_a_foreign_amount(conn):
    tx_id = store.save_form(conn, _form(amount=10, currency="usd"))
    row = conn.execute("SELECT * FROM budget_tx WHERE id = ?", (tx_id,)).fetchone()
    assert (row["amount"], row["orig_amount"], row["orig_currency"], row["source"]) == (3628, 10, "USD", "site")


def test_form_edit_keeps_id_and_source_and_clears_the_foreign_amount(conn):
    store.upsert_tx(conn, [_tx(source="claude", orig_amount=9, orig_currency="USD")])
    assert store.save_form(conn, _form(amount=2000), "r1") == "r1"
    row = conn.execute("SELECT * FROM budget_tx WHERE id = 'r1'").fetchone()
    assert (row["amount"], row["source"], row["orig_currency"]) == (2000, "claude", None)
    with pytest.raises(LookupError):
        store.save_form(conn, _form(), "missing")


def test_form_makes_a_new_category_only_when_the_rest_is_valid(conn):
    with pytest.raises(store.BudgetError):
        store.save_form(conn, _form(category="__new__", new_category="Кот", amount=0))
    assert "Кот" not in store.month_view(conn, OCT, TODAY)["category_names"]["expense"]
    with pytest.raises(store.BudgetError):
        store.save_form(conn, _form(category="__new__", new_category=" "))
    store.save_form(conn, _form(category="__new__", new_category="Кот"))
    names = store.month_view(conn, OCT, TODAY)["category_names"]
    assert "Кот" in names["expense"] and "Кот" not in names["income"]
    store.save_form(conn, _form(category="__new__", new_category="Кот"))
    assert conn.execute("SELECT COUNT(*) FROM budget_categories WHERE name = 'Кот'").fetchone()[0] == 1


def test_form_refuses_an_unknown_currency(conn):
    with pytest.raises(store.BudgetError, match="валюта"):
        store.save_form(conn, _form(currency="EUR"))


def test_site_adds_edits_and_deletes(tmp_path):
    async def scenario(client, db):
        assert (await client.post("/api/budget/tx", json=_form())).status == 401
        await client.post("/login", data={"password": PASSWORD, "next": "/"})
        r = await client.post("/api/budget/tx", data="x", headers={"Content-Type": "text/plain"})
        assert r.status == 415 or r.status == 400
        tx_id = (await (await client.post("/api/budget/tx", json=_form())).json())["id"]
        r = await client.post(f"/api/budget/tx/{tx_id}", json=_form(amount=2500, note="сок"))
        assert r.status == 200
        row = db.conn.execute("SELECT * FROM budget_tx WHERE id = ?", (tx_id,)).fetchone()
        assert (row["amount"], row["note"]) == (2500, "сок")
        assert (await client.post("/api/budget/tx/nope", json=_form())).status == 404
        r = await client.post("/api/budget/tx", json=_form(category="Нет"))
        assert r.status == 400
        assert (await client.post(f"/api/budget/tx/{tx_id}/delete", json={})).status == 200
        assert (await client.post(f"/api/budget/tx/{tx_id}/delete", json={})).status == 404
        assert db.conn.execute("SELECT 1 FROM budget_tx WHERE id = ?", (tx_id,)).fetchone() is None

    _page(tmp_path, scenario)


def test_site_sets_a_balance(tmp_path):
    async def scenario(client, db):
        await client.post("/login", data={"password": PASSWORD, "next": "/"})
        r = await client.post("/api/budget/account", json={"name": "Рублёвый счёт", "amount": 100})
        assert r.status == 200
        row = db.conn.execute("SELECT * FROM budget_accounts WHERE name = 'Рублёвый счёт'").fetchone()
        assert (row["amount"], row["currency"]) == (100, "RUB")
        assert (await client.post("/api/budget/account", json={"name": "Нет", "amount": 1})).status == 404
        r = await client.post("/api/budget/account", json={"name": "Рублёвый счёт", "amount": "x"})
        assert r.status == 400

    _page(tmp_path, scenario)


def test_november_starts_with_what_october_left(conn):
    assert store.carried_over(conn, OCT) == 0
    nov = store.month_view(conn, date(2026, 11, 1), TODAY)
    assert (nov["carried"], nov["income"], nov["left"]) == (507381, 0, 507381)
    store.upsert_tx(conn, [_tx(id="n1", date="2026-11-02", amount=1000)])
    assert store.month_view(conn, date(2026, 11, 1), TODAY)["left"] == 506381
    assert store.month_view(conn, date(2026, 12, 1), TODAY)["carried"] == 506381
    assert store.month_view(conn, OCT, TODAY)["left"] == 507381


def test_page_shows_the_carried_over_sum(tmp_path):
    async def scenario(client, db):
        await client.post("/login", data={"password": PASSWORD, "next": "/"})
        text = await (await client.get("/budget?month=2026-11")).text()
        assert "с прошлого месяца" in text and "507\u00a0381" in text
        assert "с прошлого месяца" not in await (await client.get("/budget?month=2026-10")).text()

    _page(tmp_path, scenario)
