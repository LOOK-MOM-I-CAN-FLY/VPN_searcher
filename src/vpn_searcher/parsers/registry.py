import logging

from ..core.models import ProxyEntry
from .base import ParserError, UriParser
from .shadowsocks import ShadowsocksParser
from .vless import VlessParser
from .vmess import VmessParser

logger = logging.getLogger(__name__)


class ParserRegistry:
    """Dispatches URIs to the correct parser by scheme."""

    def __init__(self) -> None:
        self._parsers: dict[str, UriParser] = {}
        for default in (VmessParser(), VlessParser(), ShadowsocksParser()):
            self.register(default)

    def register(self, parser: UriParser) -> None:
        self._parsers[parser.scheme] = parser

    def supported_schemes(self) -> list[str]:
        return sorted(self._parsers)

    def parse(self, uri: str) -> ProxyEntry:
        scheme = uri.split("://", 1)[0].lower() if "://" in uri else ""
        parser = self._parsers.get(scheme)
        if parser is None:
            raise ParserError(f"No parser for scheme: {scheme!r}")
        return parser.parse(uri)

    def parse_many(self, text: str) -> list[ProxyEntry]:
        """Parse all URIs found in a text blob, skipping bad or non-URI lines."""
        entries: list[ProxyEntry] = []
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "://" not in line:
                continue
            try:
                entries.append(self.parse(line))
            except ParserError as e:
                logger.debug("skipping line: %s", e)
                continue
        return entries
