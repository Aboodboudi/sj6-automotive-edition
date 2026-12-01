"""Offline unit tests for SJ6 Automotive Edition Phase 1A Read-Only Analyzer (Test A01).

Covers:
- Strict Phase 1A safety boundaries (allowlist 3012/3002 only, local IPv4 only,
  no URL injection, bounded timeouts, bounded max_bytes, safe RTSP paths).
- XML parsing: valid 3012/3002 across Novatek variants, non-zero status errors,
  unknown command IDs, malformed/empty/HTML/oversized replies, XXE/DOCTYPE blocking,
  non-UTF8 fallback.
- Secret & identifier redaction (passwords, serials, MACs, URL credentials).
- Capability evaluation (never marks advertised IDs as VERIFIED, flags forbidden
  3010/4004 and high-risk STA 3032/3033/3018 commands).
- Loopback-only mock HTTP server tests (normal probe, timeout, redirect blocking,
  oversize streaming abort, connection refused) — ZERO external network calls.
- Offline firmware binary inspector (read-only hash, entropy, heuristic markers,
  non-mutation check).
- CLI end-to-end tests (`analyze-files`, `demo-mock`, `inspect-firmware`, safety block).
"""

from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from urllib.parse import parse_qs, urlparse

from analyzer.catalog import evaluate_capabilities
from analyzer.cli import main as cli_main
from analyzer.firmware_inspector import inspect_firmware_file
from analyzer.http_client import fetch_readonly_command
from analyzer.reporter import build_api_report, render_api_report_markdown, write_report_bundle
from analyzer.safety import (
    SafetyViolationError,
    build_readonly_query_url,
    validate_command_id,
    validate_local_ip,
    validate_max_bytes,
    validate_rtsp_path,
    validate_timeout,
)
from analyzer.sanitize import sanitize_string, sanitize_xml_text
from analyzer.xml_parser import parse_commands_xml, parse_firmware_xml

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


class TestSafetyBoundaries(unittest.TestCase):
    def test_only_3012_and_3002_allowed(self) -> None:
        self.assertEqual(validate_command_id(3012), 3012)
        self.assertEqual(validate_command_id(3002), 3002)

        blocked_ids = [
            2001,  # start/stop recording
            3010,  # format SD
            3011,  # factory reset
            3013,  # firmware upload
            3014,  # Phase 1B status query (blocked in 1A!)
            3018,  # Wi-Fi reconnect
            3032,  # Wi-Fi STA SSID
            3033,  # Wi-Fi STA pass
            4003,  # delete file
            4004,  # delete all
            0,
            -1,
        ]
        for cid in blocked_ids:
            with self.subTest(cmd_id=cid):
                with self.assertRaises(SafetyViolationError):
                    validate_command_id(cid)

    def test_command_id_rejects_bool_and_str(self) -> None:
        with self.assertRaises(SafetyViolationError):
            validate_command_id(True)  # type: ignore[arg-type]
        with self.assertRaises(SafetyViolationError):
            validate_command_id("3012")  # type: ignore[arg-type]

    def test_local_ipv4_validation(self) -> None:
        for valid_ip in ("192.168.1.254", "10.0.0.5", "172.16.0.10", "169.254.1.2", "127.0.0.1"):
            self.assertEqual(validate_local_ip(valid_ip), valid_ip)

        invalid_targets = [
            "8.8.8.8",
            "1.1.1.1",
            "0.0.0.0",
            "255.255.255.255",
            "224.0.0.1",
            "example.com",
            "http://192.168.1.254",
            "192.168.1.254/extra",
            "user:pass@192.168.1.254",
            "192.168.1.254:80",
            "",
        ]
        for bad in invalid_targets:
            with self.subTest(target=bad):
                with self.assertRaises(SafetyViolationError):
                    validate_local_ip(bad)

    def test_build_url_strict(self) -> None:
        self.assertEqual(
            build_readonly_query_url("192.168.1.254", 3012),
            "http://192.168.1.254/?custom=1&cmd=3012",
        )
        self.assertEqual(
            build_readonly_query_url("127.0.0.1", 3002, port=8080),
            "http://127.0.0.1:8080/?custom=1&cmd=3002",
        )
        with self.assertRaises(SafetyViolationError):
            build_readonly_query_url("192.168.1.254", 2001)

    def test_bounds_and_rtsp_path(self) -> None:
        self.assertEqual(validate_timeout(5.0), 5.0)
        with self.assertRaises(SafetyViolationError):
            validate_timeout(0.1)
        with self.assertRaises(SafetyViolationError):
            validate_timeout(60.0)

        self.assertEqual(validate_max_bytes(4096), 4096)
        with self.assertRaises(SafetyViolationError):
            validate_max_bytes(100)
        with self.assertRaises(SafetyViolationError):
            validate_max_bytes(50_000_000)

        self.assertEqual(validate_rtsp_path("/sjcam.mov"), "/sjcam.mov")
        for bad_path in ("sjcam.mov", "/../etc", "/a;whoami", "/user@host/stream", ""):
            with self.assertRaises(SafetyViolationError):
                validate_rtsp_path(bad_path)


class TestXmlParsingAndSanitization(unittest.TestCase):
    def test_parse_valid_3012(self) -> None:
        raw = (FIXTURES_DIR / "mock_3012_valid.xml").read_bytes()
        res = parse_firmware_xml(raw)
        self.assertTrue(res.ok)
        self.assertEqual(res.cmd, 3012)
        self.assertEqual(res.status, 0)
        self.assertEqual(res.firmware_string, "SJ6_LEGEND_MOCK_V1.4.8_20180101")
        self.assertEqual(res.firmware_strings, ["SJ6_LEGEND_MOCK_V1.4.8_20180101"])
        self.assertIsNone(res.error)

    def test_parse_3012_multi_string_sj6_shape(self) -> None:
        raw = (
            b"<Function><Cmd>3012</Cmd><Status>0</Status>"
            b"<String>SJ6 LEGEND</String>"
            b"<String>V1.4.8</String>"
            b"<String>20180501</String>"
            b"<String>NT96660</String>"
            b"<String>SJCAM</String>"
            b"</Function>"
        )
        res = parse_firmware_xml(raw)
        self.assertTrue(res.ok)
        self.assertEqual(res.cmd, 3012)
        self.assertEqual(res.status, 0)
        self.assertEqual(len(res.firmware_strings), 5)
        self.assertEqual(res.firmware_strings[0], "SJ6 LEGEND")
        self.assertEqual(res.firmware_strings[1], "V1.4.8")
        self.assertIn("V1.4.8", res.firmware_string or "")

    def test_parse_3012_redacts_secrets(self) -> None:
        raw_text = (FIXTURES_DIR / "mock_3012_with_secrets.xml").read_text(encoding="utf-8")
        res = parse_firmware_xml(raw_text)
        self.assertTrue(res.ok)
        self.assertNotIn("SuperSecret12345", str(res.to_dict()))
        self.assertNotIn("SJ6SN999888777", str(res.to_dict()))
        self.assertNotIn("AA:BB:CC:DD:EE:FF", str(res.to_dict()))
        self.assertNotIn("11:22:33:44:55:66", str(res.to_dict()))
        self.assertTrue(len(res.redactions) >= 3)

        sanitized_xml, notes = sanitize_xml_text(raw_text)
        self.assertNotIn("SuperSecret12345", sanitized_xml)
        self.assertNotIn("SJ6SN999888777", sanitized_xml)
        self.assertNotIn("11:22:33:44:55:66", sanitized_xml)
        self.assertIn("[REDACTED]", sanitized_xml)
        self.assertTrue(len(notes) >= 3)

        san_url, url_notes = sanitize_string("rtsp://admin:hunter2@192.168.1.254/sjcam.mov")
        self.assertNotIn("hunter2", san_url)
        self.assertTrue(len(url_notes) >= 1)

    def test_parse_3012_nonzero_status(self) -> None:
        raw = (FIXTURES_DIR / "mock_3012_status_error.xml").read_bytes()
        res = parse_firmware_xml(raw)
        self.assertFalse(res.ok)
        self.assertEqual(res.status, -13)
        self.assertIn("-13", res.error or "")

    def test_parse_3002_list_and_variants(self) -> None:
        raw_list = (FIXTURES_DIR / "mock_3002_list_valid.xml").read_bytes()
        res_list = parse_commands_xml(raw_list)
        self.assertTrue(res_list.ok)
        self.assertEqual(res_list.schema_variant, "list_items")
        self.assertIn(3012, res_list.advertised_commands)
        self.assertIn(9876, res_list.advertised_commands)

        raw_cmd = (FIXTURES_DIR / "mock_3002_repeated_cmd.xml").read_bytes()
        res_cmd = parse_commands_xml(raw_cmd)
        self.assertTrue(res_cmd.ok)
        self.assertEqual(res_cmd.schema_variant, "repeated_cmd")
        self.assertEqual(res_cmd.advertised_commands, [2001, 2016, 3012, 3014])
        self.assertEqual(res_cmd.duplicate_count, 1)

        raw_val = (FIXTURES_DIR / "mock_3002_repeated_value.xml").read_bytes()
        res_val = parse_commands_xml(raw_val)
        self.assertTrue(res_val.ok)
        self.assertEqual(res_val.schema_variant, "repeated_value")
        self.assertEqual(res_val.advertised_commands, [3002, 3012, 3017])
        self.assertEqual(res_val.unparseable_items, ["not_a_number"])

    def test_malformed_xxe_html_empty_oversize_nonutf8(self) -> None:
        # Malformed
        res_mal = parse_firmware_xml((FIXTURES_DIR / "mock_malformed.xml").read_bytes())
        self.assertFalse(res_mal.ok)
        self.assertIn("Malformed XML", res_mal.error or "")

        # XXE / DOCTYPE blocked
        res_xxe = parse_firmware_xml((FIXTURES_DIR / "mock_xxe_doctype.xml").read_bytes())
        self.assertFalse(res_xxe.ok)
        self.assertIn("DOCTYPE", res_xxe.error or "")

        # HTML error page
        res_html = parse_commands_xml((FIXTURES_DIR / "mock_html_error.html").read_bytes())
        self.assertFalse(res_html.ok)
        self.assertIn("HTML", res_html.error or "")

        # Empty body
        res_empty = parse_firmware_xml(b"   \r\n ")
        self.assertFalse(res_empty.ok)
        self.assertIn("Empty", res_empty.error or "")

        # Oversize rejected
        huge = b"<Function><Cmd>3012</Cmd><Status>0</Status><String>" + (b"A" * 5000) + b"</String></Function>"
        res_big = parse_firmware_xml(huge, max_bytes=1024)
        self.assertFalse(res_big.ok)
        self.assertIn("exceeds max", res_big.error or "")

        # Non-UTF8 latin-1 fallback
        latin1_xml = b"<Function><Cmd>3012</Cmd><Status>0</Status><String>SJ6_\xe9_V1</String></Function>"
        res_l1 = parse_firmware_xml(latin1_xml)
        self.assertTrue(res_l1.ok)
        self.assertTrue(any("latin-1" in w for w in res_l1.warnings))


class TestCapabilityEvaluationAndReporting(unittest.TestCase):
    def test_capabilities_never_claim_verified(self) -> None:
        fw = parse_firmware_xml((FIXTURES_DIR / "mock_3012_valid.xml").read_bytes())
        cmds = parse_commands_xml((FIXTURES_DIR / "mock_3002_list_valid.xml").read_bytes())

        cap = evaluate_capabilities(fw, cmds)
        self.assertEqual(cap["firmware_string_observed"], "SJ6_LEGEND_MOCK_V1.4.8_20180101")
        self.assertIn(9876, cap["unknown_advertised_ids"])

        # Forbidden commands flagged
        forb_ids = {x["cmd_id"] for x in cap["forbidden_by_policy_advertised"]}
        self.assertEqual(forb_ids, {3010, 4004})

        # High-risk network commands flagged
        hr_ids = {x["cmd_id"] for x in cap["high_risk_network_advertised"]}
        self.assertEqual(hr_ids, {3018, 3032, 3033})

        # Ensure nothing is labeled VERIFIED
        for dom in cap["domain_assessments"]:
            self.assertNotEqual(dom["status"], "VERIFIED")
        for item in cap["mapped_advertised_commands"]:
            self.assertEqual(item["device_status"], "ADVERTISED_UNVERIFIED")

        # Report clearly flags SIMULATED_MOCK_FIXTURE
        report, san_xmls = build_api_report(
            data_source="SIMULATED_MOCK_FIXTURE",
            target_ip=None,
            firmware_fetch=None,
            commands_fetch=None,
            firmware_parsed=fw,
            commands_parsed=cmds,
            firmware_raw_xml=(FIXTURES_DIR / "mock_3012_valid.xml").read_text(encoding="utf-8"),
            commands_raw_xml=(FIXTURES_DIR / "mock_3002_list_valid.xml").read_text(encoding="utf-8"),
        )
        self.assertTrue(report["is_simulated"])
        md = render_api_report_markdown(report)
        self.assertIn("SIMULATED / MOCK DATA", md)
        self.assertIn("ADVERTISED_UNVERIFIED", md)
        self.assertIn("firmware_3012.sanitized.xml", san_xmls)


class _MockCameraHandler(BaseHTTPRequestHandler):
    """Loopback-only test HTTP handler simulating Novatek camera behaviors."""

    mode: str = "normal"

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return  # Keep test output clean

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        cmd = params.get("cmd", [""])[0]

        if self.mode == "redirect":
            self.send_response(302)
            self.send_header("Location", "http://127.0.0.1/redirected")
            self.end_headers()
            return

        if self.mode == "slow":
            time.sleep(2.2)
            self.send_response(200)
            self.end_headers()
            return

        if self.mode == "oversize":
            self.send_response(200)
            self.send_header("Content-Type", "application/xml")
            self.end_headers()
            self.wfile.write(b"X" * 20_000)
            return

        if cmd == "3012":
            body = (FIXTURES_DIR / "mock_3012_valid.xml").read_bytes()
        elif cmd == "3002":
            body = (FIXTURES_DIR / "mock_3002_list_valid.xml").read_bytes()
        else:
            self.send_response(404)
            self.end_headers()
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/xml")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class TestLoopbackHttpClient(unittest.TestCase):
    def setUp(self) -> None:
        _MockCameraHandler.mode = "normal"
        self.server = HTTPServer(("127.0.0.1", 0), _MockCameraHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2.0)

    def test_normal_probe_3012_and_3002(self) -> None:
        r3012 = fetch_readonly_command("127.0.0.1", 3012, port=self.port, timeout=3.0)
        self.assertTrue(r3012.ok)
        self.assertEqual(r3012.http_status, 200)
        self.assertIsNotNone(r3012.raw_sha256)
        self.assertTrue(parse_firmware_xml(r3012.raw_bytes or b"").ok)

        r3002 = fetch_readonly_command("127.0.0.1", 3002, port=self.port, timeout=3.0)
        self.assertTrue(r3002.ok)
        parsed_cmd = parse_commands_xml(r3002.raw_bytes or b"")
        self.assertTrue(parsed_cmd.ok)
        self.assertGreater(len(parsed_cmd.advertised_commands), 10)

    def test_redirect_blocked(self) -> None:
        _MockCameraHandler.mode = "redirect"
        res = fetch_readonly_command("127.0.0.1", 3012, port=self.port, timeout=3.0)
        self.assertFalse(res.ok)
        self.assertEqual(res.error_kind, "redirect_blocked")

    def test_oversize_aborted(self) -> None:
        _MockCameraHandler.mode = "oversize"
        res = fetch_readonly_command("127.0.0.1", 3012, port=self.port, timeout=3.0, max_bytes=2048)
        self.assertFalse(res.ok)
        self.assertEqual(res.error_kind, "oversize_aborted")
        self.assertIsNone(res.raw_bytes)

    def test_timeout_handled(self) -> None:
        _MockCameraHandler.mode = "slow"
        res = fetch_readonly_command("127.0.0.1", 3012, port=self.port, timeout=1.0)
        self.assertFalse(res.ok)
        self.assertEqual(res.error_kind, "timeout")

    def test_unreachable_port_handled(self) -> None:
        # Allocate and immediately close a loopback port to get a refused connection
        temp_srv = HTTPServer(("127.0.0.1", 0), _MockCameraHandler)
        dead_port = temp_srv.server_address[1]
        temp_srv.server_close()

        res = fetch_readonly_command("127.0.0.1", 3012, port=dead_port, timeout=4.0)
        self.assertFalse(res.ok)
        self.assertIn(res.error_kind, {"connection_refused", "network_error", "timeout"})


class TestFirmwareInspectorAndCli(unittest.TestCase):
    def test_firmware_inspector_readonly_synthetic_binary(self) -> None:
        synthetic_blob = (
            b"\x00\x00\x00\x00BCL1\x01\x02\x03\x04"
            b"FW96660A_SJ6_LEGEND_SYNTHETIC_V1.4.8_20261128\x00"
            b"NT96660_TEST_HEADER\x00" + bytes(range(256))
        )
        expected_sha256 = hashlib.sha256(synthetic_blob).hexdigest()

        with tempfile.TemporaryDirectory() as tmpdir:
            bin_path = Path(tmpdir) / "synthetic_fw.bin"
            bin_path.write_bytes(synthetic_blob)

            report = inspect_firmware_file(bin_path)
            self.assertTrue(report.ok)
            self.assertEqual(report.sha256, expected_sha256)
            self.assertEqual(report.file_size_bytes, len(synthetic_blob))
            self.assertIn("NOVATEK_BCL1_COMPRESSED", report.heuristic_markers)
            self.assertIn("NOVATEK_NT96660_TAG", report.heuristic_markers)
            self.assertTrue(
                any("SJ6_LEGEND_SYNTHETIC_V1.4.8" in s for s in report.candidate_version_strings)
            )
            # Verify file was not modified
            self.assertEqual(bin_path.read_bytes(), synthetic_blob)

    def test_cli_blocks_public_ip_and_runs_demo_mock(self) -> None:
        # Public IP MUST return exit code 2 (safety violation)
        rc_blocked = cli_main(["probe", "--ip", "8.8.8.8"])
        self.assertEqual(rc_blocked, 2)

        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir) / "demo_out"
            rc_demo = cli_main(["demo-mock", "--out-dir", str(out)])
            self.assertEqual(rc_demo, 0)
            json_file = out / "sj6_report.json"
            md_file = out / "sj6_report.md"
            self.assertTrue(json_file.is_file())
            self.assertTrue(md_file.is_file())

            data = json.loads(json_file.read_text(encoding="utf-8"))
            self.assertTrue(data["is_simulated"])
            self.assertEqual(data["data_source"], "SIMULATED_MOCK_FIXTURE")
            self.assertEqual(data["safety_policy"]["allowed_commands"], [3002, 3012])
            self.assertFalse(data["safety_policy"]["writes_enabled"])


if __name__ == "__main__":
    unittest.main()
