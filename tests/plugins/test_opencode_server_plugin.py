"""Tests for the OpenCode Server platform plugin.

The contract the Mobile Companion depends on:

* ``GET /health`` answers a liveness probe with the protocol version.
* ``GET /pair`` mints a pairing token and the QR payload it scans (base64 JSON
  naming the protocol version, the server URL, the token and its expiry).
* With a password configured, every request must present the matching HTTP Basic
  credential; with no password the server stays loopback-only.

The server is exercised over a real http.server on a free port — the wiring under
test is the socket, not a stubbed handler.
"""

from __future__ import annotations

import asyncio
import base64
import json
import socket
import urllib.error
import urllib.request

import pytest

from gateway.config import PlatformConfig
from plugins.platforms.opencode_server import adapter as adapter_module
from plugins.platforms.opencode_server.adapter import OpenCodeServerAdapter


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _basic(username: str, password: str) -> str:
    raw = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
    return f"Basic {raw}"


def _get(url: str, *, auth: str | None = None, headers: dict | None = None):
    request = urllib.request.Request(url, method="GET")
    if auth:
        request.add_header("Authorization", auth)
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8")
        try:
            return error.code, json.loads(body)
        except json.JSONDecodeError:
            return error.code, body


@pytest.fixture
def server(tmp_path, monkeypatch):
    """A running OpenCode server on a free loopback port."""
    for name in ("OPENCODE_SERVER_PASSWORD", "OPENCODE_SERVER_HOST", "OPENCODE_SERVER_PORT"):
        monkeypatch.delenv(name, raising=False)
    port = _free_port()
    adapter = OpenCodeServerAdapter(PlatformConfig(enabled=True, extra={"host": "127.0.0.1", "port": port}))
    asyncio.run(adapter.connect())
    try:
        yield adapter, f"http://127.0.0.1:{port}"
    finally:
        asyncio.run(adapter.disconnect())


def test_health_reports_the_server_is_up(server):
    """The companion's first call: is this OpenCode server reachable, and which protocol?"""
    _adapter, base = server
    status, payload = _get(f"{base}/health")
    assert status == 200
    assert payload["status"] == "ok"
    assert payload["protocol"] == adapter_module.PROTOCOL_VERSION
    assert payload["version"]


def test_pair_returns_a_scannable_qr_payload(server):
    """The QR the companion scans is base64 JSON: the protocol, the URL, the token, the expiry."""
    _adapter, base = server
    status, payload = _get(f"{base}/pair")
    assert status == 200
    assert payload["token"]
    assert payload["server_url"].startswith("http://")
    assert payload["expires_in"] > 0

    decoded = json.loads(base64.b64decode(payload["qr_code"]).decode("utf-8"))
    assert decoded["version"] == adapter_module.PROTOCOL_VERSION
    assert decoded["server_url"] == payload["server_url"]
    assert decoded["token"] == payload["token"]
    assert decoded["expires_at"] > 0


def test_password_protected_server_refuses_a_request_without_credentials(tmp_path, monkeypatch):
    """A configured password is the only thing that opens the server: no credential, wrong
    credential and wrong user are all 401; the right one is 200."""
    monkeypatch.setenv("OPENCODE_SERVER_PASSWORD", "s3cret")
    port = _free_port()
    adapter = OpenCodeServerAdapter(PlatformConfig(enabled=True, extra={"host": "127.0.0.1", "port": port}))
    asyncio.run(adapter.connect())
    try:
        base = f"http://127.0.0.1:{port}"
        assert _get(f"{base}/health")[0] == 401
        assert _get(f"{base}/health", auth=_basic("opencode", "wrong"))[0] == 401
        assert _get(f"{base}/health", auth=_basic("someone-else", "s3cret"))[0] == 401
        status, payload = _get(f"{base}/health", auth=_basic("opencode", "s3cret"))
        assert status == 200
        assert payload["status"] == "ok"
    finally:
        asyncio.run(adapter.disconnect())


def test_a_non_ascii_password_is_compared_not_crashed_on(tmp_path, monkeypatch):
    """A password is compared byte for byte: a non-ASCII one must answer 401, not a 500."""
    monkeypatch.setenv("OPENCODE_SERVER_PASSWORD", "pässwörd")
    port = _free_port()
    adapter = OpenCodeServerAdapter(PlatformConfig(enabled=True, extra={"host": "127.0.0.1", "port": port}))
    asyncio.run(adapter.connect())
    try:
        base = f"http://127.0.0.1:{port}"
        assert _get(f"{base}/health", auth=_basic("opencode", "pässwörd"))[0] == 200
        assert _get(f"{base}/health", auth=_basic("opencode", "nope"))[0] == 401
    finally:
        asyncio.run(adapter.disconnect())


def test_without_a_password_the_server_stays_on_loopback(monkeypatch):
    """No password means no authentication, so a requested public bind host is refused:
    the server falls back to 127.0.0.1 instead of serving the network unauthenticated."""
    monkeypatch.delenv("OPENCODE_SERVER_PASSWORD", raising=False)
    monkeypatch.setenv("OPENCODE_SERVER_HOST", "0.0.0.0")
    adapter = OpenCodeServerAdapter(PlatformConfig(enabled=True, extra={}))
    assert adapter.localhost_only is True
    assert adapter.host == "127.0.0.1"


def test_the_plugin_is_a_bundled_platform():
    """``opencode_server`` resolves as a gateway platform by name — the registry key the
    gateway, the setup flow and the status views all use."""
    assert PlatformConfig is not None  # imported for the adapter construction above
    from gateway.config import Platform

    assert Platform("opencode_server").value == "opencode_server"
