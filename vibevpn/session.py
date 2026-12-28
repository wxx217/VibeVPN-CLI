"""Connect session helpers for the VibeVPN CLI (with auto-reconnect)."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from .api.edge import EdgeNode
from .ot.socks5 import Socks5Server
from .ot.tunnel import OtEndpoint

log = logging.getLogger("vibevpn.session")

# If a session stayed up at least this long, treat the next retry as a fresh start.
_STABLE_SESSION_SECS = 30.0


@dataclass
class ReconnectPolicy:
    enabled: bool = True
    initial_delay: float = 1.0
    max_delay: float = 60.0
    failover: bool = False


def proxy_help_lines(listen_host: str, listen_port: int, *, windows: bool | None = None) -> list[str]:
    """User-facing SOCKS5 setup commands, matching README examples."""
    if windows is None:
        windows = os.name == "nt"
    proxy = f"{listen_host}:{listen_port}"
    if windows:
        return [
            f"Test proxy: curl.exe -I --socks5-hostname {proxy} https://www.google.com",
            f'Set proxy:  $env:ALL_PROXY="socks5h://{proxy}"',
        ]
    return [
        f"Test proxy: curl -I --socks5-hostname {proxy} https://www.google.com",
        f"Set proxy:  export ALL_PROXY=socks5h://{proxy}",
    ]


def node_to_endpoint(node: EdgeNode, *, force_disable_tls: bool = False) -> OtEndpoint:
    return OtEndpoint(
        server_host=node.host,
        server_port=node.port,
        server_domain=node.ssrot_domain or node.host,
        tunnel_path=node.ssrot_path,
        disable_tls=bool(force_disable_tls or node.disable_tls),
    )


async def run_socks_session(
    node: EdgeNode,
    *,
    listen_host: str,
    listen_port: int,
    disable_tls: bool = False,
) -> None:
    endpoint = node_to_endpoint(node, force_disable_tls=disable_tls)
    server = Socks5Server(endpoint, listen_host=listen_host, listen_port=listen_port)
    await server.start()
    log.info(
        "VibeVPN connected via %s:%s (domain=%s path=%s)",
        node.host,
        node.port,
        endpoint.server_domain,
        endpoint.tunnel_path,
    )
    for line in proxy_help_lines(listen_host, listen_port):
        print(line)
    try:
        await server.serve_forever()
    except asyncio.CancelledError:
        raise
    finally:
        await server.close()


async def run_socks_session_with_reconnect(
    nodes: Sequence[EdgeNode],
    *,
    listen_host: str,
    listen_port: int,
    disable_tls: bool = False,
    policy: ReconnectPolicy | None = None,
    start_index: int = 0,
    refresh_nodes: Callable[[], Sequence[EdgeNode]] | None = None,
) -> None:
    """Keep local SOCKS5 up; restart with exponential backoff on fatal errors.

    When ``policy.failover`` is true, rotate through ``nodes`` (and optionally
    ``refresh_nodes``) after each failure.
    """
    if not nodes:
        raise ValueError("no nodes to connect")
    policy = policy or ReconnectPolicy()
    delay = policy.initial_delay
    index = start_index % len(nodes)
    attempt = 0

    while True:
        current_nodes: Sequence[EdgeNode] = nodes
        if refresh_nodes is not None and attempt > 0:
            try:
                refreshed = refresh_nodes()
                if refreshed:
                    current_nodes = refreshed
                    index = index % len(current_nodes)
            except Exception as exc:
                log.warning("refresh nodes failed: %s; using previous list", exc)

        node = current_nodes[index % len(current_nodes)]
        attempt += 1
        started = time.monotonic()
        try:
            await run_socks_session(
                node,
                listen_host=listen_host,
                listen_port=listen_port,
                disable_tls=disable_tls,
            )
            # serve_forever returned unexpectedly
            if not policy.enabled:
                return
            log.warning(
                "VibeVPN SOCKS session ended; reconnecting in %.1fs (attempt %d)",
                delay,
                attempt,
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if not policy.enabled:
                raise
            log.warning(
                "VibeVPN connect error on %s:%s: %s; retry in %.1fs (attempt %d)",
                node.host,
                node.port,
                exc,
                delay,
                attempt,
            )

        if time.monotonic() - started >= _STABLE_SESSION_SECS:
            delay = policy.initial_delay

        if policy.failover and len(current_nodes) > 1:
            index = (index + 1) % len(current_nodes)
            next_node = current_nodes[index]
            log.info(
                "VibeVPN failover -> [%d] %s:%s",
                index,
                next_node.host,
                next_node.port,
            )

        await asyncio.sleep(delay)
        delay = min(delay * 2, policy.max_delay)


def connect_blocking(
    node: EdgeNode,
    *,
    listen: str,
    disable_tls: bool = False,
    reconnect: bool = True,
    failover: bool = False,
    nodes: Sequence[EdgeNode] | None = None,
    start_index: int = 0,
    refresh_nodes: Callable[[], Sequence[EdgeNode]] | None = None,
) -> None:
    host, port_s = listen.rsplit(":", 1)
    port = int(port_s)
    policy = ReconnectPolicy(enabled=reconnect, failover=failover)
    node_list: Sequence[EdgeNode] = nodes if nodes else [node]
    try:
        asyncio.run(
            run_socks_session_with_reconnect(
                node_list,
                listen_host=host,
                listen_port=port,
                disable_tls=disable_tls,
                policy=policy,
                start_index=start_index,
                refresh_nodes=refresh_nodes,
            )
        )
    except KeyboardInterrupt:
        log.info("VibeVPN disconnected")
