"""VibeVPN account APIs (device register / user register / login / logout)."""

from __future__ import annotations

from ..config import AuthInfo, clear_auth, load_auth, save_auth
from ..device import gen_uuid_with_ts_md5
from .client import ApiError, WebService
from .crypto import md5_hex


def ensure_device_registered(svc: WebService | None = None) -> AuthInfo:
    """Silent anonymous device registration (RegisterUser) if no auth yet.

    Invisible to end users — first run / after logout can connect without login.
    """
    existing = load_auth()
    if existing and existing.is_complete():
        if svc is not None:
            svc.set_auth(existing)
        return existing

    svc = svc or WebService()
    user_id = gen_uuid_with_ts_md5()
    password = gen_uuid_with_ts_md5()
    name = gen_uuid_with_ts_md5()
    resp = svc.request(
        "RegisterUser",
        {
            "userId": user_id,
            "password": password,
            "name": name,
            "sex": "1",
        },
    )
    if resp.code != 0:
        raise ApiError(resp.message or "RegisterUser failed", code=resp.code)
    if not isinstance(resp.result, dict):
        raise ApiError("invalid RegisterUser result")

    auth = AuthInfo(
        login_user_id=user_id,
        login_token=str(resp.result.get("loginToken", "")),
        login_device_seed=str(resp.result.get("seed", "")),
        username="",  # guest / not logged in as a user account
    )
    if not auth.is_complete():
        raise ApiError("RegisterUser missing auth fields")
    save_auth(auth)
    svc.set_auth(auth)
    return auth


def register_user_account(
    username: str,
    password: str,
    svc: WebService | None = None,
) -> AuthInfo:
    """Bind username/password to the current device via UpdateUserNameAndPW, then login."""
    if not username or not password:
        raise ApiError("username and password are required")

    svc = svc or WebService(auth=load_auth())
    ensure_device_registered(svc)

    resp = svc.request(
        "UpdateUserNameAndPW",
        {
            "name": username,
            "pw": md5_hex(password),
            "sex": "1",
        },
    )
    if resp.code != 0:
        raise ApiError(resp.message or "register failed", code=resp.code)

    return login_user(username, password, svc=svc)


def login_user(username: str, password: str, svc: WebService | None = None) -> AuthInfo:
    """Login with VibeVPN username/password and persist auth."""
    if not username or not password:
        raise ApiError("username and password are required")

    svc = svc or WebService(auth=load_auth())
    ensure_device_registered(svc)

    resp = svc.request(
        "LoginUser",
        {
            "username": username,
            "password": md5_hex(password),
        },
    )
    if resp.code != 0:
        raise ApiError(resp.message or "login failed", code=resp.code)
    if not isinstance(resp.result, dict):
        raise ApiError("invalid login result")

    auth = AuthInfo(
        login_user_id=str(resp.result.get("userId", "")),
        login_token=str(resp.result.get("loginToken", "")),
        login_device_seed=str(resp.result.get("seed", "")),
        username=username,
    )
    if not auth.is_complete():
        raise ApiError("login response missing auth fields")
    save_auth(auth)
    svc.set_auth(auth)
    return auth


def logout_user(*, reregister_device: bool = True) -> AuthInfo | None:
    """Clear local account session. Optionally silent re-register as guest device."""
    clear_auth()
    if not reregister_device:
        return None
    return ensure_device_registered()
