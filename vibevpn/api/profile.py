"""VibeVPN profile API (account type / display name)."""

from __future__ import annotations

from dataclasses import dataclass

from ..config import load_auth
from .account import ensure_device_registered
from .client import ApiError, WebService


@dataclass
class ProfileInfo:
    account_type: int  # 1 = Premium / VIP, otherwise Free
    name: str = ""

    @property
    def is_premium(self) -> bool:
        return self.account_type == 1

    @property
    def account_label(self) -> str:
        return "Premium" if self.is_premium else "Free"


def get_profile(query_id: str | None = None, svc: WebService | None = None) -> ProfileInfo:
    svc = svc or WebService(auth=ensure_device_registered())
    auth = load_auth()
    qid = query_id or (auth.login_user_id if auth else "")
    if not qid:
        raise ApiError("no user id for GetProfile")

    resp = svc.request("GetProfile", {"queryId": qid})
    if resp.code == 10000:
        raise ApiError("region blocked", code=10000)
    if resp.code != 0:
        raise ApiError(resp.message or "GetProfile failed", code=resp.code)
    if not isinstance(resp.result, dict):
        raise ApiError("invalid GetProfile result")

    account_type = int(resp.result.get("accountType") or 0)
    name = str(resp.result.get("name") or "")
    return ProfileInfo(account_type=account_type, name=name)
