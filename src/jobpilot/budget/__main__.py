from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from ..config import Config
from ..core.db import Database
from . import store
from .seed import seed


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m jobpilot.budget")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="write a JSON array of operations, same id = update")
    add.add_argument("file", nargs="?", default="-", help="JSON file, stdin when omitted")
    delete = commands.add_parser("delete", help="delete one operation")
    delete.add_argument("id")
    account = commands.add_parser("set-account", help="set the balance of an account")
    account.add_argument("name")
    account.add_argument("amount", type=float)
    account.add_argument("--currency", help="required for a new account")
    listing = commands.add_parser("list", help="operations of one month")
    listing.add_argument("--month", required=True, help="YYYY-MM")
    commands.add_parser("export", help="everything as JSON")
    commands.add_parser("seed", help="initial categories, accounts and planned payments, safe to repeat")
    return parser


def _month(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m").date()
    except ValueError:
        raise store.BudgetError(f"month: expected YYYY-MM, got {value!r}") from None


def _read(path: str):
    text = sys.stdin.read() if path == "-" else Path(path).read_text()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise store.BudgetError(f"bad JSON: {e}") from None


def _run(args: argparse.Namespace, cfg: Config) -> object:
    conn = Database(cfg.db_path).conn
    if args.command == "add":
        return {"written": store.upsert_tx(conn, _read(args.file))}
    if args.command == "delete":
        store.delete_tx(conn, args.id)
        return {"deleted": args.id}
    if args.command == "set-account":
        today = datetime.now(ZoneInfo(cfg.tz)).date().isoformat()
        store.set_account(conn, args.name, args.amount, args.currency, today)
        return {"account": args.name, "amount": args.amount}
    if args.command == "list":
        return [dict(r) for r in store.month_tx(conn, _month(args.month))]
    if args.command == "export":
        return store.export_all(conn)
    seed(conn)
    return {"seeded": True}


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    cfg = Config.from_env(need_telegram=False)
    try:
        result = _run(args, cfg)
    except (store.BudgetError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
