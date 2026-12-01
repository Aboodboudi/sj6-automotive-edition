# TEST_MATRIX.md — acceptance tests
All tests start NOT RUN. Record firmware, mode, power supply, SD card, network, settings, duration, timestamp and evidence. Targets are engineering proposals, not safety standards. Perform physical tests parked or on bench; use spare SD and backup footage.

| ID | Test | Acceptance / evidence |
|---|---|---|
| A01 | Offline analyzer fixture tests | Parse valid XML, status errors, unknown commands, malformed/oversize replies, timeout, no network in unit tests. |
| A02 | Read-only live probe | 3012/3002 only; retain sanitized XML/JSON and actual firmware; no settings changed. |
| A03 | Live RTSP | Verified exact URL, codec, resolution, FPS; no assumption if fails. |
| A04 | Camera status | Compare remote report with actual LCD/SD recording, unknown states explicit. |
| R01 | Battery-less cold boot | 20 cycles; recording mode starts independently of Wi-Fi, clock or iPad; record startup time and failures. |
| R02 | Filename persistence | 20 abrupt cuts, invalid RTC, existing clips, card replacement; never reuse names or overwrite completed files while free space remains. |
| R03 | Loop storage | Fill spare card; delete only oldest eligible finalized unlocked clip; preserve protected clips; no format. |
| R04 | Power loss integrity | Random cut during segments; verify prior finalized clips decode; log final clip loss; no previous completed-file damage. |
| R05 | Missing/full/read-only/corrupt SD | Clear warning; no false REC indicator; no automatic format. |
| R06 | Time sync | Correct local time on reconnect; no filename collisions or unsafe time change during segment. |
| D01 | Dual mode | >=60 min, multiple loop boundaries; compare file duration/sequence and stream interruptions; no unexplained missing finalized clips. |
| D02 | Wi-Fi drop/viewer closed | Verify recording continuity. Recover an active preview after a network interruption, and reconcile camera status. Leaving preview stops its session until viewing is requested again. |
| D03 | Resource stress | WDR/EIS and resolutions individually tested; quality fallback preserves recording, no invented sensor readings. |
| D04 | On-demand preview lifecycle | While recording on approved media, repeat Rear View and close at least three times. Verify fresh frames, a closed session after exit, and valid finalized clips. Record tap-to-first-fresh-frame time and failures for each attempt on Windows, then on the iPad. |
| D05 | Refresh Preview | During continuous preview, refresh once with live video and once after a reproduced preview failure. Verify the replaced session closes, the stale picture clears and the next picture comes from the new session. Test repeated taps and overlapping reconnect, at most one active viewer session, visible failure, recording continuity and a playable finalized clip. Record refresh-to-first-fresh-frame time. |
| N01 | STA recovery | Verified AP restore before change; disposable hotspot, no credentials in logs, DHCP change handled. |
| N02 | Share coexistence | iPhone CarPlay + camera, local API/RTSP, Uconnect audio/navigation intact; measure disconnects. |
| N03 | Restart/reconnect | 20 cold boots, hotspot absent then available; recording independent, record reconnect time. |
| V01 | Capture-to-display latency | Film physical stopwatch/LED event and display together; report p50/p95/max across 30+ samples; aspiration 150 ms, provisional p95 <=250 ms. |
| V02 | Stale frame | Unplug camera, induce network loss/stall; clear image and warn promptly (target <=500 ms after detectable loss); never label stale image live. |
| V03 | Guidelines | Calibrate only on stationary measured setup; static guidance not distance guarantee; viewer mirror does not affect recordings. |
| U01 | Remote settings/modes | Readback confirms actual state; unsupported controls disabled; stop/start warning if idle required; restore recording. |
| U02 | App transitions | Manual Showcase switch/return; no audio/navigation or ChargeLimiter/Shortcuts regression. |
| U03 | File export | Read-only listing, verify downloaded clip hash or size/decoding; avoid live-view interference; no auto deletion. |
| U04 | Event protection | If supported, lock intended clips; verify quota/full behavior and persistence. |
| F01 | Offline image audit | Exact revision, stock hash, recovery, toolchain, unpack/repack evidence; no flash until approved. |
| F02 | Rollback | On approved bench flash only, verify documented restoration; never risk bootloader without verified recovery. |
| S01 | Extended run | 2h sustained, inspect heat/power stability, dropped frames, recordings; stop at abnormal behavior or manufacturer limit. |

Release decision: no qualification as reversing aid if latency/stale detection/connectivity unacceptable. No custom firmware if recovery not established. Any unexplained loss of completed recordings blocks recording release.

Owner-specific tests: restore last selected operating mode; user-selectable supported recording profiles and audio; timestamp + collision-free sequence even when RTC invalid; manual viewer activation and return to Showcase; standalone app only, no extra hardware; configurable audible alerts with mandatory visible critical warnings; iPhone GPS/speed only after real data path verified.

## V1.4 decision acceptance tests
| ID | Test | Required result |
|---|---|---|
| FB01 | STA / auto-start unsupported | Document reproducible evidence; offline firmware assessment first, no unapproved writes or extra hardware. |
| FB02 | Combined mode fails at baseline | Test lower supported stream quality first; verify finalized clips and stream continuity. Obtain approval before recording quality concessions outside approved profiles. |
| FB03 | Excessive video latency | Optimize, remeasure capture-to-display and stale handling; do not qualify unreliable reversing aid. |
| FB04 | No safe firmware rebuild | No flash; stock client remains usable; unsupported controls marked. |
| FB05 | Showcase disconnect on app switch | Record evidence, research integration without modifying installed apps; separate approval before integration. |
| FB06 | Overload or thermal concern | Simulate trigger first; under safe bench conditions validate stream downshift and warning; do not intentionally overheat; stop unsafe operation if unresolved. |
| FB07 | SD exhausted by protected clips | On spare card, verify only eligible unlocked finalized clips can be removed; when none remain, recording stops, REC clears, persistent warning appears, protected clips unchanged. |
| FB08 | Manual reverse activation | Works without OBD or other vehicle hardware; no automatic activation assumed. |

## Final owner preference tests (Q12–Q14)
| ID | Test | Required result |
|---|---|---|
| U05 | Remote SD management | View/download/protect/delete on disposable card only after approved gate. Cancel deletion: no change. Confirm specific eligible finalized file: verify deletion and other files intact. Reject active/protected/unknown files; separate confirmed unprotect; failed or ambiguous response does not auto-retry. No formatting control. |
| U06 | Recording-interrupting settings | Cancel leaves recording unchanged. Confirm: current segment finalized, setting applied/read back and prior active recording resumes with verified status; log gap. Test apply failure and network loss; safe recovery or persistent warning, no false REC. Previously idle stays idle. |
| U07 | Front/rear mounting profiles | Manually select independent profiles in each of three modes; retain mirror, rotation, crop and calibrated guideline settings after switching and app restart; camera settings persistence checked if used. Front/rear changes do not alter original recorded image by default. Guidelines remain off until appropriate calibration. |

## Phase 1A results

| Test | Status | Evidence |
|---|---|---|
| A01 | PASS | Windows Python 3.14.6, 12 focused offline tests passed after the parser update. See [IMPLEMENTATION_LOG.md](IMPLEMENTATION_LOG.md). |
| A02 | PASS | 3002 returned the same 74 advertised IDs idle and recording. The updated 3012 parser matched menu v1.4.9 in the idle follow-up. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md). |
| A03 | PASS | 91 H.264 frames decoded in a short Windows RTSP/TCP sample at 640 × 360, reported 30 fps. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md). |
| A04 | PASS | On v1.4.9, 2016 returned 0 idle, 1 during recording and 0 after stop in two owner-controlled cycles. The owner confirmed the second finalized clip played on the camera. The query did not establish elapsed time. |
| Short recording + RTSP feasibility | PASS | 91 frames decoded during an active recording indication and the owner confirmed normal playback of the finalized clip. D01 results are tracked separately below. |
| Ten-minute Dual Mode preliminary run | PASS | 18,228 frames decoded over 600.9 seconds with a shorter viewer keepalive. The owner confirmed local playback of four approximately 3:00 clips and a 0:14 tail. D01 results are tracked separately below. |
| D01 one-hour Dual Mode | INCOMPLETE | Longest attempt decoded 91,477 frames over 51:11.5 before an RTSP read timeout. The SJ6 reported recording throughout. The separate 69-minute SD inventory remains recorded. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md). |

## Q15 Windows bench results

| Test | Windows status | Evidence |
|---|---|---|
| D04 on-demand preview | Windows PASS. iPad pending. | Three open/close cycles during recording. First decoded frames in 615.5, 930.2 and 937.5 ms. The local viewer and camera-facing socket closed each time. All live and post-close 2016 samples indicated recording. |
| D05 Refresh Preview | Windows functional checks passed. Stale-blanking target missed. iPad pending. | Live Refresh and Refresh after a viewer-only frame stall displayed fresh frames from replacement sessions in 1,222.7 and 1,082.6 ms from the scripted actions. Duplicate Refresh and overlapping reconnect requests coalesced. The old picture cleared before replacement and after the induced stall. The stall took 508.2 ms from the last frame to blanking. The provisional 500 ms stale-blanking target was missed. All status reads indicated recording. |

The owner confirmed normal in-camera playback of the shared 24-second finalized clip. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md) for decoder timings, local logs and test limits. The recording indication corroborates continuity at the sampled checkpoints. D01 still requires its separate one-hour acceptance and clip review. The rerun is deferred.

## D02 Windows recovery result

| Test | Windows status | Evidence |
|---|---|---|
| D02 laptop Wi-Fi drop and viewer close | PASS for manual Windows recovery. Stale-blanking target missed. | The laptop lost and restored its route to the SJ6 AP. The viewer blanked after 504.4 ms and showed a fresh frame 779.4 ms after manual Refresh on the restored route. The replacement closed normally. All three recording-status reads before loss and after recovery or viewer closure returned active. After manual stop, the camera returned idle. The owner confirmed normal playback of the 2:45 clip. Automatic reconnect and iPad remain unverified. |

See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md) for the local D02 artifacts.

Offline follow-up: with 50 ms reserved for scheduling and redraw, ten simulated stalls cleared in 452.9–464.7 ms. The approved idle live retest blanked at 451.5 ms and showed a fresh picture 809.8 ms after manual Refresh on the restored route. This meets the stale-blanking target in the idle run. The previous recording run used the earlier timer. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

The approved recording retest with the tuned timer also passed. The stale picture cleared in 454.6 ms and Refresh displayed a fresh frame in 914.9 ms after the route was restored. All three in-test status samples indicated recording. The owner confirmed normal playback of the finalized 1:07 clip. These results supersede the timing misses for the earlier Windows timer. D02 manual Windows recovery and stale blanking met their targets in the tested setup.

## N01 AP recovery precheck

| Test | Status | Evidence |
|---|---|---|
| N01 AP off/on recovery | PASS for the AP toggle. STA trial pending. | The owner restored the camera's existing AP using local controls. Windows lost and regained the camera Wi-Fi route. The camera answered 2016 with Value 0 before and after. Recovery from a STA configuration remains unverified. |

See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

N01 STA trial is blocked pending evidence of a supported client-mode entry point and a return path to AP. The owner found only Wi-Fi name and password settings plus the existing Wi-Fi toggle. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

F01 source review completed. Image audit remains blocked on the exact hardware revision, matched stock image and a verified recovery path. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

F01 partial offline result: the supplied v1.4.9 application image unpacked into two BCL1 blocks with matching container and block checksums. Station-related components are present in the image. A supported entry point, the exact board match and recovery remain unverified. N01 live STA remains blocked.

F01 static trace found executable internal Wi-Fi mode/credential handlers and a separate 74-ID table matching the camera's saved HTTP capability list exactly. The matching table has 3018 and omits 3032/3033. Internal station support is a firmware lead. Stock access, association to a hotspot and return to AP remain unverified.

F01 Wi-Fi startup trace links the internal station-mode setting to the setup startup handler and the network initializer. Mode 1 checks and supplies stored network credentials. This substantiates a candidate station path in the image. AP fallback on failed association and device-level operation remain unverified.

F01 failure-path trace found no AP-mode reset in the inspected Wi-Fi stop, missing-credential or initializer-failure paths. Persistence across reboot remains unverified. A temporary station trial with default AP, timeout fallback and a physical return action is a proposed design only.

F01 v1.5.0 comparison: the supplied image unpacked with matching checksums. It has the same HTTP command set as v1.4.9 and the live camera, including the omission of the two documented station setup commands. The compared startup branch structure also matches. No stock client-mode path was established.

F01 host-only station trial model passed six tests, including AP fallback on timeout and manual return after DHCP. Verification is limited to simulated events. N01 and F02 remain open.

F01 unchanged block 0 compression round trip reproduced the exact v1.4.9 image hash when the original alignment and metadata were retained. Metadata rebuild for altered data and device recovery remain unverified.

F01 changed-size envelope validation reproduced the supplied v1.4.9 and v1.5.0 images in both directions using stock application blocks and recomputed metadata. The negative offset check passed. Recovery and hardware match remain open.

The archived loader's SD candidate lookup is reached from its own startup path. This strengthens the offline recovery lead. The onboard loader match, hardware conditions for entry and failed-boot restoration remain unverified. F02 has not run.

F01 host-only dispatcher policy: **9 tests passed** on Windows Python 3.14.6. Coverage includes absent marker or unavailable card, active recording, simulated authentication failure, missing lease, lease at the deadline, successful lease with no separate association notification, manual return before and after join, stale events and AP restore retry. Camera UI reachability, native timer/queue integration and live STA remain unverified. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).

L03 startup auto-activation is unavailable in the owner-reported restart behavior. Stock direct-AP workflow requires manual Wi-Fi activation. Any automatic startup proposal requires offline review and the applicable device approval. See DEVICE_EVIDENCE.md.

L03 is required for the direct-AP workflow. After a separately approved implementation, verify repeated battery-less restarts with no camera control input, AP appearance, recording startup and a playable finalized clip through AP startup, plus direct RTSP access. Record time to AP and recording. Hardware validation is pending.

L03 Step 1 offline checks (29 Nov 2026): host-only L03 policy model (`evidence/fw-audit-149/test_l03_autowifi_model.py`) passed **10/10 tests**, and the in-memory MIPS patch + BCL1 decode round-trip + NVTPACK envelope dry-run (`evidence/fw-audit-149/l03_patch_dryrun.py --disasm`) passed with 121 instructions, 32-byte cache-line-isolated state, and all 4 checksums verified (no binary written to disk or SD). Device flash and hardware validation remain gated by F01/F02 and explicit owner approval.


L03 Step 2 offline build verification (29 Nov 2026): after owner risk acknowledgment, added async 500 ms `OnTimer` retry (`0x1be5c0`, 136 MIPS instructions total), passed **11/11** host model tests (`test_l03_autowifi_model.py`), built local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,081,876` bytes, SHA-256 `30b68c5ae24b68204e3922d2e40072b410f6579e03ce6567fce6ffe37467ea39`), and verified all CRCs (`0xB8DB`, `0x3619`, `0xD74C`) independently with `NTKFWinfo.py -i`. Stock `v1.4.9/SJ6CAM.bin` and `LD96660A.bin` untouched. Step 3 operator bench flash and Step 4 hardware acceptance (cold-boot AP + Car Mode auto-record + RTSP + `AUTOWIFI` soft rollback + stock reflash rollback) remain NOT RUN pending owner bench execution (`docs/L03_BENCH_FLASH_AND_ROLLBACK.md`).


L03 Step 2 v2 offline hardening (29 Nov 2026): fixed pre-flash review findings by gating `UIMenuWndWiFiModuleLink_OnTimer` `GxTimer_StopTimer` (`0x1be608`) while `L03_STATE` is `2 (PENDING)` or `4 (VERIFYING)` and requiring `SMediaRecFSUti_IsActFileOpen(0)` (`0x251850`) confirmation before `DONE (3)` with bounded 10 s retry/cleanup. `check_dispatch_landmarks.py` **43/43**, `test_l03_autowifi_model.py` **15/15 OK**, rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,000` bytes, SHA-256 `e7d7bad0918bc19547e32583ce2dbfe38be4031a60e03365ee06f072421b36c6`), verified CRCs (`0xB85F`, `0x2527`, `0xD74C`) via `NTKFWinfo.py -i`. Bench flash and hardware checks remain NOT RUN.


L03 Step 2 v3 offline hardening (29 Nov 2026): added early-client-join survival across `ModuleLink` ↔ `MobileLinkOK` (Hooks 3d/3e/4b) and separate `L03_ATTEMPT_TICKS` 2.0 s per-attempt window vs 10 s overall budget. `check_dispatch_landmarks.py` **49/49**, `test_l03_autowifi_model.py` **20/20 OK**, rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,060` bytes, SHA-256 `3d538d6228c7ffe1169de3d8f35c815a9acfa11c005fad0eba4d2991ae2313a4`), verified CRCs (`0xB823`, `0x4997`, `0xD74C`) via `NTKFWinfo.py -i`. Bench flash and hardware checks remain NOT RUN.


L03 Step 2 v4 offline hardening (29 Nov 2026): added `KeyWIFI` (`0x11060420`) OFF-branch cancel hook (`0x1bf2c8`) and `L03_TICKS <= 16` gate guaranteeing a full 2.0 s window for any started attempt. `check_dispatch_landmarks.py` **50/50**, `test_l03_autowifi_model.py` **22/22 OK**, rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,064` bytes, SHA-256 `f7aae9f653904f4a907e432adb2703b31961f366fe3619cd1d6161efe55ce761`), verified CRCs (`0xB81F`, `0x8C00`, `0xD74C`) via `NTKFWinfo.py -i`. Bench flash and hardware checks remain NOT RUN.


L03 v4 bench partial PASS + v5 build (29 Nov 2026): onboard loader flashed `SJCAM001.BIN` cleanly on 64 GB FAT32 spare card (manual delete required after flash); hands-off cold-boot Auto-Wi-Fi AP + live RTSP (`rtsp://192.168.1.254/sjcam.mov`, `ffmpeg` exit `0`) + `3012` (`V1.4.9`) PASSED on hardware; auto-recording stayed idle (`2016=0`) because Car Mode is `FL 0x45` (not `0xa4`). Built v5 checking `0x45 || 0xa4` (**52/52** landmarks, **23/23** L03 tests, `NTKFWinfo` CRCs `0xB807`/`0xC2D3`/`0xD74C`, SHA-256 `0bdeb4ec2102458cf542de4c22608f25bd9a0304d48bce67f9806f376bd2f95b`); v5 bench test (auto-Wi-Fi + Car Mode auto-record + 3-min loop + `AUTOWIFI` soft rollback + stock `SJCAM001.BIN` rollback) pending.


L03 v5 bench result + v6 build (29 Nov 2026): v5 started hands-off AP + live RTSP + real MP4 recording (`HTTP 3015` showed 5 consecutive 2.7 MB clips), proving `SMediaRecFSUti_IsActFileOpen(0)` returns `0` under `ISF_Media`/`ImageApp_NetMovie`. Built v6 confirming recording directly from `MovieExe_RecCB` (`0x1f3038`, `elapsed_sec >= 1`) with 3 s/12 s windows (**54/54** landmarks, **23/23** L03 tests, `NTKFWinfo` CRCs `0xB7F3`/`0x230F`/`0xD74C`, SHA-256 `b29b41adfcf3f00d76de61b80f8e4c6fe3186a17a82e02c7b1e0be2979448855`). Ready for v6 bench test.


L03 v6 hardware PASS (first hands-off cold boot, 29 Nov 2026): on battery-less SJ6 Legend with `AUTOWIFI` on 64 GB FAT32 spare card, AP started automatically, `HTTP 2016` stayed `Value=1` before RTSP (`98.7 ms`), after 3 s live RTSP decode (`rtsp://192.168.1.254/sjcam.mov`, `ffmpeg` exit `0`, `3.84 s`), and +5 s later (`22.0 ms`). Remaining Step 4 checks: 3-minute loop clip rollover + playback check, 2 more cold-boot repeats (3/3), and `AUTOWIFI` soft rollback / stock rollback checks.


L03 v6 3-minute loop rollover PASS (29 Nov 2026): after ~4+ minutes on the same hands-off boot, `HTTP 2016` stayed `Value=1`, `HTTP 3015` confirmed finalized 3:00 clip `2016_0101_000056_001.MP4` (`458 MB`) + active rollover clip `2016_0101_000357_002.MP4` (`195 MB`), and live RTSP (`rtsp://192.168.1.254/sjcam.mov`) decoded cleanly (`ffmpeg` exit `0`). Local clip playback check and 2 additional cold-boot repeats remain to close Step 4.


L03 v6 3/3 hands-off cold-boot repeatability PASS (29 Nov 2026): Boots #2 and #3 after abrupt USB power cuts both brought up Wi-Fi AP, live RTSP (`ffmpeg` exit `0`), and continuous automatic Car Mode recording at `00:00:07` (`_003.MP4`, `_004.MP4`, `HTTP 2016 = 1` before/after RTSP) while preserving finalized `_001.MP4` (`458 MB`) and all prior clips collision-free. Final Step 4 wrap-up: owner playback confirmation of `_001.MP4` and optional `AUTOWIFI` soft-rollback check.

### 30 November 2026 — Jeep Dash decoder diagnostics

D02/D04/D05 on the iPad remain open. Version 0.1.3-1 failed before the first picture per the owner. Version 0.1.4-1 passed the host decode replay and simulated failure checks. The first on-device result, lifecycle timings, loss blanking and clip continuity are pending.

### 30 November 2026 — iPad decoder callback and software recovery

First-frame check on iPad with 0.1.4 diagnostics failed at the decode callback (-12911) on the photographed IDR. Version 0.1.5 passed an offline High Profile, Level 5.1 control on macOS, two software-decoded frames, suppression of predictive frames before recovery, and the simulated unavailable-decoder case. iPad first-frame, lifecycle, stale blanking and finalized-clip checks remain open.

### 30 November 2026 - 0.1.5 iPad result

First picture failed on both live and isolated synthetic inputs. Files playback comparison pending on iPad. Desktop full software decode passed for both generated MP4s (High 5.1: 121 frames; Constrained Baseline 3.0: 120 frames). D02/D04/D05 on the iPad remain open.

### 30 November 2026 - MP4 comparison

Owner observed moving colors with the two iPad playback controls. File-player comparison passed for visible motion. D02, D04 and D05 still require live parked checks on the iPad.
