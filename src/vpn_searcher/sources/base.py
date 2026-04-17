from typing import Protocol, runtime_checkable


class SourceFetchError(RuntimeError):
    """Raised when a source cannot be fetched."""


@runtime_checkable
class SourceAdapter(Protocol):
    type: str

    async def fetch(self, url: str) -> str: ...
