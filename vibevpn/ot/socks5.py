"""Local SOCKS5 server: TCP CONNECT + UDP ASSOCIATE via VibeVPN OT."""

from __future__ import annotations

import asyncio
import logging

from .address import SocksAddress
from .tunnel import OtEndpoint, bridge_local_and_ws, open_ot_websocket
from .udp import OtUdpRelay, handle_udp_associate

log = logging.getLogger("vibevpn.socks5")


class Socks5Server:
    def __init__(self, endpoint: OtEndpoint, listen_host: str = "127.0.0.1", listen_port: int = 1080) -> None:
        self.endpoint = endpoint
        self.listen_host = listen_host
        self.listen_port = listen_port
        self._server: asyncio.AbstractServer | None = None
        self._udp_relay = OtUdpRelay(endpoint)

    async def start(self) -> None:
        self._server = await asyncio.start_server(
            self._handle_client,
            self.listen_host,
            self.listen_port,
        )
        sockets = self._server.sockets or []
        if sockets:
            sockname = sockets[0].getsockname()
            log.info(
                "VibeVPN SOCKS5 listening on %s:%s -> %s:%s path=%s tls=%s (TCP+UDP)",
                sockname[0],
                sockname[1],
                self.endpoint.server_host,
                self.endpoint.server_port,
                self.endpoint.tunnel_path,
                not self.endpoint.disable_tls,
            )

    async def serve_forever(self) -> None:
        if self._server is None:
            await self.start()
        assert self._server is not None
        async with self._server:
            await self._server.serve_forever()

    async def close(self) -> None:
        await self._udp_relay.close()
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None

    async def _handle_client(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        peer = writer.get_extra_info("peername")
        try:
            await self._socks_handshake(reader, writer)
        except Exception as exc:
            log.warning("SOCKS client %s failed: %s", peer, exc)
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass

    async def _socks_handshake(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        header = await reader.readexactly(2)
        ver, nmethods = header[0], header[1]
        if ver != 5:
            raise ConnectionError("only SOCKS5 is supported")
        await reader.readexactly(nmethods)
        writer.write(b"\x05\x00")
        await writer.drain()

        req = await reader.readexactly(4)
        ver, cmd, _, atyp = req
        if ver != 5:
            raise ConnectionError("bad socks version in request")

        if cmd == 0x01:  # CONNECT
            addr, _ = await self._read_address(reader, atyp)
            await self._handle_connect(reader, writer, addr)
            return

        if cmd == 0x03:  # UDP ASSOCIATE
            # Destination in ASSOCIATE is often 0.0.0.0:0 — still must consume address bytes.
            await self._read_address(reader, atyp)
            await handle_udp_associate(
                endpoint=self.endpoint,
                relay=self._udp_relay,
                tcp_reader=reader,
                tcp_writer=writer,
                listen_host=self.listen_host,
            )
            return

        writer.write(b"\x05\x07\x00\x01\x00\x00\x00\x00\x00\x00")
        await writer.drain()
        raise ConnectionError(f"unsupported SOCKS command {cmd}")

    async def _read_address(self, reader: asyncio.StreamReader, atyp: int) -> tuple[SocksAddress, bytes]:
        if atyp == 1:
            raw = await reader.readexactly(4 + 2)
            data = bytes([atyp]) + raw
        elif atyp == 3:
            ln = await reader.readexactly(1)
            raw = await reader.readexactly(ln[0] + 2)
            data = bytes([atyp]) + ln + raw
        elif atyp == 4:
            raw = await reader.readexactly(16 + 2)
            data = bytes([atyp]) + raw
        else:
            raise ConnectionError(f"unsupported atyp {atyp}")
        addr, _ = SocksAddress.parse_socks_request_addr(data, 0)
        return addr, data

    async def _handle_connect(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        addr: SocksAddress,
    ) -> None:
        log.info("CONNECT %s:%s", addr.host, addr.port)
        try:
            ws = await open_ot_websocket(self.endpoint, addr)
        except Exception as exc:
            log.error("OT tunnel failed for %s:%s: %s", addr.host, addr.port, exc)
            writer.write(b"\x05\x01\x00\x01\x00\x00\x00\x00\x00\x00")
            await writer.drain()
            writer.close()
            await writer.wait_closed()
            return

        writer.write(b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00")
        await writer.drain()
        await bridge_local_and_ws(reader, writer, ws)
