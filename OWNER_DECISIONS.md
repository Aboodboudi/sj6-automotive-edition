# OWNER_DECISIONS.md — questions, limitations and approval register
Version 1.4 — 28 Nov 2026. Q01–Q14 and nine conditional fallback policies confirmed (22 distinct owner selections; Q11 duplicates L16). New evidence-dependent decisions remain open.

## Known baseline (do not ask again unless contradicted)
SJ6 Legend battery removed; automatic power-on/recording with external power; clock and file sequence reset; previous completed clips must not be overwritten while space remains; loss of last unfinished clip acceptable. Target iPad 7 Wi-Fi / iPadOS 18.7.10 / palera1n / Showcase + Share; iPhone audio to Uconnect; existing charging project remains independent. Three selectable modes are required: Dash Cam, Rear Cam and Dual Mode. Remote controls are required when connected. A single sensor cannot provide front and rear footage at once.

## Owner preference intake
Ask in a batch only for unresolved preferences; allow partial answers. Suggested choices below are not selected until owner confirms. Phase 0/1A read-only offline development can proceed while these are pending; do not silently finalize behavior.

| ID | Question | Options | Suggested default | Owner decision |
|---|---|---|---|---|
| Q01 | Mounting position? | Front / inside rear window / outside rear / removable | Removable if practical | Removable, change location when needed — CONFIRMED |
| Q02 | Boot profile? | Dash / Rear / Dual / last selected | Last selected | Remember last selected mode — CONFIRMED |
| Q03 | Recording quality? | 1080p30 / 1080p60 / highest stable / profiles | Configurable; baseline 1080p30 | User-selectable profiles — CONFIRMED |
| Q04 | Recording audio? | On / off / configurable | Configurable | Configurable — CONFIRMED |
| Q05 | File naming? | Sequence / date+unique sequence / configurable | Date+unique sequence when time valid; sequence-only fallback | Date and time plus unique sequence — CONFIRMED |
| Q06 | iPad integration? | Standalone / Showcase extension if viable / both | Both eventually; standalone first | Separate Jeep Dash application — CONFIRMED |
| Q07 | Reverse activation? | Manual / automatic / both | Manual first, both eventually | Manual button — CONFIRMED |
| Q08 | Extra hardware budget? | None / low-cost / reliability-first | Low-cost only with approval | No additional hardware — CONFIRMED |
| Q09 | GPS/speed? | No / iPhone if validated / external hardware | iPhone if validated | Add if possible using iPhone — CONFIRMED |
| Q10 | Alerts? | Visual / visual+audible / configurable | Configurable; critical stale warning always visible | Configurable — CONFIRMED |
| Q11 | Protected clips fill storage? | Stop recording and warn / approved reserved quota with oldest protected deletion policy | Stop and warn; no automatic protected deletion by default | Stop recording and display a warning — CONFIRMED (L16) |
| Q12 | SD management? | View/download only / view, download, protect and delete with confirmation / full management including format | Export/protect first | View, download, protect and delete with confirmation — CONFIRMED |
| Q13 | If settings require interruption? | Apply only idle / confirm stop and resume | Confirm, show warning, verify recording restored | Ask for confirmation, apply settings and automatically resume recording — CONFIRMED |

| Q14 | Mounting presets? | Separate front/rear presets / manual orientation each time | Separate presets | Separate front and rear mounting profiles — CONFIRMED |

## Evidence to request, when needed
- Exact model label (redact serial), menu firmware version/date, SD card brand/capacity/filesystem, spare card and backup availability; any previous firmware update and its provenance. Do not ask owner to dismantle camera initially.
- Existing firmware menu photos, actual AP address, results of 3012/3002, VLC playback, whether Wi-Fi stays active during recording.
- Installed Showcase/Share versions and hotspot band; rootless or rootful only before iPad build; existing working app transitions.
- Mounting/power/waterproofing plan before vehicle installation. Do not collect Wi-Fi password or personal footage in repository.

## Limitation decisions (trigger only on evidence)
| ID | Limitation found | Options to present to owner | Recommended fallback |
|---|---|---|---|
| L01 | STA unavailable or Share incompatible | Stock direct AP with CarPlay interruption / approved local bridge / investigate minimal firmware patch / omit wireless feature | Investigate firmware modification first (confirmed L01); no bridge in current scope |
| L02 | Recording + stream incompatible | Lower verified quality / on-demand preview with explicit recording interruption / retain separate modes / later minimal firmware research | Reduce supported quality and retest, streaming first (confirmed L02) |
| L03 | Wi-Fi does not auto-start or persist | Manual activation / supported stock setting / minimal verified patch | Investigate firmware modification (confirmed L03); manual until safe patch proven |
| L04 | Recording and stream quality coupled | Supported shared quality / separate modes / research separate encoder output | Stable shared quality with recording integrity |
| L05 | Excessive latency, freezes or unreliable reconnection | Optimize buffering / downgrade to stationary manual preview / dedicated wired rear camera later / omit rear-view function | Optimize streaming and retest (confirmed L05); no reverse aid until validated |
| L06 | Remote control absent in offline Dash profile | Keep control Wi-Fi / allow manual-only offline mode | Keep Wi-Fi if stable |
| L07 | No safe firmware recovery/patch point | Keep stock + iPad client / separate replacement camera project | No flash; stock fallback |
| L08 | Clock resets without network | Persistent sequence with unknown time / sync once network returns / optional independently powered RTC only if viable | Unique sequence + safe sync; no guessed dates |
| L09 | Last segment damaged on power cut | Accept known last-clip loss / shorter segment / explore supported recoverable container / approved buffered power hardware | Existing accepted last-clip loss, protect finalized clips |
| L10 | Unexplained finalized clip loss or overwrite | Stop release and investigate storage/firmware / stock recording only if proven reliable / alternative camera | Block recording release |
| L11 | Camera cannot expose health, WDR/EIS, mode or clip lock | Hide/disable unsupported control / viewer-only equivalent where meaningful / research firmware | Explicit unknown/unavailable, never simulate real status |
| L12 | Showcase cannot remain connected in background or host viewer | Standalone switch with reconnection / verified multitasking / separate approved extension | Investigate Showcase integration if disconnections occur (confirmed L12); no installed-app changes without approval |
| L13 | Reverse signal not available | Manual button / safe read-only vehicle interface / omit automatic reverse | Manual; no CAN writes |
| L14 | Overheating or unstable power | Reduce workload / relocate or improve cooling / approved automotive power supply / disable combination | Reduce streaming quality automatically (confirmed L14); stop abnormal operation if unresolved |
| L15 | iPad toolchain unavailable or jailbreak incompatibility | Verified WSL/Theos / Mac build / prototype only | Source and tests only; no fabricated DEB |
| L16 | SD protected quota full | Stop and warn / user export and manually release protection / separately approved retention policy | Stop and warn; do not silently delete protected clips |
| L17 | Settings require recording stop | Defer until idle / explicitly confirm temporary gap then verify resume | Warn and require confirmation |
| L18 | GPS or speed path unavailable | Omit / verified phone companion / optional external GPS | Omit until approved and supported |
| L19 | iPad dashboard unavailable while locked | Manual unlock / validated app lifecycle approach | Do not bypass iPad security or change working automations |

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

## Required decision procedure for Codex
1. Record limitation ID (or create one), phase, exact evidence and reproduction steps; distinguish untested from proven unsupported.
2. Explain the impact on user-visible features, recordings, reliability, CarPlay, cost, complexity and reversibility as relevant.
3. Offer realistic options including keeping stock behavior/deferring the feature; recommend one with rationale. Do not present unsafe operations as acceptable alternatives.
4. Ask the owner one clear decision question, or batch genuinely independent decisions at the phase gate. If no answer, keep status PENDING/BLOCKED, implement only unrelated reversible read-only or mock work, and do not change agreed requirements.
5. Record explicit owner answer, date, evidence, selected option, rejected alternatives, changed requirements and acceptance tests. Do not interpret silence as approval. Hardware mutation, flashing, iPad installation, purchases and scope reductions require separate explicit approval; prior project approval is not blanket permission.
6. If a new limitation invalidates a previous decision, reopen it. Deliver phase-end summary of open questions, options, recommendation and next gate.

## Decision log (append, do not overwrite)
| ID | Date | Evidence | Options | Owner decision | Impact / acceptance test | Status |
|---|---|---|---|---|---|---|
| Q01–Q13 | — | Initial preference intake | See above | Initially pending; superseded by subsequent entries | Historical intake | SUPERSEDED |

## Confirmed constraints and scope
No additional hardware purchases or integration dependencies; no OBD, external GPS, Wi-Fi bridge, or reverse-light interface in current scope. Manual rear-view button only; standalone Jeep Dash by default; conditional Showcase integration research only under L12, no installed-app change without approval. If these constraints prevent a feature, ask the owner before any change. Existing hardware and bench test resources may be used if available. GPS/speed is conditional on an actual iPhone data path, not assumed to be exposed by CarPlay. Separate front/rear mount profiles are confirmed; exact default rotation, guideline calibration and UNKNOWN timestamp fallback details remain implementation proposals subject to review if consequential.

| Q01–Q10 | 2026-11-28 | Owner submitted preferences | As recorded above | Confirmed | Apply to requirements and tests | CLOSED |
| Q11–Q13 | — | Initially unanswered | See intake | Q11 since confirmed; Q12/Q13 open | Preserve non-destructive behavior | PARTIALLY SUPERSEDED |

| L01/L02/L03/L05/L07/L12/L13/L14/L16; Q11 | 2026-11-28 | Owner submitted nine fallback decisions; device triggers not yet tested | See approved fallback table | CONFIRMED conditional directions | Apply test matrix and gates; no blanket approval for changes | CLOSED for preference; evidence pending |
| Q12–Q14 | — | Initially unanswered | See intake | Superseded by final owner response below | Historical intake | SUPERSEDED |

| Q12 | 2026-11-28 | Final owner response | See intake | View, download, protect and delete with confirmation | U03/U05; no format | CLOSED |
| Q13 | 2026-11-28 | Final owner response | See intake | Confirm, apply and automatically resume recording | U01/U06; verify actual resume | CLOSED |
| Q14 | 2026-11-28 | Final owner response | See intake | Separate front and rear mounting profiles | U07; persist independently of operating mode | CLOSED |

All currently solicited preferences are closed. Ask only new, evidence-dependent questions; conditional approval does not waive mutation or release gates.

## Phase 0/1A gate record

| ID | Date | Evidence | Options | Owner decision | Impact / acceptance test | Status |
|---|---|---|---|---|---|---|
| G01 | 2026-11-28 | A01 passed. Bench identity, stable power, backed-up recordings, existing isolated AP and camera IPv4 await owner verification. | Approve A02 once conditions are met, or defer the probe. | Pending | A02 only. Review diagnostic and before/after camera state before advancing. | PENDING |

No confirmed preference has been reopened. See [IMPLEMENTATION_LOG.md](IMPLEMENTATION_LOG.md) for the technical dependencies and trade-offs.

### G01 approval update

| ID | Date | Evidence | Owner decision | Status |
|---|---|---|---|---|
| G01 | 2026-11-28 | Owner replied "go ahead" to the A02 checkpoint. | Approved the two-query A02 probe once the bench prerequisites are confirmed. | APPROVED; bench verification and A02 execution pending |

G01 execution is complete. A02 passed with reviewed local artifacts. Separate approval is still required for A03 bench playback.

### A03 approval

| ID | Date | Evidence | Owner decision | Status |
|---|---|---|---|---|
| A03 | 2026-11-28 | Owner replied "go ahead" to the proposed bench playback check. | Approved playback observation on the existing SJ6 stream endpoint. The owner asked for simultaneous laptop internet and camera Wi-Fi so the check can be run locally from Codex. | APPROVED; camera network and operator-confirmed endpoint pending |

A03 execution is complete. The approved Windows RTSP playback check passed. Any further device tests remain subject to the applicable approval gate.

### A04 recording-status checkpoint

| ID | Date | Evidence | Proposed test | Status |
|---|---|---|---|---|
| A04 | 2026-11-28 | A02 advertised 2016 in both runs. Novatek platform guide section 5.2.15 documents a parameterless elapsed-recording-time query that can reset at loop boundaries. A03 verified bench preview availability. | With backed-up footage and an existing spare SD, compare 2016 with the LCD before, during and after one owner-controlled short recording. Take two active samples several seconds apart. Check the finalized test clip locally. Keep RTSP closed to isolate this test. | PENDING owner approval of the manual recording test and confirmation of the spare card and backup. |

A positive reading that advances while the LCD shows recording is evidence for active recording in that tested condition. A single zero near recording start or a loop boundary is inconclusive. The idle samples and finalized clip provide independent checks. If a spare is unavailable, defer the recording portion. An idle-only read, if separately approved, cannot establish active status. No Phase 1A command allowlist change or new camera query has been made.

A04 query execution was approved and the owner confirmed their footage backup. The read-only samples were collected during an owner-controlled recording with the existing card. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md). Clips were left on the camera. Local playback verification remains pending.

A04 execution is complete. The owner confirmed local playback of the finalized clip. The observed recording indication is verified for the two tested cycles on v1.4.9. The 2016 response did not establish a camera-reported duration. No requirement change was made. Combined recording and RTSP remains a separate test.

### Short recording and preview overlap check

The owner replied "go ahead" to the next recording and preview checkpoint. Approval covers a short bench observation with one existing stream endpoint and read-only 2016 samples before, during and after decoding. It is separate from the D01 one-hour durability test. A temporary helper was prepared and the camera returned 0 at the idle preflight. The overlap test awaits an owner-confirmed active recording. The approved probe sends no camera recording commands, SD commands or setting changes.

The owner explicitly selected the backed-up original SD card for this short overlap check. The owner controls recording from the camera. Codex will open the existing RTSP endpoint and read the recording indication only. This card choice applies to this short check.

### Sustained Dual Mode duration

The owner approved proceeding to the Dual Mode checkpoint, reported a three-minute loop setting, and offered the backed-up original card. The owner asked why the test needed an hour. D01 still specifies at least 60 minutes for sustained validation. A 10-minute preliminary run would cover approximately three rollovers and give faster feedback. It would leave long-duration stability unverified. The operator has not selected a duration for this run. A local observation script for either duration was prepared. Its progress parser was checked with 30 synthetic FFmpeg frames. No new camera command was sent during preparation and no sustained run was started.

The owner selected the 10-minute preliminary run on the backed-up original card, using the reported three-minute loop setting. This is a separate feasibility run and leaves the 60-minute D01 criterion unchanged. Use the same verified preview endpoint and 2016 status samples. The owner starts and stops recording on the camera.

### D01 one-hour approval

The owner requested the full one-hour Dual Mode test and reported the card installed in response to the spare-card setup. Proceed on the existing stable bench setup with the reported three-minute loop setting. Sample the verified recording indication while decoding the existing RTSP stream with the viewer keepalive that worked in the preliminary run. The owner operates the recording button. The test requires at least 60 minutes of preview observation and a subsequent SD clip check.

D01 execution was attempted twice. Neither attempt reached one hour because the Windows relay stopped on an RTSP reply. Camera settings and preview quality were not changed. No further long run was started. Short diagnostic isolation and local clip verification are the next evidence steps.


### Q15 — Preview activation and recovery

The owner adopted an iPad Rear View button for on-demand preview and requested Refresh while continuous preview is selected. On demand is the Jeep Dash default. Continuous preview remains a selectable setting for Rear Cam and Dual Mode. Refresh replaces only the viewer session and may briefly blank the screen while it waits for a new frame. The recording state stays independent of viewer controls.

The 51-minute Windows run showed active recording after a preview timeout. It supports testing viewer recovery separately from recording. D04–D05 cover repeated open and close, refresh, first-frame timing, stale-frame handling and clip playback. D01 one-hour continuous acceptance remains open. This decision approves the product behavior. Windows bench validation and the iPad implementation follow their applicable gates.

### D04/D05 Windows bench approval

On 28 November 2026 the owner confirmed the battery-less SJ6 Legend v1.4.9 was idle on stable bench power, with its existing AP at 192.168.1.254 and a spare SD card installed with existing recordings backed up. The owner approved both stages of the short Windows checkpoint: the idle sequence and one owner-operated recording with a viewer-only interruption and local clip playback afterward. The owner controls the physical recording button. This approval covers the existing RTSP endpoint and read-only 2016 checks during the checkpoint.

### D02 Windows bench approval

On 28 November 2026 the owner replied "bench ready, approve D02" to the short Windows recovery procedure. Approval covered an owner-operated recording on the backed-up spare SD, disconnecting and rejoining the same SJ6 AP on the laptop only, viewer recovery, read-only recording status checks and local clip playback. The owner controls camera recording. The optional continuous-view one-hour D01 acceptance is deferred while validating the on-demand workflow. Its 60-minute acceptance criterion still applies.

### N01 AP recovery precheck approval

On 28 November 2026 the owner replied "approve AP recovery check". Approval covered the local camera AP off/on toggle while idle, Windows reconnecting to the same AP and read-only before/after status. A STA configuration change requires separate approval.

### L03 automatic camera Wi-Fi startup

| ID | Date | Evidence | Direction | Owner decision | Acceptance | Status |
|---|---|---|---|---|---|---|
| L03 startup requirement | 2026-11-28 | Owner reports stock Wi-Fi requires manual activation after restart and manual intervention is impractical. | Offline investigation of automatic AP startup under L03. | Require camera Wi-Fi to come on automatically after restart. | Direct-AP Rear View depends on AP startup without manual input and with automatic recording preserved. | CONFIRMED requirement. Implementation and device gates pending. |

### L03 Step 2 — experimental auto-Wi-Fi bench build & risk acknowledgment

| ID | Date | Evidence | Options | Owner decision | Impact / acceptance test | Status |
|---|---|---|---|---|---|---|
| L03 Step 2 | 2026-11-29 | Stock v1.4.9 has no built-in auto-Wi-Fi setting; Step 1 offline patch design, host model (11/11 OK), BCL1 round-trip, and `NTKFWinfo` CRC verification passed. Exact PCB/LCD revision and onboard loader failed-boot recovery remain unverified (F01/F02). | (A) Stop here and keep stock firmware with manual Wi-Fi toggle; (B) Acknowledge unverified brick/recovery risk and build the local L03 auto-Wi-Fi bench image (`SJ6CAM.bin` only; `LD96660A.bin` untouched) with removable `A:\AUTOWIFI` opt-in marker. | Owner replied `"Strat step 2 i agree on the risk"` (29 Nov 2026). | Local ignored artifact built at `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (SHA-256 `30b68c5ae24b68204e3922d2e40072b410f6579e03ce6567fce6ffe37467ea39`) + `AUTOWIFI` marker template. Stock `v1.4.9/SJ6CAM.bin` and `LD96660A.bin` untouched. Step 3 bench flash is operator-executed only after confirming footage backup, spare FAT32 SD card, and stable bench USB power; see `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`. | APPROVED for local build & operator-controlled Step 3/4 bench trial |
