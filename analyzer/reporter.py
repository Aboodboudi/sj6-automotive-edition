"""Diagnostic report builder (JSON, Markdown, and sanitized XML artifact export).

Visibly distinguishes LIVE_DEVICE_PROBE, OFFLINE_CAPTURED_FILES, and
SIMULATED_MOCK_FIXTURE runs so simulated data can never be mistaken for real
hardware evidence.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from . import SCHEMA_VERSION, __version__
from .catalog import evaluate_capabilities
from .firmware_inspector import FirmwareInspectionReport
from .http_client import HttpFetchResult
from .rtsp_inspector import RtspInspectionResult, recommended_rtsp_commands
from .safety import PHASE1A_READONLY_ALLOWLIST
from .sanitize import sanitize_xml_text
from .xml_parser import ParsedCommandListResponse, ParsedFirmwareResponse


def build_api_report(
    *,
    data_source: str,
    target_ip: str | None,
    firmware_fetch: HttpFetchResult | None,
    commands_fetch: HttpFetchResult | None,
    firmware_parsed: ParsedFirmwareResponse | None,
    commands_parsed: ParsedCommandListResponse | None,
    rtsp_result: RtspInspectionResult | None = None,
    firmware_raw_xml: str | None = None,
    commands_raw_xml: str | None = None,
    source_notes: list[str] | None = None,
) -> tuple[dict[str, object], dict[str, str]]:
    """Assemble full JSON report dict and sanitized raw XML artifacts."""
    is_simulated = data_source == "SIMULATED_MOCK_FIXTURE"
    timestamp_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    sanitized_artifacts: dict[str, str] = {}
    redaction_log: list[str] = []

    if firmware_raw_xml is not None:
        san_fw, notes_fw = sanitize_xml_text(firmware_raw_xml)
        sanitized_artifacts["firmware_3012.sanitized.xml"] = san_fw
        redaction_log.extend(notes_fw)

    if commands_raw_xml is not None:
        san_cmd, notes_cmd = sanitize_xml_text(commands_raw_xml)
        sanitized_artifacts["commands_3002.sanitized.xml"] = san_cmd
        redaction_log.extend(notes_cmd)

    if firmware_parsed is not None:
        redaction_log.extend(firmware_parsed.redactions)
    if commands_parsed is not None:
        redaction_log.extend(commands_parsed.redactions)

    redaction_log = list(dict.fromkeys(redaction_log))
    capabilities = evaluate_capabilities(firmware_parsed, commands_parsed)

    rtsp_guidance: dict[str, str] | None = None
    if target_ip:
        try:
            rtsp_guidance = recommended_rtsp_commands(target_ip)
        except ValueError:
            rtsp_guidance = None

    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "analyzer_version": __version__,
        "generated_utc": timestamp_utc,
        "data_source": data_source,
        "is_simulated": is_simulated,
        "safety_policy": {
            "phase": "Phase 1A (Read-Only)",
            "allowed_commands": sorted(PHASE1A_READONLY_ALLOWLIST),
            "writes_enabled": False,
            "network_scan_enabled": False,
            "redirects_followed": False,
        },
        "target_ip": target_ip,
        "source_notes": source_notes or [],
        "http_probes": {
            "cmd_3012": firmware_fetch.to_metadata_dict() if firmware_fetch else None,
            "cmd_3002": commands_fetch.to_metadata_dict() if commands_fetch else None,
        },
        "parsed_responses": {
            "cmd_3012": firmware_parsed.to_dict() if firmware_parsed else None,
            "cmd_3002": commands_parsed.to_dict() if commands_parsed else None,
        },
        "capability_analysis": capabilities,
        "rtsp_inspection": rtsp_result.to_dict() if rtsp_result else None,
        "rtsp_manual_commands": rtsp_guidance,
        "redaction_log": redaction_log,
    }
    return report, sanitized_artifacts


def render_api_report_markdown(report: dict[str, object]) -> str:
    """Render a clear human-readable Markdown diagnostic report."""
    lines: list[str] = []
    is_sim = bool(report.get("is_simulated"))
    data_source = str(report.get("data_source", "UNKNOWN"))

    lines.append("# SJ6 Legend — Phase 1A Read-Only Diagnostic Report")
    lines.append("")
    if is_sim:
        lines.append(
            "> **WARNING: SIMULATED / MOCK DATA — NOT REAL DEVICE EVIDENCE.**  "
        )
        lines.append(
            "> This report was generated from offline mock fixtures for verification only. "
            "All real SJ6 Legend capabilities remain **UNVERIFIED**."
        )
        lines.append("")
    else:
        lines.append(
            "> **Epistemic Rule:** Advertised command IDs in `cmd=3002` are "
            "`ADVERTISED_UNVERIFIED` only and are **not** proof of runtime behavior."
        )
        lines.append("")

    lines.append("## 1. Run Summary")
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("|---|---|")
    lines.append(f"| Generated (UTC) | `{report.get('generated_utc')}` |")
    lines.append(f"| Analyzer Version | `{report.get('analyzer_version')}` |")
    lines.append(f"| Data Source | `{data_source}` |")
    lines.append(f"| Target Local IP | `{report.get('target_ip') or 'N/A (offline files)'}` |")
    lines.append("| Allowed Commands | `3012, 3002` (strict read-only) |")

    cap = report.get("capability_analysis") or {}
    fw_str = cap.get("firmware_string_observed") if isinstance(cap, dict) else None
    lines.append(f"| Observed Firmware (`3012`) | `{fw_str or 'UNAVAILABLE / NOT RUN'}` |")
    total_adv = cap.get("total_advertised_commands", 0) if isinstance(cap, dict) else 0
    lines.append(f"| Advertised Commands (`3002`) | `{total_adv}` |")
    lines.append("")

    # HTTP Probe Transport Details
    probes = report.get("http_probes") or {}
    if isinstance(probes, dict) and (probes.get("cmd_3012") or probes.get("cmd_3002")):
        lines.append("## 2. HTTP Probe Evidence")
        lines.append("")
        lines.append("| Command | HTTP Status | Latency (ms) | Bytes | SHA-256 (first 16) | Error |")
        lines.append("|---|---:|---:|---:|---|---|")
        for key in ("cmd_3012", "cmd_3002"):
            p = probes.get(key)
            if not isinstance(p, dict):
                continue
            sha = (p.get("raw_sha256") or "-")[:16]
            err = p.get("error_message") or "None"
            lines.append(
                f"| `{p.get('cmd_id')}` | `{p.get('http_status')}` | `{p.get('elapsed_ms')}` | "
                f"`{p.get('byte_length')}` | `{sha}` | {err} |"
            )
        lines.append("")

    # Parsed XML Details
    parsed = report.get("parsed_responses") or {}
    lines.append("## 3. Parsed XML Results")
    lines.append("")
    if isinstance(parsed, dict):
        p3012 = parsed.get("cmd_3012")
        if isinstance(p3012, dict):
            lines.append(
                f"- **cmd=3012 (Firmware):** ok=`{p3012.get('ok')}`, "
                f"status=`{p3012.get('status')}`, "
                f"firmware=`{p3012.get('firmware_string')}`, "
                f"error=`{p3012.get('error')}`"
            )
            for w in p3012.get("warnings", []):
                lines.append(f"  - Warning: {w}")
        else:
            lines.append("- **cmd=3012 (Firmware):** NOT RUN")

        p3002 = parsed.get("cmd_3002")
        if isinstance(p3002, dict):
            lines.append(
                f"- **cmd=3002 (Commands):** ok=`{p3002.get('ok')}`, "
                f"status=`{p3002.get('status')}`, "
                f"schema=`{p3002.get('schema_variant')}`, "
                f"count=`{len(p3002.get('advertised_commands', []))}`, "
                f"error=`{p3002.get('error')}`"
            )
            for w in p3002.get("warnings", []):
                lines.append(f"  - Warning: {w}")
        else:
            lines.append("- **cmd=3002 (Commands):** NOT RUN")
    lines.append("")

    # V1.4 Capability Domain Assessment
    lines.append("## 4. V1.4 Capability Assessment (Unverified Until Phase 1B+)")
    lines.append("")
    lines.append("| Domain | Req Ref | Status | Advertised IDs | Missing Candidate IDs |")
    lines.append("|---|---|---|---|---|")
    if isinstance(cap, dict):
        for dom in cap.get("domain_assessments", []):
            adv_s = ", ".join(str(x) for x in dom.get("advertised_ids", [])) or "None"
            miss_s = ", ".join(str(x) for x in dom.get("missing_candidate_ids", [])) or "None"
            lines.append(
                f"| {dom.get('domain')} | `{dom.get('requirement_ref')}` | "
                f"`{dom.get('status')}` | `{adv_s}` | `{miss_s}` |"
            )
    lines.append("")

    # Phase 1B Read-Only Candidates
    if isinstance(cap, dict):
        p1b = cap.get("phase1b_readonly_candidates", [])
        lines.append("## 5. Phase 1B Read-Only Query Candidates Observed in `3002`")
        lines.append("")
        if p1b:
            lines.append(
                "These candidate read-only IDs appeared in `cmd=3002`. "
                "They remain **blocked** until explicit owner approval at Checkpoint 1:"
            )
            lines.append("")
            for item in p1b:
                lines.append(
                    f"- **`{item['cmd_id']}`** — {item['candidate_name']} "
                    f"({item['v14_relevance']})"
                )
        else:
            lines.append("- None observed (either `cmd=3002` was not run/failed, or none matched catalog).")
        lines.append("")

        # Safety Alerts: High-Risk Network & Policy-Forbidden Commands
        hr = cap.get("high_risk_network_advertised", [])
        forb = cap.get("forbidden_by_policy_advertised", [])
        if hr or forb:
            lines.append("## 6. Safety Flags (High-Risk & Policy-Forbidden Commands)")
            lines.append("")
            for item in forb:
                lines.append(
                    f"- **FORBIDDEN (`{item['cmd_id']}` — {item['candidate_name']}):** "
                    f"{item['safety_note']}"
                )
            for item in hr:
                lines.append(
                    f"- **HIGH RISK (`{item['cmd_id']}` — {item['candidate_name']}):** "
                    f"{item['safety_note']}"
                )
            lines.append("")

        unknowns = cap.get("unknown_advertised_ids", [])
        if unknowns:
            lines.append("## 7. Unmapped / Unknown Advertised Command IDs")
            lines.append("")
            lines.append(
                "Do **NOT** automatically probe unknown IDs (HTTP GET can mutate camera state): "
                + ", ".join(f"`{u}`" for u in unknowns)
            )
            lines.append("")

    # RTSP Inspection
    rtsp = report.get("rtsp_inspection")
    if isinstance(rtsp, dict):
        lines.append("## 8. Optional Read-Only RTSP Inspection")
        lines.append("")
        lines.append(
            f"- URL: `{rtsp.get('rtsp_url')}` | attempted=`{rtsp.get('attempted')}` | "
            f"ok=`{rtsp.get('ok')}` | error=`{rtsp.get('error')}`"
        )
        for st in rtsp.get("streams", []):
            lines.append(
                f"  - Stream `{st.get('codec_type')}`: codec=`{st.get('codec_name')}`, "
                f"res=`{st.get('width')}x{st.get('height')}`, "
                f"fps=`{st.get('avg_frame_rate')}`, pix_fmt=`{st.get('pix_fmt')}`"
            )
        lines.append("")

    # Redaction Log
    redactions = report.get("redaction_log", [])
    lines.append("## 9. Sanitization & Redaction Log")
    lines.append("")
    if redactions:
        for note in redactions:
            lines.append(f"- {note}")
    else:
        lines.append("- No sensitive fields detected requiring redaction.")
    lines.append("")

    return "\n".join(lines)


def render_firmware_inspection_markdown(fw_report: FirmwareInspectionReport) -> str:
    """Render a read-only offline firmware file inspection report as Markdown."""
    lines: list[str] = [
        "# SJ6 Offline Firmware File Inspection (Read-Only)",
        "",
        f"> **Disclaimer:** {fw_report.epistemic_disclaimer}",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| File Name | `{fw_report.file_name}` |",
        f"| Valid Read | `{fw_report.ok}` |",
        f"| Size (bytes) | `{fw_report.file_size_bytes}` |",
        f"| SHA-256 | `{fw_report.sha256}` |",
        f"| SHA-1 | `{fw_report.sha1}` |",
        f"| Shannon Entropy (bits/byte) | `{fw_report.shannon_entropy_bits}` |",
        f"| First 64 bytes (hex) | `{fw_report.header_hex_64}` |",
        f"| Error | `{fw_report.error or 'None'}` |",
        "",
        "## Heuristic Marker Offsets (Unverified)",
        "",
    ]
    if fw_report.heuristic_markers:
        for marker, offsets in fw_report.heuristic_markers.items():
            hex_offsets = ", ".join(f"`0x{o:X}`" for o in offsets)
            lines.append(f"- **{marker}**: {hex_offsets}")
    else:
        lines.append("- No known heuristic markers detected.")

    lines.append("")
    lines.append("## Sanitized Candidate Version Strings (Bounded)")
    lines.append("")
    if fw_report.candidate_version_strings:
        for s in fw_report.candidate_version_strings:
            lines.append(f"- `{s}`")
    else:
        lines.append("- None extracted.")
    lines.append("")
    return "\n".join(lines)


def write_report_bundle(
    out_dir: str | Path,
    report: dict[str, object],
    sanitized_xmls: dict[str, str],
) -> dict[str, Path]:
    """Write JSON report, Markdown report, and sanitized XML files to out_dir."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    written: dict[str, Path] = {}

    json_path = target / "sj6_report.json"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    written["json"] = json_path

    md_path = target / "sj6_report.md"
    md_path.write_text(render_api_report_markdown(report), encoding="utf-8")
    written["markdown"] = md_path

    for filename, content in sanitized_xmls.items():
        xml_path = target / filename
        xml_path.write_text(content, encoding="utf-8")
        written[filename] = xml_path

    return written
