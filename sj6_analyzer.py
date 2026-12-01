"""SJ6 Legend Phase 1A: two local read-only API queries and offline replay."""

import argparse
from datetime import datetime, timezone
import http.client
import ipaddress
import json
from pathlib import Path
import re
import socket
import threading
import time
import xml.etree.ElementTree as ET


QUERIES = (3012, 3002)
MAX_BODY = 128 * 1024
TIMEOUT = 5.0
LOCAL_NETWORKS = tuple(map(ipaddress.IPv4Network, (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16",
)))
# Preserve recognizable version tokens, never opaque project identifiers.
VERSION = re.compile(r"v?[0-9]{1,2}(?:\.[0-9]{1,3}){1,3}", re.I)


class ProbeError(Exception):
    """A fixed diagnostic code safe to include in a report."""


def camera_ip(value):
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError:
        raise argparse.ArgumentTypeError("enter the camera's literal local IPv4 address") from None
    if not any(address in network for network in LOCAL_NETWORKS):
        raise argparse.ArgumentTypeError("enter a private or link-local IPv4 address")
    if any(address in (net.network_address, net.broadcast_address) for net in LOCAL_NETWORKS):
        raise argparse.ArgumentTypeError("enter a camera host address")
    return str(address)


def interrupt_socket(connection):
    try:
        connection.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


def fetch(address, command):
    if command not in QUERIES:
        raise ValueError("query outside Phase 1A allowlist")
    address = camera_ip(address)
    started = time.monotonic()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
        connection.settimeout(TIMEOUT)
        connection.connect((address, 80))
        remaining = TIMEOUT - (time.monotonic() - started)
        if remaining <= 0:
            raise TimeoutError
        deadline = threading.Timer(remaining, interrupt_socket, args=(connection,))
        deadline.daemon = True
        deadline.start()
        try:
            request = (
                f"GET /?custom=1&cmd={command} HTTP/1.1\r\n"
                f"Host: {address}\r\nConnection: close\r\n"
                "Accept-Encoding: identity\r\n\r\n"
            )
            connection.sendall(request.encode("ascii"))
            with http.client.HTTPResponse(connection, method="GET") as response:
                response.begin()
                if response.status != 200:
                    return response.status, b""
                if response.getheader("Content-Encoding", "identity").lower() != "identity":
                    raise ProbeError("unexpected_encoding")
                if response.length is not None and response.length > MAX_BODY:
                    raise ProbeError("oversize")
                body = response.read(MAX_BODY + 1)
                if response.length:  # Premature EOF with Content-Length still outstanding.
                    raise ProbeError("incomplete_response")
                if len(body) > MAX_BODY:
                    raise ProbeError("oversize")
                return response.status, body
        finally:
            deadline.cancel()
            if time.monotonic() - started >= TIMEOUT:
                raise TimeoutError


def number(element, pattern):
    value = (element.text or "").strip()
    if len(element) == 0 and re.fullmatch(pattern, value):
        return int(value)
    raise ProbeError("unexpected_schema")


def parse_document(body):
    if len(body) > MAX_BODY:
        raise ProbeError("oversize")
    try:
        content = body.decode("utf-8-sig")
    except UnicodeError:
        raise ProbeError("unexpected_encoding") from None
    if "\x00" in content or "<!DOCTYPE" in content or "<!ENTITY" in content:
        raise ProbeError("unsafe_xml")
    try:
        root = ET.fromstring(content)
    except ET.ParseError:
        raise ProbeError("malformed_xml") from None
    return root


def version_reply_shape(body):
    root = parse_document(body)
    expected_tags = ("Cmd", "Status", "String")
    return {
        "function_root": root.tag == "Function",
        "direct_field_counts": {tag: len(root.findall(tag)) for tag in expected_tags},
        "other_direct_fields": sum(child.tag not in expected_tags for child in root),
        "nested_fields": sum(bool(len(child)) for child in root),
        "matching_command_fields": sum(
            not len(child) and (child.text or "").strip() == "3012"
            for child in root.findall("Cmd")
        ),
    }


def menu_version_number(value):
    normalized = value.strip().lower().removeprefix("v").strip()
    if not VERSION.fullmatch(normalized) or normalized.startswith("v"):
        raise argparse.ArgumentTypeError("enter the dotted version shown in the camera menu")
    return normalized


def parse_reply(command, body, menu_version=None):
    root = parse_document(body)
    if root.tag != "Function":
        raise ProbeError("unexpected_schema")

    clean = ET.Element("Function")
    fields = {}
    commands = [number(node, r"[0-9]{1,5}") for node in root.findall("Cmd")]
    statuses = [number(node, r"-?[0-9]{1,5}") for node in root.findall("Status")]
    if len(statuses) > 1 or (statuses and commands != [command]):
        raise ProbeError("unexpected_schema")
    if statuses and statuses[0] != 0:
        ET.SubElement(clean, "Cmd").text = str(command)
        ET.SubElement(clean, "Status").text = str(statuses[0])
        fields.update(outcome="device_error", device_status=statuses[0])
    elif command == 3012:
        strings = root.findall("String")
        # The platform example has one String. The owner's SJ6 returned five.
        if statuses != [0] or len(strings) not in (1, 5) or any(len(node) for node in strings):
            raise ProbeError("unexpected_schema")
        values = [(node.text or "").strip() for node in strings]
        if not any(values):
            raise ProbeError("unexpected_schema")
        retained = None
        if len(values) == 1 and VERSION.fullmatch(values[0]):
            retained = values[0]
        ET.SubElement(clean, "Cmd").text = str(command)
        ET.SubElement(clean, "Status").text = "0"
        for _ in values:
            ET.SubElement(clean, "String").text = retained or "[withheld]"
        fields.update(outcome="ok", project_version=retained, version_withheld=retained is None)
        if len(values) > 1:
            fields["version_string_fields"] = len(values)
        if menu_version is not None:
            fields["menu_version"] = menu_version
            fields["menu_version_matches_string"] = any(
                value.lower().removeprefix("v").strip() == menu_version for value in values
            )
    elif command == 3002 and commands and not statuses:
        for item in commands:
            ET.SubElement(clean, "Cmd").text = str(item)
        fields.update(outcome="ok", advertised_ids=sorted(set(commands)))
    else:
        raise ProbeError("unexpected_schema")

    ET.indent(clean)
    return fields, ET.tostring(clean, encoding="unicode") + "\n"


def collect(command, load, menu_version=None):
    start = time.monotonic()
    result = {"command": command}
    xml = None
    try:
        status, body = load(command)
        result.update(http_status=status, body_bytes=len(body))
        if status != 200:
            raise ProbeError("redirect_refused" if 300 <= status < 400 else "http_error")
        fields, xml = parse_reply(command, body, menu_version)
        result.update(fields)
    except ProbeError as error:
        result["outcome"] = str(error)
        if command == 3012 and str(error) == "unexpected_schema":
            result["reply_shape"] = version_reply_shape(body)
    except TimeoutError:
        result["outcome"] = "timeout"
    except http.client.HTTPException:
        result["outcome"] = "http_protocol_error"
    except OSError:
        result["outcome"] = "io_error"
    result["elapsed_ms"] = round((time.monotonic() - start) * 1000, 1)
    return result, xml


def replay(directory, command):
    with (directory / f"{command}.xml").open("rb") as source:
        return 200, source.read(MAX_BODY + 1)


def capabilities(results, offline):
    by_command = {item["command"]: item for item in results}
    ids = by_command.get(3002, {}).get("advertised_ids")
    queries = {str(item["command"]): {
        "platform_documented": True,
        "advertised": item["command"] in ids if ids is not None else None,
        "device_evidence": "observed_query_reply" if not offline and item["outcome"] == "ok" else "unknown",
        "result": item["outcome"],
    } for item in results}
    return {
        "queries": queries,
        "advertised_ids": ids,
        "project_version": by_command.get(3012, {}).get("project_version"),
        "operational": dict.fromkeys((
            "recording_status", "recording_settings", "rtsp", "record_and_stream",
            "sta", "wifi_autostart", "storage", "file_management", "clip_protection",
            "clock_sync", "thermal_telemetry",
        ), "unknown"),
        "operational_reason": "Phase 1A queries do not exercise these behaviors.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    offline = modes.add_parser("offline", help="read local XML fixtures; no network")
    offline.add_argument("--fixtures", type=Path, default=Path(__file__).parent / "tests" / "fixtures")
    live = modes.add_parser("live", help="run only after the owner approves the bench gate")
    live.add_argument("--ip", type=camera_ip, required=True)
    live.add_argument("--confirm-bench", action="store_true", required=True,
                      help="confirm SJ6 Legend identity, isolated AP and stable bench setup")
    live.add_argument("--version-only", action="store_true", help="query only 3012")
    live.add_argument("--menu-version", type=menu_version_number,
                      help="check whether a 3012 String exactly matches the camera menu version")
    for mode in (offline, live):
        mode.add_argument("--out", type=Path, required=True, help="new report directory")
    args = parser.parse_args(argv)
    try:
        args.out.mkdir(parents=True, exist_ok=False)
        if args.mode == "offline":
            def load(command):
                return replay(args.fixtures, command)
        else:
            def load(command):
                return fetch(args.ip, command)

        report = {
            "schema_version": 1,
            "source": "offline_replay_unverified" if args.mode == "offline" else "live_probe",
            "captured_utc": datetime.now(timezone.utc).isoformat(),
            "transport": "local files; HTTP 200 simulated" if args.mode == "offline" else "HTTP TCP/80",
        }
        results = []
        commands = (3012,) if args.mode == "live" and args.version_only else QUERIES
        menu_version = args.menu_version if args.mode == "live" else None
        for command in commands:
            result, xml = collect(command, load, menu_version)
            if xml is not None:
                name = f"{command}.sanitized.xml"
                (args.out / name).write_text(xml, encoding="utf-8")
                result["sanitized_xml"] = name
            results.append(result)
        report["results"] = results
        report["capabilities"] = capabilities(results, args.mode == "offline")
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except OSError:
        parser.exit(2, "Could not create or save the report. Use a fresh writable output directory.\n")
    for result in results:
        print(f"{result['command']}: {result['outcome']}")
    print("Saved report.json and any sanitized XML in the requested output directory.")
    return int(any(item["outcome"] != "ok" for item in results))


if __name__ == "__main__":
    raise SystemExit(main())
