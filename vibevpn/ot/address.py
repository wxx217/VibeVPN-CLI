"""SOCKS5 address encode/decode for VibeVPN OT Target-Address."""

from __future__ import annotations

import base64
import ipaddress
import struct
from dataclasses import dataclass


@dataclass
class SocksAddress:
    host: str
    port: int
    atyp: int  # 1=IPv4, 3=domain, 4=IPv6

    def to_binary(self) -> bytes:
        port = struct.pack("!H", self.port)
        if self.atyp == 1:
            return b"\x01" + ipaddress.IPv4Address(self.host).packed + port
        if self.atyp == 4:
            return b"\x04" + ipaddress.IPv6Address(self.host).packed + port
        host_b = self.host.encode("idna")
        if len(host_b) > 255:
            raise ValueError("domain too long")
        return b"\x03" + bytes([len(host_b)]) + host_b + port

    def to_target_address_header(self) -> str:
        return base64.b64encode(self.to_binary()).decode("ascii")

    @classmethod
    def from_host_port(cls, host: str, port: int) -> SocksAddress:
        try:
            ip = ipaddress.ip_address(host)
            if isinstance(ip, ipaddress.IPv4Address):
                return cls(host=host, port=port, atyp=1)
            return cls(host=host, port=port, atyp=4)
        except ValueError:
            return cls(host=host, port=port, atyp=3)

    @classmethod
    def parse_socks_request_addr(cls, data: bytes, offset: int = 0) -> tuple[SocksAddress, int]:
        if len(data) < offset + 1:
            raise ValueError("short socks address")
        atyp = data[offset]
        if atyp == 1:
            if len(data) < offset + 1 + 4 + 2:
                raise ValueError("short ipv4 address")
            host = str(ipaddress.IPv4Address(data[offset + 1 : offset + 5]))
            port = struct.unpack("!H", data[offset + 5 : offset + 7])[0]
            return cls(host=host, port=port, atyp=1), offset + 7
        if atyp == 3:
            if len(data) < offset + 2:
                raise ValueError("short domain address")
            ln = data[offset + 1]
            end = offset + 2 + ln + 2
            if len(data) < end:
                raise ValueError("short domain address")
            host = data[offset + 2 : offset + 2 + ln].decode("idna")
            port = struct.unpack("!H", data[offset + 2 + ln : end])[0]
            return cls(host=host, port=port, atyp=3), end
        if atyp == 4:
            if len(data) < offset + 1 + 16 + 2:
                raise ValueError("short ipv6 address")
            host = str(ipaddress.IPv6Address(data[offset + 1 : offset + 17]))
            port = struct.unpack("!H", data[offset + 17 : offset + 19])[0]
            return cls(host=host, port=port, atyp=4), offset + 19
        raise ValueError(f"unsupported atyp {atyp}")
