from vibevpn.config import AuthInfo
from vibevpn.api.traffic import format_bytes


def test_guest_vs_logged_in():
    guest = AuthInfo(
        login_user_id="a" * 32,
        login_token="t",
        login_device_seed="s" * 32,
        username="",
    )
    assert guest.is_complete()
    assert not guest.is_user_logged_in()

    user = AuthInfo(
        login_user_id="a" * 32,
        login_token="t",
        login_device_seed="s" * 32,
        username="alice",
    )
    assert user.is_user_logged_in()


def test_format_bytes():
    assert format_bytes(512) == "512 B"
    assert "KB" in format_bytes(2048)
    assert "MB" in format_bytes(2 * 1024 * 1024)
