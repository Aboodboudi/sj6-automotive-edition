# DEPENDENCIES_AND_LICENSES.md — Phase 0 / 1A Inventory

Last updated: 2026-11-28

## Runtime & Build Dependencies (Phase 1A Analyzer)

| Dependency | Version / Requirement | Purpose | License | Origin |
|---|---|---|---|---|
| Python Standard Library | Python 3.11+ (verified on 3.14.6) | CLI, bounded HTTP client (`urllib.request`), XML parser (`xml.etree.ElementTree`), JSON, SHA-256 (`hashlib`), IP validation (`ipaddress`), `unittest` | PSF License Version 2 | Standard Python distribution |

**Third-party Python packages:** None (0 external packages). No `pip install` or network download is required to run the analyzer or its offline test suite.

## Optional Host Utilities (Already Present on System or User-Installed)

| Utility | Observed Local Version | Purpose | License | Notes |
|---|---|---|---|---|
| `curl.exe` | Windows System32 built-in | Optional manual fallback capture of `3012` / `3002` XML | curl license (MIT/X derivate) | Invoked only manually by operator. |
| `ffprobe` / `ffplay` (FFmpeg) | `9.0.2-full_build-www.gyan.dev` | Optional read-only RTSP stream metadata check (`--rtsp-probe`) and playback verification | GPLv3 (full build) | Invoked as external CLI subprocess only when explicitly requested by operator; never linked into analyzer code. |
| VLC Media Player | Not detected in default path | Optional manual RTSP playback test | GPLv2+ | User-installed optional viewer. |

## Reference Documentation & Provenance Notes

All command IDs in `analyzer/catalog.py` are independently compiled read-only reference metadata derived from publicly documented Novatek NT9666x Wi-Fi API conventions listed in `REFERENCES.md` (Novatek NT9666x Wi-Fi Command User Guide 2016-04-06 and community command documentation). No proprietary firmware code, third-party binary, or GPL-licensed source code has been copied into this repository.
