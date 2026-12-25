import asyncio

from vibevpn.api.edge import EdgeNode
from vibevpn.session import ReconnectPolicy, run_socks_session_with_reconnect


def _node(host: str = "127.0.0.1") -> EdgeNode:
    return EdgeNode(
        host=host,
        port=443,
        password="x",
        ssrot_domain="example.com",
        ssrot_path="/secret/",
    )


def test_reconnect_disabled_raises(monkeypatch):
    calls = {"n": 0}

    async def boom(*_a, **_k):
        calls["n"] += 1
        raise OSError("bind failed")

    monkeypatch.setattr("vibevpn.session.run_socks_session", boom)

    async def main() -> None:
        await run_socks_session_with_reconnect(
            [_node()],
            listen_host="127.0.0.1",
            listen_port=1080,
            policy=ReconnectPolicy(enabled=False),
        )

    try:
        asyncio.run(main())
        raised = False
    except OSError as exc:
        raised = "bind failed" in str(exc)
    assert raised
    assert calls["n"] == 1


def test_reconnect_and_failover(monkeypatch):
    seen: list[str] = []

    async def fake_session(node, **_k):
        seen.append(node.host)
        if len(seen) < 3:
            raise OSError(f"fail {node.host}")
        raise asyncio.CancelledError()

    monkeypatch.setattr("vibevpn.session.run_socks_session", fake_session)

    sleeps: list[float] = []

    async def fake_sleep(delay):
        sleeps.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    nodes = [_node("10.0.0.1"), _node("10.0.0.2"), _node("10.0.0.3")]

    async def main() -> None:
        await run_socks_session_with_reconnect(
            nodes,
            listen_host="127.0.0.1",
            listen_port=1080,
            policy=ReconnectPolicy(
                enabled=True,
                failover=True,
                initial_delay=0.01,
                max_delay=0.05,
            ),
            start_index=0,
        )

    try:
        asyncio.run(main())
        cancelled = False
    except asyncio.CancelledError:
        cancelled = True
    assert cancelled
    assert seen[:3] == ["10.0.0.1", "10.0.0.2", "10.0.0.3"]
    assert sleeps
