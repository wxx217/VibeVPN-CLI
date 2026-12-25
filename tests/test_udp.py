from vibevpn.ot.address import SocksAddress
from vibevpn.ot.udp import (
    build_socks5_udp_datagram,
    build_udp_packet,
    decode_udp_packet,
    parse_socks5_udp_datagram,
)
from vibevpn.ot.ws import build_upgrade_request


def test_udp_packet_roundtrip():
    dst = SocksAddress.from_host_port("8.8.8.8", 53)
    src = SocksAddress.from_host_port("127.0.0.1", 40000)
    payload = b"dns-query"
    packet = build_udp_packet(dst, src, payload)
    d2, s2, p2 = decode_udp_packet(packet)
    assert d2.host == "8.8.8.8" and d2.port == 53
    assert s2.host == "127.0.0.1" and s2.port == 40000
    assert p2 == payload


def test_socks5_udp_datagram_roundtrip():
    dest = SocksAddress.from_host_port("1.1.1.1", 53)
    payload = b"\x12\x34hello"
    datagram = build_socks5_udp_datagram(dest, payload)
    frag, parsed, body = parse_socks5_udp_datagram(datagram)
    assert frag == 0
    assert parsed.host == "1.1.1.1" and parsed.port == 53
    assert body == payload


def test_udp_tunnel_handshake_header():
    raw, key = build_upgrade_request(
        host="example.com",
        path="/secret/",
        target_address_b64=None,
        extra_headers={"UDP-Tunnel": "true"},
    )
    text = raw.decode("latin-1")
    assert "UDP-Tunnel: true" in text
    assert "Target-Address:" not in text
    assert key
