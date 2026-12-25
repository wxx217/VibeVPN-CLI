from vibevpn.api.client import ApiError, WebService
from vibevpn.config import AuthInfo


def test_build_body_is_plaintext_form():
    svc = WebService(
        auth=AuthInfo(
            login_user_id="uid1234567",
            login_token="tok",
            login_device_seed="s" * 32,
            username="alice",
        )
    )
    body = svc._build_body({"username": "alice", "password": "x"})
    assert "username=alice" in body
    assert "token=tok" in body
    assert "userId=uid1234567" in body


def test_decode_plaintext_response():
    svc = WebService()
    resp = svc._decode_response('{"code":0,"massege":"","result":{"ok":1}}')
    assert resp.code == 0
    assert resp.result == {"ok": 1}


def test_decode_rejects_response_without_code():
    svc = WebService()
    try:
        svc._decode_response('{"result":{}}')
        raised = False
    except ApiError as exc:
        raised = "invalid API response" in str(exc)
    assert raised
