"""Bounded, no-redirect, strictly read-only HTTP client for Phase 1A queries.

Security properties:
- Enforces validate_local_ip, validate_command_id ({3012, 3002}), validate_timeout,
  and validate_max_bytes before any socket is opened.
- Blocks all HTTP 3xx redirects (no arbitrary URL following).
- Reads in fixed chunks and aborts cleanly if response exceeds max_bytes.
- Never retries automatically.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import socket
import time
import urllib.error
import urllib.request

from .safety import (
    DEFAULT_MAX_RESPONSE_BYTES,
    DEFAULT_TIMEOUT_SECONDS,
    build_readonly_query_url,
    validate_max_bytes,
    validate_timeout,
)

_CHUNK_SIZE = 8192


class _RedirectBlockedError(urllib.error.URLError):
    """Raised when the remote endpoint attempts an HTTP 3xx redirect."""

    def __init__(self, status_code: int, location: str | None) -> None:
        super().__init__(f"HTTP redirect ({status_code}) blocked by Phase 1A policy.")
        self.status_code = status_code
        self.location = location


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Disables following HTTP 3xx redirects."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        raise _RedirectBlockedError(code, headers.get("Location") if headers else None)


@dataclass(frozen=True)
class HttpFetchResult:
    cmd_id: int
    url: str
    ok: bool
    http_status: int | None
    content_type: str | None
    elapsed_ms: float
    byte_length: int
    raw_sha256: str | None
    error_kind: str | None
    error_message: str | None
    raw_bytes: bytes | None = None

    def to_metadata_dict(self) -> dict[str, object]:
        data = asdict(self)
        data.pop("raw_bytes", None)
        return data


def fetch_readonly_command(
    ip_str: str,
    cmd_id: int,
    *,
    port: int = 80,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    max_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
    allow_loopback: bool = True,
) -> HttpFetchResult:
    """Execute a single bounded HTTP GET for an allowlisted Phase 1A command ID."""
    # Raises SafetyViolationError immediately if policy is violated.
    url = build_readonly_query_url(ip_str, cmd_id, port=port, allow_loopback=allow_loopback)
    safe_timeout = validate_timeout(timeout)
    safe_max_bytes = validate_max_bytes(max_bytes)

    opener = urllib.request.build_opener(
        _NoRedirectHandler(),
        urllib.request.ProxyHandler({}),  # Direct local link only; never route via system proxy.
    )
    request = urllib.request.Request(
        url=url,
        method="GET",
        headers={
            "User-Agent": "SJ6-Automotive-Analyzer/0.1.0-phase1a (read-only)",
            "Accept": "application/xml, text/xml, */*;q=0.1",
            "Connection": "close",
        },
    )

    started = time.monotonic()
    try:
        with opener.open(request, timeout=safe_timeout) as response:
            http_status = getattr(response, "status", None) or response.getcode()
            content_type = response.headers.get("Content-Type") if response.headers else None

            buf = bytearray()
            while True:
                chunk = response.read(min(_CHUNK_SIZE, safe_max_bytes - len(buf) + 1))
                if not chunk:
                    break
                buf.extend(chunk)
                if len(buf) > safe_max_bytes:
                    elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
                    return HttpFetchResult(
                        cmd_id=cmd_id,
                        url=url,
                        ok=False,
                        http_status=http_status,
                        content_type=content_type,
                        elapsed_ms=elapsed_ms,
                        byte_length=len(buf),
                        raw_sha256=None,
                        error_kind="oversize_aborted",
                        error_message=(
                            f"Response exceeded safety cap of {safe_max_bytes} bytes; aborted."
                        ),
                        raw_bytes=None,
                    )

            elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
            raw_bytes = bytes(buf)
            digest = hashlib.sha256(raw_bytes).hexdigest()
            return HttpFetchResult(
                cmd_id=cmd_id,
                url=url,
                ok=True,
                http_status=http_status,
                content_type=content_type,
                elapsed_ms=elapsed_ms,
                byte_length=len(raw_bytes),
                raw_sha256=digest,
                error_kind=None,
                error_message=None,
                raw_bytes=raw_bytes,
            )

    except _RedirectBlockedError as exc:
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        return HttpFetchResult(
            cmd_id=cmd_id,
            url=url,
            ok=False,
            http_status=exc.status_code,
            content_type=None,
            elapsed_ms=elapsed_ms,
            byte_length=0,
            raw_sha256=None,
            error_kind="redirect_blocked",
            error_message=f"Blocked HTTP {exc.status_code} redirect (Phase 1A forbids URL following).",
            raw_bytes=None,
        )

    except urllib.error.HTTPError as exc:
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        return HttpFetchResult(
            cmd_id=cmd_id,
            url=url,
            ok=False,
            http_status=exc.code,
            content_type=exc.headers.get("Content-Type") if exc.headers else None,
            elapsed_ms=elapsed_ms,
            byte_length=0,
            raw_sha256=None,
            error_kind="http_error",
            error_message=f"HTTP error {exc.code}: {exc.reason}",
            raw_bytes=None,
        )

    except (TimeoutError, socket.timeout):
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        return HttpFetchResult(
            cmd_id=cmd_id,
            url=url,
            ok=False,
            http_status=None,
            content_type=None,
            elapsed_ms=elapsed_ms,
            byte_length=0,
            raw_sha256=None,
            error_kind="timeout",
            error_message=f"Request timed out after {safe_timeout:.1f}s.",
            raw_bytes=None,
        )

    except urllib.error.URLError as exc:
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        reason = exc.reason
        if isinstance(reason, (TimeoutError, socket.timeout)):
            kind = "timeout"
            msg = f"Request timed out after {safe_timeout:.1f}s."
        elif isinstance(reason, ConnectionRefusedError):
            kind = "connection_refused"
            msg = f"Connection refused by {ip_str}:{port}."
        else:
            kind = "network_error"
            msg = f"Network error contacting {ip_str}:{port}: {reason}"
        return HttpFetchResult(
            cmd_id=cmd_id,
            url=url,
            ok=False,
            http_status=None,
            content_type=None,
            elapsed_ms=elapsed_ms,
            byte_length=0,
            raw_sha256=None,
            error_kind=kind,
            error_message=msg,
            raw_bytes=None,
        )

    except OSError as exc:
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        return HttpFetchResult(
            cmd_id=cmd_id,
            url=url,
            ok=False,
            http_status=None,
            content_type=None,
            elapsed_ms=elapsed_ms,
            byte_length=0,
            raw_sha256=None,
            error_kind="os_error",
            error_message=f"OS/socket error: {exc}",
            raw_bytes=None,
        )
