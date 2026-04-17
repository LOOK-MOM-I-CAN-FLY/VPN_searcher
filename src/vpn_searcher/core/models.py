from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field

from .protocols import Protocol


def utcnow() -> datetime:
    """Timezone-naive UTC timestamp used consistently across domain and storage."""
    return datetime.now(UTC).replace(tzinfo=None)


class ProxyEntry(BaseModel):
    """Normalized proxy configuration entry, parser-agnostic."""

    model_config = ConfigDict(frozen=False, extra="ignore")

    protocol: Protocol
    host: str
    port: int = Field(ge=1, le=65535)

    uuid: str | None = None
    password: str | None = None
    cipher: str | None = None

    tls: bool = False
    sni: str | None = None
    alpn: list[str] | None = None

    network: str | None = None
    path: str | None = None
    host_header: str | None = None

    flow: str | None = None
    security: str | None = None
    alter_id: int | None = None

    remark: str | None = None
    raw_uri: str

    source_id: int | None = None
    discovered_at: datetime = Field(default_factory=utcnow)

    def unique_key(self) -> str:
        """Stable deduplication key across sources."""
        secret = self.uuid or self.password or ""
        return f"{self.protocol.value}:{self.host}:{self.port}:{secret}"


class Source(BaseModel):
    id: int | None = None
    name: str
    type: str
    url: str
    enabled: bool = True
    last_fetched_at: datetime | None = None
    last_status: str | None = None
    entry_count: int = 0


class TestResult(BaseModel):
    __test__ = False  # prevent pytest from collecting this as a test class

    entry_key: str
    timestamp: datetime = Field(default_factory=utcnow)
    reachable: bool
    latency_ms: float | None = None
    error: str | None = None
