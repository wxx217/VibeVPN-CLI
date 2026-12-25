"""Persistent VibeVPN device identity for Linux."""

from __future__ import annotations

import json
import os
import platform
import secrets
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from .version import APP_VERSION, BUNDLE_ID


DEVICE_SUFFIX = ".lin"


@dataclass
class DeviceProfile:
    bundle_id: str
    device_id: str
    app_version: str
    os_version: str


def _config_dir() -> Path:
    override = os.environ.get("VIBEVPN_CONFIG_DIR")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg) / "vibevpn"
    return Path.home() / ".config" / "vibevpn"


def config_dir() -> Path:
    path = _config_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def device_path() -> Path:
    return config_dir() / "device.json"


def _random_device_hex() -> str:
    return secrets.token_hex(16)


def load_or_create_device_id() -> str:
    path = device_path()
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        device_id = str(data.get("device_id", "")).strip()
        if device_id:
            return device_id

    device_id = f"{_random_device_hex()}{DEVICE_SUFFIX}"
    path.write_text(
        json.dumps({"device_id": device_id, "created_at": int(time.time())}, indent=2)
        + "\n",
        encoding="utf-8",
    )
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return device_id


def get_device_profile() -> DeviceProfile:
    release = platform.release() or "unknown"
    return DeviceProfile(
        bundle_id=BUNDLE_ID,
        device_id=load_or_create_device_id(),
        app_version=APP_VERSION,
        os_version=f"Linux {release}",
    )


def gen_uuid_with_ts_md5() -> str:
    from hashlib import md5

    raw = f"{int(time.time())}-{uuid.uuid4()}"
    return md5(raw.encode("utf-8")).hexdigest()
