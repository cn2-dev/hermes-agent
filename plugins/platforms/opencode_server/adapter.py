"""OpenCode-compatible pairing server: a stdlib http.server (daemon thread) serving
``GET /health`` and ``GET /pair``.

The Mobile Companion speaks HTTP Basic against this server — user ``opencode``,
password ``OPENCODE_SERVER_PASSWORD``. With no password configured the server binds
127.0.0.1 only and serves local requests unauthenticated; with a password every
request must present it, and the bind host is whatever the operator configured.

``GET /pair`` mints a short-lived pairing token and returns the QR payload the
companion scans: base64-encoded JSON naming the protocol version, the server URL,
the token and its expiry.

Every value this server serves is captured at construction time (inside the
profile's scope) rather than read from the environment per request: the HTTP
handlers run on ThreadingHTTPServer's per-connection OS threads, which never
inherit the profile scope contextvar, so a per-request ``os.getenv`` would resolve
to the launch profile's values.
"""

from __future__ import annotations

import base64
import binascii
import contextlib
import hmac
import ipaddress
import json
import logging
import os
import secrets
import socket
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional

from gateway.config import Platform
from gateway.platforms._shared import coerce_port as _to_int, get_scoped_secret as _get_scoped_secret
from gateway.platforms.base import BasePlatformAdapter, SendResult

logger = logging.getLogger(__name__)

_DEFAULT_HOST = "127.0.0.1"
_DEFAULT_PORT = 8643
_DEFAULT_USERNAME = "opencode"
PROTOCOL_VERSION = "opencode-v1"
# How long a minted pairing token stays valid. The companion scans the QR and
# connects immediately; the token is a handshake, not a session credential.
_PAIRING_TTL_SECONDS = 300
_LOOPBACK_NAMES = frozenset({"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"})


def _server_version() -> str:
    """The Hermes version this server runs on.

    Read through the published ``hermes_user_agent`` helper (the same
    ``<product>/<version>`` identity every outbound surface sends) so the plugin
    crosses no unpublished core name.
    """
    try:
        from hermes_cli.version_info import hermes_user_agent

        return hermes_user_agent("opencode-server").rsplit("/", 1)[-1] or "unknown"
    except Exception:
        logger.debug("OpenCode Server: version info unavailable", exc_info=True)
        return "unknown"


def _is_loopback_host(name: str) -> bool:
    """Whether a host name or literal addresses the loopback interface."""
    name = (name or "").strip().lower()
    if name in _LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def _host_name(header: str) -> str:
    """The host part of a Host header, without the port (``[::1]:8643`` -> ``::1``)."""
    header = (header or "").strip()
    if header.startswith("["):
        end = header.find("]")
        return header[1:end] if end != -1 else header
    return header.rsplit(":", 1)[0] if header.count(":") == 1 else header


def _lan_address() -> str:
    """This host's LAN address, or "" when it cannot be determined.

    Resolution only — no packet is sent. Used to advertise a scannable URL when
    the server is bound to a wildcard address.
    """
    try:
        address = socket.gethostbyname(socket.gethostname())
    except Exception:
        return ""
    return "" if _is_loopback_host(address) else address


class _ThreadingHTTPServerV6(ThreadingHTTPServer):
    """IPv6 listener. ``V6ONLY=0`` makes the ``::`` wildcard dual-stack, so one socket
    serves IPv6-only private networks and IPv4 alike."""

    address_family = socket.AF_INET6

    def server_bind(self):
        with contextlib.suppress(OSError, AttributeError):  # no IPV6_V6ONLY: the bind stays v6-only
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def _http_server_class(host: str) -> type:
    """``ThreadingHTTPServer`` is AF_INET only, so an IPv6 bind (``::1``, ``::``) needs the v6 family."""
    return _ThreadingHTTPServerV6 if ":" in host else ThreadingHTTPServer


class OpenCodeRequestHandler(BaseHTTPRequestHandler):
    """HTTP handler for the OpenCode pairing surface; all state lives on ``self.server.adapter``."""

    @property
    def adapter(self) -> OpenCodeServerAdapter:
        return self.server.adapter  # type: ignore[attr-defined]

    def log_message(self, format, *args):
        logger.debug("OpenCode server http: " + format, *args)  # silence the default stderr access log

    def _json(self, code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        for k, v in (("Content-Type", "application/json"), ("Content-Length", str(len(body)))):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _unauthorized(self):
        body = b'{"error": "unauthorized"}'
        self.send_response(401)
        for k, v in (("WWW-Authenticate", 'Basic realm="opencode"'),
                     ("Content-Type", "application/json"),
                     ("Content-Length", str(len(body)))):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        adapter = self.adapter
        path = urllib.parse.urlsplit(self.path or "/").path or "/"

        # Without a password the server is loopback-only, so a page on a hostname that
        # re-resolved to 127.0.0.1 (DNS rebinding) would be same-origin to this
        # listener. Refuse before any route runs.
        if adapter.localhost_only and not adapter.host_header_allowed(self.headers.get("Host")):
            self._json(403, {"error": "the OpenCode server is loopback-only"})
            return
        if not adapter.authorized(self.headers.get("Authorization")):
            self._unauthorized()
            return

        if path == "/health":
            return self._json(200, adapter.health_payload())
        if path == "/pair":
            return self._json(200, adapter.pair_payload())
        if path == "/":
            return self._json(200, adapter.info_payload())
        self._json(404, {"error": "not found"})

    def do_POST(self):
        # The session/message surface is not part of this adapter yet; answer honestly
        # instead of accepting a body it would never act on.
        self._json(404, {"error": "not found"})


class OpenCodeServerAdapter(BasePlatformAdapter):
    """Inbound OpenCode-compatible pairing server."""

    def __init__(self, config, **kwargs):
        super().__init__(config=config, platform=Platform("opencode_server"))
        extra = getattr(config, "extra", {}) or {}
        self._password = str(_get_scoped_secret("OPENCODE_SERVER_PASSWORD", "") or "")
        port_env = _get_scoped_secret("OPENCODE_SERVER_PORT", "")
        self.port = _to_int(port_env or extra.get("port", _DEFAULT_PORT), _DEFAULT_PORT)
        host_env = str(_get_scoped_secret("OPENCODE_SERVER_HOST", "") or "")
        requested_host = (host_env or str(extra.get("host", _DEFAULT_HOST))).strip() or _DEFAULT_HOST
        # No password means no authentication, so the server must not be reachable from
        # the network: a configured non-loopback host is ignored rather than honoured.
        self.localhost_only = not self._password
        if self.localhost_only and not _is_loopback_host(requested_host):
            logger.warning(
                "OpenCode Server: no OPENCODE_SERVER_PASSWORD is configured, so the server stays "
                "loopback-only; ignoring the requested bind host %r", requested_host)
            requested_host = _DEFAULT_HOST
        self.host = requested_host
        self._version = _server_version()
        self._pairings: dict[str, float] = {}
        self._pairings_lock = threading.Lock()
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._server_thread: Optional[threading.Thread] = None

    @property
    def name(self) -> str:
        return "OpenCode Server"

    @property
    def authorization_is_upstream(self) -> bool:
        """Requests are authenticated by the handler's HTTP Basic check; the gateway's
        allowlist would otherwise reject the Basic user ("opencode") as an unknown
        sender. This is not a fail-open: with a password configured every request is
        401'd unless it presents the right credential.
        """
        return True

    # ---- request-time helpers (all state captured at construction) ----

    def host_header_allowed(self, header: str) -> bool:
        """Whether a Host header names this loopback listener."""
        name = _host_name(header)
        return _is_loopback_host(name) or _is_loopback_host(self.host)

    def authorized(self, header: Optional[str]) -> bool:
        """HTTP Basic check: user ``opencode`` and this profile's password."""
        if self.localhost_only:
            return True  # loopback-only bind, no credential to check
        if not header or not header.lower().startswith("basic "):
            return False
        try:
            decoded = base64.b64decode(header.split(" ", 1)[1].strip(), validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            return False
        username, _, password = decoded.partition(":")
        # compare_digest works on bytes: a non-ASCII password must compare, not raise.
        return (hmac.compare_digest(username.encode("utf-8"), _DEFAULT_USERNAME.encode("utf-8"))
                and hmac.compare_digest(password.encode("utf-8"), self._password.encode("utf-8")))

    def server_url(self) -> str:
        """The URL a companion should point at."""
        host = self.host
        if host in ("0.0.0.0", "::", ""):
            host = _lan_address() or _DEFAULT_HOST
        if ":" in host:
            host = f"[{host}]"
        return f"http://{host}:{self.port}"

    def health_payload(self) -> dict:
        return {"status": "ok", "version": self._version, "protocol": PROTOCOL_VERSION}

    def info_payload(self) -> dict:
        return {
            "name": self.name,
            "version": self._version,
            "protocol": PROTOCOL_VERSION,
            "server_url": self.server_url(),
            "authenticated": not self.localhost_only,
        }

    def pair_payload(self) -> dict:
        """Mint a pairing token and the QR payload the companion scans."""
        token = secrets.token_urlsafe(32)
        expires_at = int(time.time()) + _PAIRING_TTL_SECONDS
        server_url = self.server_url()
        qr_payload = {
            "version": PROTOCOL_VERSION,
            "server_url": server_url,
            "token": token,
            "expires_at": expires_at,
        }
        qr_code = base64.b64encode(json.dumps(qr_payload, separators=(",", ":")).encode("utf-8")).decode("ascii")
        with self._pairings_lock:
            now = time.time()
            self._pairings[token] = expires_at
            for stale in [t for t, exp in self._pairings.items() if exp < now]:
                self._pairings.pop(stale, None)
        return {
            "token": token,
            "qr_code": qr_code,
            "expires_in": _PAIRING_TTL_SECONDS,
            "server_url": server_url,
        }

    # ---- lifecycle ----

    async def connect(self, *, is_reconnect: bool = False) -> bool:
        try:
            self._httpd = _http_server_class(self.host)((self.host, self.port), OpenCodeRequestHandler)
        except OSError as e:
            logger.error("OpenCode Server: could not bind %s:%s — %s", self.host, self.port, e)
            self._set_fatal_error("bind_failed", f"OpenCode Server bind failed: {e}", retryable=True)
            return False
        self._httpd.daemon_threads = True
        self._httpd.adapter = self  # type: ignore[attr-defined]
        self._server_thread = threading.Thread(
            target=self._httpd.serve_forever, name="opencode-server-http", daemon=True)
        self._server_thread.start()
        self._mark_connected()
        logger.info("OpenCode Server: serving the OpenCode pairing surface on %s (%s)",
                    self.server_url(), "loopback-only" if self.localhost_only else "password-protected")
        self._wire_plugin_handlers(None)  # plugin-registered native handlers
        return True

    async def disconnect(self) -> None:
        self._mark_disconnected()
        if self._httpd is not None:
            with contextlib.suppress(Exception):
                self._httpd.shutdown()
                self._httpd.server_close()
            self._httpd = None
        self._server_thread = None

    async def send(self, chat_id: str, content: str, reply_to: Optional[str] = None,
                   metadata: Optional[dict[str, Any]] = None) -> SendResult:
        """No outbound chat surface: the companion reads replies over its own session API."""
        return SendResult(success=False, error="The OpenCode server has no outbound chat surface")

    async def get_chat_info(self, chat_id: str) -> dict[str, Any]:
        """The server has no chats — a companion session is not a chat room."""
        return {"name": "OpenCode Server", "type": "dm"}
