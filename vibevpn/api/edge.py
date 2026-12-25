"""VibeVPN edge node APIs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .account import ensure_device_registered
from .client import ApiError, WebService

# Default node pool for the Linux CLI (no group listing API).
DEFAULT_GROUP_ID = "LinFree"


@dataclass
class EdgeNode:
    host: str
    port: int
    password: str
    ssrot_domain: str
    ssrot_path: str
    disable_tls: bool = False
    remarks: str = ""

    @classmethod
    def from_api(cls, item: dict[str, Any]) -> EdgeNode:
        return cls(
            host=str(item.get("host") or ""),
            port=int(item.get("port") or 0),
            password=str(item.get("password") or ""),
            ssrot_domain=str(item.get("ssrotDomain") or ""),
            ssrot_path=str(item.get("ssrotPath") or ""),
            disable_tls=bool(int(item.get("disableTLS") or 0)),
            remarks=str(item.get("host") or ""),
        )

    @classmethod
    def from_json(cls, item: dict[str, Any]) -> EdgeNode:
        return cls(
            host=str(item["host"]),
            port=int(item["port"]),
            password=str(item.get("password") or ""),
            ssrot_domain=str(item.get("ssrotDomain") or item.get("ssrot_domain") or ""),
            ssrot_path=str(item.get("ssrotPath") or item.get("ssrot_path") or ""),
            disable_tls=bool(item.get("disableTLS") or item.get("disable_tls") or False),
            remarks=str(item.get("remarks") or item.get("host") or ""),
        )


def _require_service(svc: WebService | None) -> WebService:
    if svc is not None:
        return svc
    # First-run / after logout: silent device register so guest can connect.
    return WebService(auth=ensure_device_registered())


def get_edge_list(group_id: str | None = None, svc: WebService | None = None) -> list[EdgeNode]:
    group_id = group_id or DEFAULT_GROUP_ID
    svc = _require_service(svc)
    resp = svc.request("GetEdgeListWithGroup", {"groupId": group_id})
    if resp.code != 0:
        raise ApiError(resp.message or "GetEdgeListWithGroup failed", code=resp.code)
    if not isinstance(resp.result, list):
        raise ApiError("unexpected nodes payload")
    nodes = [EdgeNode.from_api(item) for item in resp.result if isinstance(item, dict)]
    return [n for n in nodes if n.host and n.port]
