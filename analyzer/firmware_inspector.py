"""Strictly read-only offline firmware binary inspector (Phase 1A / pre-Phase 5).

Never modifies, downloads, repacks, or flashes firmware images.
Computes cryptographic hashes, byte entropy overview, heuristic Novatek/container
signature offsets, and bounded sanitized version-like ASCII strings.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, field
import hashlib
import math
from pathlib import Path
import re

from .sanitize import sanitize_string

MAX_FIRMWARE_FILE_BYTES: int = 64 * 1024 * 1024  # 64 MiB safety cap
_MAX_MATCHES_PER_MARKER = 16
_MAX_VERSION_STRINGS = 40

# Heuristic markers only — NOT proof of partition layout or safe patch points.
_HEURISTIC_MARKERS: tuple[tuple[str, bytes], ...] = (
    ("NOVATEK_BCL1_COMPRESSED", b"BCL1"),
    ("NOVATEK_NT96660_TAG", b"NT96660"),
    ("NOVATEK_FW96660_TAG", b"FW96660"),
    ("SJCAM_SJ6_TAG", b"SJ6"),
    ("SJCAM_BRAND_TAG", b"SJCAM"),
    ("UBOOT_UIMAGE_MAGIC", b"\x27\x05\x19\x56"),
    ("GZIP_MAGIC", b"\x1f\x8b\x08"),
    ("SQUASHFS_LE_MAGIC", b"hsqs"),
    ("UBI_MAGIC", b"UBI#"),
)

_ASCII_VERSION_RE = re.compile(
    rb"[A-Za-z0-9_.\-/ ]{4,80}(?:V\d+\.\d+|v\d+\.\d+|20\d{2}[-./]?\d{2}[-./]?\d{2}|SJ6|NT9666\d|FW9666\d)[A-Za-z0-9_.\-/ ]{0,40}"
)


@dataclass(frozen=True)
class FirmwareInspectionReport:
    ok: bool
    file_name: str
    file_size_bytes: int | None
    sha256: str | None
    sha1: str | None
    header_hex_64: str | None
    shannon_entropy_bits: float | None
    heuristic_markers: dict[str, list[int]] = field(default_factory=dict)
    candidate_version_strings: list[str] = field(default_factory=list)
    redactions: list[str] = field(default_factory=list)
    epistemic_disclaimer: str = (
        "Heuristic offline read-only inspection only — NOT a verified partition layout, "
        "bootloader map, checksum audit, or safe flashable image."
    )
    error: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    total = len(data)
    counts = Counter(data)
    entropy = 0.0
    for count in counts.values():
        p = count / total
        entropy -= p * math.log2(p)
    return round(entropy, 4)


def inspect_firmware_file(
    file_path: str | Path,
    *,
    max_bytes: int = MAX_FIRMWARE_FILE_BYTES,
) -> FirmwareInspectionReport:
    """Read-only inspection of a local firmware binary file."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        return FirmwareInspectionReport(
            ok=False,
            file_name=path.name,
            file_size_bytes=None,
            sha256=None,
            sha1=None,
            header_hex_64=None,
            shannon_entropy_bits=None,
            error=f"File does not exist or is not a regular file: {path}",
        )

    size = path.stat().st_size
    if size == 0:
        return FirmwareInspectionReport(
            ok=False,
            file_name=path.name,
            file_size_bytes=0,
            sha256=hashlib.sha256(b"").hexdigest(),
            sha1=hashlib.sha1(b"").hexdigest(),
            header_hex_64="",
            shannon_entropy_bits=0.0,
            error="Firmware file is empty (0 bytes).",
        )

    if size > max_bytes:
        return FirmwareInspectionReport(
            ok=False,
            file_name=path.name,
            file_size_bytes=size,
            sha256=None,
            sha1=None,
            header_hex_64=None,
            shannon_entropy_bits=None,
            error=f"File size ({size} bytes) exceeds offline inspector cap ({max_bytes} bytes).",
        )

    data = path.read_bytes()
    sha256_hex = hashlib.sha256(data).hexdigest()
    sha1_hex = hashlib.sha1(data).hexdigest()
    header_hex = data[:64].hex()
    entropy = _shannon_entropy(data)

    markers_found: dict[str, list[int]] = {}
    for label, magic in _HEURISTIC_MARKERS:
        offsets: list[int] = []
        start = 0
        while len(offsets) < _MAX_MATCHES_PER_MARKER:
            idx = data.find(magic, start)
            if idx == -1:
                break
            offsets.append(idx)
            start = idx + 1
        if offsets:
            markers_found[label] = offsets

    raw_strings: list[str] = []
    redactions: list[str] = []
    seen_strings: set[str] = set()
    for match in _ASCII_VERSION_RE.finditer(data):
        if len(raw_strings) >= _MAX_VERSION_STRINGS:
            break
        candidate = match.group(0).decode("ascii", errors="ignore").strip()
        if len(candidate) < 5 or candidate in seen_strings:
            continue
        clean, str_redactions = sanitize_string(candidate)
        redactions.extend(str_redactions)
        if clean not in seen_strings:
            seen_strings.add(clean)
            raw_strings.append(clean)

    return FirmwareInspectionReport(
        ok=True,
        file_name=path.name,
        file_size_bytes=size,
        sha256=sha256_hex,
        sha1=sha1_hex,
        header_hex_64=header_hex,
        shannon_entropy_bits=entropy,
        heuristic_markers=markers_found,
        candidate_version_strings=raw_strings,
        redactions=list(dict.fromkeys(redactions)),
        error=None,
    )
