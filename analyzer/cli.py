"""Windows-compatible CLI for SJ6 Automotive Edition Phase 1A Read-Only Analyzer."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from . import __version__
from .firmware_inspector import inspect_firmware_file
from .http_client import fetch_readonly_command
from .reporter import (
    build_api_report,
    render_firmware_inspection_markdown,
    write_report_bundle,
)
from .rtsp_inspector import probe_rtsp_metadata
from .safety import (
    DEFAULT_MAX_RESPONSE_BYTES,
    DEFAULT_TIMEOUT_SECONDS,
    SafetyViolationError,
    validate_local_ip,
    validate_max_bytes,
    validate_port,
    validate_rtsp_path,
    validate_timeout,
)
from .xml_parser import parse_commands_xml, parse_firmware_xml


def _default_out_dir(prefix: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%SZ")
    return Path("evidence") / f"{prefix}_{stamp}"


def _cmd_probe(args: argparse.Namespace) -> int:
    safe_ip = validate_local_ip(args.ip)
    safe_port = validate_port(args.port)
    safe_timeout = validate_timeout(args.timeout)
    safe_max_bytes = validate_max_bytes(args.max_bytes)

    print(f"[SJ6 Analyzer {__version__}] Read-only Phase 1A probe -> {safe_ip}:{safe_port}")
    print("Allowed commands ONLY: 3012 (firmware version), 3002 (supported commands). No writes.")

    fw_fetch = fetch_readonly_command(
        safe_ip,
        3012,
        port=safe_port,
        timeout=safe_timeout,
        max_bytes=safe_max_bytes,
    )
    cmd_fetch = fetch_readonly_command(
        safe_ip,
        3002,
        port=safe_port,
        timeout=safe_timeout,
        max_bytes=safe_max_bytes,
    )

    fw_raw_text: str | None = None
    fw_parsed = None
    if fw_fetch.ok and fw_fetch.raw_bytes is not None:
        fw_parsed = parse_firmware_xml(fw_fetch.raw_bytes, max_bytes=safe_max_bytes)
        fw_raw_text = fw_fetch.raw_bytes.decode("utf-8", errors="replace")

    cmd_raw_text: str | None = None
    cmd_parsed = None
    if cmd_fetch.ok and cmd_fetch.raw_bytes is not None:
        cmd_parsed = parse_commands_xml(cmd_fetch.raw_bytes, max_bytes=safe_max_bytes)
        cmd_raw_text = cmd_fetch.raw_bytes.decode("utf-8", errors="replace")

    rtsp_res = None
    if args.rtsp_probe:
        safe_rtsp_path = validate_rtsp_path(args.rtsp_path)
        print(f"Running optional read-only ffprobe check on rtsp://{safe_ip}{safe_rtsp_path} ...")
        rtsp_res = probe_rtsp_metadata(safe_ip, rtsp_path=safe_rtsp_path, timeout=safe_timeout)

    report, sanitized_xmls = build_api_report(
        data_source="LIVE_DEVICE_PROBE",
        target_ip=safe_ip,
        firmware_fetch=fw_fetch,
        commands_fetch=cmd_fetch,
        firmware_parsed=fw_parsed,
        commands_parsed=cmd_parsed,
        rtsp_result=rtsp_res,
        firmware_raw_xml=fw_raw_text,
        commands_raw_xml=cmd_raw_text,
        source_notes=[
            "Captured via Phase 1A strict read-only probe (commands 3012 and 3002 only)."
        ],
    )

    out_dir = Path(args.out_dir) if args.out_dir else _default_out_dir("live_probe")
    written = write_report_bundle(out_dir, report, sanitized_xmls)

    print("")
    print(f"cmd=3012 HTTP ok={fw_fetch.ok} | parsed_ok={bool(fw_parsed and fw_parsed.ok)} | fw={fw_parsed.firmware_string if fw_parsed else None}")
    if not fw_fetch.ok:
        print(f"  cmd=3012 transport error: {fw_fetch.error_message}")
    elif fw_parsed and fw_parsed.error:
        print(f"  cmd=3012 parse error: {fw_parsed.error}")

    print(
        f"cmd=3002 HTTP ok={cmd_fetch.ok} | parsed_ok={bool(cmd_parsed and cmd_parsed.ok)} | "
        f"advertised_count={len(cmd_parsed.advertised_commands) if cmd_parsed else 0}"
    )
    if not cmd_fetch.ok:
        print(f"  cmd=3002 transport error: {cmd_fetch.error_message}")
    elif cmd_parsed and cmd_parsed.error:
        print(f"  cmd=3002 parse error: {cmd_parsed.error}")

    if rtsp_res is not None:
        print(f"RTSP ffprobe ok={rtsp_res.ok} | streams={len(rtsp_res.streams)} | error={rtsp_res.error}")

    print("")
    print(f"Sanitized artifacts written to: {out_dir.resolve()}")
    for label, path in written.items():
        print(f"  - {label}: {path}")
    return 0


def _cmd_analyze_files(args: argparse.Namespace) -> int:
    if not args.firmware_xml and not args.commands_xml:
        print("Error: provide at least one of --firmware-xml or --commands-xml.", file=sys.stderr)
        return 2

    safe_max_bytes = validate_max_bytes(args.max_bytes)
    notes: list[str] = []

    fw_raw_text: str | None = None
    fw_parsed = None
    if args.firmware_xml:
        fw_path = Path(args.firmware_xml)
        if not fw_path.is_file():
            print(f"Error: firmware XML file not found: {fw_path}", file=sys.stderr)
            return 1
        raw_bytes = fw_path.read_bytes()
        fw_parsed = parse_firmware_xml(raw_bytes, max_bytes=safe_max_bytes)
        fw_raw_text = raw_bytes.decode("utf-8", errors="replace")
        notes.append(f"Loaded firmware XML from local file: {fw_path.name}")

    cmd_raw_text: str | None = None
    cmd_parsed = None
    if args.commands_xml:
        cmd_path = Path(args.commands_xml)
        if not cmd_path.is_file():
            print(f"Error: commands XML file not found: {cmd_path}", file=sys.stderr)
            return 1
        raw_bytes = cmd_path.read_bytes()
        cmd_parsed = parse_commands_xml(raw_bytes, max_bytes=safe_max_bytes)
        cmd_raw_text = raw_bytes.decode("utf-8", errors="replace")
        notes.append(f"Loaded commands XML from local file: {cmd_path.name}")

    data_source = "SIMULATED_MOCK_FIXTURE" if args.simulated else "OFFLINE_CAPTURED_FILES"
    report, sanitized_xmls = build_api_report(
        data_source=data_source,
        target_ip=None,
        firmware_fetch=None,
        commands_fetch=None,
        firmware_parsed=fw_parsed,
        commands_parsed=cmd_parsed,
        rtsp_result=None,
        firmware_raw_xml=fw_raw_text,
        commands_raw_xml=cmd_raw_text,
        source_notes=notes,
    )

    prefix = "mock_analysis" if args.simulated else "offline_analysis"
    out_dir = Path(args.out_dir) if args.out_dir else _default_out_dir(prefix)
    written = write_report_bundle(out_dir, report, sanitized_xmls)

    print(f"[SJ6 Analyzer {__version__}] Offline XML analysis complete ({data_source}).")
    print(f"Sanitized artifacts written to: {out_dir.resolve()}")
    for label, path in written.items():
        print(f"  - {label}: {path}")
    return 0


def _cmd_inspect_firmware(args: argparse.Namespace) -> int:
    fw_path = Path(args.file)
    result = inspect_firmware_file(fw_path)

    out_dir = Path(args.out_dir) if args.out_dir else _default_out_dir("firmware_inspect")
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / "firmware_inspection.json"
    json_path.write_text(
        json.dumps(result.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    md_path = out_dir / "firmware_inspection.md"
    md_path.write_text(render_firmware_inspection_markdown(result), encoding="utf-8")

    print(f"[SJ6 Analyzer {__version__}] Read-only offline firmware inspection complete.")
    print(f"  ok={result.ok} | size={result.file_size_bytes} | sha256={result.sha256}")
    if result.error:
        print(f"  error={result.error}")
    print(f"  json: {json_path.resolve()}")
    print(f"  markdown: {md_path.resolve()}")
    return 0 if result.ok else 1


def _cmd_demo_mock(args: argparse.Namespace) -> int:
    repo_root = Path(__file__).resolve().parent.parent
    fixtures_dir = repo_root / "tests" / "fixtures"
    fw_fixture = fixtures_dir / "mock_3012_valid.xml"
    cmd_fixture = fixtures_dir / "mock_3002_list_valid.xml"

    if not fw_fixture.is_file() or not cmd_fixture.is_file():
        print("Error: bundled mock fixtures not found under tests/fixtures/.", file=sys.stderr)
        return 1

    ns = argparse.Namespace(
        firmware_xml=str(fw_fixture),
        commands_xml=str(cmd_fixture),
        max_bytes=DEFAULT_MAX_RESPONSE_BYTES,
        out_dir=args.out_dir or str(Path("evidence") / "mock_sample"),
        simulated=True,
    )
    return _cmd_analyze_files(ns)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sj6-analyzer",
        description=(
            "SJ6 Automotive Edition — Phase 1A Read-Only Firmware & API Analyzer. "
            "Allows ONLY reviewed read-only queries (3012 and 3002) against an "
            "operator-specified local IPv4 address. No writes, no scanning, no flashing."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="subcommand", required=True)

    # 1. probe
    p_probe = sub.add_parser(
        "probe",
        help="Run strict read-only HTTP queries (3012 and 3002 ONLY) against an explicit local IP.",
    )
    p_probe.add_argument(
        "--ip",
        required=True,
        help="Explicit local camera IPv4 address (e.g. 192.168.1.254). No scanning performed.",
    )
    p_probe.add_argument("--port", type=int, default=80, help="HTTP port (default: 80).")
    p_probe.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help=f"Per-request timeout in seconds, bounded 1..15 (default: {DEFAULT_TIMEOUT_SECONDS}).",
    )
    p_probe.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_RESPONSE_BYTES,
        help=f"Maximum HTTP response bytes (default: {DEFAULT_MAX_RESPONSE_BYTES}).",
    )
    p_probe.add_argument(
        "--out-dir",
        default=None,
        help="Output directory for sanitized XML, JSON, and Markdown reports.",
    )
    p_probe.add_argument(
        "--rtsp-probe",
        action="store_true",
        help="Optionally inspect local RTSP metadata with ffprobe (read-only, off by default).",
    )
    p_probe.add_argument(
        "--rtsp-path",
        default="/sjcam.mov",
        help="Candidate RTSP stream path when --rtsp-probe is enabled (default: /sjcam.mov).",
    )
    p_probe.set_defaults(func=_cmd_probe)

    # 2. analyze-files
    p_files = sub.add_parser(
        "analyze-files",
        help="Analyze previously captured firmware.xml and/or commands.xml offline.",
    )
    p_files.add_argument("--firmware-xml", default=None, help="Path to captured cmd=3012 XML.")
    p_files.add_argument("--commands-xml", default=None, help="Path to captured cmd=3002 XML.")
    p_files.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_RESPONSE_BYTES,
        help=f"Maximum XML input size in bytes (default: {DEFAULT_MAX_RESPONSE_BYTES}).",
    )
    p_files.add_argument("--out-dir", default=None, help="Output directory for reports.")
    p_files.add_argument(
        "--simulated",
        action="store_true",
        help="Mark output explicitly as SIMULATED_MOCK_FIXTURE.",
    )
    p_files.set_defaults(func=_cmd_analyze_files)

    # 3. inspect-firmware
    p_fw = sub.add_parser(
        "inspect-firmware",
        help="Read-only offline inspection of a local firmware binary (hashes, entropy, markers).",
    )
    p_fw.add_argument("--file", required=True, help="Path to local firmware binary (read-only).")
    p_fw.add_argument("--out-dir", default=None, help="Output directory for inspection report.")
    p_fw.set_defaults(func=_cmd_inspect_firmware)

    # 4. demo-mock
    p_demo = sub.add_parser(
        "demo-mock",
        help="Generate a clearly labeled SIMULATED sample report from bundled offline mock fixtures.",
    )
    p_demo.add_argument("--out-dir", default=None, help="Output directory (default: evidence/mock_sample).")
    p_demo.set_defaults(func=_cmd_demo_mock)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except SafetyViolationError as exc:
        print(f"SAFETY POLICY BLOCKED OPERATION: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
