"""VibeVPN traffic usage API."""

from __future__ import annotations

from dataclasses import dataclass

from .account import ensure_device_registered
from .client import ApiError, WebService


@dataclass
class TrafficUsage:
    total_bytes: int
    used_bytes: int
    user_id: str = ""
    cur_month: str = ""

    @property
    def remain_bytes(self) -> int:
        return max(0, self.total_bytes - self.used_bytes)


def format_bytes(n: int) -> str:
    value = float(max(0, n))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.2f} {unit}"
        value /= 1024.0
    return f"{n} B"


def get_my_traffic_usage(svc: WebService | None = None) -> TrafficUsage:
    svc = svc or WebService(auth=ensure_device_registered())
    resp = svc.request("GetMyTrafficUsage")
    if resp.code != 0:
        raise ApiError(resp.message or "GetMyTrafficUsage failed", code=resp.code)
    if not isinstance(resp.result, dict):
        raise ApiError("invalid GetMyTrafficUsage result")

    def _ll(key: str) -> int:
        raw = resp.result.get(key, 0)
        try:
            return int(raw)
        except (TypeError, ValueError):
            return 0

    return TrafficUsage(
        total_bytes=_ll("totalTrafficCurMonth"),
        used_bytes=_ll("usedTrafficCurMonth"),
        user_id=str(resp.result.get("userId") or ""),
        cur_month=str(resp.result.get("curMonth") or ""),
    )
