import base64

from vibevpn.ot.address import SocksAddress


def test_ipv4_binary_and_header():
    addr = SocksAddress.from_host_port("1.2.3.4", 443)
    raw = addr.to_binary()
    assert raw[0] == 1
    assert raw[-2:] == b"\x01\xbb"
    header = addr.to_target_address_header()
    assert base64.b64decode(header) == raw


def test_domain_roundtrip():
    addr = SocksAddress.from_host_port("example.com", 80)
    raw = addr.to_binary()
    parsed, end = SocksAddress.parse_socks_request_addr(raw, 0)
    assert end == len(raw)
    assert parsed.host == "example.com"
    assert parsed.port == 80
