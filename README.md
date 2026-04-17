# vpn-searcher

Desktop aggregator for **publicly available** proxy/VPN configurations. The app
collects URIs from trustworthy public sources (plain-text lists, GitHub repos,
subscription URLs), normalizes them into a common schema, tests connectivity,
stores results in a local SQLite database and lets you export entries in
formats accepted by common clients such as V2RayN.

The tool is intended for legitimate connectivity management, endpoint
monitoring and research. It does **not** ship any platform-restriction-bypass
logic, does not scrape private data, and respects source terms of use.

Current status: milestone **M1** — foundation.
Implemented so far:

- domain models (`ProxyEntry`, `Source`, `TestResult`) with pydantic v2
- URI parsers for `vmess://`, `vless://`, `ss://`
- SQLite persistence layer with deduplication (SQLAlchemy 2)
- `raw_text` source adapter (async, httpx)
- CLI entry point for end-to-end smoke testing
- full unit-test suite (parsers, storage, source adapter)

Upcoming:

- M2: async reachability/latency checker + PySide6 UI
- M3: V2RayN export + GitHub API adapter + subscription (base64) adapter
- M4: favorites, history charts, scheduled refresh, Windows installer

## Requirements

- Python **3.12+**
- Windows, macOS or Linux (only CLI for now; desktop UI in M2)

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -e ".[dev]"
```

## Running the tests

```bash
pytest
```

## CLI (M1 smoke test)

Ingest a raw-text list of URIs and store them locally:

```bash
python -m vpn_searcher ingest https://example.com/public-list.txt --name "Public List"
```

List stored entries:

```bash
python -m vpn_searcher list --limit 50
```

By default the SQLite database lives under the OS-standard user data directory
(via `platformdirs`). Pass `--db path/to/file.db` to override.

## Architecture (short)

```
core/      pydantic domain models + Protocol enum
parsers/   scheme-specific URI parsers behind a registry
sources/   async adapters that fetch raw data (raw_text today, github next)
storage/   SQLAlchemy models + repositories (Source / Entry / TestResult)
__main__   CLI composition root (M1) — PySide6 window will land in M2
tests/     mirrors src/ layout
```

All layers are wired through narrow interfaces so new parsers or sources can
be added without touching the UI or storage.

## License

MIT (see `pyproject.toml`). This project only aggregates information already
published by third parties; it does not redistribute private data.
