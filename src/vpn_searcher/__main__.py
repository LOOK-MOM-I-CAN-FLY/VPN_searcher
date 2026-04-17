"""CLI entry point for M1: ingest a raw-text URL and inspect local storage.

Until the PySide6 UI lands in M2 this CLI is the primary way to exercise the
end-to-end pipeline (fetch -> parse -> dedupe -> persist).
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from platformdirs import user_data_dir

from .core.models import Source, utcnow
from .parsers import ParserRegistry
from .sources import RawTextSource, SourceFetchError
from .storage import (
    EntryRepository,
    SourceRepository,
    create_schema,
    make_engine,
    make_session_factory,
)

logger = logging.getLogger("vpn_searcher")


def default_db_path() -> Path:
    return Path(user_data_dir("vpn-searcher", appauthor=False)) / "vpn_searcher.db"


async def ingest_url(url: str, name: str | None, db_path: Path) -> int:
    engine = make_engine(db_path)
    create_schema(engine)
    factory = make_session_factory(engine)

    adapter = RawTextSource()
    registry = ParserRegistry()

    print(f"Fetching {url} ...")
    try:
        text = await adapter.fetch(url)
    except SourceFetchError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    entries = registry.parse_many(text)
    print(f"Parsed {len(entries)} entries from {len(text.splitlines())} lines")

    with factory() as session:
        sources = SourceRepository(session)
        existing = sources.get_by_url(url)
        if existing is None:
            saved = sources.add(
                Source(name=name or url, type="raw_text", url=url, last_fetched_at=utcnow())
            )
        else:
            saved = existing

        for entry in entries:
            entry.source_id = saved.id

        entry_repo = EntryRepository(session)
        inserted, updated = entry_repo.upsert_many(entries)
        session.commit()
        print(
            f"Inserted: {inserted}, Updated: {updated}, "
            f"Total entries in DB: {entry_repo.count()}"
        )
    return 0


def list_entries(db_path: Path, limit: int) -> int:
    engine = make_engine(db_path)
    create_schema(engine)
    factory = make_session_factory(engine)

    with factory() as session:
        entries = EntryRepository(session).list_all()
    if not entries:
        print("(no entries in DB)")
        return 0

    for e in entries[:limit]:
        label = e.remark or ""
        print(f"[{e.protocol.value}] {e.host}:{e.port}  {label}")
    if len(entries) > limit:
        print(f"... ({len(entries) - limit} more)")
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="vpn-searcher")
    parser.add_argument("--db", type=Path, default=default_db_path(), help="SQLite database path")
    sub = parser.add_subparsers(dest="command")

    p_ingest = sub.add_parser("ingest", help="Fetch a raw-text URL and store parsed entries")
    p_ingest.add_argument("url", help="URL of the raw-text source")
    p_ingest.add_argument("--name", help="Friendly name for the source")

    p_list = sub.add_parser("list", help="List stored entries")
    p_list.add_argument("--limit", type=int, default=50)

    args = parser.parse_args(argv)

    if args.command == "ingest":
        return asyncio.run(ingest_url(args.url, args.name, args.db))
    if args.command == "list":
        return list_entries(args.db, args.limit)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
