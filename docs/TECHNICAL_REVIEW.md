# TECHNICAL_REVIEW.md — SJ6 Automotive Edition V1.4 (Phase 0)

Date: 2026-11-28  
Scope: Final pre-hardware technical review of V1.4 requirements, confirmed owner decisions (`Q01–Q14` and 9 conditional fallbacks), Windows host environment findings, and remaining technical dependencies/limitations prior to live SJ6 Legend testing.

> **Epistemic rule:** All camera hardware, firmware, API, RTSP, Wi-Fi STA/AP, and iPad jailbreak facts remain **UNVERIFIED / UNKNOWN** until observed on the actual devices and recorded in `DEVICE_EVIDENCE.md`.

---

## 1. Consistency Audit of Confirmed V1.4 Requirements (All 22 Owner Selections)

All 14 preference items (`Q01–Q14`) and 9 conditional fallback policies (`L01`, `L02`, `L03`, `L05`, `L07`, `L12`, `L13`, `L14`, `L16/Q11`) in `OWNER_DECISIONS.md` are internally consistent and form a coherent architecture:

- **Deployment model:** Standalone native iPad app (`Jeep Dash`), manual rear-view activation button, no extra hardware purchases, no modifications to installed Showcase, Share, ChargeLimiter, or Shortcuts.
- **Operating & mounting separation:** Three operating modes (`Dash Cam`, `Rear Cam`, `Dual Mode`) persisted across reboots (remember last selected mode), orthogonal to two persistent manual mounting presets (`Front`, `Rear`) that govern viewer-only rotation/mirror/crop/guidelines without altering recorded footage by default.
- **Recording integrity & UX policies:**
  - User-selectable recording quality profiles + configurable recording audio + configurable alerts (with critical stale-feed/recording errors always visible).
  - Date/time + collision-free unique sequence filenames (with invalid-RTC fallback).
  - Protected-clip exhaustion stops recording and shows a persistent warning (never auto-deletes protected clips).
  - Remote SD management allows view, download, protect, and single-item confirmed deletion of eligible finalized unprotected clips while parked (no formatting, no bulk erase, no ambiguous retries).
  - Settings requiring recording interruption ask explicit confirmation, finalize active clip, apply + read back, and automatically resume + verify recording if it was active beforehand.
- **Risk-controlled fallback ladder:** Software/configuration optimizations first (`L02`, `L05`, `L14`), offline minimal firmware investigation with strict recovery gates if STA/auto-Wi-Fi fails (`L01`, `L03`), safe fallback to stock firmware + client app if rebuild/recovery is unsafe (`L07`), and offline Showcase integration research only if switching causes CarPlay disconnects (`L12`).

No contradictions were found among the 22 confirmed decisions.

---

## 2. Host Environment Findings (Observed on Windows Development PC)

Observed during Phase 0 environment inspection:

| Component | Observed Status | Evidence / Impact | Mitigation in Phase 1A |
|---|---|---|---|
| Python 3.14.6 | **Installed (PATH shadowed)** | `%LOCALAPPDATA%\Python\bin\python.exe` reports `Python 3.14.6`, **but** `%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe` (Windows Store App Execution Alias) comes first in `PATH` and fails with `The file cannot be accessed by the system`. | Ship `run_analyzer.ps1` wrapper that automatically resolves a working Python 3.11+ executable; document explicit path in runbook. |
| FFmpeg / `ffprobe` | **Installed (v9.0.2)** | `ffprobe version 9.0.2-full_build-www.gyan.dev` is available on `PATH`. | Optional read-only RTSP stream inspection works out-of-the-box without installing extra packages. |
| `curl.exe` | **Installed** | `C:\Windows\System32\curl.exe` present. | Fallback manual capture workflow in `START_HERE.md` works directly. |
| VLC Media Player | **Not found in default path** | Neither `C:\Program Files\VideoLAN\VLC\vlc.exe` nor `(x86)` exists. | Runbook provides `ffprobe` / `ffplay` commands (using installed FFmpeg) in addition to optional VLC instructions. |
| Git | **Installed (v2.55.0)** | `git version 2.55.0.windows.2`; folder not yet initialized as a Git repo; `user.name`/`user.email` not set globally. | Preserve baseline cleanly; document optional local Git init in runbook without fabricating author identity. |

---

## 3. Remaining Technical Dependencies & Potential Limitations

None of the items below require changing agreed V1.4 requirements today; all are tracked for empirical verification in Phases 1A–5. Where a future trade-off is not yet covered by the 9 confirmed fallbacks, it is explicitly marked.

### TD-01 — Battery-less Offline Sequence/Loop Bug Cannot Be Fixed Purely by an iPad App
- **Dependency:** With the internal battery removed, the camera boots and records autonomously before any iPad/Wi-Fi connection exists (`PROJECT.md` §3, §5). An iPad app can sync time and manage files only *after* Wi-Fi connects.
- **Implication:** Resolving RTC-reset filename collisions and premature loop overwrites during offline cold boots requires either:
  1. An official newer SJCAM SJ6 Legend firmware revision that already fixes the bug (verify via `cmd=3012` in Phase 1A and official SJCAM release notes), **or**
  2. Minimal camera firmware modification in Phases 5–6 (strictly gated by exact hardware revision, stock image, unpack/repack reproducibility, and verified recovery per `L07`).
- **Status:** Evidence-dependent (awaits Phase 1A `cmd=3012` firmware string + Phase 1B/2 reproduction on spare SD).

### TD-02 — Wi-Fi Radio Band Compatibility with Share Hotspot (2.4 GHz vs. 5 GHz)
- **Dependency:** NT96660-generation action cameras (SJ6 Legend class) typically include a 2.4 GHz-only Wi-Fi radio. Meanwhile, wireless CarPlay / Share hotspot configurations on iPad may operate on 2.4 GHz or 5 GHz.
- **Implication:** Even if STA mode (`3032`/`3033`/`3018`) is supported by camera firmware, a 5 GHz-only Share hotspot would prevent the camera from seeing or joining Share. Conversely, running Share on 2.4 GHz must be verified not to degrade Showcase CarPlay latency or Uconnect Bluetooth audio (`N02`).
- **Status:** Evidence-dependent (record Share hotspot band in `DEVICE_EVIDENCE.md`; test in Phase 3).

### TD-03 — Coupled Recording & Streaming Quality (`L04`, Not Yet Pre-Decided)
- **Dependency:** Novatek platform documentation (`REFERENCES.md`) shows that starting/stopping movie recording interrupts RTSP streams, and on some stock firmwares live-stream resolution/bitrate is coupled to the main recording profile or fixed by the firmware encoder pipeline.
- **Implication:** While `L02` covers simultaneous-mode failure (reduce streaming quality first), if stock firmware does not allow independent stream quality adjustment (`L04`), we will present measured options (shared quality vs. separate modes vs. Phase 5 firmware research) after Phase 1B/2 evidence.
- **Status:** Evidence-dependent (awaits Phase 1B/2 live camera results).

### TD-04 — Remote Clip Protect/Lock API Availability (`Q12` / `L11`)
- **Dependency:** Community Novatek command catalogs commonly document file listing (`3015`) and single-file deletion (`4003`), whereas remote HTTP read-only/protect toggling (`RO` flag) is frequently absent from stock SJCAM Wi-Fi APIs even when physical button / G-sensor protection exists on-camera.
- **Implication:** If `cmd=3002` and Phase 1B testing show no remote protect/unprotect endpoint, remote protection cannot be safely faked; we will report evidence and request owner direction (`L11`) before Phase 4/7 UI implementation.
- **Status:** Evidence-dependent (Phase 1A `3002` gives initial advertisement signal; Phase 1B verifies behavior).

### TD-05 — iPhone GPS / Speed Data Path to Standalone Wi-Fi iPad (`Q09` / `L18`)
- **Dependency:** The iPad 7 Wi-Fi lacks an internal GPS chip. Showcase CarPlay does not expose raw iPhone GPS telemetry to independent third-party iPad apps (`Jeep Dash`), and `Q08` excludes external GPS hardware.
- **Implication:** To satisfy `Q09` ("Add if possible using iPhone") without violating `Q08` or modifying Showcase, Phase 7 would need a lightweight user-authorized local sender on the iPhone (e.g., an iOS Shortcut / companion sender transmitting location over the Share local network to `Jeep Dash`), or else gracefully omit GPS/speed per `L18`.
- **Status:** Deferred to Phase 7 (non-blocking for Phases 0–4; requires no decision until core camera/iPad MVP is proven).

### TD-06 — Exact SJ6 Legend Hardware Revision, Bootloader & Recovery Path (`L07`)
- **Dependency:** SJCAM shipped multiple hardware/LCD/sensor revisions across the SJ6 Legend lifecycle. Flashing a mismatched firmware image on a battery-less camera carries high brick risk.
- **Implication:** Exact firmware string (`cmd=3012`), menu version/date, and physical label/revision must be captured first; official matching stock image + SHA-256 + verified recovery mechanism are mandatory prerequisites before any Phase 5/6 firmware work is considered.
- **Status:** Evidence-dependent (starts in Phase 0/1A with zero camera writes).

### TD-07 — iPadOS 18.7.10 Native Build Toolchain & arm64 RTSP Player Stack (`L15`)
- **Dependency:** Developing and packaging a native arm64 UIKit/Objective-C app (`Jeep Dash`) for iPadOS 18.7.10 (rootless palera1n presumed, unverified) requires either WSL2 Ubuntu + Theos + legitimate iOS SDK or a Mac with Xcode/Theos, plus a license-compatible arm64 low-latency RTSP/H.264 player stack (e.g., VideoToolbox + minimal RTSP/RTP parser or FFmpeg/MobileVLCKit).
- **Implication:** Windows alone handles Phases 0–3 cleanly; Phase 4 native compilation will verify toolchain availability before claiming any `.deb`/`.ipa` build.
- **Status:** Deferred to Phase 4 (non-blocking for Phases 0–3).

---

## 4. Minor Implementation Proposals (No Requirement Change Needed Today)

Per `OWNER_DECISIONS.md` ("Confirmed constraints and scope"), three minor implementation defaults remain provisional until Phase 4/6/7 review and do **not** block Phase 0/1A:
1. Invalid-RTC filename fallback prefix: `UNKNOWN_000129.MP4` (format `YYYYMMDD_HHMMSS_NNNNNN.MP4` when clock valid).
2. Mounting profile defaults: Front = mirror OFF, guidelines OFF; Rear = mirror ON, guidelines OFF until calibrated.
3. Exact camera-side vs. iPad-side persistence split for mounting profiles (viewer-only transforms stay on iPad so they survive regardless of camera firmware).

---

## 5. Phase 0 / 1A Gate Summary

- **No agreed requirements were changed.**
- **No owner decision is blocking Phase 0 or Phase 1A.**
- **Next required owner action:** Follow `docs/TEST_RUNBOOK_PHASE1A.md` to capture baseline inventory (`DEVICE_EVIDENCE.md`) and run the read-only analyzer (`3012` and `3002` only) against the actual SJ6 Legend.
