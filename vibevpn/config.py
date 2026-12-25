"""VibeVPN config and auth persistence."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .device import config_dir

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


DEFAULT_LISTEN = "127.0.0.1:1080"

DEFAULT_SEED_HOSTS = [
    "http://api78b877d2055.turbobyte.pro:8080/LJPushService",
]


@dataclass
class AuthInfo:
    login_user_id: str = ""
    login_token: str = ""
    login_device_seed: str = ""
    username: str = ""

    def is_complete(self) -> bool:
        return bool(
            self.login_user_id
            and self.login_token
            and self.login_device_seed
        )

    def is_user_logged_in(self) -> bool:
        """True only after LoginUser / user register — not anonymous device auth."""
        return bool(self.username and self.username.strip())


@dataclass
class AppConfig:
    listen: str = DEFAULT_LISTEN
    api_hosts: list[str] = field(default_factory=lambda: list(DEFAULT_SEED_HOSTS))
    last_group: str = ""
    last_node_index: int = 0


def config_path() -> Path:
    return config_dir() / "config.toml"


def auth_path() -> Path:
    return config_dir() / "auth.json"


def load_app_config() -> AppConfig:
    path = config_path()
    cfg = AppConfig()
    if not path.exists():
        return cfg
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    cfg.listen = str(data.get("listen", cfg.listen))
    hosts = data.get("api_hosts")
    if isinstance(hosts, list) and hosts:
        cfg.api_hosts = [str(h) for h in hosts]
    cfg.last_group = str(data.get("last_group", ""))
    cfg.last_node_index = int(data.get("last_node_index", 0) or 0)
    return cfg


def save_app_config(cfg: AppConfig) -> None:
    lines = [
        f'listen = "{cfg.listen}"',
        "",
    ]
    if cfg.api_hosts and cfg.api_hosts != DEFAULT_SEED_HOSTS:
        lines.append("api_hosts = [")
        for host in cfg.api_hosts:
            lines.append(f'  "{host}",')
        lines.append("]")
        lines.append("")
    if cfg.last_group:
        lines.append(f'last_group = "{cfg.last_group}"')
        lines.append(f"last_node_index = {cfg.last_node_index}")
        lines.append("")
    config_path().write_text("\n".join(lines), encoding="utf-8")


def load_auth() -> AuthInfo | None:
    path = auth_path()
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    auth = AuthInfo(
        login_user_id=str(data.get("login_user_id", "")),
        login_token=str(data.get("login_token", "")),
        login_device_seed=str(data.get("login_device_seed", "")),
        username=str(data.get("username", "")),
    )
    return auth if auth.is_complete() else None


def save_auth(auth: AuthInfo) -> None:
    path = auth_path()
    path.write_text(json.dumps(asdict(auth), indent=2) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def clear_auth() -> None:
    path = auth_path()
    if path.exists():
        path.unlink()


def parse_listen(listen: str) -> tuple[str, int]:
    host, _, port_s = listen.rpartition(":")
    if not host or not port_s:
        raise ValueError(f"invalid listen address: {listen!r}")
    return host, int(port_s)


def load_node_json(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    required = ("host", "port", "ssrotDomain", "ssrotPath")
    missing = [k for k in required if k not in data]
    if missing:
        raise ValueError(f"node json missing fields: {', '.join(missing)}")
    return data
