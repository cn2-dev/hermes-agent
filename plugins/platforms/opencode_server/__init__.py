"""OpenCode Server platform plugin.

Registers the ``opencode_server`` adapter: an inbound HTTP surface that speaks the
OpenCode pairing protocol the OPEN-VERSE Mobile Companion expects — ``GET /health``
for a liveness probe and ``GET /pair`` for a pairing token with a scannable QR
payload.

The adapter is stdlib-only and binds 127.0.0.1 unless the operator configures both
a bind host and a password, so it is safe to leave enabled on a workstation.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

__all__ = ["register"]


def check_requirements() -> bool:
    """Always loadable — stdlib only; binds loopback-only unless a password is configured."""
    return True


def validate_config(config) -> bool:
    """No required config: the bind host and the port have safe defaults."""
    return True


def is_connected(config) -> bool:
    """'Connected' when explicitly enabled, or when this profile's OWN scope carries a
    password or a port.

    Scoped read, never ``os.getenv``: under multiplexing ``os.environ`` holds the
    launch profile's values, so a raw read would report the default profile's server
    as configured in every secondary.
    """
    extra = getattr(config, "extra", {}) or {}
    if extra.get("enabled"):
        return True
    from gateway.platforms._shared import get_scoped_secret

    return any(
        str(get_scoped_secret(name, "") or "").strip()
        for name in ("OPENCODE_SERVER_PASSWORD", "OPENCODE_SERVER_PORT")
    )


def register(ctx) -> None:
    """Plugin entry point: register the inbound ``opencode_server`` platform adapter."""
    try:
        from .adapter import OpenCodeServerAdapter
        ctx.register_platform(
            name="opencode_server",
            label="OpenCode Server",
            adapter_factory=lambda cfg: OpenCodeServerAdapter(cfg),
            check_fn=check_requirements,
            validate_config=validate_config,
            is_connected=is_connected,
            required_env=[],
            install_hint="No extra packages needed (stdlib only)",
            emoji="\U0001f517",  # link
            allow_update_command=False,
        )
    except Exception:
        logger.warning("OpenCode Server: failed to register platform adapter", exc_info=True)
