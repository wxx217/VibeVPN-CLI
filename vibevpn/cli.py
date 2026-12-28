"""VibeVPN command-line interface."""

from __future__ import annotations

import argparse
import getpass
import logging
import sys
from typing import Sequence

from . import __version__
from .api import (
    DEFAULT_GROUP_ID,
    ApiError,
    EdgeNode,
    ensure_device_registered,
    format_bytes,
    get_edge_list,
    get_my_traffic_usage,
    get_profile,
    login_user,
    logout_user,
    register_user_account,
)
from .config import (
    load_app_config,
    load_auth,
    load_node_json,
    parse_listen,
    save_app_config,
)
from .device import config_dir, get_device_profile
from .session import connect_blocking


_BANNER = r"""
__     ___ _          __     ______  _   _      ____ _     ___
\ \   / (_) |__   ___\ \   / /  _ \| \ | |    / ___| |   |_ _|
 \ \ / /| | '_ \ / _ \\ \ / /| |_) |  \| |   | |   | |    | |
  \ V / | | |_) |  __/ \ V / |  __/| |\  |   | |___| |___ | |
   \_/  |_|_.__/ \___|  \_/  |_|   |_| \_|    \____|_____|___|
""".strip("\n")


def print_banner() -> None:
    print(_BANNER)
    print(f"VibeVPN CLI {__version__}")
    print()


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    if not verbose:
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)


def _ensure_ready() -> None:
    """Silent device registration so guest commands work without login."""
    ensure_device_registered()


def cmd_login(args: argparse.Namespace) -> int:
    username = args.username or input("VibeVPN username: ").strip()
    password = args.password or getpass.getpass("VibeVPN password: ")
    try:
        auth = login_user(username, password)
    except ApiError as exc:
        print(f"login failed: {exc}", file=sys.stderr)
        return 1
    print(f"logged in as {auth.username}")
    return 0


def cmd_logout(_args: argparse.Namespace) -> int:
    try:
        logout_user(reregister_device=True)
    except ApiError as exc:
        print(f"logout failed: {exc}", file=sys.stderr)
        return 1
    print("logged out; guest device session ready")
    return 0


def cmd_register(args: argparse.Namespace) -> int:
    """Register a user account (UpdateUserNameAndPW) on the current device."""
    username = args.username or input("New VibeVPN username: ").strip()
    password = args.password or getpass.getpass("New VibeVPN password: ")
    if args.password:
        confirm = password
    else:
        confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("passwords do not match", file=sys.stderr)
        return 2
    try:
        _ensure_ready()
        auth = register_user_account(username, password)
    except ApiError as exc:
        print(f"register failed: {exc}", file=sys.stderr)
        return 1
    print(f"registered and logged in as {auth.username}")
    return 0


def collect_account_summary(
    auth,
    *,
    include_device: bool = False,
    query_remote: bool = True,
) -> list[str]:
    """Query login state, Premium/Free type, and remaining traffic as one block."""
    lines: list[str] = []
    if include_device:
        device = get_device_profile()
        lines.append(f"device id : {device.device_id}")

    if not auth or not auth.is_user_logged_in():
        lines.append("account   : not logged in (guest device)")
    else:
        lines.append(f"account   : {auth.username}")

    if not query_remote:
        return lines

    try:
        profile = get_profile()
        lines.append(f"type      : {profile.account_label}")
        if profile.name and auth and auth.is_user_logged_in():
            lines.append(f"name      : {profile.name}")
    except ApiError as exc:
        lines.append(f"type      : (unavailable: {exc})")

    try:
        traffic = get_my_traffic_usage()
        lines.append(
            f"traffic   : {format_bytes(traffic.remain_bytes)} left "
            f"(used {format_bytes(traffic.used_bytes)} / "
            f"{format_bytes(traffic.total_bytes)}"
            + (f", {traffic.cur_month}" if traffic.cur_month else "")
            + ")"
        )
    except ApiError as exc:
        lines.append(f"traffic   : (unavailable: {exc})")
    return lines


def print_account_summary(
    auth,
    *,
    include_device: bool = False,
    query_remote: bool = True,
) -> None:
    """Print login state, Premium/Free type, and remaining traffic."""
    for line in collect_account_summary(
        auth,
        include_device=include_device,
        query_remote=query_remote,
    ):
        print(line)


def cmd_account(_args: argparse.Namespace) -> int:
    """Show current account, type, and remaining traffic."""
    try:
        auth = ensure_device_registered()
    except ApiError as exc:
        print(f"account failed: {exc}", file=sys.stderr)
        return 1
    print_account_summary(auth, include_device=True)
    return 0


def cmd_nodes(args: argparse.Namespace) -> int:
    group = args.group or DEFAULT_GROUP_ID
    try:
        _ensure_ready()
        nodes = get_edge_list(group)
    except ApiError as exc:
        print(f"nodes failed: {exc}", file=sys.stderr)
        return 1
    if not nodes:
        print("no nodes")
        return 0
    print(f"group={group}")
    for i, node in enumerate(nodes):
        tls = "plain" if node.disable_tls else "tls"
        print(f"[{i}] {node.host}:{node.port}  {tls}")
    return 0


def cmd_connect(args: argparse.Namespace) -> int:
    cfg = load_app_config()
    listen = args.listen or cfg.listen
    parse_listen(listen)

    disable_tls = bool(args.disable_tls)
    reconnect = not bool(args.no_reconnect)
    failover = bool(args.failover)
    node: EdgeNode | None = None
    nodes: list[EdgeNode] | None = None
    start_index = 0
    refresh = None

    if args.config:
        node = EdgeNode.from_json(load_node_json(args.config))
        nodes = [node]
    else:
        try:
            _ensure_ready()
        except ApiError as exc:
            print(f"connect failed: {exc}", file=sys.stderr)
            return 1
        group = args.group or cfg.last_group or DEFAULT_GROUP_ID
        try:
            nodes = get_edge_list(group)
        except ApiError as exc:
            print(f"connect failed: {exc}", file=sys.stderr)
            return 1
        if not nodes:
            print("no nodes in group", file=sys.stderr)
            return 1
        index = args.index if args.index is not None else 0
        if index < 0 or index >= len(nodes):
            print(f"index out of range 0..{len(nodes)-1}", file=sys.stderr)
            return 2
        start_index = index
        node = nodes[index]
        cfg.last_group = group
        cfg.last_node_index = index
        if args.listen:
            cfg.listen = listen
        save_app_config(cfg)

        def _refresh() -> list[EdgeNode]:
            return get_edge_list(group)

        refresh = _refresh

    assert node is not None and nodes is not None
    auth = load_auth()
    summary = collect_account_summary(
        auth,
        query_remote=bool(auth and auth.is_complete()),
    )
    summary.append(f"node      : {node.host}:{node.port}")
    summary.append(f"domain    : {node.ssrot_domain}")
    summary.append(f"path      : {node.ssrot_path}")
    summary.append(f"listen    : {listen}")
    if reconnect:
        mode = "on"
        if failover:
            mode += ", failover"
        summary.append(f"reconnect : {mode}")
    else:
        summary.append("reconnect : off")

    print_banner()
    for line in summary:
        print(line)
    print()
    if disable_tls or node.disable_tls:
        print("WARNING: OT TLS disabled — debug only", file=sys.stderr)
    connect_blocking(
        node,
        listen=listen,
        disable_tls=disable_tls,
        reconnect=reconnect,
        failover=failover,
        nodes=nodes,
        start_index=start_index,
        refresh_nodes=refresh,
    )
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    cfg = load_app_config()
    auth = load_auth()
    device = get_device_profile()
    print(f"VibeVPN CLI {__version__}")
    print(f"config dir : {config_dir()}")
    print(f"device id  : {device.device_id}")
    print(f"listen     : {cfg.listen}")
    print(f"default group: {DEFAULT_GROUP_ID}")
    if auth and auth.is_complete():
        if auth.is_user_logged_in():
            print(f"account    : {auth.username}")
        else:
            print("account    : not logged in (guest device)")
    else:
        print("account    : no local session (will auto-register on connect)")
    if cfg.last_group:
        print(f"last node  : group={cfg.last_group} index={cfg.last_node_index}")
    return 0


def cmd_version(_args: argparse.Namespace) -> int:
    print(f"vibevpn {__version__}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vibevpn",
        description="VibeVPN open-source Linux CLI client",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    p_login = sub.add_parser("login", help="login with an existing VibeVPN account")
    p_login.add_argument("--username", "-u")
    p_login.add_argument("--password", "-p")
    p_login.set_defaults(func=cmd_login)

    p_logout = sub.add_parser("logout", help="logout and return to guest device session")
    p_logout.set_defaults(func=cmd_logout)

    p_reg = sub.add_parser(
        "register",
        help="register a user account on this device (UpdateUserNameAndPW)",
    )
    p_reg.add_argument("--username", "-u")
    p_reg.add_argument("--password", "-p")
    p_reg.set_defaults(func=cmd_register)

    p_account = sub.add_parser(
        "account",
        help="show account, Premium/Free type, and remaining traffic",
    )
    p_account.set_defaults(func=cmd_account)

    p_nodes = sub.add_parser("nodes", help=f"list nodes (default group: {DEFAULT_GROUP_ID})")
    p_nodes.add_argument(
        "--group",
        "-g",
        default=DEFAULT_GROUP_ID,
        help=f"node group id (default: {DEFAULT_GROUP_ID})",
    )
    p_nodes.set_defaults(func=cmd_nodes)

    p_conn = sub.add_parser("connect", help="start local SOCKS5 + OT tunnel (TCP/UDP)")
    p_conn.add_argument(
        "--group",
        "-g",
        help=f"node group id (default: {DEFAULT_GROUP_ID})",
    )
    p_conn.add_argument("--index", "-i", type=int, default=0, help="node index (default: 0)")
    p_conn.add_argument("--listen", "-l", help="local listen host:port")
    p_conn.add_argument("--config", "-c", help="offline node JSON")
    p_conn.add_argument(
        "--disable-tls",
        action="store_true",
        help="plain OT without TLS (debug only)",
    )
    p_conn.add_argument(
        "--no-reconnect",
        action="store_true",
        help="exit on fatal error instead of auto-reconnect",
    )
    p_conn.add_argument(
        "--failover",
        action="store_true",
        help="on reconnect, rotate to the next node in the group",
    )
    p_conn.set_defaults(func=cmd_connect)

    p_status = sub.add_parser("status", help="show local client status")
    p_status.set_defaults(func=cmd_status)

    p_ver = sub.add_parser("version", help="show version")
    p_ver.set_defaults(func=cmd_version)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    _setup_logging(args.verbose)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
