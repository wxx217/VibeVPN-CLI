from vibevpn.ot.ws import WsClient, _accept_key, build_upgrade_request


def test_build_upgrade_contains_target_address():
    raw, key = build_upgrade_request(
        host="example.com",
        path="/secret/",
        target_address_b64="YWJj",
    )
    text = raw.decode("latin-1")
    assert "GET /secret/ HTTP/1.1" in text
    assert "Target-Address: YWJj" in text
    assert key
    assert _accept_key(key)


def test_build_upgrade_omits_empty_target_address():
    raw, _ = build_upgrade_request(
        host="example.com",
        path="/secret/",
        target_address_b64=None,
        extra_headers={"UDP-Tunnel": "true"},
    )
    text = raw.decode("latin-1")
    assert "Target-Address:" not in text
    assert "UDP-Tunnel: true" in text


def test_encode_binary_roundtrip_length():
    # encode only — decode needs async reader; just sanity-check header size
    class _Dummy:
        pass

    ws = WsClient.__new__(WsClient)
    frame = WsClient.encode_binary(ws, b"hello")
    assert frame[0] == 0x82
    assert (frame[1] & 0x7F) == 5
