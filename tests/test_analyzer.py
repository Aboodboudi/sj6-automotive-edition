import contextlib
import http.client
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import sj6_analyzer as analyzer


class AnalyzerTests(unittest.TestCase):
    def test_offline_cli_generates_report_without_socket(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(
            analyzer.socket, "socket", side_effect=AssertionError("network attempted")
        ), contextlib.redirect_stdout(io.StringIO()):
            out = Path(temp) / "example"
            self.assertEqual(analyzer.main(["offline", "--out", str(out)]), 0)
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["source"], "offline_replay_unverified")
            capabilities = report["capabilities"]
            self.assertEqual(capabilities["project_version"], "v1.4.8")
            self.assertEqual(capabilities["advertised_ids"], [3002, 3012, 3014, 65535])
            self.assertEqual(capabilities["queries"]["3012"]["device_evidence"], "unknown")
            self.assertEqual(capabilities["operational"]["rtsp"], "unknown")
            self.assertTrue((out / "3002.sanitized.xml").is_file())
            self.assertTrue((out / "3012.sanitized.xml").is_file())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                analyzer.main(["offline", "--out", str(out)])

    def test_status_error_and_schema_mismatch(self):
        xml = b"<Function><Cmd>3012</Cmd><Status>-1</Status></Function>"
        result, _ = analyzer.collect(3012, lambda _: (200, xml))
        self.assertEqual(result["outcome"], "device_error")
        self.assertEqual(result["device_status"], -1)
        result, _ = analyzer.collect(3002, lambda _: (200, xml))
        self.assertEqual(result["outcome"], "unexpected_schema")

    def test_untrusted_payloads_are_not_saved(self):
        cases = (
            (b"<html>password</html>", "unexpected_schema"),
            (b"<Function>password", "malformed_xml"),
            (b'<!DOCTYPE Function SYSTEM "file:///secret"><Function/>', "unsafe_xml"),
            (b"<Function/>".decode().encode("utf-16"), "unexpected_encoding"),
            (b"x" * (analyzer.MAX_BODY + 1), "oversize"),
            (b"<Function><Cmd>3002</Cmd><Status>0</Status></Function>", "unexpected_schema"),
        )
        for payload, expected in cases:
            with self.subTest(expected=expected):
                result, sanitized = analyzer.collect(3002, lambda _: (200, payload))
                self.assertEqual(result["outcome"], expected)
                self.assertIsNone(sanitized)

    def test_xml_projection_discards_identifiers(self):
        body = b"""<Function serial="secret"><Cmd>3012</Cmd><Status>0</Status>
                    <String>opaque-secret</String><Password>example</Password></Function>"""
        result, sanitized = analyzer.collect(3012, lambda _: (200, body))
        self.assertTrue(result["version_withheld"])
        self.assertNotIn("secret", sanitized)
        self.assertNotIn("example", sanitized)

    def test_transport_checks_before_opening_socket(self):
        with patch.object(analyzer.socket, "socket") as opener:
            for address in ("8.8.8.8", "127.0.0.1", "192.168.0.1:80",
                            "camera.local", "192.168.0.1/?cmd=3010", "::1"):
                with self.subTest(address=address), self.assertRaises(analyzer.argparse.ArgumentTypeError):
                    analyzer.fetch(address, 3012)
            with self.assertRaises(ValueError):
                analyzer.fetch("192.168.1.254", 3014)
            opener.assert_not_called()

    def test_exact_request_and_no_redirect_follow(self):
        connection = Mock()
        connection.makefile.return_value = io.BytesIO(
            b"HTTP/1.1 302 Found\r\nLocation: http://192.168.1.3/?cmd=3010\r\n\r\n"
        )
        with patch.object(analyzer.socket, "socket") as opener:
            opener.return_value.__enter__.return_value = connection
            result, _ = analyzer.collect(3012, lambda cmd: analyzer.fetch("192.168.1.254", cmd))
        self.assertEqual(result["outcome"], "redirect_refused")
        opener.assert_called_once()
        connection.connect.assert_called_once_with(("192.168.1.254", 80))
        connection.sendall.assert_called_once_with(
            b"GET /?custom=1&cmd=3012 HTTP/1.1\r\nHost: 192.168.1.254\r\n"
            b"Connection: close\r\nAccept-Encoding: identity\r\n\r\n"
        )

    def test_transport_failure_classification(self):
        for error, code in (
            (TimeoutError(), "timeout"),
            (OSError("private path"), "io_error"),
            (http.client.BadStatusLine("private payload"), "http_protocol_error"),
        ):
            with self.subTest(code=code):
                result, xml = analyzer.collect(3002, Mock(side_effect=error))
                self.assertEqual(result["outcome"], code)
                self.assertIsNone(xml)
                self.assertNotIn("private", json.dumps(result))

    def test_short_and_oversize_http_bodies(self):
        for headers, body, expected in (
            (b"Content-Length: 100\r\n", b"<Function/>", "incomplete_response"),
            (b"Content-Length: 999999\r\n", b"", "oversize"),
            (b"", b"x" * (analyzer.MAX_BODY + 1), "oversize"),
            (b"Content-Encoding: gzip\r\n", b"", "unexpected_encoding"),
        ):
            with self.subTest(expected=expected), patch.object(analyzer.socket, "socket") as opener:
                connection = opener.return_value.__enter__.return_value
                connection.makefile.return_value = io.BytesIO(
                    b"HTTP/1.1 200 OK\r\n" + headers + b"\r\n" + body
                )
                result, xml = analyzer.collect(3002, lambda cmd: analyzer.fetch("192.168.1.254", cmd))
                self.assertEqual(result["outcome"], expected)
                self.assertIsNone(xml)

    def test_absent_advertisement_does_not_override_observation(self):
        first = {"command": 3012, "outcome": "ok", "project_version": "1.4.8"}
        second = {"command": 3002, "outcome": "ok", "advertised_ids": [3002]}
        results = analyzer.capabilities([first, second], False)
        self.assertFalse(results["queries"]["3012"]["advertised"])
        self.assertEqual(results["queries"]["3012"]["device_evidence"], "observed_query_reply")
        self.assertEqual(results["operational"]["sta"], "unknown")

    def test_version_only_keeps_schema_diagnostic_private(self):
        body = b"""<Function serial="private"><Cmd>3012</Cmd>
                    <PrivateTag>private-value</PrivateTag></Function>"""
        with tempfile.TemporaryDirectory() as temp, patch.object(
            analyzer, "fetch", return_value=(200, body)
        ) as fetch, contextlib.redirect_stdout(io.StringIO()):
            out = Path(temp) / "report"
            code = analyzer.main([
                "live", "--ip", "192.168.1.254", "--confirm-bench", "--version-only",
                "--out", str(out),
            ])
            fetch.assert_called_once_with("192.168.1.254", 3012)
            self.assertEqual(code, 1)
            report_text = (out / "report.json").read_text(encoding="utf-8")
            report = json.loads(report_text)
            self.assertNotIn("PrivateTag", report_text)
            self.assertNotIn("private", report_text)
            result, = report["results"]
            self.assertEqual(result["outcome"], "unexpected_schema")
            self.assertTrue(result["reply_shape"]["function_root"])
            self.assertEqual(result["reply_shape"]["direct_field_counts"]["Status"], 0)
            self.assertEqual(result["reply_shape"]["other_direct_fields"], 1)
            self.assertIsNone(report["capabilities"]["advertised_ids"])
            self.assertFalse((out / "3012.sanitized.xml").exists())


    def test_five_string_version_reply_withholds_values(self):
        body = b"""<Function><Cmd>3012</Cmd><Status>0</Status>
                   <String>private-model</String><String>v 1.4.9</String>
                   <String>private-serial</String><String />
                   <String>https://example.invalid/private</String></Function>"""
        for menu, expected in (("v 1.4.9", True), ("1.4.8", False)):
            with self.subTest(menu=menu), tempfile.TemporaryDirectory() as temp, patch.object(
                analyzer, "fetch", return_value=(200, body)
            ) as fetch, contextlib.redirect_stdout(io.StringIO()):
                out = Path(temp) / "report"
                code = analyzer.main([
                    "live", "--ip", "192.168.1.254", "--confirm-bench", "--version-only",
                    "--menu-version", menu, "--out", str(out),
                ])
                fetch.assert_called_once_with("192.168.1.254", 3012)
                self.assertEqual(code, 0)
                report_text = (out / "report.json").read_text(encoding="utf-8")
                xml = (out / "3012.sanitized.xml").read_text(encoding="utf-8")
                self.assertNotIn("private", report_text + xml)
                self.assertNotIn("1.4.9", xml)
                self.assertEqual(xml.count("[withheld]"), 5)
                result, = json.loads(report_text)["results"]
                self.assertIsNone(result["project_version"])
                self.assertEqual(result["version_string_fields"], 5)
                self.assertEqual(result["menu_version_matches_string"], expected)

    def test_unrecognized_version_string_counts_remain_errors(self):
        for fields in ("", "<String>1.4.9</String>" * 2, "<String />" * 5):
            with self.subTest(fields=fields):
                body = ("<Function><Cmd>3012</Cmd><Status>0</Status>"
                        + fields + "</Function>").encode("utf-8")
                result, xml = analyzer.collect(3012, lambda _: (200, body))
                self.assertEqual(result["outcome"], "unexpected_schema")
                self.assertIsNone(xml)


if __name__ == "__main__":
    unittest.main()
