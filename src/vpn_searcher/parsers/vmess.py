import base64
import binascii
import json

from ..core.models import ProxyEntry
from ..core.protocols import Protocol
from .base import ParserError


class VmessParser:
    scheme = "vmess"

    def parse(self, uri: str) -> ProxyEntry:
        if not uri.startswith("vmess://"):
            raise ParserError(f"Not a vmess URI: {uri!r}")

        payload = uri[len("vmess://") :].strip()
        try:
            padded = payload + "=" * (-len(payload) % 4)
            decoded = base64.b64decode(padded, validate=False).decode("utf-8")
            data = json.loads(decoded)
        except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError) as e:
            raise ParserError(f"Invalid vmess payload: {e}") from e

        if not isinstance(data, dict):
            raise ParserError("vmess payload is not a JSON object")

        try:
            host = str(data["add"])
            port = int(data["port"])
            uuid = str(data["id"])
        except (KeyError, TypeError, ValueError) as e:
            raise ParserError(f"vmess payload missing required field: {e}") from e

        network = str(data.get("net") or "tcp")
        tls_value = str(data.get("tls") or "").lower()
        alter_id_raw = data.get("aid", 0)
        try:
            alter_id = int(alter_id_raw) if alter_id_raw not in (None, "") else 0
        except (TypeError, ValueError):
            alter_id = 0

        return ProxyEntry(
            protocol=Protocol.VMESS,
            host=host,
            port=port,
            uuid=uuid,
            alter_id=alter_id,
            security=str(data.get("scy") or "auto"),
            network=network,
            path=str(data["path"]) if data.get("path") else None,
            host_header=str(data["host"]) if data.get("host") else None,
            sni=str(data["sni"]) if data.get("sni") else None,
            tls=tls_value == "tls",
            remark=str(data["ps"]) if data.get("ps") else None,
            raw_uri=uri,
        )
