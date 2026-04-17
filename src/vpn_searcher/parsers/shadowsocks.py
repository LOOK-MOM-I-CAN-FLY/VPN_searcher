import base64
import binascii
from urllib.parse import unquote, urlparse

from ..core.models import ProxyEntry
from ..core.protocols import Protocol
from .base import ParserError


class ShadowsocksParser:
    """Parser for ss:// URIs.

    Supports three formats:
      1. ss://BASE64(method:password)@host:port#tag          (SIP002)
      2. ss://method:urlencoded-password@host:port#tag       (SIP002 plaintext)
      3. ss://BASE64(method:password@host:port)#tag          (legacy)
    """

    scheme = "ss"

    def parse(self, uri: str) -> ProxyEntry:
        if not uri.startswith("ss://"):
            raise ParserError(f"Not a ss URI: {uri!r}")

        body, _, frag = uri.partition("#")
        fragment = unquote(frag) if frag else None

        try:
            parsed = urlparse(body)
        except ValueError as e:
            raise ParserError(f"Invalid ss URI: {e}") from e

        if parsed.hostname and parsed.port is not None:
            method, password = self._extract_userinfo(parsed.username, parsed.password)
            return ProxyEntry(
                protocol=Protocol.SHADOWSOCKS,
                host=parsed.hostname,
                port=parsed.port,
                cipher=method,
                password=password,
                remark=fragment,
                raw_uri=uri,
            )

        return self._parse_legacy_full_base64(body, uri, fragment)

    @staticmethod
    def _extract_userinfo(username: str | None, password: str | None) -> tuple[str, str]:
        if not username:
            raise ParserError("ss URI missing userinfo")
        if password is not None:
            return username, unquote(password)
        try:
            padded = username + "=" * (-len(username) % 4)
            decoded = base64.urlsafe_b64decode(padded).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError) as e:
            raise ParserError(f"Invalid ss base64 userinfo: {e}") from e
        if ":" not in decoded:
            raise ParserError("ss userinfo missing ':' separator")
        method, pwd = decoded.split(":", 1)
        return method, pwd

    @staticmethod
    def _parse_legacy_full_base64(body: str, uri: str, fragment: str | None) -> ProxyEntry:
        payload = body[len("ss://") :]
        if not payload:
            raise ParserError("ss URI has empty payload")
        try:
            padded = payload + "=" * (-len(payload) % 4)
            decoded = base64.urlsafe_b64decode(padded).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError) as e:
            raise ParserError(f"Invalid ss base64 payload: {e}") from e
        if "@" not in decoded:
            raise ParserError("ss legacy payload missing '@'")
        userinfo_part, _, hostport = decoded.rpartition("@")
        if ":" not in userinfo_part or ":" not in hostport:
            raise ParserError("Malformed ss legacy payload")
        method, password = userinfo_part.split(":", 1)
        host, _, port_str = hostport.rpartition(":")
        try:
            port = int(port_str)
        except ValueError as e:
            raise ParserError(f"Invalid ss port: {port_str!r}") from e
        return ProxyEntry(
            protocol=Protocol.SHADOWSOCKS,
            host=host,
            port=port,
            cipher=method,
            password=password,
            remark=fragment,
            raw_uri=uri,
        )
