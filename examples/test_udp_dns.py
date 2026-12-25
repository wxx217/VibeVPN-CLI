#!/usr/bin/env python3
"""Smoke-test VibeVPN SOCKS5 UDP via a DNS query to 8.8.8.8.

Requires:
  pip install PySocks
  vibevpn connect ...   # already running on 127.0.0.1:1080

Usage:
  python examples/test_udp_dns.py
  python examples/test_udp_dns.py --proxy 127.0.0.1:1080 --name www.google.com
"""

from __future__ import annotations

import argparse
import socket
import struct
import sys


def build_dns_query(name: str) -> bytes:
    transaction_id = b"\xab\xcd"
    flags = b"\x01\x00"  # standard query
    counts = b"\x00\x01\x00\x00\x00\x00\x00\x00"
    qname = b"".join(bytes([len(label)]) + label.encode("ascii") for label in name.split(".")) + b"\x00"
    qtype_qclass = b"\x00\x01\x00\x01"  # A IN
    return transaction_id + flags + counts + qname + qtype_qclass


def main() -> int:
    parser = argparse.ArgumentParser(description="VibeVPN SOCKS5 UDP DNS smoke test")
    parser.add_argument("--proxy", default="127.0.0.1:1080")
    parser.add_argument("--name", default="www.google.com")
    parser.add_argument("--dns", default="8.8.8.8")
    args = parser.parse_args()

    try:
        import socks  # PySocks
    except ImportError:
        print("install PySocks first: pip install PySocks", file=sys.stderr)
        return 2

    host, _, port_s = args.proxy.partition(":")
    proxy_port = int(port_s or "1080")

    sock = socks.socksocket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.set_proxy(socks.SOCKS5, host, proxy_port)
    sock.settimeout(10)

    query = build_dns_query(args.name)
    sock.sendto(query, (args.dns, 53))
    data, addr = sock.recvfrom(4096)
    sock.close()

    if len(data) < 12:
        print(f"short DNS response from {addr}: {len(data)} bytes", file=sys.stderr)
        return 1

    ancount = struct.unpack("!H", data[6:8])[0]
    print(f"DNS OK via VibeVPN UDP: {args.name} @ {args.dns} -> {ancount} answer(s), {len(data)} bytes from {addr}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
