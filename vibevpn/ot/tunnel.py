"""VibeVPN OT TCP tunnel: TLS/plain + WebSocket + binary relay."""

from __future__ import annotations

import asyncio
import logging
import ssl
from dataclasses import dataclass

from .address import SocksAddress
from .ws import WsClient

log = logging.getLogger("vibevpn.ot")


@dataclass
class OtEndpoint:
    server_host: str
    server_port: int
    server_domain: str
    tunnel_path: str
    disable_tls: bool = False


async def open_ot_stream(endpoint: OtEndpoint) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    if endpoint.disable_tls:
        log.warning("VibeVPN OT TLS disabled (--disable-tls); debug only")
        return await asyncio.open_connection(endpoint.server_host, endpoint.server_port)

    ctx = ssl.create_default_context()
    server_hostname = endpoint.server_domain or endpoint.server_host
    return await asyncio.open_connection(
        endpoint.server_host,
        endpoint.server_port,
        ssl=ctx,
        server_hostname=server_hostname,
    )


async def open_ot_websocket(endpoint: OtEndpoint, target: SocksAddress) -> WsClient:
    reader, writer = await open_ot_stream(endpoint)
    host_header = endpoint.server_domain or endpoint.server_host
    try:
        return await WsClient.connect(
            reader,
            writer,
            host=host_header,
            path=endpoint.tunnel_path,
            target_address_b64=target.to_target_address_header(),
        )
    except Exception:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass
        raise


async def bridge_local_and_ws(
    local_reader: asyncio.StreamReader,
    local_writer: asyncio.StreamWriter,
    ws: WsClient,
) -> None:
    async def local_to_ws() -> None:
        try:
            while True:
                data = await local_reader.read(65536)
                if not data:
                    break
                await ws.send_binary(data)
        except Exception as exc:
            log.debug("local->ws closed: %s", exc)
        finally:
            await ws.send_close()

    async def ws_to_local() -> None:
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
                if payload:
                    local_writer.write(payload)
                    await local_writer.drain()
        except Exception as exc:
            log.debug("ws->local closed: %s", exc)
        finally:
            try:
                local_writer.close()
                await local_writer.wait_closed()
            except Exception:
                pass

    await asyncio.wait(
        [
            asyncio.create_task(local_to_ws()),
            asyncio.create_task(ws_to_local()),
        ],
        return_when=asyncio.FIRST_COMPLETED,
    )
    await ws.close()
