"""Optional read-only RTSP stream metadata inspector using local ffprobe.

Only invoked when explicitly requested by the operator (--rtsp-probe).
Never sends HTTP commands to start/modify camera streaming.
Never uses shell=True.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import shutil
import subprocess
import time

from .safety import (
    DEFAULT_TIMEOUT_SECONDS,
    validate_local_ip,
    validate_rtsp_path,
    validate_timeout,
)


@dataclass(frozen=True)
class RtspInspectionResult:
    attempted: bool
    ok: bool
    rtsp_url: str
    ffprobe_available: bool
    elapsed_ms: float | None
    streams: list[dict[str, object]] = field(default_factory=list)
    format_name: str | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def recommended_rtsp_commands(ip_str: str, rtsp_path: str = "/sjcam.mov") -> dict[str, str]:
    """Return copy-paste read-only RTSP inspection commands for Windows."""
    safe_ip = validate_local_ip(ip_str)
    safe_path = validate_rtsp_path(rtsp_path)
    url = f"rtsp://{safe_ip}{safe_path}"
    return {
        "candidate_rtsp_url": url,
        "ffprobe_metadata": (
            f"ffprobe -v error -rtsp_transport tcp -rw_timeout 5000000 "
            f"-show_streams -show_format -print_format json \"{url}\""
        ),
        "ffplay_live_preview": (
            f"ffplay -rtsp_transport tcp -fflags nobuffer -flags low_delay \"{url}\""
        ),
        "vlc_manual": f"VLC -> Media -> Open Network Stream -> {url}",
    }


def probe_rtsp_metadata(
    ip_str: str,
    *,
    rtsp_path: str = "/sjcam.mov",
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> RtspInspectionResult:
    """Inspect a local RTSP stream's codec/resolution/FPS via ffprobe (read-only)."""
    safe_ip = validate_local_ip(ip_str)
    safe_path = validate_rtsp_path(rtsp_path)
    safe_timeout = validate_timeout(timeout)
    rtsp_url = f"rtsp://{safe_ip}{safe_path}"

    ffprobe_bin = shutil.which("ffprobe")
    if not ffprobe_bin:
        return RtspInspectionResult(
            attempted=False,
            ok=False,
            rtsp_url=rtsp_url,
            ffprobe_available=False,
            elapsed_ms=None,
            error="ffprobe was not found on PATH. Use VLC or install FFmpeg to inspect RTSP.",
        )

    rw_timeout_us = str(int(safe_timeout * 1_000_000))
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-rtsp_transport",
        "tcp",
        "-rw_timeout",
        rw_timeout_us,
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        rtsp_url,
    ]

    started = time.monotonic()
    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=safe_timeout + 3.0,
            check=False,
        )
    except subprocess.TimeoutExpired:
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        return RtspInspectionResult(
            attempted=True,
            ok=False,
            rtsp_url=rtsp_url,
            ffprobe_available=True,
            elapsed_ms=elapsed_ms,
            error=f"ffprobe timed out after {safe_timeout + 3.0:.1f}s.",
        )
    except OSError as exc:
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        return RtspInspectionResult(
            attempted=True,
            ok=False,
            rtsp_url=rtsp_url,
            ffprobe_available=True,
            elapsed_ms=elapsed_ms,
            error=f"Failed to execute ffprobe: {exc}",
        )

    elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
    if completed.returncode != 0:
        stderr_clean = (completed.stderr or "").strip()[:400]
        return RtspInspectionResult(
            attempted=True,
            ok=False,
            rtsp_url=rtsp_url,
            ffprobe_available=True,
            elapsed_ms=elapsed_ms,
            error=f"ffprobe exited with code {completed.returncode}: {stderr_clean or 'no stderr'}",
        )

    try:
        payload = json.loads(completed.stdout or "{}")
    except json.JSONDecodeError as exc:
        return RtspInspectionResult(
            attempted=True,
            ok=False,
            rtsp_url=rtsp_url,
            ffprobe_available=True,
            elapsed_ms=elapsed_ms,
            error=f"Failed to parse ffprobe JSON output: {exc}",
        )

    streams_out: list[dict[str, object]] = []
    for st in payload.get("streams", []):
        streams_out.append(
            {
                "codec_type": st.get("codec_type"),
                "codec_name": st.get("codec_name"),
                "width": st.get("width"),
                "height": st.get("height"),
                "avg_frame_rate": st.get("avg_frame_rate"),
                "r_frame_rate": st.get("r_frame_rate"),
                "pix_fmt": st.get("pix_fmt"),
                "sample_rate": st.get("sample_rate"),
                "channels": st.get("channels"),
            }
        )

    fmt_name = payload.get("format", {}).get("format_name")
    return RtspInspectionResult(
        attempted=True,
        ok=bool(streams_out),
        rtsp_url=rtsp_url,
        ffprobe_available=True,
        elapsed_ms=elapsed_ms,
        streams=streams_out,
        format_name=fmt_name,
        error=None if streams_out else "ffprobe succeeded but reported zero streams.",
    )
