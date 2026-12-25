"""Minimal WebSocket client framing for VibeVPN OT."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import os
import struct
from typing import Optional


GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def _accept_key(key: str) -> str:
    digest = hashlib.sha1((key + GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")


def build_upgrade_request(
    *,
    host: str,
    path: str,
    target_address_b64: Optional[str] = None,
    extra_headers: Optional[dict[str, str]] = None,
) -> tuple[bytes, str]:
    if not path.startswith("/"):
        path = "/" + path
    if not path.endswith("/"):
        path = path + "/"

    key = base64.b64encode(os.urandom(16)).decode("ascii")
    headers = [
        f"GET {path} HTTP/1.1",
        f"Host: {host}",
        "Upgrade: websocket",
        "Connection: Upgrade",
        f"Sec-WebSocket-Key: {key}",
        "Sec-WebSocket-Version: 13",
    ]
    if target_address_b64:
        headers.append(f"Target-Address: {target_address_b64}")
    if extra_headers:
        for name, value in extra_headers.items():
            headers.append(f"{name}: {value}")
    headers.append("")
    headers.append("")
    return ("\r\n".join(headers)).encode("latin-1"), key


class WsClient:
    """Very small client-side WebSocket over an already-connected stream."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.reader = reader
        self.writer = writer
        self._closed = False

    @classmethod
    async def connect(
        cls,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        *,
        host: str,
        path: str,
        target_address_b64: Optional[str] = None,
        extra_headers: Optional[dict[str, str]] = None,
    ) -> "WsClient":
        req, key = build_upgrade_request(
            host=host,
            path=path,
            target_address_b64=target_address_b64,
            extra_headers=extra_headers,
        )
        writer.write(req)
        await writer.drain()

        header_blob = await reader.readuntil(b"\r\n\r\n")
        head = header_blob[: -4]
        lines = head.decode("latin-1").split("\r\n")
        status_line = lines[0]
        parts = status_line.split(" ", 2)
        status = int(parts[1]) if len(parts) >= 2 else 0
        headers: dict[str, str] = {}
        for line in lines[1:]:
            if ":" not in line:
                continue
            name, value = line.split(":", 1)
            headers[name.strip().lower()] = value.strip()

        if status != 101:
            raise ConnectionError(f"websocket upgrade failed: HTTP {status}")
        accept = headers.get("sec-websocket-accept")
        if accept != _accept_key(key):
            raise ConnectionError("websocket accept key mismatch")
        return cls(reader, writer)

    def encode_binary(self, payload: bytes) -> bytes:
        fin_opcode = 0x82
        length = len(payload)
        header = bytearray([fin_opcode])
        if length < 126:
            header.append(0x80 | length)
        elif length < (1 << 16):
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        mask_key = os.urandom(4)
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        return bytes(header) + masked

    async def send_binary(self, payload: bytes) -> None:
        if self._closed:
            raise ConnectionError("websocket closed")
        self.writer.write(self.encode_binary(payload))
        await self.writer.drain()

    async def send_close(self) -> None:
        if self._closed:
            return
        mask_key = os.urandom(4)
        frame = bytes([0x88, 0x80]) + mask_key
        try:
            self.writer.write(frame)
            await self.writer.drain()
        except Exception:
            pass
        self._closed = True

    async def send_pong(self, payload: bytes) -> None:
        length = len(payload)
        header = bytearray([0x8A])
        if length < 126:
            header.append(0x80 | length)
        else:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        mask_key = os.urandom(4)
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        self.writer.write(bytes(header) + masked)
        await self.writer.drain()

    async def recv(self) -> tuple[int, bytes]:
        h1 = await self.reader.readexactly(2)
        opcode = h1[0] & 0x0F
        masked = (h1[1] & 0x80) != 0
        length = h1[1] & 0x7F
        if length == 126:
            length = struct.unpack("!H", await self.reader.readexactly(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", await self.reader.readexactly(8))[0]
        mask_key = await self.reader.readexactly(4) if masked else b""
        payload = await self.reader.readexactly(length)
        if masked:
            payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        return opcode, payload

    async def close(self) -> None:
        await self.send_close()
        try:
            self.writer.close()
            await self.writer.wait_closed()
        except Exception:
            pass
