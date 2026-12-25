"""Synchronous VibeVPN web service client (plaintext _LN APIs).

Linux client talks to ``{ApiName}_LN`` endpoints with plaintext form bodies
and plaintext JSON responses.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote, urlencode

import httpx

from ..config import AuthInfo, DEFAULT_SEED_HOSTS
from ..device import get_device_profile

API_SUFFIX = "_LN"


class ApiError(Exception):
    def __init__(self, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class ApiResponse:
    code: int
    message: str
    result: Any


def _should_filter(value: str | None) -> bool:
    return value is None or value == "" or value == "(null)"


def plaintext_api_name(api: str) -> str:
    """Ensure API name ends with ``_LN``."""
    name = (api or "").strip()
    if not name:
        raise ApiError("empty API name")
    if name.endswith(API_SUFFIX):
        return name
    return f"{name}{API_SUFFIX}"


class WebService:
    def __init__(
        self,
        auth: AuthInfo | None = None,
        hosts: list[str] | None = None,
        timeout: float = 25.0,
    ) -> None:
        self.auth = auth
        self.hosts = list(hosts or DEFAULT_SEED_HOSTS)
        self.timeout = timeout
        self._active_host: str | None = None
        self._device = get_device_profile()

    def set_auth(self, auth: AuthInfo | None) -> None:
        self.auth = auth

    def request(self, api: str, params: dict[str, str] | None = None) -> ApiResponse:
        api_ln = plaintext_api_name(api)
        body = self._build_body(params or {})
        errors: list[str] = []
        host_order = self._host_order()
        for host in host_order[:3]:
            url = f"{host.rstrip('/')}/{api_ln}"
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        url,
                        content=body,
                        headers={
                            "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                        },
                    )
                resp.raise_for_status()
                decoded = self._decode_response(resp.text)
                self._active_host = host
                return decoded
            except Exception as exc:  # noqa: BLE001 - collect and try next host
                errors.append(f"{host}: {exc}")
                continue
        raise ApiError("all VibeVPN API hosts failed: " + " | ".join(errors), code=-2)

    def _host_order(self) -> list[str]:
        hosts = list(self.hosts)
        if not hosts:
            raise ApiError("no API hosts configured")
        if self._active_host and self._active_host in hosts:
            rest = [h for h in hosts if h != self._active_host]
            random.shuffle(rest)
            return [self._active_host, *rest]
        random.shuffle(hosts)
        return hosts

    def _build_body(self, params: dict[str, str]) -> str:
        all_params: dict[str, str] = {
            "apiv": "1.0",
            "bundleId": self._device.bundle_id,
            "deviceId": self._device.device_id,
            "appVersion": self._device.app_version,
            "osVersion": self._device.os_version,
        }
        for key, value in params.items():
            if not _should_filter(value):
                all_params[key] = value

        auth = self.auth
        if auth and auth.is_complete():
            all_params["userId"] = auth.login_user_id
            all_params["token"] = auth.login_token
            all_params["seed"] = auth.login_device_seed

        return urlencode(
            {k: v for k, v in all_params.items() if not _should_filter(v)},
            quote_via=quote,
        )

    def _decode_response(self, response_text: str) -> ApiResponse:
        try:
            payload = json.loads(response_text)
        except json.JSONDecodeError as exc:
            raise ApiError(f"invalid plaintext JSON response: {exc}", code=-3) from exc

        if not isinstance(payload, dict) or "code" not in payload:
            raise ApiError("invalid API response", code=-3)

        code = int(payload.get("code", -1))
        message = str(payload.get("massege") or payload.get("message") or "")
        return ApiResponse(code=code, message=message, result=payload.get("result"))
