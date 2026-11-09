from __future__ import annotations

import calendar
import json
import math
import sqlite3
import uuid
from datetime import date, datetime, timezone

DEFAULT_SETTINGS = {"currency": "AMD", "rates": {"RUB": 4.24, "USD": 362.83}}
TYPES = ("expense", "income")
TRANSFERS = "Переводы на свои счета"
OPENING = "Начальный остаток"
NEW_CATEGORY = "__new__"
TABLES = ("budget_tx", "budget_accounts", "budget_categories", "budget_recurring", "budget_settings")


class BudgetError(ValueError):
    pass


def settings(conn: sqlite3.Connection) -> dict:
    stored = {r["key"]: json.loads(r["value"]) for r in conn.execute("SELECT key, value FROM budget_settings")}
    return {**DEFAULT_SETTINGS, **stored}


def to_amd(amount: float, currency: str, rates: dict) -> float:
    return amount if currency == "AMD" else amount * rates[currency]


def money(value: float) -> str:
    text = f"{value:,.0f}" if float(value).is_integer() else f"{value:,.2f}"
    return text.replace(",", " ")


def _text(item: dict, key: str, default: str = "") -> str:
    value = item.get(key, default)
    if value is None:
        return default
    if not isinstance(value, str):
        raise BudgetError(f"{key}: expected a string, got {value!r}")
    return value.strip()


def _amount(value, name: str = "amount") -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise BudgetError(f"{name}: expected a positive number, got {value!r}")
    return float(value)


def _day(value) -> str:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date().isoformat()
    except (TypeError, ValueError):
        raise BudgetError(f"date: expected YYYY-MM-DD, got {value!r}") from None


def _clean_tx(item, categories: set[tuple[str, str]]) -> tuple:
    if not isinstance(item, dict):
        raise BudgetError(f"operation must be an object, got {item!r}")
    tx_id = _text(item, "id")
    if not tx_id:
        raise BudgetError(f"id is required: {item!r}")
    try:
        kind = item.get("type")
        if kind not in TYPES:
            raise BudgetError(f"type: expected expense or income, got {kind!r}")
        category = _text(item, "category")
        if (kind, category) not in categories:
            names = ", ".join(sorted(name for t, name in categories if t == kind))
            raise BudgetError(f"unknown {kind} category {category!r}; known: {names}")
        orig_amount = item.get("orig_amount")
        orig_currency = _text(item, "orig_currency").upper() or None
        if (orig_amount is None) != (orig_currency is None):
            raise BudgetError("orig_amount and orig_currency go together")
        if orig_amount is not None:
            orig_amount = _amount(orig_amount, "orig_amount")
        return (tx_id, kind, _amount(item.get("amount")), category, _text(item, "note"), _day(item.get("date")),
                _text(item, "source", "claude"), orig_amount, orig_currency)
    except BudgetError as e:
        raise BudgetError(f"{tx_id}: {e}") from None


def upsert_tx(conn: sqlite3.Connection, items) -> int:
    """All or nothing: one bad operation leaves the database untouched."""
    if not isinstance(items, list):
        raise BudgetError("expected a JSON array of operations")
    categories = {(r["type"], r["name"]) for r in conn.execute("SELECT type, name FROM budget_categories")}
    rows = [_clean_tx(item, categories) for item in items]
    now = datetime.now(timezone.utc).isoformat()
    conn.execute("BEGIN")
    try:
        conn.executemany(
            "INSERT INTO budget_tx (id, type, amount, category, note, date, source, orig_amount, orig_currency,"
            " created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT (id) DO UPDATE SET type = excluded.type, amount = excluded.amount,"
            " category = excluded.category, note = excluded.note, date = excluded.date, source = excluded.source,"
            " orig_amount = excluded.orig_amount, orig_currency = excluded.orig_currency",
            [(*row, now) for row in rows],
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return len(rows)


def save_form(conn: sqlite3.Connection, body: dict, tx_id: str | None = None) -> str:
    """One operation from the site: the amount in any known currency, optionally in a category made on the spot."""
    row = conn.execute("SELECT source FROM budget_tx WHERE id = ?", (tx_id,)).fetchone() if tx_id else None
    if tx_id and not row:
        raise LookupError(tx_id)
    kind = body.get("type")
    category = _text(body, "category")
    is_new = category == NEW_CATEGORY
    if is_new:
        category = _text(body, "new_category")[:40]
        if not category:
            raise BudgetError("Укажите название новой категории")
    rates = settings(conn)["rates"]
    currency = _text(body, "currency", "AMD").upper()
    if currency != "AMD" and currency not in rates:
        raise BudgetError(f"Неизвестная валюта {currency}")
    amount = _amount(body.get("amount"), "Сумма")
    item = {"id": tx_id or f"web-{uuid.uuid4().hex}", "type": kind, "amount": round(to_amd(amount, currency, rates)),
            "category": category, "note": _text(body, "note")[:200], "date": body.get("date"),
            "source": row["source"] if row else "site"}
    if currency != "AMD":
        item.update(orig_amount=amount, orig_currency=currency)
    known = {(r["type"], r["name"]) for r in conn.execute("SELECT type, name FROM budget_categories")}
    _clean_tx(item, known | {(kind, category)})
    if is_new and (kind, category) not in known:
        conn.execute("INSERT INTO budget_categories (type, name, sort) SELECT ?, ?, COALESCE(MAX(sort), 0) + 1"
                     " FROM budget_categories WHERE type = ?", (kind, category, kind))
    upsert_tx(conn, [item])
    return item["id"]


def delete_tx(conn: sqlite3.Connection, tx_id: str) -> None:
    if not conn.execute("DELETE FROM budget_tx WHERE id = ?", (tx_id,)).rowcount:
        raise BudgetError(f"no operation with id {tx_id!r}")


def set_account(conn: sqlite3.Connection, name: str, amount: float, currency: str | None, updated: str) -> None:
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount):
        raise BudgetError(f"amount: expected a number, got {amount!r}")
    row = conn.execute("SELECT currency FROM budget_accounts WHERE name = ?", (name,)).fetchone()
    currency = currency.upper() if currency else row["currency"] if row else None
    known = {"AMD", *settings(conn)["rates"]}
    if currency not in known:
        raise BudgetError(f"currency: expected one of {', '.join(sorted(known))}, got {currency!r}")
    conn.execute(
        "INSERT INTO budget_accounts (name, amount, currency, updated) VALUES (?, ?, ?, ?)"
        " ON CONFLICT (name) DO UPDATE SET amount = excluded.amount, currency = excluded.currency,"
        " updated = excluded.updated",
        (name, float(amount), currency, updated),
    )


def month_tx(conn: sqlite3.Connection, first: date) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM budget_tx WHERE substr(date, 1, 7) = ? ORDER BY date DESC, created_at DESC, id",
        (first.strftime("%Y-%m"),),
    ).fetchall()


def export_all(conn: sqlite3.Connection) -> dict:
    out = {t: [dict(r) for r in conn.execute(f"SELECT * FROM {t}")] for t in TABLES}
    out["budget_settings"] = settings(conn)
    return out


def _planned(conn: sqlite3.Connection, first: date, rates: dict) -> list[dict]:
    month = first.strftime("%Y-%m")
    last_day = calendar.monthrange(first.year, first.month)[1]
    rows = conn.execute(
        "SELECT * FROM budget_recurring WHERE active = 1 AND start_month <= ? ORDER BY day, id", (month,)
    )
    return [{**dict(r), "date": first.replace(day=min(r["day"], last_day)),
             "amd": to_amd(r["amount"], r["currency"], rates)} for r in rows]


def carried_over(conn: sqlite3.Connection, first: date) -> float:
    """What all earlier months left: their income minus everything spent or moved to other accounts."""
    row = conn.execute(
        "SELECT COALESCE(SUM(CASE type WHEN 'income' THEN amount ELSE -amount END), 0) FROM budget_tx WHERE date < ?",
        (first.isoformat(),),
    ).fetchone()
    return row[0]


def month_view(conn: sqlite3.Connection, first: date, today: date) -> dict:
    """What the /budget page shows. Planned items stay outside the totals and are never written as operations."""
    rates = settings(conn)["rates"]
    rows = month_tx(conn, first)
    carried = carried_over(conn, first)
    spending = [r for r in rows if r["type"] == "expense" and r["category"] != TRANSFERS]
    expense = sum(r["amount"] for r in spending)
    transfers = sum(r["amount"] for r in rows if r["type"] == "expense" and r["category"] == TRANSFERS)
    opening = sum(r["amount"] for r in rows if r["type"] == "income" and r["category"] == OPENING)
    income = sum(r["amount"] for r in rows if r["type"] == "income" and r["category"] != OPENING)

    by_category: dict[str, float] = {}
    for r in spending:
        by_category[r["category"]] = by_category.get(r["category"], 0) + r["amount"]
    top = max(by_category.values(), default=0)
    categories = [{"name": name, "amount": amount, "share": round(amount / expense * 100),
                   "width": amount / top * 100}
                  for name, amount in sorted(by_category.items(), key=lambda kv: -kv[1])]

    days: dict[str, dict] = {}
    for r in rows:
        day = days.setdefault(r["date"], {"date": date.fromisoformat(r["date"]), "spent": 0, "rows": []})
        day["rows"].append(dict(r))
        if r["type"] == "expense" and r["category"] != TRANSFERS:
            day["spent"] += r["amount"]

    accounts = [{**dict(r), "amd": to_amd(r["amount"], r["currency"], rates)}
                for r in conn.execute("SELECT * FROM budget_accounts ORDER BY rowid")]
    planned = _planned(conn, first, rates) if first >= today.replace(day=1) else []
    return {
        "expense": expense, "transfers": transfers, "income": income, "opening": opening, "carried": carried,
        "left": carried + opening + income - expense - transfers,
        "categories": categories, "days": list(days.values()),
        "accounts": accounts, "accounts_total": sum(a["amd"] for a in accounts),
        "planned": planned,
        "planned_income": sum(p["amd"] for p in planned if p["type"] == "income"),
        "planned_expense": sum(p["amd"] for p in planned if p["type"] == "expense"),
        "rates": rates, "currencies": ["AMD", *rates],
        "category_names": {t: [r["name"] for r in conn.execute(
            "SELECT name FROM budget_categories WHERE type = ? ORDER BY sort, name", (t,))] for t in TYPES},
    }
