# SJ6 Automotive Edition V1.4 handoff

## Current checkpoint · 1 December 2026, Muscat time

### Paste into the new chat

```text
Continue building the Jeep Dash iPad app from HANDOFF.md in
<path-to-repo>

Read AGENTS.md, HANDOFF.md, PROJECT.md, OWNER_DECISIONS.md, and inspect the
approved UI mockup at docs/ui-concepts/jeep_dash_fullwidth_carplay_blue_concept.jpg.

Live SJ6 RTSP streaming is now verified working on my iPad 7 with Jeep Dash 0.1.7-1
using AVSampleBufferDisplayLayer (AVSampleBufferVideoRenderer). Keep that working
renderer intact and build the approved Full-Width Bottom Dock + CarPlay Blue UI
around it (viewer-only controls first; keep unverified camera commands disabled
with clear reasons; never add fake telemetry or modify Showcase/Share/Shortcuts).
Build and upload the next rootless Sileo .deb to my private GitHub repo
(Aboodboudi/jeep-dash-ipad-build) as a pre-release so I can download it on the iPad.
```

### Goal

Build the **Jeep Dash native landscape iPad UI** on top of the now-working **`0.1.7-1` live RTSP streaming engine** (`AVSampleBufferDisplayLayer` / `AVSampleBufferVideoRenderer`), matching the owner's approved **Full-Width Bottom Dock + CarPlay Blue** design ([docs/ui-concepts/jeep_dash_fullwidth_carplay_blue_concept.jpg](docs/ui-concepts/jeep_dash_fullwidth_carplay_blue_concept.jpg)).

Keep all project safety rules intact:
- **Zero camera writes or unverified commands** in this UI phase; keep the camera connection read-only RTSP (and optional read-only `HTTP 2016` recording check only if explicitly scoped and proven non-disruptive).
- **Never regress from `AVSampleBufferDisplayLayer` back to direct `VTDecompressionSession`** (direct `VTDecompressionSession` fails with `callback -12911` on this rootless iPad even on synthetic `PTS 0/90000` frames).
- **Truthful status only:** never display simulated/fabricated telemetry (no fake SD space, temperature, battery, speed, or `REC`), never present a stale frame as live, and keep `"Supplemental view. Check your surroundings directly."` visible.
- **No changes** to Showcase, Share, ChargeLimiter, Shortcuts, or Apple security mechanisms.

### Current verified baseline

| Area | Status |
|---|---|
| Camera firmware | **Bench verified.** Battery-less SJCAM SJ6 Legend v1.4.9 with **L03 v6** (`b29b41adfcf3f00d76de61b80f8e4c6fe3186a17a82e02c7b1e0be2979448855`) and `AUTOWIFI` marker. 3/3 hands-off cold boots (including after abrupt power cuts) started Wi-Fi AP, live RTSP, and continuous 3-minute Car Mode loop recording. |
| Camera stream | **Verified on Windows and iPad 7.** Direct AP at `192.168.1.254`, RTSP/TCP at `rtsp://192.168.1.254/sjcam.mov`, H.264 640 × 360 @ ~30 fps, aggregate control `/stream0/svc0//`, media track `/stream0/svc0/track1`, 3 s `GET_PARAMETER` keepalive. |
| iPad environment | Owner-confirmed **iPad 7 Wi-Fi (A10, 10.2-inch 4:3)**, **iPadOS 18.7.10**, **rootless palera1n** and **Sileo**. Installs to `/var/jb/Applications/JeepDash.app`. |
| Jeep Dash `0.1.7-1` | **Working live on iPad 7 (owner confirmed 1 Dec 2026).** Native `AVSampleBufferDisplayLayer` (`AVSampleBufferVideoRenderer`) decodes and displays live SJ6 video cleanly. Built in Xcode 16.4 run `46698212572`, packaged in Sileo run `46698433141`, SHA-256 `c289299e9744847a1330e36225280838d500bfe58d1295bda762b4b0f68d8fd8`, private release `https://github.com/Aboodboudi/jeep-dash-ipad-build/releases/tag/v0.1.7-1`. |
| Minor startup polish to include | On first cold press of Rear View, `showBlank:` calls async `flushWithRemovalOfDisplayedImage:YES completionHandler:nil` right before `[session start]`. Harden cold-start flush ordering (wait for flush or avoid flushing an already-idle renderer on fresh start) so first-tap open never needs a Refresh. |
| Separate later milestones | Formal parked bench timings (first-frame time, Wi-Fi-drop blanking <=500 ms, 3× open/close, finalized SD clip check), verified read-only `HTTP 2016` REC badge / `HTTP 3015` parked clip browser, and Share/STA wireless CarPlay coexistence remain separate gated tracks. |

### Approved Jeep Dash UI specification

- **Visual reference (UI concept mockup — simulated data):** [docs/ui-concepts/jeep_dash_fullwidth_carplay_blue_concept.jpg](docs/ui-concepts/jeep_dash_fullwidth_carplay_blue_concept.jpg)
- **Layout (10.2-inch landscape, 4:3):**
  1. **Slim single-row top header bar:**
     - Left: `Jeep Dash` title.
     - Center: compact dark graphite status pills — live connection state (Apple green `#30D158` dot when streaming, neutral/amber when disconnected/reconnecting), truthful `REC` pill (only red `#FF453A` when verified from camera; otherwise `REC: Unknown` / unverified), and current local `Mount` / `Mode` pill.
     - Right: **Low-Glare** moon toggle button + **Return to CarPlay** button (with CarPlay-style icon).
  2. **Edge-to-edge full-width live video canvas (~74% screen height, zero side rails):**
     - `AVSampleBufferDisplayLayer` (`AVLayerVideoGravityResizeAspect`, 16 pt rounded corners, pure black frame).
     - Subtle floating top-left badge when live: `LIVE · Mirrored (Viewer Only)` (or `LIVE · Unmirrored` when mirror is off).
     - Optional **static calibrated parking guidelines** overlay (thin translucent green/amber/red trapezoid lines — **viewer-only, no dynamic steering curves, no uncalibrated distance numbers**).
     - Centered footnote directly beneath video: `"Supplemental view. Check your surroundings directly."`
     - Immediate blanking (`_video.hidden = YES` + `flushWithRemovalOfDisplayedImage:YES`) on stale watchdog (`>= 450 ms`), disconnect, Refresh, Close View, backgrounding, or decode error.
  3. **Chunky 8-button horizontal bottom command dock:**
     - **Primary filled button (`#0A84FF` Apple System Blue, white icon/text):** `Rear View` / `Close View`
     - **Action buttons (`#21242C` dark graphite, subtle `#2F3540` border):** `Refresh`, `Protect Clip` *(disabled with reason until camera lock API is verified)*
     - **Viewer-only toggle buttons (`#21242C` fill, `#0A84FF` border + blue `On` text when active):** `Guides: On/Off`, `Mirror: On/Off`
     - Subtle vertical divider, then **3 parked/utility buttons (`#21242C`):** `Clips` *(parked-only; shows unavailable/pending verification notice until camera file API is approved)*, `Settings` *(Mounting Profiles Front/Rear, viewer rotation/mirror/crop, guideline calibration, display theme / low-glare, on-demand vs continuous preview preference)*, `Status` *(Diagnostics sheet: live RTSP/session state, resolution/profile/level, frame freshness/count, verified vs unverified capability matrix, no fake telemetry)*.
- **Color palette (CarPlay dark graphite + Apple Blue):**
  - Background: `#14161B`
  - Elevated buttons / pills / cards: `#21242C` with 1 px `#2F3540` border
  - Primary accent & active toggle outline/text: `#0A84FF`
  - Connected dot: `#30D158` · Verified REC dot: `#FF453A` · Warning/pending badge: `#FF9F0A`
  - Low-glare mode: dimmed contrast / night-safe brightness tint while keeping critical warnings legible.
- **Persistence (local `NSUserDefaults`, survives app relaunch):**
  - Separate persistent **Front Mount** and **Rear Mount** profiles (Q14), independent of operating mode.
  - Defaults: Front Mount (`mirror = OFF`, `guides = OFF`), Rear Mount (`mirror = ON`, `guides = OFF` until calibrated).
  - Never mirror/alter recorded SD footage.

### Fast Windows → GitHub Actions → iPad Sileo build loop

- **Private builder repo:** `https://github.com/Aboodboudi/jeep-dash-ipad-build` (verified private; push **only** `jeep-dash/` and `.github/workflows/` — never push `evidence/`, firmware, credentials, or owner photos).
- **Local tools on this Windows host:**
  - GitHub CLI: `C:\Program Files\GitHub CLI\gh.exe` (already authenticated)
  - Python 3: `py -3` (`python` is the Windows Store alias)
  - Offline analyzer regression suite: `py -3 -m unittest discover -s tests` (31 tests)
- **Version bump checklist for each release (e.g. `0.2.0` / build `9` / `0.2.0-1`):**
  1. `jeep-dash/App/Info.plist` (`CFBundleShortVersionString`, `CFBundleVersion`)
  2. `jeep-dash/Packaging/rootless/control` (`Version`)
  3. `.github/workflows/jeep-dash-rootless.yml` (asserts plist version/build and `.deb` filename/version)
  4. `jeep-dash/README.md` (`.deb` filename reference)
  5. If adding new `.m` files or frameworks, register them in `jeep-dash/JeepDash.xcodeproj/project.pbxproj`.
- **Cloud build & release commands:**
  1. Push viewer branch to `Aboodboudi/jeep-dash-ipad-build`.
  2. `& 'C:\Program Files\GitHub CLI\gh.exe' workflow run jeep-dash-ios.yml --repo Aboodboudi/jeep-dash-ipad-build --ref <branch>`
  3. Watch run -> note `<ipad_run_id>` -> run:
     `& 'C:\Program Files\GitHub CLI\gh.exe' workflow run jeep-dash-rootless.yml --repo Aboodboudi/jeep-dash-ipad-build --ref <branch> -f ipad_build_run=<ipad_run_id>`
  4. Download `JeepDash-rootless` artifact into `evidence/jeep-dash-cloud-build/run-<pkg_run_id>/`, verify SHA-256 + Debian metadata + `Info.plist` + arm64 `LC_CODE_SIGNATURE`.
  5. Publish pre-release on `Aboodboudi/jeep-dash-ipad-build` with `.deb` + `SHA256.txt` attached so the owner downloads directly in Safari on the iPad and installs via Sileo.

### Active viewer files & decode history summary

| File | Purpose |
|---|---|
| [jeep-dash/App/SJ6Preview.h](jeep-dash/App/SJ6Preview.h) & [SJ6Preview.m](jeep-dash/App/SJ6Preview.m) | Read-only RTSP/TCP session (`192.168.1.254:554`), SDP aggregate/track resolution, RTP/FU-A/STAP-A H.264 reassembly, zero-based PTS + wrap handling, `CMSampleBufferRef` emission (`DisplayImmediately`, `NotSync`), `requestKeyframe`. |
| [jeep-dash/App/main.m](jeep-dash/App/main.m) & [PreviewTiming.h](jeep-dash/App/PreviewTiming.h) | `JeepDashSampleDisplayView` (`AVSampleBufferDisplayLayer` / `AVSampleBufferVideoRenderer`), mirroring, stale watchdog (`450 ms`), open timeout (`6 s`), error reporting, and current minimal prototype UI (ready to upgrade to the approved Full-Width Bottom Dock + CarPlay Blue UI). |
| [jeep-dash/App/SJ6RTSPTargets.h](jeep-dash/App/SJ6RTSPTargets.h) | Same-camera URI validation and aggregate/track URI resolution. |
| [jeep-dash/tests/preview_decode.m](jeep-dash/tests/preview_decode.m), [rtsp_targets.m](jeep-dash/tests/rtsp_targets.m), [preview_timing.c](jeep-dash/tests/preview_timing.c) | macOS 15 CI tests: 7 timing checks, 8 RTSP target checks, 640 × 360 fragmented IDR/P + High 5.1 RTP wrap + `AVSampleBufferVideoRenderer` enqueue checks. |
| [jeep-dash/JeepDash.xcodeproj/project.pbxproj](jeep-dash/JeepDash.xcodeproj/project.pbxproj) | Xcode 16.4 arm64 iPad target (iOS 17.0+, links `AVFoundation`, `CoreMedia`, `CoreVideo`, `CoreImage`, `Network`, `QuartzCore`, `UIKit`, `VideoToolbox`). |
| [jeep-dash/Packaging/rootless/](jeep-dash/Packaging/rootless/) & [.github/workflows/](.github/workflows/) | Rootless palera1n Sileo package metadata/scripts (`ldid` v2.1.5-procursus8 + `dpkg-deb`) and cloud build workflows. |

**Version history (`0.1.0-1` → `0.1.7-1`):**
- `0.1.0-1` → `0.1.1-1`: Fixed RTSP 404 by using SDP aggregate `/stream0/svc0//` for PLAY/GET_PARAMETER/TEARDOWN and `/stream0/svc0/track1` for SETUP.
- `0.1.2-1`: Split Local Network / RTSP / RTP arrival diagnostics; confirmed RTP packets reached the iPad.
- `0.1.3-1` → `0.1.6-1`: Isolated `VTDecompressionSession` `submit 0 · callback -12911` (`kVTVideoDecoderMalfunctionErr`) on both live SJ6 and 90-byte synthetic High 5.1 IDRs even at `PTS 0/90000`, while iPad Files played the identical 90-byte IDR cleanly.
- `0.1.7-1`: Switched to native **`AVSampleBufferDisplayLayer` (`AVSampleBufferVideoRenderer`)** — **live SJ6 video works cleanly on the owner's iPad 7**.

---

## Earlier handoff and firmware history

The entries below preserve earlier investigation checkpoints and firmware work. Use the 1 December 2026 checkpoint above for active Jeep Dash UI work.

**Updated 28 November 2026, Oman time.** The active objective is to get the owner's working SJ6 Legend to **join the iPad's existing Share hotspot as a Wi-Fi client** so Jeep Dash and wireless CarPlay can eventually coexist. Continue the camera-side investigation offline. Direct AP is a working Windows bench baseline. The owner explicitly wants the Share client-mode option pursued, including a minimal firmware change if the evidence supports it.

## Earlier paste template (firmware / STA track)

```text
Continue SJ6 Automotive Edition V1.4 from HANDOFF.md in
<path-to-repo>

Use this checkout and its local evidence/ directory. Read AGENTS.md, HANDOFF.md,
OWNER_DECISIONS.md, PROJECT.md, PHASES.md, TEST_MATRIX.md, DEVICE_EVIDENCE.md,
START_HERE.md and the relevant IMPLEMENTATION_LOG.md entries.

The active goal is to make my SJ6 Legend join the iPad Share hotspot. Continue
the offline v1.4.9 station-mode investigation from the latest Wi-Fi window
routing work. Start with the next checkpoint in HANDOFF.md. I am willing to
consider an experimental patch, but keep camera changes behind the applicable
gates. Do not flash, write configuration, place update files on the SD card,
start another one-hour run, or build/install anything on the iPad. I operate
the camera's recording button.
```

## Device and owner decisions

- Working SJCAM **SJ6 Legend**, HDMI present, battery removed, stable bench power used for live checks. Exact board and LCD revision are unknown. The visible label only says SJ6 Legend. The Version screen shows **V1.4.9, October 30, 2017, SJCAM**. This date is separate from the camera clock.
- Target is the owner's iPad 7 Wi-Fi with iPadOS 18.7.10, palera1n, Showcase and Share. Jailbreak layout and installed app versions remain unverified. iPhone audio stays on Uconnect. Preserve the existing iPad, vehicle, Showcase, Share, ChargeLimiter and Shortcuts setup.
- Q15 is approved. On-demand Rear View is the default. Continuous preview is optional and supports Refresh. Viewer actions and recording are independent. D01 one-hour continuous preview is deferred, with its acceptance criterion intact.
- The owner clarified that the camera still works and is dedicated to this project. The owner is willing to consider a minimal experimental station patch. That discussion did not establish board identity, failed-boot recovery or a live flash go-ahead. Keep the loader untouched and preserve recordings.
- The proposed SD marker is a removable, nonpersistent opt-in for a patched application after it boots. The first trial starts in AP and requires an explicit local Join hotspot action while idle, a readable SD card and a confirmed marker. A missing or unreadable marker keeps AP. The marker does not recover a failed application boot. Automatic timeout and a separate physical return to AP are both part of the proposal.

## Verified bench results

| Check | Result |
|---|---|
| A01–A04 | Offline analyzer passed. HTTP 3012 corroborated the version. Live 3002 advertised 74 IDs. RTSP/TCP at `rtsp://192.168.1.254/sjcam.mov` decoded H.264 640 × 360, reported 30 fps. HTTP 2016 showed 0 idle and 1 recording in the observed tests. Its elapsed-time semantics remain unverified. |
| D04/D05 | Three on-demand open/close cycles and both Refresh scenarios worked on Windows during owner-controlled recording. The owner verified normal playback of the 24-second clip. Repeated Refresh requests were coalesced in the harness. |
| D02 | Real laptop Wi-Fi disconnect and manual Refresh recovery passed. With the tuned 450 ms watchdog, the idle run blanked in 451.5 ms and the recording run in 454.6 ms. The latter displayed a fresh picture 914.9 ms after Refresh on the restored route. The owner verified the 1:07 clip. Automatic reconnect and iPad behavior remain unverified. |
| D01 | Longest attempt streamed 51:11.5 before a camera-facing RTSP timeout. Sampled recording stayed active. One-hour acceptance remains incomplete and deferred. |
| N01 AP toggle | With the camera idle, the owner swiped down from the top of the rear screen and tapped Wi-Fi off and on. Windows lost and regained the AP route and 2016 returned idle before and after. Recovery from STA has yet to be verified. |
| N01 stock menu | Owner saw Wi-Fi name and password settings plus the toggle. No join-network or client-mode menu was observed. |
| F01 live identification | At 20:32 Oman time, read-only 3012 confirmed the version and date. Reviewed one-shot 3022 returned capability value 1, which the archived handler also returns as a literal. Neither read identified the board or onboard loader. Raw version strings were withheld. |

Windows was last verified on Wi-Fi source `192.168.1.33` to the camera AP at `192.168.1.254`, with Ethernet as the preferred default route. Recheck locally before any approved camera query. The production analyzer allowlist is still 3012 and 3002. The 2016 checks and reviewed 3022 observation were separate, bounded bench probes. Do not replay them automatically.

## Firmware findings

- Original supplied files are in `v1.4.9/`. Action Camera Finder is the third-party source of `SJ6CAM.bin` and `LD96660A.bin`. The regional package supplied for comparison is nested under `v1.4.9/SJCAM_SJ6_Legend_firmware_v_1.5.0/`. Treat both as offline artifacts. Firmware files and extracts stay outside Git and off the camera's SD card.
- The third-party v1.4.9 application contains the camera's version and October 30, 2017 date. Its 74-entry HTTP registration table exactly matches the device's live list. This strongly corroborates the application baseline. It does not identify the exact PCB or onboard loader.
- The v1.4.9 and v1.5.0 images both omit documented station-setup IDs 3032 and 3033 from their HTTP registration tables, and both include 3018. Their compared Wi-Fi startup branch structure matches. v1.5.0 supplied no stock workaround. v1.5.2 is listed for no-HDMI units. The two v1.5.1 packages are differentiated by LCD revision.
- v1.4.9 contains executable internal mode and credential setters. Its Wi-Fi startup event reads the mode, checks station credentials and passes the selection into the network initializer. The DHCP client path checks the outcome and reads the leased IPv4 address. Use confirmed lease acquisition as the candidate trial-success signal. The station callback codes still need interpretation.
- Existing setup events start and stop Wi-Fi, and one path posts them in sequence. The stop handler and the traced failure paths do not establish a reset to AP. Explicit AP selection is needed before recovery restart. Mode persistence across reboot remains unverified.
- The supplied application was unpacked into two BCL1 blocks. The unchanged block 0 round trip reproduced the exact firmware hash. In-memory substitutions of the stock application blocks reproduced both v1.4.9 and v1.5.0 envelopes byte for byte after offset and checksum recalculation. The negative offset test passed. Edited-image signature policy and device acceptance are unverified.
- The supplied loader has a verified outer checksum and reproducible BCL payload. Its own startup contains a conditional SD update lookup, before the main application loads. The filename and BCL1 check were traced in code. This is a plausible recovery lead. The onboard loader match, entry conditions on this board and actual failed-boot restoration remain unverified.
- The SD file metadata wrapper fails when its filesystem dispatch table is unavailable. A guarded native open/read/close sequence supplies a candidate file-check contract. The exact stat ABI, backend open flags and SD readiness relative to the chosen local action still need verification.
- The latest trace, commit `a628527`, found separate Wi-Fi Wait, Module Link and Mobile Link OK windows. The Wi-Fi key handler is associated with Mobile Link OK and branches by state. Its availability during a failed or pending STA join is unproven. Keep the original swipe-down toggle behavior and use a local return action independent of that connection screen.

## Next checkpoint

1. **Trace a reachable local Return action.** The movie UI can open Wi-Fi Wait before link success, and one background-completion branch replaces Wait with Module Link. A shared network event can then open Mobile Link OK. See the offsets and event tables in DEVICE_EVIDENCE.md. The Ux receive loops route into application dispatch and active-window hit-testing. Trace a dedicated touch control or gesture through those paths and establish coverage while association or DHCP is pending, after failure and after a lease. Keep Join hotspot separate from the stock toggle.
2. **Finish timer handoff and station-attempt ownership.** The timer callback runs from SwTimer_Task and receives a timer ID. The station DHCP callback posts a shared UI event only from its nonzero-address branch, with no trial token in the message. The DHCP receiver loads a shared callback pointer at dispatch, while stock stop waits for IPC replies. Trace the peer response producer and message ordering to establish a drain or producer-owned token. Prove timer handoff delivery to a cross-window consumer. Nine host-only tests pass for the proposed policy. Native queue delivery and generation ownership remain open.
3. **Keep hardware recovery as a separate gate.** A verified exact board/onboard loader and viable failed-boot recovery are still required. A working AP toggle, app match, archive loader trace or SD opt-in marker cannot establish that. If the evidence remains inconclusive, report the blocker. No live STA mode commands, stock reflash or patch flash from the current state.
4. **Only after the applicable gates:** test STA on a disposable 2.4 GHz hotspot before any Share coexistence test. Verify AP return, DHCP, RTSP and recording independence. Verify CarPlay and Uconnect behavior only in the separately approved phase. Leave D01 deferred and iPad build/install pending.

## Local starting points

| Path | Purpose |
|---|---|
| [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md) | Full chronology, artifact references, hashes and static trace results. Search for `F01 Wi-Fi window routing`, `read-only onboard identification`, and `archived loader pre-application ordering`. |
| [TEST_MATRIX.md](TEST_MATRIX.md) and [IMPLEMENTATION_LOG.md](IMPLEMENTATION_LOG.md) | Current pass/blocked distinctions and offline model checks. |
| `evidence/fw-audit-149/` and `evidence/fw-audit-150/` | Local audit copies, blocks and tool. NTKFWinfo 8.0 is pinned at `9c7b654628a5b8c8b5b87f705049f03aa0a9127a`. Use read-only inputs or deliberate local copies. |
| `evidence/fw-audit-149/station_trial_model.py` | Host-only Python model of temporary STA, SD opt-in, timeout, explicit AP readiness and stale callback rejection. No device I/O. |
| `evidence/fw-audit-149/verify_envelope.py` and `BclRoundTrip.cs` | In-memory stock envelope verification and BCL encoding used for the offline round trip. |
| `evidence/hardware-query-20261128-203228-961225.json` | Sanitized direct device identification results. |
| `evidence/d02-20261128-185608-261595/events.jsonl` | Tuned Windows recording and real Wi-Fi recovery retest. |
| `evidence/observe_preview_lifecycle.py` and `evidence/observe_wifi_recovery.py` | Local Q15 and D02 Windows harnesses. No production affordances or iPad implementation. |

Preserve the existing local evidence and pre-existing untracked analyzer files, docs, launchers and fixtures. The checkout contains local firmware artifacts, including archive metadata. Stage only explicitly reviewed text changes. Never stage firmware, extracts, credentials, device IDs or owner photos.

## Direct-AP Rear View and ignition startup

The owner reports that the SJ6 AP stays off after restart and requires manual activation. The proposed stock workflow requires the camera Wi-Fi toggle before Rear View can join. Treat AP availability as a prerequisite for the direct-AP route. Keep Return to CarPlay available after a failed join or stream. The approved L03 direction is offline investigation of minimal startup changes. Identify the stock startup event producer and its ordering relative to automatic recording before considering a patch. Keep this checkpoint separate from the Share STA path and preserve both investigations.

Automatic AP startup is a confirmed requirement for direct-AP Rear View. The owner cannot rely on the manual toggle. The existing Wi-Fi startup event and its background caller are mapped. Next, trace the automatic recording boot path and establish a safe ordering for AP startup and recording. See DEVICE_EVIDENCE.md and TEST_MATRIX.md.

The owner confirmed that Car Mode is already enabled and provides automatic recording. Preserve that baseline. The movie recording dispatch at block offset 0x1cc210 is a starting point for tracing Car Mode boot ordering against AP startup. See DEVICE_EVIDENCE.md.

L03 next checkpoint: trace the cold-boot producer and the value-bearing recording callback documented in DEVICE_EVIDENCE.md. Verify recording readiness and distinguish initial startup from clip rollover. Audit the AP initialization dependencies and identify a path that does not invoke the stock Wi-Fi window transition.

L03 update: callback code 6 feeds movie progress and duration-dependent UI handling. Trace native writer success and the Car Mode power-on producer next. The progress event by itself is insufficient for a one-time AP startup trigger.

L03 update: the native recorder checks for a file handle, and a save-queue caller distinguishes write success from error. Trace the save-queue media type, byte count and Car Mode state before using the successful write as an AP startup prerequisite.

L03 update (29 Nov 2026): static v1.4.9 tracing confirmed **no stock menu setting, hidden flag, or SD file** auto-starts Wi-Fi on reboot. Located the Car Mode auto-record producer in `UIFlowWndMovie_OnOpen` (`UI_GetData(0xa4)` at `0x1cb6ec` -> Shutter2 `0x1106010e` at `0x1cb918`) and the `MovieExe_OnOpen` pipeline split (`SysGetState(7) == 1` at `0x1f25c4` -> `ImageApp_NetMovie` at `0x1f2be8` for RTSP+recording vs `ImageApp_CamMovie` in normal mode). Because RTSP requires `SYS_SUBMODE_WIFI = 1` and stock Wi-Fi start stops normal-mode recording first (`0x1ca4cc` -> `0x1ca53c`), a minimal L03 boot patch would either: (a) trigger one-shot `WiFiWait` + `BKW 0x12` after `sdio wait_finish`/`NVTEVT_FILEID_RESET` in `UIFlowWndMovie_OnOpen`, start `ImageApp_NetMovie` recording via `0x1d33ec` when `UIMenuWndWiFiModuleLink` opens (which already handles movie storage/loop events and keeps recording uninterrupted when `UIMenuWndWiFiMobileLinkOK` later opens at `0x1c160c`), and fall back to normal `UIFlowWndMovie` auto-record if Wi-Fi init fails; or (b) run AP-only in normal mode if RTSP is not needed before a mode switch. Also recorded STA Return-guard (`[0x806e78dd]` AP-ready only), cross-window `0x1xxxxxxx` App inheritance (`SystemObj`/`UISetupObj`), 255-slot `Ux_PostEvent` pool bounds, and CPU2 `dhcpipc` peer at `0x8f600000` in `DEVICE_EVIDENCE.md`. F01 board/loader identity and F02 failed-boot recovery remain gating prerequisites before any firmware flash.

L03 Step 1 complete (29 Nov 2026, offline only): verified `[0x80653004]` = `PRIMARY_MODE_MOVIE` vs `[0x80656594]` = `PRIMARY_MODE_PLAYBACK` and `System_ChangeMode` (`0x1aee4c`) submode transition. Built ignored `evidence/fw-audit-149/l03_autowifi_model.py` + `test_l03_autowifi_model.py` (10/10 OK) and `l03_patch_dryrun.py` (121 MIPS instructions in dead `Set_PowerOn_Mode` cave `0x1b8480..0x1b8664`, `"A:\AUTOWIFI"` at `0x1b8680`, isolated `L03_STATE` at `0x1b86a0`, passed BCL1 decode round-trip and NVTPACK checksums, dry-run SHA-256 `366d121f15281b20b24d54336f6412846d4e913bff5cff4e50a7ff168d705553`; no file written). Ready for Step 2 (F01/F02 pre-flash safety & recovery gate).


L03 Step 2 complete (29 Nov 2026): owner acknowledged unverified PCB/LCD/failed-boot recovery risk (`OWNER_DECISIONS.md`). Hardened patch with async 500 ms `OnTimer` retry (`0x1be5c0`, 136 MIPS instructions in `0x1b8480..0x1b86a0`, `"A:\AUTOWIFI"` at `0x1b86c0`, `L03_STATE` at `0x1b86e0`), passed 11/11 model tests (`test_l03_autowifi_model.py`), built local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,081,876` bytes, SHA-256 `30b68c5ae24b68204e3922d2e40072b410f6579e03ce6567fce6ffe37467ea39`) + `AUTOWIFI` template, and independently verified all CRCs (`0xB8DB`, `0x3619`, `0xD74C`) with `NTKFWinfo.py -i`. Stock `v1.4.9/SJ6CAM.bin` and `LD96660A.bin` remain untouched. Next: owner-executed Step 3 bench flash and Step 4 acceptance/rollback checks following `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`.


L03 Step 2 v2 update (29 Nov 2026): resolved two pre-flash review findings in the local L03 build — added Hook 3c (`0x1be608`) so AP-ready does not cancel the 500 ms `UIMenuWndWiFiModuleLink` timer while recording startup/verification is active, and added `AUTOREC_VERIFYING (4)` requiring `SMediaRecFSUti_IsActFileOpen(0)` (`0x251850`) clip-open confirmation with bounded 20-tick (10 s) retry and clean `StopRec` timeout fallback. Rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,000` bytes, SHA-256 `e7d7bad0918bc19547e32583ce2dbfe38be4031a60e03365ee06f072421b36c6`), verified **43/43** landmarks, **15/15** L03 model tests, and `NTKFWinfo.py -i` CRCs (`0xB85F`, `0x2527`, `0xD74C`). Supersedes earlier v1 hash `30b68c5a...`. Bench flash (Step 3) remains NOT RUN; follow `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`.


L03 Step 2 v3 complete (29 Nov 2026): fixed both remaining review findings — (1) early client join survival across `WiFiModuleLink` ↔ `WiFiMobileLinkOK` (Hook 3d `0x1bff14`, Hook 3e `0x1bea5c`, Hook 4b `0x1bfd68`) and (2) separate per-attempt `L03_ATTEMPT_TICKS` (full 2.0 s window per `StartRec` attempt, independent of delayed readiness ticks, within the 10 s overall budget, never interrupting an already-open clip). Rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,060` bytes, SHA-256 `3d538d6228c7ffe1169de3d8f35c815a9acfa11c005fad0eba4d2991ae2313a4`), verified **49/49** landmarks, **20/20** L03 model tests, and `NTKFWinfo.py -i` CRCs (`0xB823`, `0x4997`, `0xD74C`). Supersedes v1 (`30b68c5a...`) and v2 (`e7d7bad0...`). Bench flash (Step 3) remains NOT RUN; follow `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`.


L03 Step 2 v4 ready for bench flash (29 Nov 2026): added Hook 4c (`0x1bf2c8` `KeyWIFI` OFF cancel) and `L03_TICKS <= 16` start gate (full 2.0 s window guaranteed for any started attempt). Rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,064` bytes, SHA-256 `f7aae9f653904f4a907e432adb2703b31961f366fe3619cd1d6161efe55ce761`), verified **50/50** landmarks, **22/22** L03 model tests, and `NTKFWinfo.py -i` CRCs (`0xB81F`, `0x8C00`, `0xD74C`). Supersedes v1–v3. Bench flash (Step 3) remains NOT RUN; follow `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`.


L03 v4 bench milestone & v5 ready (29 Nov 2026): confirmed on hardware that onboard loader accepts `SJCAM001.BIN` on 64 GB FAT32 (manual delete needed after flash) and v4 booted hands-off into Auto-Wi-Fi AP + live RTSP (`rtsp://192.168.1.254/sjcam.mov`, `ffmpeg` exit 0). Diagnosed `2016 = 0`: Car Mode is `FL 0x45` (not `0xa4`). Built verified v5 (`0x45 || 0xa4`, **52/52** landmarks, **23/23** L03 tests, `NTKFWinfo` CRCs `0xB807`/`0xC2D3`/`0xD74C`, SHA-256 `0bdeb4ec2102458cf542de4c22608f25bd9a0304d48bce67f9806f376bd2f95b`). Next: flash v5 as `SJCAM001.BIN` on `E:` and verify hands-off AP + RTSP + `2016 = 1` + 3-min loop recording.


L03 v5 bench finding & v6 ready (29 Nov 2026): hardware `HTTP 3015` proved v5 started hands-off Auto-Wi-Fi + live RTSP + Car Mode recording (5 real 2.7 MB MP4 clips), and `SMediaRecFSUti_IsActFileOpen(0)` falsely returned `0` under `ISF_Media`. Built verified v6 confirming active recording directly via `MovieExe_RecCB` (`0x1f3038`, `elapsed_sec >= 1`, 3 s attempt / 12 s overall budget, **54/54** landmarks, **23/23** L03 tests, `NTKFWinfo` CRCs `0xB7F3`/`0x230F`/`0xD74C`, SHA-256 `b29b41adfcf3f00d76de61b80f8e4c6fe3186a17a82e02c7b1e0be2979448855`). Next: flash v6 as `E:\SJCAM001.BIN` and confirm continuous `2016 = 1` + RTSP + 3-min loop recording.


L03 v6 hardware milestone PASSED (29 Nov 2026): on battery-less SJ6 Legend with `AUTOWIFI` on spare 64 GB FAT32 card, completely hands-off cold boot brought up Wi-Fi AP (`192.168.1.254`), live RTSP (`rtsp://192.168.1.254/sjcam.mov`, 3 s TCP `ffmpeg` exit `0`), and continuous automatic Car Mode recording (`HTTP 2016 = 1` before RTSP, after RTSP, and +5 s later). Next Step 4 bench checks: confirm 3-minute loop rollover & playable finalized clip on SD, 2 additional hands-off cold-boot repeats (3/3), and `AUTOWIFI` soft-rollback verification.


L03 v6 3-minute loop rollover PASSED on hardware (29 Nov 2026): finalized 3:00 clip `2016_0101_000056_001.MP4` (`458 MB`, `00:00:56` → `00:03:56`) + seamless rollover into `2016_0101_000357_002.MP4` (`195 MB`), `HTTP 2016 = 1`, and live RTSP `ffmpeg` exit `0`. Remaining Step 4 checks: verify local playback of `2016_0101_000056_001.MP4`, 2 more hands-off cold-boot repeats (3/3), and optional `AUTOWIFI` soft-rollback check.


L03 v6 Step 4 repeatability PASSED (3/3 hands-off cold boots, 29 Nov 2026): Boots #1–#3 (including two abrupt power cuts during active recording) all brought up Wi-Fi AP (`192.168.1.254`), live RTSP (`rtsp://192.168.1.254/sjcam.mov`, `ffmpeg` exit `0`), and automatic Car Mode recording (`HTTP 2016 = 1`, starting at `~00:00:07`, exact 3:00 finalized loop clip `_001.MP4` `458 MB` + collision-free `_002`–`_004`). Remaining optional wrap-up: verify local playback of `_001.MP4` on PC and optional `AUTOWIFI` soft-rollback check.
