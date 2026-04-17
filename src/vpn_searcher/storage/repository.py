from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.models import ProxyEntry, Source, TestResult
from .tables import EntryRow, SourceRow, TestResultRow


class SourceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, source: Source) -> Source:
        row = SourceRow(
            name=source.name,
            type=source.type,
            url=source.url,
            enabled=source.enabled,
            last_fetched_at=source.last_fetched_at,
            last_status=source.last_status,
            entry_count=source.entry_count,
        )
        self._session.add(row)
        self._session.flush()
        source.id = row.id
        return source

    def get_by_url(self, url: str) -> Source | None:
        row = self._session.scalars(select(SourceRow).where(SourceRow.url == url)).first()
        return self._to_model(row) if row else None

    def list_all(self) -> list[Source]:
        rows = self._session.scalars(select(SourceRow).order_by(SourceRow.name)).all()
        return [self._to_model(r) for r in rows]

    @staticmethod
    def _to_model(row: SourceRow) -> Source:
        return Source(
            id=row.id,
            name=row.name,
            type=row.type,
            url=row.url,
            enabled=row.enabled,
            last_fetched_at=row.last_fetched_at,
            last_status=row.last_status,
            entry_count=row.entry_count,
        )


class EntryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def upsert_many(self, entries: Iterable[ProxyEntry]) -> tuple[int, int]:
        """Insert or update entries keyed by ``ProxyEntry.unique_key()``.

        Returns (inserted, updated).
        """
        inserted = updated = 0
        for entry in entries:
            key = entry.unique_key()
            existing = self._session.scalars(
                select(EntryRow).where(EntryRow.unique_key == key)
            ).first()
            if existing is None:
                self._session.add(
                    EntryRow(
                        unique_key=key,
                        protocol=entry.protocol.value,
                        host=entry.host,
                        port=entry.port,
                        remark=entry.remark,
                        raw_uri=entry.raw_uri,
                        source_id=entry.source_id,
                        discovered_at=entry.discovered_at,
                        payload_json=entry.model_dump_json(),
                    )
                )
                inserted += 1
            else:
                existing.raw_uri = entry.raw_uri
                existing.remark = entry.remark
                existing.payload_json = entry.model_dump_json()
                if entry.source_id is not None:
                    existing.source_id = entry.source_id
                updated += 1
            self._session.flush()
        return inserted, updated

    def list_all(self) -> list[ProxyEntry]:
        rows = self._session.scalars(
            select(EntryRow).order_by(EntryRow.protocol, EntryRow.host)
        ).all()
        return [ProxyEntry.model_validate_json(r.payload_json) for r in rows]

    def count(self) -> int:
        return int(self._session.scalar(select(func.count()).select_from(EntryRow)) or 0)


class TestResultRepository:
    __test__ = False  # prevent pytest from collecting this as a test class

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, result: TestResult) -> None:
        self._session.add(
            TestResultRow(
                entry_key=result.entry_key,
                timestamp=result.timestamp,
                reachable=result.reachable,
                latency_ms=result.latency_ms,
                error=result.error,
            )
        )
        self._session.flush()

    def list_for(self, entry_key: str, limit: int = 20) -> list[TestResult]:
        rows = self._session.scalars(
            select(TestResultRow)
            .where(TestResultRow.entry_key == entry_key)
            .order_by(TestResultRow.timestamp.desc())
            .limit(limit)
        ).all()
        return [
            TestResult(
                entry_key=r.entry_key,
                timestamp=r.timestamp,
                reachable=r.reachable,
                latency_ms=r.latency_ms,
                error=r.error,
            )
            for r in rows
        ]
