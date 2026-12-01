# SJ6 Automotive Edition V1.4 implementation log

## 28 November 2026 — Phase 0 and Phase 1A

| Phase | Status | Evidence |
|---|---|---|
| 0 — inventory and baseline | BLOCKED | Requirements and source review complete. Physical model, bench power, card backup and active AP still need owner verification. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md). |
| 1A — offline analyzer | PASS | A01 passed on Windows with Python 3.14.6. A02 remains NOT RUN pending the first owner approval. |
| 1B and later | NOT STARTED | Live API behavior, media streaming, writes and installation remain gated. |

### Analyzer verification

```text
> py -3 -m unittest discover -s tests -v
Ran 9 tests in 0.036s
OK

> py -3 .\sj6_analyzer.py offline --out <fresh directory>
3012: ok
3002: ok
Saved report.json and any sanitized XML in the requested output directory.
```

The nine offline tests use synthetic fixtures and mocked sockets, including an assertion that offline CLI execution never opens a socket. They cover successful XML, unknown advertised IDs, device error status, mismatched reply, malformed/oversize documents, DTD rejection, sanitization, destination and command validation, exact GET, redirect refusal, transport timeout/error and short HTTP replies. Python 3.11 is the source compatibility target. This host has Python 3.14.6 only.

The live path uses direct IPv4 TCP port 80 with one request per query, a five-second deadline per query and a 128 KiB XML body limit. The operator identifies the target and isolates the network. Python does not authenticate this legacy HTTP peer or verify network isolation. Response URLs and headers are never copied into reports. Recognized replies produce allowlisted XML projections. Malformed payloads and arbitrary free text are withheld. A firmware String outside the conservative dotted pattern is recorded as present and withheld. Use the version/date observed in the camera menu to reconcile the firmware identity. No Python packages, external binaries or firmware are bundled. Python's standard library is distributed under the Python Software Foundation license. Optional VLC is separately obtained and unused by the analyzer.

### Capability matrix at the checkpoint

| Capability | Evidence | Device result |
|---|---|---|
| 3012 project version | Novatek §5.3.12, successful offline fixture | Unknown, A02 pending |
| 3002 advertised command list | Novatek §5.3.2, successful offline fixture | Unknown, A02 pending |
| Recording and storage status, settings, clip operations | 3002 may list relevant IDs | Unknown, A04 and controlled later tests |
| Live RTSP and simultaneous recording | Platform guide, candidate SJ6 URL | Unknown, A03 and D01 |
| Wi-Fi STA, automatic Wi-Fi, Share coexistence | Platform and upstream descriptions | Unknown, N01–N03 |
| Matching stock recovery and image format | Public stock update paths | Unknown, F01 |
| Unsupported features | No unit-specific evidence | No unsupported classification assigned |

### Technical dependencies and decisions

| Dependency and evidence | Options and trade-offs | Recommendation and impact |
|---|---|---|
| **Active camera AP and preserved recording state.** The owner reports automatic recording on external power. Novatek documents query semantics, and SJCAM describes manual AP activation as a normal connection step. Whether this unit already has an active AP and whether enabling it affects recording are unknown. | Use an already active, isolated AP for two queries, which preserves the intended first gate but depends on bench conditions. Defer the live probe if the AP is unavailable, which preserves footage but delays API evidence. A separately reviewed physical transition would provide more reachability evidence and could interrupt recording. | Use the existing AP only. If reaching it requires a transition, report the observed condition before deciding any further test. |
| **Firmware identity and response variants.** The version command returns a project string and the capability list may be mode-specific. Public manuals cover other builds. The bundled parser recognizes the documented XML structure. | Use sanitized live XML plus menu version/date, which provides a cross-check with minimal exposure. If a response differs, privately transcribe its safe structure for a targeted parser update, which adds review time. Treating raw payloads as shareable would expose identifiers. | Keep the strict parser and report failures as unknown. Gather device evidence before proposing a supported variant. |
| **Recovery and persistent recording.** Current power-loss symptoms are owner-reported. Update packages do not establish a unit-specific recovery path. Filename collisions, loop protection and clock behavior require spare-card evidence. | Keep stock for evidence collection, which avoids recovery risk but leaves gaps unresolved. Later assess matching stock artifacts offline if gaps are proven, which requires exact revision and recovery evidence. | Keep baseline tests parked and gated. Require reproducible storage tests and verified recovery before firmware work. The invalid-clock filename token remains a future design choice under the confirmed uniqueness requirement. |
| **Single camera, independent mounting presets and profiles.** A removable single sensor sees one direction at a time. The project mode table includes viewer mirror defaults, while Q14 requires independent mount settings. | Derive viewer transforms from the selected mount, preserving calibration through mode changes. Mode-based transforms would make the same mount render differently and undermine Q14. | Apply the confirmed independent front/rear presets in later work. Exact calibration and default rotation await physical evidence. |
| **Dual, thermal and viewing performance.** Platform documentation describes mode and stream transitions. Continuous recording, resource coupling, thermal observability, capture-to-display latency and stale recovery remain device-specific. | Measure stock behavior and test lower preview quality if triggered, which protects recording priority but can reduce preview detail. Defer a claimed capability if evidence is missing, which delays qualification. | Apply L02/L05/L14 only when triggered. Require timestamped bench measurements and verified finalized clips. |
| **iPad, Share and optional telemetry.** Installed versions, rootless status, hotspot band, camera STA compatibility, background CarPlay behavior, arm64 build and playback library licensing are unverified. The iPhone GPS/speed path is conditional. | Use direct AP for development, which is simple but gives no coexistence evidence. Later test Share with the installed setup, which can establish compatibility but requires controlled coexistence testing. Develop mock/source builds while a native toolchain or verified data path is unavailable. | Keep standalone Jeep Dash as specified. Verify installed versions, jailbreak, toolchain and iPhone data path at their gates. Apply L01/L12/L15/L18 as indicated by evidence and owner review. |

The 22 confirmed decisions remain authoritative. None of the current evidence establishes a new device limitation requiring a requirement change. The pending decision is approval to proceed with A02 once the bench prerequisites are confirmed.

### Changed files

- `sj6_analyzer.py`, `tests/test_analyzer.py`, `tests/fixtures/3002.xml`, `tests/fixtures/3012.xml` implement the analyzer and offline verification.
- `START_HERE.md`, `DEVICE_EVIDENCE.md`, `REFERENCES.md`, `TEST_MATRIX.md`, `IMPLEMENTATION_LOG.md` record the runbook, source review, capability matrix and test status.
- `OWNER_DECISIONS.md` records the pending gate. `.gitignore` excludes locally generated evidence by default.

## A02 version reply follow-up

Both live runs observed an unrecognized 3012 XML structure. The analyzer now supports a version-only rerun using `--version-only`. On an unrecognized reply it reports counts of documented fields, a matching command indicator and counts of other or nested fields. It omits unknown tag names and all raw text and attributes. This diagnostic leaves unrecognized responses classified as errors. The new regression test passed. The full local suite reported 28 tests passing, including 10 for this CLI. The version-only run on the camera is pending.

The owner completed the version-only diagnostic. The reply shape differed from the platform example by containing five String fields. The primary CLI now recognizes that shape on a zero device status and withholds all five String values. Optional `--menu-version` compares the owner-supplied version against each complete field in memory and reports the match, independent of which field was intended as the project version. The original single-field form retains its existing behavior. Tests cover matching and mismatching menu values, private fields, an empty field and unsupported field counts. The focused Windows suite passed 12 tests. A live run of the updated parser is pending.

The live 3012 rerun passed with HTTP 200, camera status 0 and a 32.6 ms response. A full reply field matched menu v1.4.9. A02 is complete using the 3012 follow-up and earlier 3002 idle and recording reports. A03 remains at its separate approval gate.

## A03 approved live preview check

The owner joined the SJ6 Wi-Fi while using wired Ethernet for internet. The route check confirmed separate interfaces. The candidate RTSP URL supplied H.264 video over interleaved RTP/TCP. A bounded FFprobe sample decoded 91 frames at 640 × 360 and reported 30 fps. Evidence contains protocol statuses and stream metadata without footage. A03 is complete. Recording coexistence and latency are still open. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

## A04 recording-status progress

The owner approved the check and confirmed the original footage was backed up. Windows sampled only the parameterless 2016 query before, during and after the owner-controlled recording on the existing card. The raw sequence was 0, 1, 1, 1, 0. This corroborates a recording-state indication during the observed cycle and provides no evidence that the value measures elapsed seconds on v1.4.9. Local playback of the finalized clip is pending. The production analyzer allowlist was left unchanged.

### A04 complete

Both owner-controlled recordings produced the observed 2016 sequence of 0 idle, 1 active and 0 stopped. The owner confirmed the second finalized clip played on the camera. The repeated constant active values support using 2016 as a recording indication for the tested firmware and conditions. Any elapsed duration or loop-boundary behavior remains unknown. If a camera-side duration is needed later, verify a separate source first. Combined recording and RTSP has not been tested.

## Short recording and preview overlap

The approved Windows test decoded 91 frames and observed an active recording indication before, during and after the preview. The during-preview read was bracketed by video packets. The owner controlled recording on the original backed-up SD card. This was a short feasibility observation. The finalized clip playback check is pending and D01 remains NOT RUN. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

The owner confirmed the overlap clip played normally on the camera. The short feasibility check passed. D01 still requires a separate approved run across multiple loop boundaries.

## Ten-minute Dual Mode preliminary run

Accepted 600.9 seconds of sustained decoder progress with 18,228 decoded frames and 12 successful active recording indications. Two shorter attempts ended early. The successful run used a viewer-side approximately three-second RTSP keepalive. The original SD remains with the owner to verify finalized clip counts, durations and playback. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

The owner confirmed normal in-camera playback of all five new clips, four approximately three minutes each and a fourteen-second tail. The 10-minute preliminary Dual Mode test passed under the observed Windows conditions. D01 one-hour acceptance remains separate.

## D01 one-hour attempts

The first attempt ended after 80.6 seconds and the retry after 138.9 seconds. Both ended after a Windows relay response rejection. The retry identified rejection of the RTSP status line. Both attempts finished with 2016 Value 1. The root cause could be the camera's RTSP framing or the Windows relay parser. The available sanitized logs cannot distinguish the two. The 10-minute preliminary pass stands and D01 remains incomplete. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

The owner confirmed the card started empty. The SD held 23 approximately three-minute clips afterward, and the newest played on the camera. This supports about 69 minutes of SD recording. The one-hour simultaneous preview acceptance remains incomplete.

## Short RTSP relay isolation

With the camera idle, the original relay rejected a binary-looking RTSP start line and the viewer ended early. Passing stream bytes to FFmpeg after verified setup maintained three minutes of decoding. FFmpeg returned code 1 after stopping and the detailed reason was not captured. The local test script now records sanitized player error categories and stop behavior. No 60-minute run was repeated. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

The revised RTSP relay completed a three-minute preview while recording. Windows decoded 5,588 frames over 180.6 seconds and all five status samples indicated recording. The Windows player required forced closure after the measurement window. D01 has yet to be repeated with this relay behavior.

## D01 long retry after relay changes

The first retry ended before two minutes when the outbound relay rejected a viewer message. Allowing constrained RTSP replies on the existing session enabled a second retry to decode 91,477 frames over 51:11.5. A camera-facing RTSP read timed out while the HTTP recording indication remained active. All 54 sampled states were active. After the owner stopped manually, a final read confirmed 0. D01 remains incomplete. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

## Owner-approved preview behavior

Recorded Q15. Jeep Dash will default to opening preview through Rear View on demand. Continuous preview remains a selectable setting with Refresh Preview. The manual refresh and automatic reconnect use the same single-session lifecycle and keep recording independent. Added D04 and D05 acceptance checks. This is a requirements update. The button behavior has yet to be implemented and bench-tested.

## D04/D05 Windows preview lifecycle

The local bench harness `evidence/observe_preview_lifecycle.py` uses the existing pinned RTSP/RTP TCP relay, FFmpeg 9.0.2 and Tk 8.6. It records the first complete decoded frame and the first window update per viewer session. It keeps only the latest frame in memory and logs state transitions, closure verification, status reads and response metadata. A small optional socket callback in the local relay lets the harness interrupt the relay during shutdown and confirm local closure before starting a replacement. The standalone analyzer allowlist is unchanged.

The Windows analyzer suite reported `Ran 31 tests in 6.656s` and `OK`. The final generated-video run and the approved idle camera run both exited 0. The idle run verified six opens and local closes, visible blank/unavailable state after a viewer-side frame interruption, refresh from live and unavailable states, and coalescing of scripted repeated Refresh and overlapping reconnect requests. Recovery requests are exercised through the Windows harness, with production automatic reconnect scheduling and iPad input still pending.

The active sequence exited 0. An independent review of the three JSONL logs verified six start/frame/close cycles and three coalesced requests in each run. The reviewed idle and active runs each had eleven matching recording-status samples and four RTSP 200 setup replies per viewer session. The owner stopped recording after the sequence, and the separate post-stop status read returned 0. The owner confirmed normal in-camera playback of the finalized 24-second clip. D04 passed on Windows. D05 passed the Windows functional checks, with stale blanking exceeding the provisional target by 8.2 ms during recording. D01, D02 and iPad tests remain open. No follow-on test was started.

## D02 Windows Wi-Fi loss and recovery

Added the local `evidence/observe_wifi_recovery.py` runner around the Q15 harness. It waits for the viewer to report loss, closes the old session and waits for operator-confirmed route restoration before issuing one manual Refresh. The offline generated-frame orchestration reported `D02 synthetic orchestration passed`. The live runner exited 0. Independent artifact checks verified two serialized sessions, a blank unavailable state, active samples 1/1/1 and post-stop 0. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

The owner confirmed normal playback of the finalized 2:45 clip. D02 passed for manual Windows recovery. Stale blanking exceeded the provisional target by 4.4 ms. The optional D01 continuous-preview rerun remains deferred.

### Windows stale-frame timer follow-up

The Windows bench viewer now starts clearing the picture after 450 ms without a decoded frame, leaving 50 ms for Windows scheduling and Tk redraw within the existing 500 ms target. This is a local change to `evidence/observe_preview_lifecycle.py`, also used by the D02 runner. It does not change the camera. Ten generated-video sequences completed, each with six fresh-frame opens and verified closes, three coalesced requests, and one induced stall that produced a blank unavailable state. Measured blanking was 452.9–464.7 ms from the last decoded frame. The logs are the ten `evidence/q15-synthetic-20261128-1851*.jsonl` and `evidence/q15-synthetic-20261128-1852*.jsonl` runs from 18:51:45 through 18:52:29 Oman time. The earlier live measurements still stand pending a separately approved short retest.

Added an explicit idle mode to the local Windows D02 runner and repeated the approved laptop-only disconnect and rejoin. The live run exited 0. Stale blanking passed at 451.5 ms while idle. Post-rejoin manual Refresh displayed a fresh frame in 809.8 ms. The tuned timer was exercised live while idle. Its performance under simultaneous recording remains unverified.

Repeated D02 during an approved owner-operated recording with the tuned timer. The live runner exited 0. Independent log checks confirmed blanking within target, serialized recovery and status 0/1/1/1/0 across the preflight, three active reads and final idle read. The owner confirmed normal playback of the finalized 1:07 clip. No D01 rerun or iPad work occurred.

## N01 AP recovery precheck

The owner approved and performed an idle AP off/on check on the camera. Windows observed the Wi-Fi route disappear and return. Read-only 2016 returned idle before and after. The AP toggle check passed. The next N01 gate is review and separate approval of a controlled STA trial and its recovery procedure.

The owner reported the Legend is out of manufacturer support. The project retained stock firmware under L07 because the hardware match and recovery path remain unverified. Direct-AP Windows evidence still applies. A standalone iPad prototype has a separate gate, and its direct-AP use alongside Showcase and Share remains unverified.

### F01 temporary station trial model

The host-only model in `evidence/fw-audit-149/station_trial_model.py` starts in AP, requires idle before attempting a station join, and uses one bounded deadline through association and DHCP. On timeout or failure it requests AP restore. A local return request also works after a successful lease. Callback generations prevent stale station or AP results from overriding the current state. AP readiness requires its own result, and a failed restore remains visible and can be retried locally.

Six offline tests passed for active recording, absent hotspot, DHCP timeout, authentication rejection, local return with a late station callback, and failed AP restoration with a late AP callback. The model makes no network calls and is separate from firmware code. The actual notification, timer and local UI hooks, verified AP restoration and failed-update recovery remain open.

### F01 SD marker design

The archived v1.4.9 application contains a file metadata query with a diagnostic naming FileSys_StatFile, as well as local SD file operations. The read-only stat path is a candidate for a station opt-in marker. Its caller contract and timing relative to SD mount and Wi-Fi start still need verification. The existing file operations are not themselves an opt-in implementation.

The local station trial model now requires an explicit positive marker check and idle state. Four offline tests passed for absent or unreadable media, active recording, timeout with the marker present, and restart without the marker after a successful simulated join. This models the safety policy without firmware changes. No SD card or camera action occurred. Failed-boot recovery remains a separate gate.

### F01 local UI, timer and DHCP checkpoint

Mapped the movie UI to Wi-Fi Wait, Wait background completion to Module Link on one branch, and Module Link to Mobile Link OK through a stock event that has more than one producer. Found the station-specific nonzero DHCP address branch upstream of that event. Confirmed the software timer callback runs in its worker task and receives a timer ID. A local Return action reachable across the full station attempt, safe timeout handoff and attempt ownership are still open. The exact board, onboard loader and failed-boot recovery remain separate gates.

Updated the ignored host-only station model and added nine repeatable tests. On Windows Python 3.14.6, `py -3 evidence/fw-audit-149/test_station_trial_model.py -v` reported `Ran 9 tests` and `OK`. The model now accepts a confirmed lease without a separate association notification and rejects stale timer work. Authentication rejection is a simulated failure input. No camera, SD or iPad action occurred. The static offsets and reproduction inputs are in DEVICE_EVIDENCE.md.

### F01 common dispatcher and DHCP callback ownership

Traced the UI queue through application dispatch and active-window touch hit-testing. Traced setup stop to the DHCP IPC reply waits and identified the shared client callback slot read by the separate receiver. The stop waits have no established callback-drain guarantee. The local read-only landmark check matched 20 words and the host station model rerun passed all nine tests. Independent Return input and failed-boot recovery remain open. See DEVICE_EVIDENCE.md.

### Direct-AP Rear View and L03

The owner reports that the SJ6 Wi-Fi requires manual activation after restart. For the proposed on-demand direct-AP flow, wait for the manually activated camera AP before leaving the current CarPlay connection when the iPad permits a reliable availability check. Otherwise prompt the owner before attempting the switch. Keep Return to CarPlay available after a failed camera join or stream. Network switching and restoration remain pending iPad validation. Automatic camera AP startup is an offline L03 investigation under the existing firmware gates. No live check was performed.

### L03 startup entry point

The owner requires AP startup without manual activation after restart. Static v1.4.9 tracing connected stock Wi-Fi background item 0x12 to setup start event 0x14080092. A boot trigger and recording-safe execution point remain unverified. No camera action was taken.

### L03 boot/auto-record/Wi-Fi ordering and STA checkpoint progress (29 November 2026)

Completed static v1.4.9 tracing of the cold-boot, automatic-recording, and Wi-Fi startup paths. Confirmed stock v1.4.9 has no built-in menu setting, hidden flag, or SD file to auto-start Wi-Fi on reboot: `System_OnBoot` (`0x0d0218`) always enters normal Movie mode (`SYS_SUBMODE_NORMAL`), and every stock `BKG_PostEvent(0x12)` / `0x14080092` producer is manual or mode-handoff driven. Traced why stock Wi-Fi stops active recording (`0x1ca4cc` -> `0x1ca53c`) before switching into `SYS_SUBMODE_WIFI = 1` (`MovieExe_OnOpen` `0x1f25c4` -> `ImageApp_NetMovie` for RTSP+recording). Found that `UIFlowWndMovie_OnOpen` (`0x1cb4b8`) already runs `sdio wait_finish` (`0x1cb668`), `NVTEVT_FILEID_RESET` (`0x1cb988`), and Car Mode auto-record (`UI_GetData(0xa4)` at `0x1cb6ec`) alongside a deferred `WiFiWait`+`BKW 0x12` hook (`0x1cb758`), and that `UIMenuWndWiFiModuleLink` (`0x634d50`) already handles movie recording storage/loop events while `FlowWiFiMovie_StartRec` (`0x1d33ec`) starts `ImageApp_NetMovie` recording without a connected client and `UIMenuWndWiFiMobileLinkOK_OnOpen` (`0x1c160c`) preserves active movie mode when a client later joins. Also verified for the STA track that stock `UIMenuWndWiFiModuleLink` Return (`0x1be3d4`, `0x1be57c`) is gated by AP-ready flag `[0x806e78dd]` (set only at `0x1eba10`), that `0x1xxxxxxx` events reach `UISetupObj`/`SystemObj` before window dispatch in both Ux loops, that `Ux_PostEvent` uses 255-entry non-blocking pools (dropping silently when full), and that the CPU2 `dhcpipc` peer lives in unpacked block 1 at base `0x8f600000`. Expanded `evidence/fw-audit-149/check_dispatch_landmarks.py` to 40 static landmarks. No camera, SD, firmware-write, or iPad action occurred. F01 board/loader identity and F02 failed-boot recovery remain gating prerequisites before any firmware trial.

### L03 Step 1 offline patch design, model tests, and in-memory dry-run (29 November 2026)

Completed Step 1 (offline only) for L03 automatic AP startup with Car Mode recording preservation on v1.4.9. Confirmed `[0x80653004]` = `PRIMARY_MODE_MOVIE`, `[0x80656594]` = `PRIMARY_MODE_PLAYBACK`, and `System_ChangeMode` (`0x1aee4c`) unconditionally reopens `MovieMode` when switching from normal submode `0` to `SYS_SUBMODE_WIFI = 1`. Designed four minimal MIPS32 hooks inside the dead `Set_PowerOn_Mode` duplicate-`printf` cave (`0x1b8480..0x1b8664`, 121 instructions) with `"A:\AUTOWIFI\0"` at `0x1b8680` and `L03_STATE` isolated in its own 32-byte cache line at `0x1b86a0`. Added ignored host-only model/tests (`evidence/fw-audit-149/l03_autowifi_model.py`, `test_l03_autowifi_model.py`: **10/10 OK**) and in-memory patch/envelope dry-run (`evidence/fw-audit-149/l03_patch_dryrun.py`: assembled cleanly, passed independent Python `bcl_decode` byte-for-byte round-trip and all 4 NVTPACK/block 16-bit checksums, dry-run size `4,081,884` bytes, `+216` bytes, SHA-256 `366d121f15281b20b24d54336f6412846d4e913bff5cff4e50a7ff168d705553`). No firmware image was written to disk or SD card. Step 2 (F01/F02 recovery gate and explicit owner approval) blocks building/flashing.

### L03 recording readiness follow-up

Traced the normal movie record request and narrowed the readiness lead to a value-bearing native recording callback event. Excluded the slow-card callback route as an ignition trigger. The stock Wi-Fi handler has additional initialization and GPIO dependencies. Car Mode's exact cold-boot producer and an AP start point that preserves recording and the movie UI remain open. See DEVICE_EVIDENCE.md.

L03 callback follow-up: mapped the recorder event to a value used by the stock movie UI in duration comparisons. Did not establish a first-clip-open signal. Static and host-only regressions passed. See DEVICE_EVIDENCE.md.

L03 native writer follow-up: separated movie context creation from checked file open and checked write return. First Car Mode payload attribution and recording-safe AP dispatch are pending. Static and host-only regressions passed. See DEVICE_EVIDENCE.md.


### L03 Step 2 local bench build, `NTKFWinfo` verification, and bench runbook (29 November 2026)

Following the owner's explicit Step 2 risk acknowledgment (`"Strat step 2 i agree on the risk"`), hardened the L03 auto-Wi-Fi patch with a 5th hook (`0x1be5c0` in `UIMenuWndWiFiModuleLink_OnTimer`, 500 ms retry until `0x1d26fc() == 1` in case `ImageApp_NetMovie_Open` completes asynchronously; 136 MIPS instructions in `0x1b8480..0x1b86a0`, `"A:\AUTOWIFI\0"` at `0x1b86c0`, `L03_STATE` at `0x1b86e0`), updated `test_l03_autowifi_model.py` (**11/11 OK**), and built the local ignored bench artifact at `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,081,876` bytes, SHA-256 `30b68c5ae24b68204e3922d2e40072b410f6579e03ce6567fce6ffe37467ea39`) plus 0-byte `AUTOWIFI` marker template and `SHA256.txt`. Independently verified the built image with `NTKFWinfo.py -i` on a temporary copy: header/table CRC `0xB8DB`, Partition 0 CRC `0x3619`, Partition 1 CRC `0xD74C` all matched. Verified stock `v1.4.9/SJ6CAM.bin` and `v1.4.9/LD96660A.bin` remain untouched. Added operator runbook `docs/L03_BENCH_FLASH_AND_ROLLBACK.md` for Step 3 (operator-executed bench flash) and Step 4 (bench acceptance & rollback verification). No SD card writes, camera commands, or iPad actions were performed.


### L03 Step 2 v2 hardening — AP-ready timer gate & open-clip confirmation (29 November 2026)

Addressed two review findings caught before bench flashing: (1) stock `UIMenuWndWiFiModuleLink_OnTimer` (`0x1be608`) cancelled the 500 ms timer `[0x80634e20]` as soon as AP-ready `[0x806e78dd] == 1`, risking missed recording retries if `ImageApp_NetMovie` was still initializing; (2) `l03_try_start_rec` marked `L03_STATE = DONE (3)` before confirming an open clip file, and `WiFiCmd_GetMovieStatus()` (`0x1d26fc`) can return `2` during live view whenever `UI_GetData(0x92) == 1` even without an open file. Added Hook 3c (`0x1be608` -> `0x1b86dc`) to keep the 500 ms timer alive while `L03_STATE` is `2 (PENDING)` or `4 (VERIFYING)`, verified `SMediaRecFSUti_IsActFileOpen(0)` (`0x251850`, checking `gpSMediaRecActfilehdl[0]` at `0x806f3b1c`), and added `AUTOREC_VERIFYING (4)` with bounded 20-tick (10 s) clip-open verification, 2 s clean `StopRec` retries, and timeout cleanup so HTTP `2016` cannot report false recording. Expanded `check_dispatch_landmarks.py` to 43 landmarks (43/43), `test_l03_autowifi_model.py` to 15/15 OK, rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,000` bytes, SHA-256 `e7d7bad0918bc19547e32583ce2dbfe38be4031a60e03365ee06f072421b36c6`), and verified all CRCs (`0xB85F`, `0x2527`, `0xD74C`) independently with `NTKFWinfo.py -i`. Updated `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`. No SD, camera, or iPad action occurred.


### L03 Step 2 v3 hardening — early client join survival & per-attempt window (29 November 2026)

Implemented and verified both v3 fixes offline: (1) added Cave B (`0x1bf18c..0x1bf26c` dead `printf`s in `UIMenuWndWiFiMobileLinkOK`) with Hook 3d (`0x1bff14`, `MobileLinkOK` 500 ms timer continuing `l03_try_start_rec`), Hook 3e (`0x1bea5c`, `ModuleLink_OnChildClose` restarting `[0x80634e20]` if client disconnects early while state in `{2, 4}`), and Hook 4b (`0x1bfd68`, `MobileLinkOK_OnKeyUp` manual exit sharing `l03_cancel_and_stop` with Hook 4); (2) split `L03_ATTEMPT_TICKS` (`0x801bf1c8`, reset on every `StartRec`, 4-tick = 2.0 s window) from overall 20-tick (10 s) `L03_TICKS` (`0x801bf1c4`), keeping `SMediaRecFSUti_IsActFileOpen(0)` checked first so an open clip is never interrupted. Verified **49/49** landmarks, **20/20** L03 model tests, **9/9** STA tests, **31/31** analyzer tests, `bcl_decode` round-trip, and `NTKFWinfo.py -i` CRCs (`0xB823`, `0x4997`, `0xD74C`) on local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,060` bytes, SHA-256 `3d538d6228c7ffe1169de3d8f35c815a9acfa11c005fad0eba4d2991ae2313a4`). Updated `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`. No SD, camera, or iPad action occurred.


### L03 Step 2 v4 hardening — `KeyWIFI` OFF hook & guaranteed 2 s start budget (29 November 2026)

Added Hook 4c (`0x1bf2c8` → `l03_cancel_and_stop` on the `0x11060420` `KeyWIFI` OFF branch) and gated new recording attempts in `state 2` on `L03_TICKS <= 16` (`L03_START_LIMIT_EXC = 17`) so every attempt receives a full 4-tick (2.0 s) window inside the 20-tick (10 s) budget. Verified **50/50** landmarks, **22/22** L03 model tests, **9/9** STA tests, `bcl_decode` round-trip, and `NTKFWinfo.py -i` CRCs (`0xB81F`, `0x8C00`, `0xD74C`) on local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,064` bytes, SHA-256 `f7aae9f653904f4a907e432adb2703b31961f366fe3619cd1d6161efe55ce761`). Updated `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`. No SD, camera, or iPad action occurred.


### L03 v4 bench test & v5 Car Mode (`0x45`) build (29 November 2026)

On the owner's battery-less SJ6 Legend (64 GB FAT32 spare SD `E:`, stable bench USB power), confirmed onboard loader ignores `SJ6CAM.bin` and flashes **`SJCAM001.BIN`** cleanly (does not auto-delete after flash). Verified hands-off cold-boot Auto-Wi-Fi AP (`192.168.1.254`), `HTTP 3012` (`V1.4.9`/`Oct 30 2017`), and live RTSP (`rtsp://192.168.1.254/sjcam.mov`, `ffmpeg` exit `0` across two boots). Diagnosed `HTTP 2016 = 0` on-device: SJ6 v1.4.9 Car Mode is `FL 0x45` (`0x1b92c8`, `0x1c7ec0`) while `0xa4` is Quick Capture. Updated `l03_patch_dryrun.py` / model / tests to check `UI_GetData(0x45) || UI_GetData(0xa4)` (**52/52** landmarks, **23/23** L03 tests, **9/9** STA tests), built local ignored v5 `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,088` bytes, SHA-256 `0bdeb4ec2102458cf542de4c22608f25bd9a0304d48bce67f9806f376bd2f95b`), and verified CRCs (`0xB807`, `0xC2D3`, `0xD74C`) via `NTKFWinfo.py -i`.


### L03 v5 bench test & v6 `MovieExe_RecCB` (`0x1f3038`) confirmation build (29 November 2026)

On hardware, v5 automatically booted into Wi-Fi AP + live RTSP (`ffmpeg` exit `0`) and started real Car Mode recording — owner-approved read-only `HTTP 3015` showed five consecutive 2.7 MB MP4 clips (`002.MP4`–`006.MP4`) that our own `h3_verify` stopped every 2 s because `SMediaRecFSUti_IsActFileOpen(0)` (`0x251850`) returned `0` under `ImageApp_NetMovie` (`ISF_Media`). Built v6 replacing `0x251850` with Hook 5 (`0x1f3038` in `MovieExe_RecCB` `cb_code 6`, registered on `ISF_Media` at `0x1f2e14`) setting `L03_REC_CONFIRMED` (`0x801bf1cc`) when `elapsed_sec >= 1`, with a 3.0 s (6-tick) attempt window inside a 12.0 s (24-tick) overall budget. Verified **54/54** landmarks, **23/23** L03 tests, **9/9** STA tests, `bcl_decode` round-trip, and `NTKFWinfo.py -i` CRCs (`0xB7F3`, `0x230F`, `0xD74C`) on local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,108` bytes, SHA-256 `b29b41adfcf3f00d76de61b80f8e4c6fe3186a17a82e02c7b1e0be2979448855`).


### L03 v6 hardware PASS — hands-off Auto-Wi-Fi + live RTSP + continuous recording (29 November 2026)

Verified L03 v6 (`b29b41ad...`, flashed via `SJCAM001.BIN` then removed, `AUTOWIFI` retained) on the owner's battery-less SJ6 Legend after a completely hands-off cold boot on stable bench USB power: Wi-Fi AP started automatically (`192.168.1.254`), `HTTP 2016` reported `Value=1` continuously across all three samples (`t0_before_rtsp` 98.7 ms, `t1_after_rtsp` 33.7 ms, `t2_plus_5s` 22.0 ms), and live RTSP (`rtsp://192.168.1.254/sjcam.mov`, 3 s TCP decode) passed with `ffmpeg` exit `0` and zero errors. Remaining Step 4 checks: 3-minute loop rollover clip playback, 2 more cold-boot repeats, and soft/stock rollback checks.


### L03 v6 3-minute loop rollover PASS (29 November 2026)

Verified 3-minute loop rollover on hardware after ~4+ minutes of uninterrupted hands-off v6 recording: `HTTP 2016` remained `Value=1` (`89.8 ms`), `HTTP 3015` showed finalized 3:00 clip `2016_0101_000056_001.MP4` (`458,073,391` bytes, `00:00:56` → `00:03:56`) and active rollover clip `2016_0101_000357_002.MP4` (`195,297,280` bytes, started `00:03:57`), and live RTSP decoded cleanly (`ffmpeg` exit `0`) across the rollover.


### L03 v6 3/3 hands-off cold-boot repeatability PASS (29 November 2026)

Verified Boots #2 and #3 after abrupt USB power cuts on the battery-less SJ6 Legend (3/3 total PASS): both boots brought up Wi-Fi AP, live RTSP (`ffmpeg` exit `0`), and automatic Car Mode recording at `00:00:07` (`2016_0101_000007_003.MP4` and `2016_0101_000007_004.MP4`, `HTTP 2016 = 1` before and after RTSP), preserving all prior clips (`_001`–`_003`) without filename collisions or overwrites.

### 30 November 2026 — Jeep Dash decoder diagnostics

Commit `eb2d086` adds separate submission and callback results with bounded sample metadata on screen. An absent callback appears as “not called”. Decoder settings and recovery behavior are unchanged. The [Xcode 16.4 build](https://github.com/Aboodboudi/jeep-dash-ipad-build/actions/runs/46477282758) passed seven timing checks, eight RTSP target checks, a two-frame 640 × 360 synthetic decode replay and two injected failure checks. Windows passed 31 offline analyzer tests and verified the [rootless package](https://github.com/Aboodboudi/jeep-dash-ipad-build/actions/runs/46477389894/artifacts/15405048640) against SHA-256 `7618b3e65d6767bfc214986a06b575fc5384d94fe594043860189bc8e2f3ddd8`. The downloaded DEB is in `evidence/jeep-dash-cloud-build/run-46477389894/`. Its metadata, exact app payload, package scripts, ARM64 signature structure and diagnostic string were inspected.

### 30 November 2026 — iPad decoder callback and software recovery

After the photographed startup callback -12911, version 0.1.5 runs an isolated synthetic High 5.1 control and attempts Apple's software decoder on a fresh live IDR. Only live frames can reach the viewer. The control result provides a comparison across inputs. It cannot establish a signing or bitstream defect. The [iPad build](https://github.com/Aboodboudi/jeep-dash-ipad-build/actions/runs/46478945200) passed 7 timing checks, 8 RTSP target checks, the original replay, and the new control and software recovery checks. All 31 Windows analyzer tests passed. The [Sileo package run](https://github.com/Aboodboudi/jeep-dash-ipad-build/actions/runs/46479051834) produced SHA-256 `3dbc65458532ab10a215316670cca635bc3d9d870c34be82d400bcb13cc9ecd3`. Windows verified checksum, package metadata, scripts, exact payload, build 6 plist, ARM64 signature structure and control diagnostic. On-device response and software decoding performance are pending.

### 30 November 2026 - system player comparison prepared

Transcribed the owner's 0.1.5 diagnostic into DEVICE_EVIDENCE.md. Created two local synthetic 640x360, 30 fps MP4s under evidence/ipad-files-decoder-controls/. Both contain a moving test pattern, 4-byte H.264 NAL lengths and a zero-based timeline. Verified the first High 5.1 MP4 sample contains the identical IDR bytes from SJ6DecoderFixture.h and the encoded SPS/PPS match the fixture. FFmpeg decoded both complete files on Windows with error-on-failure enabled. High 5.1 SHA-256 c5f397d67254c5ac644ce6014e0d933be38756264f607f503067966c8a521ee7; Baseline 3.0 SHA-256 fe1a2d567c08671e919d391c38ea96e242f21bf553bc8280de3ca37f0c8c3167. Awaiting the two iPad Files results. No new app build or camera connection.

### 1 December 2026 — Jeep Dash 0.1.7-1 AVSampleBufferDisplayLayer migration

After Jeep Dash 0.1.6-1 confirmed `callback -12911` at `PTS 0/90000` for both live SJ6 and 90-byte synthetic High 5.1 IDRs inside direct `VTDecompressionSessionDecodeFrameWithOutputHandler` (while iPad Files played the same 90-byte IDR cleanly), migrated the viewer to native `AVSampleBufferDisplayLayer` (`AVSampleBufferVideoRenderer`) with `kCMSampleAttachmentKey_DisplayImmediately`, `flushWithRemovalOfDisplayedImage:YES` stale blanking, strict session ownership, and `AVSampleBufferVideoRendererDidFailToDecodeNotification` error reporting. Private Xcode 16.4 build (`46698212572`, branch `codex/avsb-display-017`) passed 7 timing checks, 8 RTSP target checks, 640x360 fragmented IDR/P replay, and High 5.1 RTP wrap / `AVSampleBufferVideoRenderer` enqueue checks. Rootless Sileo package (`46698433141`) produced `local.sj6.jeepdash_0.1.7-1_iphoneos-arm64.deb` (SHA-256 `c289299e9744847a1330e36225280838d500bfe58d1295bda762b4b0f68d8fd8`), verified on Windows and uploaded to private GitHub pre-release `v0.1.7-1`. Parked iPad check pending.

### 1 December 2026 — Jeep Dash 0.1.7-1 iPad live stream verified by owner

Owner confirmed live SJ6 Rear View video works on the iPad 7 with Jeep Dash 0.1.7-1 (`AVSampleBufferDisplayLayer`). Logged in DEVICE_EVIDENCE.md; formal parked timing/blanking/recording-continuity checks and UI / Share-STA / camera-control phases are ready to prioritize next.
