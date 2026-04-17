from typing import Protocol, runtime_checkable

from ..core.models import ProxyEntry


class ParserError(ValueError):
    """Raised when a URI cannot be parsed into a ProxyEntry."""


@runtime_checkable
class UriParser(Protocol):
    scheme: str

    def parse(self, uri: str) -> ProxyEntry: ...
