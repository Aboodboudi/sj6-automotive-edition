"""Safe, bounded XML parser for Novatek camera HTTP responses (cmd=3012 and cmd=3002).

Security properties:
- Rejects DOCTYPE / ENTITY / DTD declarations before parsing to block XXE and
  XML entity-expansion (billion laughs) payloads using Python stdlib only.
- Rejects empty payloads, oversized payloads, and HTML error pages cleanly.
- Never raises uncaught XML parse exceptions to callers; returns typed results.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
import xml.etree.ElementTree as ET

from .safety import HARD_MAX_RESPONSE_BYTES
from .sanitize import is_sensitive_tag, sanitize_string

_DTD_PATTERN = re.compile(r"<!\s*(?:DOCTYPE|ENTITY|ELEMENT|ATTLIST)\b", re.IGNORECASE)
_HTML_PATTERN = re.compile(r"^\s*(?:<!doctype\s+html|<html\b)", re.IGNORECASE)


@dataclass(frozen=True)
class ParsedFirmwareResponse:
    ok: bool
    cmd: int | None
    status: int | None
    firmware_string: str | None
    firmware_strings: list[str] = field(default_factory=list)
    extra_fields: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    redactions: list[str] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class ParsedCommandListResponse:
    ok: bool
    cmd: int | None
    status: int | None
    advertised_commands: list[int] = field(default_factory=list)
    unparseable_items: list[str] = field(default_factory=list)
    duplicate_count: int = 0
    schema_variant: str = "unknown"
    warnings: list[str] = field(default_factory=list)
    redactions: list[str] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _decode_bytes(raw_bytes: bytes) -> tuple[str, list[str]]:
    warnings: list[str] = []
    # Strip UTF-8 BOM if present
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        raw_bytes = raw_bytes[3:]
    try:
        return raw_bytes.decode("utf-8"), warnings
    except UnicodeDecodeError:
        warnings.append("Response was not valid UTF-8; decoded with latin-1 fallback.")
        return raw_bytes.decode("latin-1"), warnings


def _safe_parse_root(
    raw_input: bytes | str,
    *,
    max_bytes: int = HARD_MAX_RESPONSE_BYTES,
) -> tuple[ET.Element | None, list[str], str | None]:
    """Decode and parse XML with DTD/XXE/HTML/size guards."""
    warnings: list[str] = []

    if isinstance(raw_input, bytes):
        if len(raw_input) > max_bytes:
            return None, warnings, f"Payload size {len(raw_input)} exceeds max allowed {max_bytes} bytes."
        text, dec_warnings = _decode_bytes(raw_input)
        warnings.extend(dec_warnings)
    elif isinstance(raw_input, str):
        encoded_len = len(raw_input.encode("utf-8", errors="replace"))
        if encoded_len > max_bytes:
            return None, warnings, f"Payload size {encoded_len} exceeds max allowed {max_bytes} bytes."
        text = raw_input.lstrip("\ufeff")
    else:
        return None, warnings, f"Unsupported payload type: {type(raw_input).__name__}."

    stripped = text.strip()
    if not stripped:
        return None, warnings, "Empty response body."

    if _HTML_PATTERN.search(stripped):
        return None, warnings, "Received HTML document instead of Novatek XML."

    if _DTD_PATTERN.search(stripped):
        return None, warnings, "Blocked unsafe XML containing DOCTYPE/ENTITY/DTD declaration."

    try:
        root = ET.fromstring(stripped)
    except ET.ParseError as exc:
        return None, warnings, f"Malformed XML: {exc}"

    return root, warnings, None


def _strip_ns(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def _try_parse_int(value: str | None) -> int | None:
    if value is None:
        return None
    s = value.strip()
    if not s:
        return None
    try:
        return int(s, 10)
    except ValueError:
        return None


def parse_firmware_xml(
    raw_input: bytes | str,
    *,
    max_bytes: int = HARD_MAX_RESPONSE_BYTES,
) -> ParsedFirmwareResponse:
    """Parse a Novatek cmd=3012 firmware version XML response."""
    root, warnings, error = _safe_parse_root(raw_input, max_bytes=max_bytes)
    if error or root is None:
        return ParsedFirmwareResponse(
            ok=False,
            cmd=None,
            status=None,
            firmware_string=None,
            warnings=warnings,
            error=error or "Unknown XML parse failure.",
        )

    cmd_val: int | None = None
    status_val: int | None = None
    fw_candidates: list[str] = []
    extra_fields: dict[str, str] = {}
    redactions: list[str] = []

    for child in root:
        tag = _strip_ns(child.tag)
        tag_lower = tag.lower()
        text = (child.text or "").strip()

        if is_sensitive_tag(tag):
            if text:
                redactions.append(f"Redacted sensitive XML field <{tag}>.")
                extra_fields[tag] = "[REDACTED]"
            continue

        clean_text, str_redactions = sanitize_string(text)
        redactions.extend(str_redactions)

        if tag_lower == "cmd" and cmd_val is None:
            cmd_val = _try_parse_int(clean_text)
        elif tag_lower == "status" and status_val is None:
            status_val = _try_parse_int(clean_text)
            if status_val is None and clean_text:
                warnings.append(f"Non-integer <Status> value: {clean_text!r}")
        elif tag_lower in {"string", "value", "version", "firmware", "fwversion"}:
            if clean_text:
                fw_candidates.append(clean_text)
            key = tag if tag not in extra_fields else f"{tag}_{len(fw_candidates)}"
            extra_fields[key] = clean_text
        else:
            if clean_text:
                extra_fields[tag] = clean_text

    if cmd_val is not None and cmd_val != 3012:
        warnings.append(f"Expected <Cmd>3012</Cmd>, observed <Cmd>{cmd_val}</Cmd>.")

    firmware_string = " | ".join(fw_candidates) if len(fw_candidates) > 1 else (fw_candidates[0] if fw_candidates else None)
    redactions = list(dict.fromkeys(redactions))

    if status_val is not None and status_val != 0:
        return ParsedFirmwareResponse(
            ok=False,
            cmd=cmd_val,
            status=status_val,
            firmware_string=firmware_string,
            firmware_strings=fw_candidates,
            extra_fields=extra_fields,
            warnings=warnings,
            redactions=redactions,
            error=f"Camera returned non-zero status code: {status_val}.",
        )

    if not firmware_string:
        return ParsedFirmwareResponse(
            ok=False,
            cmd=cmd_val,
            status=status_val,
            firmware_string=None,
            firmware_strings=[],
            extra_fields=extra_fields,
            warnings=warnings,
            redactions=redactions,
            error="XML parsed cleanly, but no firmware version string (<String>/<Value>) was found.",
        )

    return ParsedFirmwareResponse(
        ok=True,
        cmd=cmd_val,
        status=status_val,
        firmware_string=firmware_string,
        firmware_strings=fw_candidates,
        extra_fields=extra_fields,
        warnings=warnings,
        redactions=redactions,
        error=None,
    )


def parse_commands_xml(
    raw_input: bytes | str,
    *,
    max_bytes: int = HARD_MAX_RESPONSE_BYTES,
) -> ParsedCommandListResponse:
    """Parse a Novatek cmd=3002 supported command list XML response.

    Handles multiple Novatek firmware XML layouts:
    1. <Function><Cmd>3002</Cmd><Status>0</Status><List><Item>2001</Item>...</List></Function>
    2. <Function><Cmd>3002</Cmd><Status>0</Status><Value>2001</Value><Value>...</Value></Function>
    3. <Function><Cmd>3002</Cmd><Status>0</Status><Item>2001</Item>...</Function>
    4. <Function><Cmd>3002</Cmd><Status>0</Status><Cmd>2001</Cmd><Cmd>...</Cmd></Function>
    5. <Function><Cmd>3002</Cmd><Status>0</Status><String>2001,2002,...</String></Function>
    """
    root, warnings, error = _safe_parse_root(raw_input, max_bytes=max_bytes)
    if error or root is None:
        return ParsedCommandListResponse(
            ok=False,
            cmd=None,
            status=None,
            warnings=warnings,
            error=error or "Unknown XML parse failure.",
        )

    cmd_val: int | None = None
    status_val: int | None = None
    raw_tokens: list[str] = []
    schema_variant = "unknown"
    redactions: list[str] = []

    children = list(root)
    extra_cmd_elements: list[str] = []

    for idx, child in enumerate(children):
        tag = _strip_ns(child.tag)
        tag_lower = tag.lower()
        text = (child.text or "").strip()

        if is_sensitive_tag(tag):
            if text:
                redactions.append(f"Redacted sensitive XML field <{tag}>.")
            continue

        if tag_lower == "cmd":
            if cmd_val is None and idx <= 1:
                cmd_val = _try_parse_int(text)
            else:
                if text:
                    extra_cmd_elements.append(text)
        elif tag_lower == "status" and status_val is None:
            status_val = _try_parse_int(text)
            if status_val is None and text:
                warnings.append(f"Non-integer <Status> value: {text!r}")
        elif tag_lower == "list":
            schema_variant = "list_items"
            for sub in child:
                sub_text = (sub.text or "").strip()
                if sub_text:
                    raw_tokens.append(sub_text)
        elif tag_lower == "item":
            schema_variant = "direct_items"
            if text:
                raw_tokens.append(text)
        elif tag_lower == "value":
            schema_variant = "repeated_value"
            if text:
                raw_tokens.append(text)
        elif tag_lower == "string" and text:
            schema_variant = "delimited_string"
            raw_tokens.extend(tok for tok in re.split(r"[\s,;]+", text) if tok)

    # Some Novatek firmwares list every supported command as repeated <Cmd> elements
    # under <Function> (sometimes even without a header <Cmd>3002</Cmd> or after it).
    if not raw_tokens and extra_cmd_elements:
        schema_variant = "repeated_cmd"
        if cmd_val is not None and cmd_val != 3002:
            raw_tokens.append(str(cmd_val))
            cmd_val = None
        raw_tokens.extend(extra_cmd_elements)

    if cmd_val is not None and cmd_val != 3002:
        warnings.append(f"Expected <Cmd>3002</Cmd>, observed <Cmd>{cmd_val}</Cmd>.")

    seen: set[int] = set()
    advertised: list[int] = []
    unparseable: list[str] = []
    duplicates = 0

    for tok in raw_tokens:
        clean_tok, str_redactions = sanitize_string(tok)
        redactions.extend(str_redactions)
        # Handle tokens that themselves contain comma/space-separated IDs
        sub_tokens = [p for p in re.split(r"[\s,;]+", clean_tok) if p]
        for sub in sub_tokens:
            parsed = _try_parse_int(sub)
            if parsed is None or parsed < 0:
                unparseable.append(sub)
            elif parsed in seen:
                duplicates += 1
            else:
                seen.add(parsed)
                advertised.append(parsed)

    advertised.sort()
    redactions = list(dict.fromkeys(redactions))

    if status_val is not None and status_val != 0:
        return ParsedCommandListResponse(
            ok=False,
            cmd=cmd_val,
            status=status_val,
            advertised_commands=advertised,
            unparseable_items=unparseable,
            duplicate_count=duplicates,
            schema_variant=schema_variant,
            warnings=warnings,
            redactions=redactions,
            error=f"Camera returned non-zero status code: {status_val}.",
        )

    if not advertised:
        return ParsedCommandListResponse(
            ok=False,
            cmd=cmd_val,
            status=status_val,
            advertised_commands=[],
            unparseable_items=unparseable,
            duplicate_count=duplicates,
            schema_variant=schema_variant,
            warnings=warnings,
            redactions=redactions,
            error="XML parsed cleanly, but no advertised command IDs were extracted.",
        )

    return ParsedCommandListResponse(
        ok=True,
        cmd=cmd_val,
        status=status_val,
        advertised_commands=advertised,
        unparseable_items=unparseable,
        duplicate_count=duplicates,
        schema_variant=schema_variant,
        warnings=warnings,
        redactions=redactions,
        error=None,
    )
