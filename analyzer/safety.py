"""Strict Phase 1A safety policy and input validators.

Enforces non-negotiable Phase 1A boundaries:
- Only reviewed read-only query command IDs {3012, 3002} are permitted.
- Target must be an explicit local/private IPv4 address (no scanning, no public IPs).
- Bounded timeouts and response byte limits.
- Safe RTSP path validation without shell metacharacters or credentials.
"""

from __future__ import annotations

import ipaddress
import re

PHASE1A_READONLY_ALLOWLIST: frozenset[int] = frozenset({3012, 3002})

DEFAULT_TIMEOUT_SECONDS: float = 5.0
MIN_TIMEOUT_SECONDS: float = 1.0
MAX_TIMEOUT_SECONDS: float = 15.0

DEFAULT_MAX_RESPONSE_BYTES: int = 262_144  # 256 KiB
MIN_MAX_RESPONSE_BYTES: int = 1_024
HARD_MAX_RESPONSE_BYTES: int = 1_048_576  # 1 MiB

_SAFE_RTSP_PATH_RE = re.compile(r"^/[A-Za-z0-9._/\-]{1,128}$")


class SafetyViolationError(ValueError):
    """Raised when an operation violates Phase 1A read-only safety boundaries."""


def validate_command_id(cmd_id: int) -> int:
    """Ensure command ID is strictly within the Phase 1A read-only allowlist."""
    if isinstance(cmd_id, bool) or not isinstance(cmd_id, int):
        raise SafetyViolationError(
            f"Command ID must be an integer, got {type(cmd_id).__name__}."
        )
    if cmd_id not in PHASE1A_READONLY_ALLOWLIST:
        allowed = ", ".join(str(c) for c in sorted(PHASE1A_READONLY_ALLOWLIST))
        raise SafetyViolationError(
            f"Command ID {cmd_id} is blocked by Phase 1A read-only policy. "
            f"Only reviewed read-only commands {{{allowed}}} are permitted."
        )
    return cmd_id


def validate_local_ip(ip_str: str, *, allow_loopback: bool = True) -> str:
    """Validate an explicit local/private IPv4 address (no hostnames or public IPs)."""
    if not isinstance(ip_str, str) or not ip_str.strip():
        raise SafetyViolationError("An explicit local IPv4 address is required.")

    cleaned = ip_str.strip()
    if any(ch in cleaned for ch in ("/", ":", "@", "?", "#", " ", "\\")):
        raise SafetyViolationError(
            f"Invalid IPv4 literal {cleaned!r}: provide a bare IPv4 address only "
            "(no scheme, port, credentials, or path)."
        )

    try:
        addr = ipaddress.IPv4Address(cleaned)
    except ipaddress.AddressValueError as exc:
        raise SafetyViolationError(
            f"Target {cleaned!r} is not a valid IPv4 address."
        ) from exc

    if addr.is_unspecified or addr.is_multicast or addr == ipaddress.IPv4Address("255.255.255.255"):
        raise SafetyViolationError(
            f"Target IP {addr} is unspecified, multicast, or broadcast and is not allowed."
        )

    if addr.is_loopback:
        if not allow_loopback:
            raise SafetyViolationError(
                f"Loopback IP {addr} is disabled for this operation."
            )
        return str(addr)

    # Permit RFC1918 private networks and IPv4 link-local (169.254.0.0/16) only.
    if addr.is_private or addr.is_link_local:
        return str(addr)

    raise SafetyViolationError(
        f"Target IP {addr} is not a local/private IPv4 address. "
        "Phase 1A only permits RFC1918 private, link-local, or loopback targets."
    )


def validate_port(port: int) -> int:
    """Validate TCP port range."""
    if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
        raise SafetyViolationError(f"Port must be an integer between 1 and 65535, got {port!r}.")
    return port


def validate_timeout(timeout: float) -> float:
    """Validate bounded request timeout in seconds."""
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise SafetyViolationError(f"Timeout must be numeric, got {timeout!r}.")
    val = float(timeout)
    if not (MIN_TIMEOUT_SECONDS <= val <= MAX_TIMEOUT_SECONDS):
        raise SafetyViolationError(
            f"Timeout {val}s is outside allowed Phase 1A bounds "
            f"[{MIN_TIMEOUT_SECONDS}, {MAX_TIMEOUT_SECONDS}] seconds."
        )
    return val


def validate_max_bytes(max_bytes: int) -> int:
    """Validate bounded maximum HTTP response size in bytes."""
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int):
        raise SafetyViolationError(f"max_bytes must be an integer, got {max_bytes!r}.")
    if not (MIN_MAX_RESPONSE_BYTES <= max_bytes <= HARD_MAX_RESPONSE_BYTES):
        raise SafetyViolationError(
            f"max_bytes={max_bytes} is outside allowed bounds "
            f"[{MIN_MAX_RESPONSE_BYTES}, {HARD_MAX_RESPONSE_BYTES}]."
        )
    return max_bytes


def validate_rtsp_path(path: str) -> str:
    """Validate a safe RTSP stream path (e.g. '/sjcam.mov')."""
    if not isinstance(path, str) or not _SAFE_RTSP_PATH_RE.match(path) or ".." in path:
        raise SafetyViolationError(
            f"Invalid RTSP path {path!r}: must start with '/' and contain only safe "
            "path characters [A-Za-z0-9._/-] without '..'."
        )
    return path


def build_readonly_query_url(
    ip_str: str,
    cmd_id: int,
    *,
    port: int = 80,
    allow_loopback: bool = True,
) -> str:
    """Construct a validated, strictly read-only Novatek HTTP query URL."""
    safe_ip = validate_local_ip(ip_str, allow_loopback=allow_loopback)
    safe_cmd = validate_command_id(cmd_id)
    safe_port = validate_port(port)
    host_part = safe_ip if safe_port == 80 else f"{safe_ip}:{safe_port}"
    return f"http://{host_part}/?custom=1&cmd={safe_cmd}"
