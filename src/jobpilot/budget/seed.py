from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from .store import DEFAULT_SETTINGS, OPENING, TRANSFERS

EXPENSE = ("Продукты", "Хлеб и выпечка", "Овощи и фрукты", "Мясо и птица", "Молочные продукты и яйца",
           "Крупы и макароны", "Консервы", "Соусы", "Полуфабрикаты", "Ништяки", "Газировка и энергетики", "Соки",
           "Пиво", "Алкоголь", "Сигареты", "Кафе и рестораны", "Транспорт", "Товары для дома",
           "Жильё и коммуналка", "Съём жилья", "Связь и подписки", "Нейронки", "Здоровье", "Одежда", "Юки",
           "Развлечения", "Спорт", "Обучение", "Семья", "Подарки", TRANSFERS, "Другое")
INCOME = (OPENING, "Зарплата", "Сдача квартиры", "Фриланс", "Подарки", "Проценты", "Другое")

TX = (
    ("seed-2026-10-30-opening", "income", 181181, OPENING, "Деньги на карте до зарплаты", "2026-10-30"),
    ("seed-2026-10-30-salary", "income", 1441200, "Зарплата", "", "2026-10-30"),
    ("seed-2026-10-30-to-usd", "expense", 400000, TRANSFERS, "На долларовый счёт, сейчас там $1102", "2026-10-30"),
    ("seed-2026-10-30-mentor", "expense", 700000, "Обучение", "Оплата ментору", "2026-10-30"),
    ("seed-2026-10-30-usd-account", "expense", 15000, "Другое", "Открытие долларового счёта", "2026-10-30"),
)
ACCOUNTS = (
    ("Карта (драмы)", 507381, "AMD", "2026-10-30"),
    ("Долларовый счёт", 1102, "USD", "2026-10-30"),
    ("Рублёвый счёт", 203000, "RUB", "2026-10-30"),
)
RECURRING = (
    ("rent", "expense", 250000, "AMD", "Съём жилья", "Аренда", 20, "2026-11"),
    ("flat-income", "income", 15000, "RUB", "Сдача квартиры", "Сдача квартиры", 20, "2026-11"),
    ("salary", "income", 4000, "USD", "Зарплата", "Зарплата", 1, "2026-12"),
)


def seed(conn: sqlite3.Connection) -> None:
    """Safe to run again: anything already there, edited balances included, stays as it is."""
    now = datetime.now(timezone.utc).isoformat()
    conn.execute("BEGIN")
    try:
        for kind, names in (("expense", EXPENSE), ("income", INCOME)):
            conn.executemany("INSERT OR IGNORE INTO budget_categories (type, name, sort) VALUES (?, ?, ?)",
                             [(kind, name, sort) for sort, name in enumerate(names)])
        conn.executemany(
            "INSERT OR IGNORE INTO budget_tx (id, type, amount, category, note, date, created_at, source)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 'seed')",
            [(*tx, now) for tx in TX],
        )
        conn.executemany("INSERT OR IGNORE INTO budget_accounts (name, amount, currency, updated)"
                         " VALUES (?, ?, ?, ?)", ACCOUNTS)
        conn.executemany(
            "INSERT OR IGNORE INTO budget_recurring (id, type, amount, currency, category, note, day, start_month)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)", RECURRING,
        )
        conn.executemany("INSERT OR IGNORE INTO budget_settings (key, value) VALUES (?, ?)",
                         [(k, json.dumps(v)) for k, v in DEFAULT_SETTINGS.items()])
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
