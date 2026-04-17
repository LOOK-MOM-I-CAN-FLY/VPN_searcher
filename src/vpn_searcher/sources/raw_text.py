import httpx

from .base import SourceFetchError

_USER_AGENT = "vpn-searcher/0.1 (+https://github.com/)"


class RawTextSource:
    """Fetches a plain-text list of proxy URIs from an HTTP(S) URL."""

    type = "raw_text"

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        timeout: float = 15.0,
    ) -> None:
        self._client = client
        self._timeout = timeout

    async def fetch(self, url: str) -> str:
        if self._client is not None:
            return await self._fetch_with(self._client, url)
        async with httpx.AsyncClient(
            timeout=self._timeout,
            follow_redirects=True,
        ) as client:
            return await self._fetch_with(client, url)

    @staticmethod
    async def _fetch_with(client: httpx.AsyncClient, url: str) -> str:
        try:
            response = await client.get(url, headers={"User-Agent": _USER_AGENT})
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise SourceFetchError(f"Failed to fetch {url}: {e}") from e
        return response.text
