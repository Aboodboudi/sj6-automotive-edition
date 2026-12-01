"""Sanitization and secret redaction for XML responses, strings, and reports.

Ensures Wi-Fi passwords, pairing secrets, camera serial numbers, MAC addresses,
and URL credentials are redacted before writing sanitized artifacts or reports.
"""

from __future__ import annotations

import re

REDACTED_TOKEN = "[REDACTED]"

# Sensitive XML tag substrings (case-insensitive)
_SENSITIVE_TAG_PATTERNS: tuple[str, ...] = (
    "pass",
    "pwd",
    "wpa",
    "secret",
    "token",
    "auth",
    "key",
    "serial",
    "mac",
    "bssid",
    "imei",
    "uuid",
    "deviceid",
    "pin",
)

# XML element content matcher for sensitive tags
_SENSITIVE_XML_TAG_RE = re.compile(
    r"(<(?P<tag>[A-Za-z0-9_:\-]*?(?:"
    + "|".join(_SENSITIVE_TAG_PATTERNS)
    + r")[A-Za-z0-9_:\-]*)(?P<attrs>\s[^>]*)?>)(?P<body>[^<]*)(</(?P=tag)>)",
    re.IGNORECASE,
)

# Inline key=value / key: value secrets in free text or query strings
_INLINE_SECRET_RE = re.compile(
    r"(?i)\b(password|passwd|passphrase|pwd|wpa_psk|psk|wifi_pass|secret|token|serial|sn|mac|bssid)\b"
    r"(\s*[:=]\s*)([^\s&;,'\"<>]+)"
)

# URL embedded credentials: http://user:pass@host
_URL_CRED_RE = re.compile(r"(?i)(https?|rtsp)://([^/\s@]+)@")

# MAC address pattern AA:BB:CC:DD:EE:FF or AA-BB-CC-DD-EE-FF
_MAC_RE = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")


def is_sensitive_tag(tag_name: str) -> bool:
    """Return True if an XML tag name indicates sensitive or identifying data."""
    lowered = tag_name.lower()
    # Strip namespace prefix if present
    if "}" in lowered:
        lowered = lowered.rsplit("}", 1)[-1]
    if ":" in lowered:
        lowered = lowered.rsplit(":", 1)[-1]
    if lowered in {"sn", "mac", "pwd", "pin", "key"}:
        return True
    return any(pat in lowered for pat in _SENSITIVE_TAG_PATTERNS)


def sanitize_string(text: str) -> tuple[str, list[str]]:
    """Redact inline credentials, secret key/value pairs, and MAC addresses."""
    if not text:
        return text, []

    notes: list[str] = []
    result = text

    def _replace_url_cred(match: re.Match[str]) -> str:
        notes.append("Redacted embedded URL credentials.")
        return f"{match.group(1)}://{REDACTED_TOKEN}@"

    result = _URL_CRED_RE.sub(_replace_url_cred, result)

    def _replace_inline_secret(match: re.Match[str]) -> str:
        key_name = match.group(1)
        notes.append(f"Redacted inline field '{key_name}'.")
        return f"{key_name}{match.group(2)}{REDACTED_TOKEN}"

    result = _INLINE_SECRET_RE.sub(_replace_inline_secret, result)

    def _replace_mac(match: re.Match[str]) -> str:
        notes.append("Redacted MAC/BSSID address.")
        return REDACTED_TOKEN

    result = _MAC_RE.sub(_replace_mac, result)

    # Deduplicate notes while preserving order
    deduped = list(dict.fromkeys(notes))
    return result, deduped


def sanitize_xml_text(raw_xml: str) -> tuple[str, list[str]]:
    """Redact sensitive XML tags and inline secrets from raw XML text."""
    if not raw_xml:
        return raw_xml, []

    notes: list[str] = []

    def _replace_tag(match: re.Match[str]) -> str:
        tag = match.group("tag")
        body = match.group("body")
        if body.strip():
            notes.append(f"Redacted XML element <{tag}>.")
            return f"{match.group(1)}{REDACTED_TOKEN}{match.group(5)}"
        return match.group(0)

    redacted = _SENSITIVE_XML_TAG_RE.sub(_replace_tag, raw_xml)
    redacted, inline_notes = sanitize_string(redacted)
    notes.extend(inline_notes)

    deduped = list(dict.fromkeys(notes))
    return redacted, deduped
