# PROJECT.md — SJ6 Automotive Edition / Jeep Dash
Version 1.4 — technical specification, 28 Nov 2026

## 1. Baseline and goal
Owner has SJ6 Legend without a battery; external power starts camera and recording. Clock and sequence reset, loop recording may overwrite existing clips despite free space, missing videos occur. Loss of the final unfinalized clip on abrupt power failure is acceptable; loss of earlier completed recordings is not. The target iPad runs Showcase/Share with iPhone providing CarPlay/navigation and Bluetooth audio to Jeep Wrangler JL 2020 Uconnect. Preserve existing working power management. Unknown: camera firmware version, exact board/flash/LCD revision, RTSP path, API behavior, Wi-Fi client support, simultaneous record/stream behavior, recovery mechanism. Do not infer any of these from chipset alone.

## 2. Deliverables
A. Windows SJ6 Analyzer (read-only initial CLI, capability report, optional stream metadata and later controlled test runner). B. Jeep Dash native iPad application (mock first, stock camera adapter, local camera control, video and file browser). C. Optional minimal SJ6 firmware patch set, only if justified by proven gaps; no full rewrite by default. D. Device compatibility matrix, reproducible build, rollback/runbook and test evidence.

## 3. Profiles
| Feature | Dash Cam | Rear Cam | Dual Mode |
|---|---|---|---|
| Local SD loop recording | On | Off | On |
| Wi-Fi control | On by default, offline optional | On | On |
| RTSP preview | Off until requested, if verified | On demand by default; optional continuous | On demand by default; optional continuous |
| Live view mirror | Viewer only, optional | On by default | On by default |
| Recording audio | User choice | N/A | User choice |
| Stream audio | Off | Off | Off |
| Screen sleep | Configurable | Configurable | Configurable |
| Auto reconnect/time sync | If network available | On | On |
| Restore saved profile | Yes | Yes | Yes |

Persist separate recording/stream settings and last selected profile. Desired mode and actual camera state are separate. If remote change fails or disconnects, reconcile on return; do not claim success. In offline mode explain that remote mode switching requires physical Wi-Fi activation. On boot start recording in recording profiles independent of network or time sync. In Dual Mode keep recording if viewer closes or network drops, throttle/stop stream if overload is detected, and visibly report degraded state. A single camera has one viewing direction; rear mount means rear-facing dashcam in Dual Mode.

## 4. Architecture
Stock SJ6 camera -> documented local HTTP adapter for commands and telemetry; RTSP for live video. Share creates a local DHCP network; iPhone and camera join it only if compatible. Camera IP is discovered via known DHCP lease or manually entered, not assumed fixed in STA mode. Avoid broad scans. iPad camera app is independent of Showcase; begin with manual app switch and verify CarPlay reconnection and audio. Native app switching or supported multitasking may be tested; investigate Showcase integration only if disconnections occur (L12); installed Showcase remains unchanged pending explicit approval. No claim that third-party CarPlay apps can display arbitrary camera views. Standalone direct-AP mode is a development fallback; it can interrupt CarPlay. No additional hardware, including a bridge, is in scope. If STA fails, investigate minimal firmware modification offline first (L01), then ask the owner if a new trade-off arises.

## 5. Recording and storage integrity
- Recover highest valid sequence from existing filenames, persistent journal and card identity, without needing a clock. Preferred date/time plus unique sequence, e.g. 20261128_093520_000128.MP4; proposed invalid-clock fallback UNKNOWN_000129.MP4 (confirm naming details). Handle legacy files, gaps, wrap, replaced/full/read-only SD cards, invalid directory entries and interrupted journal writes. Never overwrite an existing path; use exclusive creation or equivalent if supported. Avoid high-frequency flash writes; use a tested atomic/journal scheme. Keep sequence collision prevention independent of timestamps.
- Delete only the oldest eligible finalized unlocked clip when space is required, not simply after reboot. Preserve protected clips; when no eligible unprotected finalized files remain and storage is insufficient, stop recording and warn (Q11/L16). No automatic protected deletion or unapproved quota. Never auto-format. Test with disposable SD card. No claim of atomicity until filesystem behavior measured.
- Prefer native recording container and segmentation; test 1/3/5-minute durations where supported. Investigate recoverable container only if native hardware pipeline permits; retain last-segment loss tolerance, never promise zero loss. Record clip gaps, failures and incomplete final files separately. Do not automatically repair/delete evidence clips.
- Sync time from iPad (local timezone and date) when connected, but defer clock changes until safe segment boundary/idle if necessary. Never rename past clips automatically; keep valid/unknown time marker. Do not block offline recording. Optional GPS/location sidecar from iPhone only if a real approved data path exists; Wi-Fi iPad lacks onboard GPS.

## 6. Advanced features, prioritized
P0: health/status truth, reconnect, persistent settings/sequence, safe failure, SD error/full/missing warning, recording gap/failure logs, stream watchdog, explicit unavailable controls, native thermal protection and reliable power behavior.
P1: manual event clip lock (current/previous clip if API/firmware permits), recording/stream settings presets, date/time sync, storage and file browser with download/export (only while parked; manual deletion with explicit confirmation, no formatting), SD estimated remaining recording time, camera connection quality if exposed, screen auto-off, stream mute, remote start/stop, manual mode select, diagnostics export, default profile restore, local status alerts, recording independent of iPad.
P1: adjustable viewer-only mirror, rotation, crop/aspect fit, brightness/contrast rendering, static parking guidelines that can be calibrated with known distances; no uncalibrated distance claims or dynamic steering lines. Live/stale/offline states, frame timestamp if available, measured latency in diagnostics; keep reverse view uncluttered. No old frame when disconnected; watchdog clears feed and warns. Do not use image equality as sole frozen-frame detector.
P2: G-sensor/event locking if hardware supports and avoids false triggers; configurable sensitivity; optional auto quality fallback; protected-file full-storage warning; optional GPS/time sidecar only with validated access; manual rear-view activation and manual return to CarPlay; no automatic reverse trigger or vehicle interface in scope. Optional on-demand preview in Dash Cam if validated. OTA/custom firmware updates explicitly excluded from initial releases; firmware restore via verified documented method only.
Out of scope: ADAS/AI collision detection, cloud service, always-on parking surveillance (no reliable always-on power), vehicle controls, automatic steering, unsupported thermal overrides, replacing Showcase/Share, front+rear simultaneous views from one sensor.

## 7. Initial performance targets (not proven)
Recording 1080p30, 3-minute segments, native bitrate (12–16 Mbps only if supported). Start stream at lowest stable supported quality, aim 480p/720p 25–30 fps, 1.5–3 Mbps if configurable. WDR on if supported; EIS off initially (crop and processing cost), then compare. LCD sleep target 30s. End-to-end latency aspiration <=150 ms, provisional development ceiling 250 ms p95 for parking aid evaluation; not a safety certification. Measure actual capture-to-display with filmed stopwatch/LED event; report p50/p95/max, freezes, dropped frames, boot and reconnect times, not network ping alone. Blank stale video promptly (target <=500 ms after detectable loss; evaluate actual buffering). If targets fail, do not qualify the feed as a reversing aid or characterize as dependable; show warning and preserve manual observation. Monitor recording gaps, frame rate, SD throughput, CarPlay navigation/audio continuity, heat, and power over sustained runs. No fake current/temperature/signal telemetry if unavailable.

## 8. Jeep Dash interface
Native iPad landscape, large touch targets, dark/light and low-glare mode, legible on 10.2-inch display. Main: connection status, actual mode, REC indicator, Rear View, Refresh Preview and clear return to CarPlay. Settings: recording resolution/FPS, loop length, WDR, EIS, audio, date stamp, G-sensor if exposed, stream quality, mirror/rotation/guidelines, LCD sleep and saved profiles. File browser: view/download/protect/delete with confirmation, after capability validation and phase approval; no format. See section 14. Diagnostics: camera firmware, capability list, SD state/free space, connection/stream state, measured latency and logs. Disabled controls with reason. No mode or recording settings edits while reversing; disallow file transfers in live-view priority. Use a mock backend first; distinguish simulated telemetry from actual. Remote settings may require stopping recording; warn, confirm, restore recording and verify. Separate preview-only transformations from recorded footage. Manual rear-view activation only.

## 9. API and security
Reference Novatek guide and community list in REFERENCES.md. Candidate read-only commands: 3012 firmware version, 3002 supported commands, 3014 status, 3017 storage, 3024 SD, 3037 mode, 2016 recording time; review each before use. Only 3012 and 3002 are initial live probes. AP candidate 192.168.1.254; candidate RTSP path /sjcam.mov, not assumed. Use operator-specified local IP, bounded requests and XML parsing; retain sanitized raw fixtures. Later writes only per reviewed capability and phase approval; no automatic numeric sweeps. Commands 3032/3033/3018 change network and can lock out access; require AP recovery confirmed and disposable hotspot first. Never expose credentials in Git, screenshots or logs; legacy HTTP query strings can disclose passwords. Secure local SSID and avoid untrusted clients; no internet exposure or remote forwarding.

## 10. Firmware engineering and recovery
Obtain exact revision and matching official stock files, checksums, provenance, board evidence if safely obtainable, and documented recovery method. Firmware archive may be update image, not complete flash backup. Distinguish bootloader and application image; preserve bootloader, calibration, unique device data and stock ISP/encoder. Analyze offline; compare tool outputs, inspect compression/checksums and signatures, require reproducible unpack/repack and byte/semantic comparison. No blind offsets, cross-model images or unsafe firmware changes. Only patch demonstrably necessary modules. If SDK/source or safe patch point unavailable, report blocker and retain stock-firmware client workflow. Stable bench power, spare card, rollback procedure and explicit user approval before any flash; battery-less camera increases power-loss risk.

## 11. Testing and releases
Follow PHASES.md and TEST_MATRIX.md. Initial code is read-only analyzer only. Later build iPad app with macOS/Xcode or verified Theos/WSL toolchain and legitimate SDK; test target architecture and package scheme; no install without approval. Deliver source, dependencies/license inventory, evidence, compatibility matrix, hashes, build and removal instructions. No changes to existing iPad charging automations.

## 12. Owner preferences and limitations
OWNER_DECISIONS.md is the authoritative register of pending choices and approved exceptions. Proposed defaults in this specification remain provisional where an owner decision is pending. At each gate, present evidence, alternatives, impact and recommendation for unsupported features or trade-offs. Do not silently change scope or acceptance targets. New hardware purchases, mode degradation policies, and modifications to existing systems require explicit approval; no decision overrides the safety and recovery gates.

## 13. Owner-confirmed preferences (V1.4)
- Q01: Removable, change location when needed
- Q02: Remember last selected mode
- Q03: User-selectable profiles
- Q04: Configurable
- Q05: Date and time plus unique sequence
- Q06: Separate Jeep Dash application
- Q07: Manual button
- Q08: No additional hardware
- Q09: Add if possible using iPhone
- Q10: Configurable
Separate front/rear mounting presets (rotation, viewer mirroring, guidelines) are owner-confirmed. Keep recorded footage unmirrored by default. No extra hardware or unapproved changes to Showcase; iPhone GPS/speed only if a verified data path exists and permission is granted. Critical stale-feed/recording errors must remain visible even when optional audible alerts are muted. Q11 and nine fallback directions are confirmed. Q12–Q14 (remote SD management, interruption policy, mounting presets) are confirmed. All 22 distinct owner selections are recorded; new limitations remain subject to consultation. Preserve recordings and do not silently change scope.

## Owner-approved fallback policies (2026-11-28)
These are conditional preferences, not proof a limitation exists or authorization for a device write, firmware flash, installation, or integration change. Apply the evidence and approval gates in OWNER_DECISIONS.md.

| ID | Trigger | Approved direction |
|---|---|---|
| L01 | STA unavailable | Investigate minimal firmware modification first, offline; no additional hardware. |
| L02 | Simultaneous recording and streaming unsupported | Test lower supported quality, reducing streaming first; any recording-quality downgrade beyond approved profiles needs owner review. |
| L03 | Wi-Fi cannot auto-start | Investigate minimal firmware modification, subject to recovery gates. |
| L05 | Rear-view latency excessive | Optimize encoding/player buffering and retest; do not qualify unreliable live view for reversing. |
| L07 | Firmware cannot safely be rebuilt | Retain stock firmware and develop iPad app with verified capabilities; report unmet requirements. |
| L12 | Showcase disconnects on opening Jeep Dash | Investigate Showcase integration separately; standalone remains default; no modification of installed Showcase without separate approval. |
| L13 | Reverse detection requires hardware | Manual activation only; no hardware additions. |
| L14 | Dual Mode overheating | Automatically reduce streaming quality within validated limits; if still unsafe, stop stream or unsafe operation, warn and preserve recording only while safe. No thermal overrides. |
| L16 / Q11 | Protected recordings exhaust usable storage | Stop recording and show persistent warning when no eligible unprotected finalized clips remain. Never automatically delete protected files. |

## 14. Final owner-approved behavior (Q12–Q14)
**Remote SD management:** list/view and download, protect clips, and delete selected finalized unprotected clips with explicit confirmation while parked. Show filename and size in confirmation; verify file identity, recording state and protection before mutation; prevent deletion of active or protected clips. Unprotect requires a separate confirmed action. No formatting, bulk erase, automatic deletion of protected files or retry after ambiguous response. Verify result and refresh list; show failure rather than optimistic success. Avoid transfers while live view is prioritized; recording remains independent. Missing API capability is reported and the control disabled pending owner decision.

**Setting changes requiring recording interruption:** show exact change and potential recording gap before asking confirmation. If declined, no change. If approved and recording was active, stop/finalize, apply and read back setting, automatically resume and verify recording. If application fails, restore prior settings and recording when verified safe; if unable to confirm recovery, show persistent recording failure and do not display REC. Record gap and result. If previously idle, remain idle. Only while parked; no hidden recording interruption.

**Mounting profiles:** persistent Front and Rear settings selected manually, independent of the three operating modes and recording-quality profiles. Each stores viewer rotation, mirror, crop/aspect and optional calibrated guidelines. Proposed defaults are front mirror off and guidelines off, rear mirror on and guidelines optional/off until calibrated. Original recorded video remains unmirrored by default. No automatic assumption about physical direction; selecting Rear Cam mode does not move the camera. Verify persistence after abrupt power loss, if camera-side storage is involved; local iPad preferences must also survive app relaunch. Do not silently apply one mount's calibration to another.


## 15. Owner-approved preview controls

**On-demand preview:** Rear View starts one RTSP playback session against the verified camera endpoint. Show Connecting until the new session provides a fresh frame. Leaving the preview closes the session. The camera can continue SD recording independently and stays reachable for the next tap. The demand setting manages the viewer session. Any reduction in camera encoder load requires separate measurement.

**Continuous preview:** Offer a selectable setting in Rear Cam and Dual Mode that opens preview automatically when the viewer is in use and keeps it active until it is closed. Keep the existing reconnect behavior for an active preview request. Use a verified keepalive for the selected player and report interruptions. The 60-minute Dual Mode acceptance remains applicable to continuous preview.

**Refresh Preview:** Clear the old picture, close the old playback session and open a replacement against the same verified endpoint. Show Reconnecting until a fresh frame arrives. If recovery fails, show a visible unavailable state and keep Refresh available. Serialize manual refresh and automatic reconnect so repeated taps cannot leave multiple sessions active. Discard frames that arrive late from closed sessions. Refresh operates on the viewer only and cannot send recording, Wi-Fi, mode or settings commands.
