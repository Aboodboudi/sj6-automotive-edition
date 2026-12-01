# CAPABILITY_MATRIX.md — SJ6 Legend Capability & Command Matrix

Last updated: 2026-11-28 (Updated with live `cmd=3002` evidence from `evidence/live-20261128-133954` and `evidence/live-20261128-134125`; `cmd=3012` multi-`<String>` payload still pending capture)  
Target device: SJCAM SJ6 Legend (firmware string: **PENDING — `cmd=3012` returned HTTP 200 / 217 bytes with 5 `<String>` tags**)

## Status Definitions (Strict Epistemic Labels)

| Label | Meaning |
|---|---|
| `UNKNOWN / UNVERIFIED` | Not yet tested against the owner's actual SJ6 Legend. |
| `ADVERTISED_UNVERIFIED` | Command ID appeared in live `cmd=3002` output (74 IDs observed). **Not proof** the command works, is safe, or has expected semantics. |
| `NOT_ADVERTISED` | Command ID did **not** appear in live `cmd=3002` output. Strong signal it may be unsupported on stock firmware, though not absolute proof without further verification. |
| `VERIFIED_READ_ONLY` | Empirically observed and confirmed read-only on the owner's SJ6 Legend with recorded artifact. |
| `VERIFIED_MUTATION` | Empirically verified write/control behavior on spare SD after explicit phase approval. |
| `FORBIDDEN_BY_POLICY` | Explicitly prohibited by project safety rules (e.g., SD format `3010`, delete all `4004`, factory reset `3011`, firmware upload `3013`). |

---

## 1. Phase 1A Read-Only Allowlist (Live Evidence Summary)

| Cmd ID | Platform Candidate Meaning | Live Phase 1A Result | Notes / Evidence |
|---|---|---|---|
| `3012` | Query firmware version string | **HTTP 200 (217 B), 5 `<String>` elements — payload pending** | `evidence/version-20261128-135437/report.json` showed `<Cmd>3012</Cmd>`, `<Status>`, and **5 `<String>`** elements (rejected by strict 1-string parser). Updated `analyzer/xml_parser.py` now parses multi-`<String>` responses cleanly; re-run `.\run_analyzer.cmd probe` to capture sanitized version strings. |
| `3002` | Query supported command list | **VERIFIED_READ_ONLY (74 IDs captured)** | Identical across two live runs (`133954` & `134125`, HTTP 200, 1247 B, 36–37 ms). Schema: repeated `<Cmd>` under `<Function>`. |

---

## 2. Phase 1B Candidate Read-Only Queries (Blocked Until Owner Approval)

| Cmd ID | Platform Candidate Meaning | Status From Live `3002` | Relevant Requirement |
|---|---|---|---|
| `3014` | Query current camera status / settings map | `ADVERTISED_UNVERIFIED` | Truthful status reconciliation (`A04`, `P0`) |
| `3017` | Query free storage space | `ADVERTISED_UNVERIFIED` | SD remaining time / storage alerts (`P1`) |
| `3024` | Query SD card presence / status | `ADVERTISED_UNVERIFIED` | Missing/full/corrupt SD warning (`R05`, `P0`) |
| `2016` | Query active movie recording elapsed time | `ADVERTISED_UNVERIFIED` | Live REC confirmation (`A04`, `P0`) |
| `3015` | Query SD card file list | `ADVERTISED_UNVERIFIED` | Remote file browser (`Q12`, `U03`, `U05`) |
| `3019` | Query battery level | `ADVERTISED_UNVERIFIED` | Power telemetry check on battery-less unit |
| `3025` | Query camera info/version variant | `ADVERTISED_UNVERIFIED` | Additional metadata check |
| `3037` | Query current operating mode | **`NOT_ADVERTISED`** | Mode may instead be exposed inside `3014` or `3016`; check in Phase 1B |

---

## 3. V1.4 Feature-to-Capability Mapping (Updated With Live `3002`)

| Feature Area | V1.4 Requirement | Candidate IDs Observed (`ADVERTISED_UNVERIFIED`) | Candidate IDs Missing (`NOT_ADVERTISED`) | Assessment / Next Gate |
|---|---|---|---|---|
| Firmware identification | Exact model & FW string | `3012` (HTTP 200, 5 `<String>` tags) | — | Re-run `.\run_analyzer.cmd probe` to capture sanitized 5-string `3012` output (`A02`). |
| Live video stream (RTSP) | Rear Cam & Dual Mode live preview | `2014`, `2015` | `2017`, `2018` | Run read-only `ffprobe` / `ffplay` check (`A03`). |
| Recording control & settings | 1080p30/60, loop, WDR, audio, stamp (`Q03`, `Q04`, `Q13`) | `2001`, `2002`, `2003`, `2004`, `2005`, `2006`, `2007`, `2008`, `2009`, `2010`, `2013`, `2019`, `2021`, `2022` | `2011`, `2012` (SJCAM-specific `9002–9013` present — do NOT probe blindly!) | Phase 1B read-only `3014` first; write tests on spare SD only after approval. |
| Operating mode switching | Dash / Rear / Dual (`Q02`) | `3001` | `3037` | Check mode status inside `3014` during Phase 1B. |
| Time synchronization | Sync local time from iPad (`R06`) | `3005`, `3006` | — | Verify safe boundary sync in Phase 1B/4. |
| Remote file list & single delete | View, download, confirmed single delete (`Q12`, `U03`, `U05`) | `3015`, `4001`, `4002`, `4003` | Remote protect/lock ID unknown | Verify `3015` read-only in Phase 1B; check whether clip protection is exposed. |
| SD Format / Delete All / Reset / Flash | Permanently excluded by safety policy (`Q12`) | **`3010`, `3011`, `3013`, `4004` advertised by camera** | — | **`FORBIDDEN_BY_POLICY`** — permanently blocked in analyzer & future app. |
| **Wi-Fi STA mode (Share LAN)** | Join Share hotspot (`L01`, `N01`, `N02`) | `3003`, `3004`, `3018` (AP/Wi-Fi config & reconnect) | **`3032`, `3033` NOT ADVERTISED** | **Early `L01` signal:** Standard Novatek STA commands `3032`/`3033` are absent from `3002`. Do NOT call `3003`/`3004`/`3018` yet; verify in Phase 3 / firmware audit (`L01`: offline minimal firmware research first). |
| LCD sleep / power control | LCD sleep 30s (`P1`) | `3007` | — | Verify whether `3007` is LCD sleep or power-off before any write. |
| Unmapped SJCAM / Vendor IDs | Unknown semantics | `1001–1012`, `3016`, `3021–3023`, `3027–3030`, `5001`, `8001–8002`, `9002–9013` | — | **DO NOT PROBE BLINDLY** (HTTP GET can mutate state; `3029` is sensitive Wi-Fi credential query). |
