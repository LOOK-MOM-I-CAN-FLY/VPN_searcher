from urllib.parse import parse_qs, unquote, urlparse

from ..core.models import ProxyEntry
from ..core.protocols import Protocol
from .base import ParserError

_TLS_SECURITIES = {"tls", "reality", "xtls"}


class VlessParser:
    scheme = "vless"

    def parse(self, uri: str) -> ProxyEntry:
        if not uri.startswith("vless://"):
            raise ParserError(f"Not a vless URI: {uri!r}")

        try:
            parsed = urlparse(uri)
        except ValueError as e:
            raise ParserError(f"Invalid vless URI: {e}") from e

        if not parsed.username:
            raise ParserError("vless URI missing uuid")
        if not parsed.hostname:
            raise ParserError("vless URI missing host")
        if parsed.port is None:
            raise ParserError("vless URI missing port")

        query = parse_qs(parsed.query, keep_blank_values=False)

        def first(key: str) -> str | None:
            vals = query.get(key)
            return vals[0] if vals else None

        security = first("security")
        alpn_raw = first("alpn")
        alpn = [a.strip() for a in alpn_raw.split(",") if a.strip()] if alpn_raw else None

        return ProxyEntry(
            protocol=Protocol.VLESS,
            host=parsed.hostname,
            port=parsed.port,
            uuid=parsed.username,
            flow=first("flow"),
            network=first("type") or "tcp",
            security=security,
            tls=security in _TLS_SECURITIES if security else False,
            sni=first("sni"),
            host_header=first("host"),
            path=unquote(first("path")) if first("path") else None,
            alpn=alpn,
            remark=unquote(parsed.fragment) if parsed.fragment else None,
            raw_uri=uri,
        )
