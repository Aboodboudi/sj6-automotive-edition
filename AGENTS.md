# AGENTS.md — SJ6 Automotive Edition

## Mission and target
Develop an evidence-led three-mode automotive camera system for the owner's SJCAM SJ6 Legend (not SJ6 Air or another model), powered by an ignition-switched car charger with the internal battery removed. The target viewer is an iPad 7 Wi-Fi, A10, iPadOS 18.7.10, palera1n (rootless presumed, verify), using existing Showcase + Share for wireless CarPlay. iPhone audio remains connected to Uconnect. ChargeLimiter and existing Shortcuts are independent; do not modify them. Windows laptop is the primary development host; WSL2 or Mac is optional for later native builds.

## Read first
Read PROJECT.md, PHASES.md, TEST_MATRIX.md, REFERENCES.md and OWNER_DECISIONS.md. Use START_HERE.md for operator instructions. Keep a device evidence file based on DEVICE_EVIDENCE.md and an implementation log. Treat earlier design mockups and candidate command IDs as hypotheses, never verified hardware capabilities.

## Non-negotiable boundaries
- First session: Phase 0 and Phase 1A only. Build a Windows-compatible read-only analyzer and offline tests. Do not send any write, configuration, recording, update, restart or Wi-Fi transition commands in this phase. Never run automatic command enumeration by guessing numeric IDs; HTTP GET can mutate camera state. Only documented, reviewed query IDs may be called, against the single operator-specified camera on the isolated local network. No network scanning, internet-facing server, automatic firmware download or flashing.
- Preserve user recordings. No SD formatting, file deletion, factory reset, bootloader writes, partition changes, flash writes, or firmware upload without a separate explicit gate. Copy footage before even controlled recording tests; use a spare known-good SD card for write/power-loss tests.
- Never flash firmware unless the exact model/hardware revision, stock recovery image and viable recovery procedure are established; review binary format, checksums, partition layout, signature constraints and repack round-trip first. No invented SDK, recovery procedure, addresses or firmware APIs. Stop if evidence is missing. Firmware images stay outside Git; no proprietary code redistribution.
- Do not make changes to Showcase, Share, ChargeLimiter, Shortcuts or vehicle systems. Do not disable Apple protection mechanisms. No vehicle interface or automatic reverse signal in scope; manual rear-view activation only. No additional hardware. Standalone Jeep Dash is default; offline Showcase integration investigation is permitted only if app switching causes disconnections (L12); installed-app changes require separate approval.
- Do not claim hardware tests ran unless observed with artifacts. Record actual firmware, transport, response, timing, test conditions and status. Separate platform-documented, observed, unsupported and unknown. Capability listing is not proof that a command works.
- Treat the rear view as a supplemental parking aid; no stale frame presented as live, no fabricated telemetry, no promises of safe reversing or guaranteed latency. Use only parked/bench validation before road use. Temperature and power safeguards are conservative; do not bypass native protection.
- Never log Wi-Fi passwords, pairing secrets, camera serials or identifiable footage by default. Local-only, trusted network; legacy HTTP/RTSP may be unencrypted. No arbitrary URL following, external entities, automatic retries of write actions or uncontrolled shell calls. Use explicit timeouts and bounded response sizes. Keep dependencies pinned and license notes.

## Engineering approach
One shared camera engine with three persistent profiles; reuse stock encoder/ISP/recording components where possible. Separate capability adapter, connection state, recording state, stream state, and UI. Explicit state machine and verified read-back after writes; serialize mutations. Unknown capabilities are disabled with a reason. Never report desired state as actual state. Avoid redundant firmware work if stock API or an external app can satisfy a requirement.

Phase 1 analyzer: Python 3.11+ stdlib, CLI first, offline fixture tests, JSON + sanitized raw responses, optional ffprobe/VLC guidance. A polished UI can follow; do not install unnecessary frameworks. Later iPad: native landscape UIKit/Objective-C or another verified compatible stack, local network permission/ATS scoped as necessary, RTSP player library evaluated for licensing and arm64 build; rootless Theos only after toolchain and jailbreak verification. Keep iPad client usable without modifying Showcase.

## Delivery rules
At each phase provide code, tests with actual output, manual steps, known limitations, risks, changed files and next gate. Commit small changes when Git available. Keep a capability matrix and decision log; no advancement into mutation, firmware, installation or field testing without the user's approval of the prior gate. Clearly label mock UI and simulated data. If a toolchain is unavailable, deliver source and instructions, not a fake DEB or firmware binary.

## Owner consultation — mandatory
Follow OWNER_DECISIONS.md for preferences and every consequential limitation. Never silently drop, downgrade, substitute or expand a feature; never choose paid hardware, a firmware risk, a recording interruption policy, or a new integration without the owner's explicit decision. Ask unresolved questions relevant to the current phase; do not repeat known facts. Provide evidence, alternatives, recommendation and impact. Log decisions and update project/test requirements after approval. If a decision is pending, block only the affected work and continue safe unrelated tasks. First session remains read-only Phase 0/1A.

## Owner-confirmed V1.4 scope
Q01–Q14 are confirmed in OWNER_DECISIONS.md. Do not re-ask them. Standalone Jeep Dash, manual rear view, no additional hardware. Ask before any departure from these constraints. Q11 and nine fallback directions are confirmed. Q12–Q14 are also confirmed. Only new evidence-dependent decisions remain open. Follow the approved policies below; keep actual hardware results unverified until tested.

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

## Final owner decisions (Q12–Q14)
- Remote file browser: view, download, protect and manually delete with confirmation; formatting excluded. Deletion only for eligible finalized inactive files, while parked, after verified capability, explicit item-specific confirmation and applicable phase approval. Protected clips require a separate explicit unprotect action before deletion; never auto-delete them. Re-read current file identity and state, verify operation, never retry ambiguous deletion automatically.
- Settings that require recording to stop: request confirmation, finalize current clip, apply validated change, read back and automatically resume if recording was active before the change. Cancellation does not interrupt recording. On failure, attempt safe restoration of previous settings/recording only if state is known; show persistent warning if recording is not verified. No unattended interruption or false REC indication.
- Separate persistent front/rear mounting profiles, independent of Dash/Rear/Dual operating mode. Viewer-only mirror/rotation/guidelines by default; no change to original recording without explicit setting and verified support. Proposed defaults: front mirror off/guidelines off, rear mirror on/guidelines optional. Calibrate each mount separately; no automatic mount inference.
