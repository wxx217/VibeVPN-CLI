from vibevpn.api.client import ApiError
from vibevpn.api.profile import ProfileInfo
from vibevpn.api.traffic import TrafficUsage
from vibevpn.cli import _BANNER, collect_account_summary, print_account_summary, print_banner
from vibevpn.config import AuthInfo
from vibevpn.session import proxy_help_lines


def _guest() -> AuthInfo:
    return AuthInfo(
        login_user_id="a" * 32,
        login_token="t",
        login_device_seed="s" * 32,
        username="",
    )


def test_print_account_summary_queries_type_and_traffic(monkeypatch, capsys):
    monkeypatch.setattr(
        "vibevpn.cli.get_profile",
        lambda: ProfileInfo(account_type=1, name="alice"),
    )
    monkeypatch.setattr(
        "vibevpn.cli.get_my_traffic_usage",
        lambda: TrafficUsage(
            total_bytes=2 * 1024 * 1024,
            used_bytes=512 * 1024,
            cur_month="2026-12",
        ),
    )
    auth = AuthInfo(
        login_user_id="a" * 32,
        login_token="t",
        login_device_seed="s" * 32,
        username="alice",
    )
    print_account_summary(auth)
    out = capsys.readouterr().out
    assert "account   : alice" in out
    assert "type      : Premium" in out
    assert "name      : alice" in out
    assert "traffic   :" in out
    assert "left" in out
    assert "2026-12" in out


def test_print_account_summary_keeps_going_when_queries_fail(monkeypatch, capsys):
    def boom():
        raise ApiError("network down")

    monkeypatch.setattr("vibevpn.cli.get_profile", boom)
    monkeypatch.setattr("vibevpn.cli.get_my_traffic_usage", boom)
    print_account_summary(_guest())
    out = capsys.readouterr().out
    assert "not logged in (guest device)" in out
    assert "type      : (unavailable: network down)" in out
    assert "traffic   : (unavailable: network down)" in out


def test_collect_account_summary_is_one_block(monkeypatch):
    monkeypatch.setattr(
        "vibevpn.cli.get_profile",
        lambda: ProfileInfo(account_type=0),
    )
    monkeypatch.setattr(
        "vibevpn.cli.get_my_traffic_usage",
        lambda: TrafficUsage(total_bytes=1000, used_bytes=0, cur_month="2026-12"),
    )
    lines = collect_account_summary(_guest())
    assert lines[0] == "account   : not logged in (guest device)"
    assert lines[1] == "type      : Free"
    assert lines[2].startswith("traffic   :")
    assert "HTTP Request" not in "\n".join(lines)


def test_banner_contains_cli_logo(capsys):
    print_banner()
    out = capsys.readouterr().out
    assert "VibeVPN CLI" in out
    assert "____ _     ___" in _BANNER
    assert out.startswith("__     ___ _")


def test_proxy_help_lines_match_readme():
    linux = proxy_help_lines("127.0.0.1", 1080, windows=False)
    assert linux == [
        "Test proxy: curl -I --socks5-hostname 127.0.0.1:1080 https://www.google.com",
        "Set proxy:  export ALL_PROXY=socks5h://127.0.0.1:1080",
    ]
    windows = proxy_help_lines("127.0.0.1", 1080, windows=True)
    assert windows == [
        "Test proxy: curl.exe -I --socks5-hostname 127.0.0.1:1080 https://www.google.com",
        'Set proxy:  $env:ALL_PROXY="socks5h://127.0.0.1:1080"',
    ]


def test_proxy_help_lines_follow_os(monkeypatch):
    monkeypatch.setattr("vibevpn.session.os.name", "posix")
    posix = proxy_help_lines("127.0.0.1", 1080)
    assert posix[1] == "Set proxy:  export ALL_PROXY=socks5h://127.0.0.1:1080"
    monkeypatch.setattr("vibevpn.session.os.name", "nt")
    windows = proxy_help_lines("127.0.0.1", 1080)
    assert windows[1] == 'Set proxy:  $env:ALL_PROXY="socks5h://127.0.0.1:1080"'
