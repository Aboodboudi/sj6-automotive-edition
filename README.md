# SJ6 Automotive Edition

[![Hardware Target](https://img.shields.io/badge/Camera-SJCAM%20SJ6%20Legend%20v1.4.9-blue)](#hardware-verification)
[![Firmware Patch](https://img.shields.io/badge/L03%20v6-Bench%20Verified%20(3%2F3)-brightgreen)](#hardware-verification)
[![Platform](https://img.shields.io/badge/Tools-Python%203%20%7C%20MIPS%20%7C%20iOS%20UIKit-informational)](#repository-structure)
[![License](https://img.shields.io/badge/License-Personal%20Use%20(No%20Modification)-red)](LICENSE)

Hands-off automotive conversion toolkit for turning a **battery-less SJCAM SJ6 Legend (Novatek NT96660, stock firmware v1.4.9)** into an automatic dash/rear camera with live RTSP streaming, paired with a read-only diagnostic analyzer and a native iPad viewer (**Jeep Dash**).

> **Legal & Safety Notice:** This repository contains **zero proprietary SJCAM or Novatek firmware binaries**. The L03 firmware patcher operates exclusively on a user-supplied, SHA-256-verified stock **SJ6 Legend v1.4.9 `SJ6CAM.bin`** image and includes two-level rollback (marker-file disable + full stock re-flash).

---

## What Problem This Solves

On stock SJCAM SJ6 Legend v1.4.9 firmware:
- Enabling **Car Mode** automatically starts recording when vehicle ignition power turns on, **but Wi-Fi stays OFF** — requiring a manual button press on the camera every time you want live RTSP preview.
- Turning **Wi-Fi ON** stops active recording and puts the camera into a waiting screen without automatically resuming Car Mode recording.

**L03 v6 (`firmware-l03/`)** solves both on real hardware with a minimal, opt-in MIPS patch:
1. When vehicle power turns on and a 0-byte **`AUTOWIFI`** marker file is present on the microSD card root, the camera **automatically boots into Wi-Fi AP mode** (`192.168.1.254`) with live RTSP (`rtsp://192.168.1.254/sjcam.mov`).
2. Once the Wi-Fi AP and `ISF_Media` (`ImageApp_NetMovie`) pipeline are ready, L03 automatically starts **Car Mode loop recording** (`FL 0x45 || 0xa4`) and confirms active recording via `MovieExe_RecCB` (`cb_code 6`, `elapsed >= 1 s`) — **before any phone or iPad connects**.
3. Live RTSP viewing and loop recording run **simultaneously**, surviving early Wi-Fi client joins, disconnects, and abrupt ignition power cuts.
4. Deleting the `AUTOWIFI` marker file immediately restores 100% stock boot behavior without re-flashing.

---

## Hardware Verification

Bench-verified on a real **battery-less SJCAM SJ6 Legend** (64 GB FAT32 microSD, Car Mode ON, 3-minute loop recording, stable 5 V USB power):

| Check | Result | Details |
|---|---|---|
| **Stock Firmware Verification** | **PASS** | `v1.4.9/SJ6CAM.bin` SHA-256 `7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901` (`4,081,668` bytes) |
| **Static MIPS Landmark Audit** | **54 / 54 PASS** | Every dispatch, Wi-Fi, Car Mode, and `ISF_Media` callback offset verified before patching |
| **Offline Policy & Analyzer Tests** | **63 / 63 PASS** | `31` analyzer tests + `23` L03 policy model tests + `9` station-trial model tests |
| **L03 v6 Rebuilt Image** | **PASS** | `4,082,108` bytes (`+440 B`), SHA-256 `b29b41adfcf3f00d76de61b80f8e4c6fe3186a17a82e02c7b1e0be2979448855`, all 3 NVTPACK checksums + BCL1 decode round-trip verified |
| **Cold Boot #1 (4+ min run)** | **PASS** | Hands-off AP + live RTSP (`ffmpeg` exit `0`) + `HTTP 2016 = 1` + exact `3:00` clip finalized (`458 MB`) + seamless rollover to clip #2 |
| **Cold Boot #2 (after power cut)** | **PASS** | Hands-off AP + live RTSP + recording started at `00:00:07` (`155 MB`), prior clips intact |
| **Cold Boot #3 (after power cut)** | **PASS** | Hands-off AP + live RTSP + recording started at `00:00:07` (`96 MB`), prior clips intact and collision-free |

> **Important Camera Menu Setting (`Auto Power Off`):** Stock SJ6 v1.4.9 does not reset its `Auto Power Off` countdown (`FL 0x3b`) while recording in Wi-Fi mode. After flashing, set **Settings → Auto Power Off → OFF** on the camera so it stays powered indefinitely even when no Wi-Fi client is connected.

---

## Repository Structure

```text
sj6-automotive-edition/
├── firmware-l03/          # Self-contained L03 v6 MIPS patch builder, BCL1 codec, landmark verifier & policy tests
│   ├── l03_patch_builder.py       # Offline dry-run verifier & NVTPACK builder (user supplies stock v1.4.9 SJ6CAM.bin)
│   ├── BclRoundTrip.cs            # Pure C# BCL1 LZ77 encoder used for NVTPACK partition 0 repack
│   ├── check_dispatch_landmarks.py # Verifies 54 stock v1.4.9 MIPS landmarks before patching
│   ├── l03_autowifi_model.py      # Host-side state-machine model of the L03 v6 cold-boot policy
│   ├── test_l03_autowifi_model.py # 23 unit tests covering cold boots, early join/disconnect, retries & manual exit
│   ├── station_trial_model.py     # Host-side model for bounded Wi-Fi STA trial fallback research
│   └── README.md                  # Technical architecture, SD flashing runbook & rollback guide
├── analyzer/              # Read-only Novatek HTTP/XML diagnostic analyzer (cmd 3012 / 3002, XXE-safe, auto-redacting)
├── tests/                 # 31 offline unit tests & XML/sanitization fixtures for the analyzer
├── jeep-dash/             # Native iPad UIKit/Objective-C rear-view RTSP viewer & rootless Sileo packaging
├── docs/                  # Technical review, capability matrix, Phase 1A runbook & L03 bench flash/rollback runbook
├── sj6_analyzer.py        # CLI entry point for read-only camera capability analysis
├── run_analyzer.ps1       # Windows PowerShell helper resolving a working Python 3.11+ interpreter
├── LICENSE                # Personal Use License (No Modification)
└── CONTRIBUTING.md        # Read-only contribution & code ownership policy
```

---

## Quick Start

### 1. Run All Offline Tests (No Camera or Firmware Required)

```powershell
# Read-only analyzer unit tests (31 tests)
python -m unittest discover -s tests -v

# L03 v6 cold-boot & station-trial state-machine tests (32 tests)
python -m unittest discover -s firmware-l03 -p "test_*.py" -v
```

### 2. Verify & Build L03 v6 From Your Own Stock v1.4.9 Firmware

Obtain the official stock **SJCAM SJ6 Legend v1.4.9** `SJ6CAM.bin` (SHA-256 `7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901`), then run:

```powershell
# 1. Verify all 54 stock MIPS landmarks (read-only)
python firmware-l03/check_dispatch_landmarks.py --stock path\to\SJ6CAM.bin

# 2. Run read-only in-memory patch assembly & round-trip verification (writes nothing)
python firmware-l03/l03_patch_builder.py --stock path\to\SJ6CAM.bin

# 3. Emit flash-ready SJCAM001.BIN + AUTOWIFI marker + SHA256.txt to a local build folder
python firmware-l03/l03_patch_builder.py --stock path\to\SJ6CAM.bin --out build\l03-v6
```

See **[firmware-l03/README.md](firmware-l03/README.md)** and **[docs/L03_BENCH_FLASH_AND_ROLLBACK.md](docs/L03_BENCH_FLASH_AND_ROLLBACK.md)** for the full flashing procedure (including why the SJ6 onboard loader requires the filename **`SJCAM001.BIN`** and why you must delete it after flashing) and rollback steps.

### 3. Read-Only Camera Diagnostics (`analyzer/`)

Connect to your SJ6 Legend Wi-Fi AP (`192.168.1.254`) and run a strictly read-only capability query (`cmd=3012` and `cmd=3002` only — zero camera writes):

```powershell
python sj6_analyzer.py --ip 192.168.1.254
```

---

## Safety & Design Principles

- **Opt-in by default:** L03 cold-boot auto-Wi-Fi only activates when a 0-byte `AUTOWIFI` marker exists on the microSD card root. Remove the file for instant stock boot behavior.
- **No bootloader changes:** `LD96660A.bin` is never modified or flashed. Only NVTPACK partition 0 is patched with verified 16-bit checksums and 32-byte D-cache/I-cache line isolation.
- **Read-only diagnostics:** The Python analyzer enforces an allowlist of read-only commands, disables HTTP redirects, blocks XXE/DTD payloads, and redacts sensitive fields automatically.
- **Reversible rollback:** Reflashing stock v1.4.9 `SJ6CAM.bin` (renamed to `SJCAM001.BIN` on FAT32 microSD) restores factory firmware cleanly.

---

## Documentation

- [firmware-l03/README.md](firmware-l03/README.md) — L03 v6 MIPS patch architecture, build steps, flashing & rollback
- [docs/L03_BENCH_FLASH_AND_ROLLBACK.md](docs/L03_BENCH_FLASH_AND_ROLLBACK.md) — Hardware bench flash runbook & recorded verification results
- [docs/CAPABILITY_MATRIX.md](docs/CAPABILITY_MATRIX.md) — Observed Novatek HTTP/XML command & RTSP capability matrix
- [docs/TECHNICAL_REVIEW.md](docs/TECHNICAL_REVIEW.md) — Pre-implementation architecture & safety review
- [jeep-dash/README.md](jeep-dash/README.md) — Native iPad rear-view RTSP viewer & rootless Sileo packaging notes
- [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md) — Chronological hardware test & firmware audit log

---

## License & Ownership

Copyright © 2026 **Aboodboudi**. All Rights Reserved.

Licensed under the **[Personal Use License (No Modification)](LICENSE)**:
- Anyone may download, build, and use this project for **personal, non-commercial use**.
- **No one other than `Aboodboudi` is permitted to modify, alter, or redistribute modified versions of this code.**
