"""VibeVPN OT UDP relay (overtls-compatible).

Wire format on the shared UDP WebSocket (method=none):

    dst_addr_bin + src_addr_bin + payload

Handshake uses header ``UDP-Tunnel: true`` (no per-packet Target-Address).
SOCKS5 UDP ASSOCIATE binds a local UDP socket; datagrams are RFC1928-framed.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import time
from typing import Optional

from .address import SocksAddress
from .tunnel import OtEndpoint, open_ot_stream
from .ws import WsClient

log = logging.getLogger("vibevpn.udp")

MAX_UDP_PACKET = 65535
UDP_WS_MAX_LIFETIME_SECS = 3600


def build_udp_packet(dst: SocksAddress, src: SocksAddress, payload: bytes) -> bytes:
    return dst.to_binary() + src.to_binary() + payload


def decode_udp_packet(data: bytes) -> tuple[SocksAddress, SocksAddress, bytes]:
    dst, off = SocksAddress.parse_socks_request_addr(data, 0)
    src, off2 = SocksAddress.parse_socks_request_addr(data, off)
    return dst, src, data[off2:]


def parse_socks5_udp_datagram(data: bytes) -> tuple[int, SocksAddress, bytes]:
    """Return (frag, dest, payload). Frag != 0 is unsupported."""
    if len(data) < 4:
        raise ValueError("short socks5 udp datagram")
    if data[0] != 0 or data[1] != 0:
        raise ValueError("socks5 udp rsv must be zero")
    frag = data[2]
    dest, off = SocksAddress.parse_socks_request_addr(data, 3)
    return frag, dest, data[off:]


def build_socks5_udp_datagram(dest: SocksAddress, payload: bytes, frag: int = 0) -> bytes:
    return b"\x00\x00" + bytes([frag & 0xFF]) + dest.to_binary() + payload


class OtUdpRelay:
    """One shared OT WebSocket tunnel multiplexing all SOCKS5 UDP traffic."""

    def __init__(self, endpoint: OtEndpoint) -> None:
        self.endpoint = endpoint
        self._ws: Optional[WsClient] = None
        self._lock = asyncio.Lock()
        self._recv_task: Optional[asyncio.Task] = None
        self._started_at = 0.0
        self._clients: dict[str, asyncio.Queue[tuple[SocksAddress, bytes]]] = {}
        self._closed = False

    @staticmethod
    def _client_key(host: str, port: int) -> str:
        return f"{host}:{port}"

    def _ws_is_healthy(self) -> bool:
        if self._ws is None or self._closed:
            return False
        if self._recv_task is None or self._recv_task.done():
            return False
        if time.monotonic() - self._started_at > UDP_WS_MAX_LIFETIME_SECS:
            return False
        return True

    async def ensure_started(self) -> None:
        async with self._lock:
            if self._ws_is_healthy():
                return
            if self._ws is not None:
                reason = "recv loop died" if (self._recv_task is None or self._recv_task.done()) else "max lifetime"
                log.info("VibeVPN UDP WS reconnecting (%s)", reason)
                await self._close_ws_unlocked()
            if self._closed:
                raise ConnectionError("UDP relay closed")
            await self._open_ws_unlocked()

    async def _open_ws_unlocked(self) -> None:
        reader, writer = await open_ot_stream(self.endpoint)
        host_header = self.endpoint.server_domain or self.endpoint.server_host
        try:
            self._ws = await WsClient.connect(
                reader,
                writer,
                host=host_header,
                path=self.endpoint.tunnel_path,
                target_address_b64=None,
                extra_headers={"UDP-Tunnel": "true"},
            )
        except Exception:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            raise
        self._started_at = time.monotonic()
        self._closed = False
        self._recv_task = asyncio.create_task(self._recv_loop(), name="vibevpn-udp-ws-recv")
        log.info("VibeVPN OT UDP tunnel established")

    async def _close_ws_unlocked(self) -> None:
        task = self._recv_task
        self._recv_task = None
        ws = self._ws
        self._ws = None
        if task is not None:
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):
                pass
        if ws is not None:
            await ws.close()

    async def close(self) -> None:
        self._closed = True
        async with self._lock:
            await self._close_ws_unlocked()
        self._clients.clear()

    def register_client(self, host: str, port: int) -> asyncio.Queue[tuple[SocksAddress, bytes]]:
        key = self._client_key(host, port)
        q: asyncio.Queue[tuple[SocksAddress, bytes]] = asyncio.Queue(maxsize=256)
        self._clients[key] = q
        return q

    def unregister_client(self, host: str, port: int) -> None:
        self._clients.pop(self._client_key(host, port), None)

    async def send_datagram(
        self,
        dest: SocksAddress,
        src: SocksAddress,
        payload: bytes,
    ) -> None:
        await self.ensure_started()
        ws = self._ws
        if ws is None:
            raise ConnectionError("UDP tunnel not ready")
        packet = build_udp_packet(dest, src, payload)
        try:
            await ws.send_binary(packet)
        except Exception:
            # Force reopen on next datagram
            async with self._lock:
                await self._close_ws_unlocked()
            raise
        log.debug("UDP -> %s:%s len=%d", dest.host, dest.port, len(payload))

    async def _recv_loop(self) -> None:
        assert self._ws is not None
        ws = self._ws
        try:
            while True:
                opcode, payload = await ws.recv()
                if opcode == 0x8:
                    break
                if opcode == 0x9:
                    await ws.send_pong(payload)
                    continue
                if opcode == 0xA:
                    continue
                if opcode not in (0x1, 0x2, 0x0) or not payload:
                    continue
                try:
                    # Server swaps: first=original client src, second=remote
                    client_addr, remote_addr, pkt = decode_udp_packet(payload)
                except Exception as exc:
                    log.warning("bad UDP WS packet: %s", exc)
                    continue
                key = self._client_key(client_addr.host, client_addr.port)
                queue = self._clients.get(key)
                if queue is None:
                    log.debug("UDP reply for unknown client %s", key)
                    continue
                try:
                    queue.put_nowait((remote_addr, pkt))
                except asyncio.QueueFull:
                    log.warning("UDP client queue full, dropping packet for %s", key)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.info("UDP WS recv loop ended: %s", exc)
        finally:
            self._ws = None


async def handle_udp_associate(
    *,
    endpoint: OtEndpoint,
    relay: OtUdpRelay,
    tcp_reader: asyncio.StreamReader,
    tcp_writer: asyncio.StreamWriter,
    listen_host: str,
) -> None:
    """Serve one SOCKS5 UDP ASSOCIATE until the controlling TCP connection closes."""
    del endpoint  # relay already bound to endpoint; kept for API clarity
    loop = asyncio.get_running_loop()
    bind_host = listen_host if listen_host not in ("0.0.0.0", "::") else "127.0.0.1"

    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.setblocking(False)
    udp_sock.bind((bind_host, 0))
    udp_host, udp_port = udp_sock.getsockname()[:2]

    relay_addr = SocksAddress.from_host_port(udp_host, udp_port)
    tcp_writer.write(b"\x05\x00\x00" + relay_addr.to_binary())
    await tcp_writer.drain()
    log.info("UDP ASSOCIATE relay on %s:%s", udp_host, udp_port)

    client_host: Optional[str] = None
    client_port: Optional[int] = None
    client_queue: Optional[asyncio.Queue[tuple[SocksAddress, bytes]]] = None

    async def pump_udp_to_ot() -> None:
        nonlocal client_host, client_port, client_queue
        while True:
            data, addr = await loop.sock_recvfrom(udp_sock, MAX_UDP_PACKET)
            ch, cp = addr[0], int(addr[1])
            if client_host is None:
                client_host, client_port = ch, cp
                client_queue = relay.register_client(ch, cp)
                log.debug("UDP client peer %s:%s", ch, cp)
            elif (ch, cp) != (client_host, client_port):
                continue
            try:
                frag, dest, payload = parse_socks5_udp_datagram(data)
            except Exception as exc:
                log.warning("invalid SOCKS5 UDP datagram: %s", exc)
                continue
            if frag != 0:
                log.warning("UDP fragment not supported; dropping")
                continue
            src = SocksAddress.from_host_port(ch, cp)
            try:
                await relay.send_datagram(dest, src, payload)
            except Exception as exc:
                log.error("UDP send failed: %s", exc)

    async def pump_ot_to_udp() -> None:
        nonlocal client_queue
        while client_queue is None:
            await asyncio.sleep(0.05)
            if tcp_reader.at_eof():
                return
        assert client_queue is not None
        while True:
            remote, payload = await client_queue.get()
            if client_host is None or client_port is None:
                continue
            datagram = build_socks5_udp_datagram(remote, payload)
            await loop.sock_sendto(udp_sock, datagram, (client_host, client_port))
            log.debug("UDP <- %s:%s len=%d", remote.host, remote.port, len(payload))

    async def watch_tcp() -> None:
        try:
            while True:
                data = await tcp_reader.read(4096)
                if not data:
                    break
        except Exception:
            pass

    tasks = [
        asyncio.create_task(pump_udp_to_ot(), name="udp-to-ot"),
        asyncio.create_task(pump_ot_to_udp(), name="ot-to-udp"),
        asyncio.create_task(watch_tcp(), name="udp-assoc-tcp"),
    ]
    try:
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for t in pending:
            t.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        for t in done:
            if not t.cancelled() and t.exception():
                log.debug("UDP associate task ended with %s", t.exception())
    finally:
        if client_host is not None and client_port is not None:
            relay.unregister_client(client_host, client_port)
        try:
            udp_sock.close()
        except Exception:
            pass
        try:
            tcp_writer.close()
            await tcp_writer.wait_closed()
        except Exception:
            pass
        log.info("UDP ASSOCIATE closed (%s:%s)", udp_host, udp_port)
