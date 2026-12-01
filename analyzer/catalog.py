"""Candidate Novatek NT9666x command reference catalog and V1.4 capability evaluator.

IMPORTANT:
- Entries here are PLATFORM-DOCUMENTED / COMMUNITY CANDIDATES only (see REFERENCES.md).
- Presence of an ID in live cmd=3002 output means ADVERTISED_UNVERIFIED, NEVER VERIFIED.
- Destructive commands (e.g. 3010 SD format, 4004 delete all) are explicitly tagged
  FORBIDDEN_BY_POLICY so they are never accidentally proposed or enabled.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .xml_parser import ParsedCommandListResponse, ParsedFirmwareResponse


@dataclass(frozen=True)
class CommandRef:
    cmd_id: int
    candidate_name: str
    category: str
    access_class: str  # read_only_phase1a | read_only_phase1b | write_config | network_high_risk | destructive_forbidden | system_control
    v14_relevance: str
    safety_note: str


# Independently compiled candidate reference table from public Novatek NT9666x docs.
CANDIDATE_NOVATEK_CATALOG: dict[int, CommandRef] = {
    # --- Phase 1A Read-Only Allowlist ---
    3012: CommandRef(
        3012,
        "Query firmware version",
        "identification",
        "read_only_phase1a",
        "Exact firmware revision identification (Phase 1A / A02).",
        "Allowed in Phase 1A.",
    ),
    3002: CommandRef(
        3002,
        "Query supported command list",
        "identification",
        "read_only_phase1a",
        "Discover advertised command IDs (Phase 1A / A02).",
        "Allowed in Phase 1A. Advertisement is NOT proof of behavior.",
    ),
    # --- Phase 1B Candidate Read-Only Status Queries ---
    3014: CommandRef(
        3014,
        "Query current camera status/settings",
        "status_readonly",
        "read_only_phase1b",
        "Truthful status reconciliation & readback (P0 / A04 / U01).",
        "Phase 1B candidate; blocked in Phase 1A.",
    ),
    3017: CommandRef(
        3017,
        "Query free storage space",
        "status_readonly",
        "read_only_phase1b",
        "SD remaining recording time and full-card alerts (P1 / R05).",
        "Phase 1B candidate; blocked in Phase 1A.",
    ),
    3024: CommandRef(
        3024,
        "Query SD card status/presence",
        "status_readonly",
        "read_only_phase1b",
        "Missing/full/corrupt SD warning (P0 / R05).",
        "Phase 1B candidate; blocked in Phase 1A.",
    ),
    3037: CommandRef(
        3037,
        "Query current camera mode",
        "status_readonly",
        "read_only_phase1b",
        "Actual vs. desired operating mode truth (P0 / A04).",
        "Phase 1B candidate; blocked in Phase 1A.",
    ),
    2016: CommandRef(
        2016,
        "Query active movie recording time",
        "status_readonly",
        "read_only_phase1b",
        "Verify active REC state and detect gaps (P0 / A04 / U06).",
        "Phase 1B candidate; blocked in Phase 1A.",
    ),
    3015: CommandRef(
        3015,
        "Query SD file list",
        "file_management",
        "read_only_phase1b",
        "Remote file browser listing (Q12 / U03 / U05).",
        "Phase 1B candidate; read-only listing only.",
    ),
    3019: CommandRef(
        3019,
        "Query battery level",
        "status_readonly",
        "read_only_phase1b",
        "Power/battery telemetry check on battery-less camera.",
        "Phase 1B candidate; must not fabricate telemetry if N/A.",
    ),
    3025: CommandRef(
        3025,
        "Query current camera version/info variant",
        "status_readonly",
        "read_only_phase1b",
        "Additional device metadata if supported.",
        "Phase 1B candidate; review before use.",
    ),
    3029: CommandRef(
        3029,
        "Query Wi-Fi SSID/password (SENSITIVE)",
        "network_sensitive",
        "network_high_risk",
        "Do NOT query or log Wi-Fi credentials by default.",
        "Sensitive credential endpoint; avoid in automated logs.",
    ),
    # --- Recording & Quality Control Candidates (Write — Phase 1B+/2/4/7 only) ---
    2001: CommandRef(
        2001,
        "Start / stop movie recording",
        "recording_control",
        "write_config",
        "Dash Cam / Dual Mode recording control & Q13 stop/resume.",
        "MUTATING command. Requires spare SD & Phase 1B+ approval.",
    ),
    2002: CommandRef(
        2002,
        "Movie resolution / FPS setting",
        "recording_settings",
        "write_config",
        "User-selectable recording profiles (Q03 / 1080p30 baseline).",
        "MUTATING; typically requires idle state (Q13).",
    ),
    2003: CommandRef(
        2003,
        "Cyclic / loop recording duration",
        "recording_settings",
        "write_config",
        "1/3/5-minute loop segmentation (R03).",
        "MUTATING; typically requires idle state (Q13).",
    ),
    2004: CommandRef(
        2004,
        "Movie HDR / WDR setting",
        "recording_settings",
        "write_config",
        "WDR toggle and resource comparison (D03).",
        "MUTATING; typically requires idle state (Q13).",
    ),
    2005: CommandRef(
        2005,
        "Movie EV / exposure compensation",
        "recording_settings",
        "write_config",
        "Optional image tuning.",
        "MUTATING; review before use.",
    ),
    2006: CommandRef(
        2006,
        "Motion detection setting",
        "recording_settings",
        "write_config",
        "Verify disabled to avoid unintended recording pauses.",
        "MUTATING; review before use.",
    ),
    2007: CommandRef(
        2007,
        "Movie audio recording on/off",
        "recording_settings",
        "write_config",
        "Configurable recording audio (Q04).",
        "MUTATING; typically requires idle state (Q13).",
    ),
    2008: CommandRef(
        2008,
        "Movie date stamp on/off",
        "recording_settings",
        "write_config",
        "Date/time stamp configuration.",
        "MUTATING; review before use.",
    ),
    2011: CommandRef(
        2011,
        "G-sensor sensitivity setting",
        "recording_settings",
        "write_config",
        "Optional G-sensor event protection (P2).",
        "MUTATING; review before use.",
    ),
    2012: CommandRef(
        2012,
        "Movie EIS / gyro stabilization (candidate)",
        "recording_settings",
        "write_config",
        "EIS off initially, compare crop/load (D03).",
        "MUTATING; candidate ID varies across Novatek builds.",
    ),
    2013: CommandRef(
        2013,
        "Movie bitrate / quality (candidate)",
        "recording_settings",
        "write_config",
        "Recording bitrate / quality profile tuning.",
        "MUTATING; verify exact semantics on device.",
    ),
    # --- Streaming / Live View Candidates ---
    2014: CommandRef(
        2014,
        "Live view stream resolution/size (candidate)",
        "streaming",
        "write_config",
        "Independent stream quality reduction (L02 / L04 / L14).",
        "MUTATING; critical for L02/L14 if supported.",
    ),
    2015: CommandRef(
        2015,
        "Live view start / stop",
        "streaming",
        "write_config",
        "RTSP live preview control.",
        "MUTATING; interrupts/controls live view.",
    ),
    2017: CommandRef(
        2017,
        "Live view / dual stream bitrate (candidate)",
        "streaming",
        "write_config",
        "Latency and bandwidth tuning (L05 / L14).",
        "MUTATING; candidate ID varies across builds.",
    ),
    2018: CommandRef(
        2018,
        "Live view streaming mode / codec (candidate)",
        "streaming",
        "write_config",
        "Stream pipeline configuration (L02 / L05).",
        "MUTATING; review before use.",
    ),
    3001: CommandRef(
        3001,
        "Change camera operating mode (photo/movie/playback)",
        "mode_control",
        "write_config",
        "Mode switching between recording and playback/preview.",
        "MUTATING; interrupts recording/stream.",
    ),
    # --- Time Sync Candidates ---
    3005: CommandRef(
        3005,
        "Set camera date",
        "time_sync",
        "write_config",
        "iPad local date sync at safe segment boundary (R06).",
        "MUTATING; defer until safe boundary when recording.",
    ),
    3006: CommandRef(
        3006,
        "Set camera time",
        "time_sync",
        "write_config",
        "iPad local time sync at safe segment boundary (R06).",
        "MUTATING; defer until safe boundary when recording.",
    ),
    # --- Power / LCD / System ---
    3007: CommandRef(
        3007,
        "Auto power off / LCD sleep (candidate)",
        "system_control",
        "write_config",
        "LCD sleep target 30s (P1).",
        "MUTATING; verify whether this controls LCD sleep or full power-off.",
    ),
    3008: CommandRef(
        3008,
        "Language setting",
        "system_control",
        "write_config",
        "Not required.",
        "MUTATING; out of scope.",
    ),
    3009: CommandRef(
        3009,
        "TV format / frequency setting",
        "system_control",
        "write_config",
        "Not required.",
        "MUTATING; out of scope.",
    ),
    3011: CommandRef(
        3011,
        "Factory reset / system reset (DESTRUCTIVE)",
        "destructive",
        "destructive_forbidden",
        "FORBIDDEN without explicit emergency recovery gate.",
        "DESTRUCTIVE — DO NOT CALL.",
    ),
    3013: CommandRef(
        3013,
        "Firmware upload / update trigger (DESTRUCTIVE)",
        "destructive",
        "destructive_forbidden",
        "FORBIDDEN in Phases 0–4; requires Phase 5/6 recovery gate.",
        "FLASHING RISK — DO NOT CALL.",
    ),
    # --- Destructive / Policy-Forbidden Storage Commands ---
    3010: CommandRef(
        3010,
        "Format SD card (FORBIDDEN BY POLICY)",
        "destructive",
        "destructive_forbidden",
        "Explicitly excluded by owner decision Q12.",
        "FORBIDDEN BY POLICY — NEVER EXPOSE OR CALL.",
    ),
    4003: CommandRef(
        4003,
        "Delete single file",
        "file_management",
        "write_config",
        "Confirmed single-file deletion of eligible finalized unprotected clip (Q12 / U05).",
        "DESTRUCTIVE FILE MUTATION — Phase 7 only with spare SD & confirmation.",
    ),
    4004: CommandRef(
        4004,
        "Delete ALL files (FORBIDDEN BY POLICY)",
        "destructive",
        "destructive_forbidden",
        "Explicitly excluded by owner decision Q12 (no bulk erase).",
        "FORBIDDEN BY POLICY — NEVER EXPOSE OR CALL.",
    ),
    # --- High-Risk Network / Wi-Fi STA Commands (Lockout Risk) ---
    3003: CommandRef(
        3003,
        "Set Wi-Fi SSID (HIGH RISK)",
        "network_high_risk",
        "network_high_risk",
        "Wi-Fi configuration; can break AP connection.",
        "HIGH LOCKOUT RISK — Phase 3 only after AP recovery verified.",
    ),
    3004: CommandRef(
        3004,
        "Set Wi-Fi passphrase (HIGH RISK)",
        "network_high_risk",
        "network_high_risk",
        "Wi-Fi credentials; never log query string.",
        "HIGH LOCKOUT RISK — Phase 3 only after AP recovery verified.",
    ),
    3018: CommandRef(
        3018,
        "Reconnect / apply Wi-Fi mode (HIGH RISK)",
        "network_high_risk",
        "network_high_risk",
        "Apply AP/STA Wi-Fi transition (N01 / L01).",
        "HIGH LOCKOUT RISK — Phase 3 only after physical AP recovery verified.",
    ),
    3032: CommandRef(
        3032,
        "Set Wi-Fi STA SSID/mode (HIGH RISK)",
        "network_high_risk",
        "network_high_risk",
        "Join Share hotspot in STA mode (N01 / L01).",
        "HIGH LOCKOUT RISK — Phase 3 only after physical AP recovery verified.",
    ),
    3033: CommandRef(
        3033,
        "Set Wi-Fi STA password/config (HIGH RISK)",
        "network_high_risk",
        "network_high_risk",
        "Join Share hotspot in STA mode (N01 / L01).",
        "HIGH LOCKOUT RISK — Phase 3 only after physical AP recovery verified.",
    ),
}


@dataclass(frozen=True)
class CapabilityDomainAssessment:
    domain: str
    requirement_ref: str
    status: str  # NOT_RUN | UNAVAILABLE_ERROR | ADVERTISED_UNVERIFIED | NOT_ADVERTISED
    candidate_ids: list[int]
    advertised_ids: list[int]
    missing_candidate_ids: list[int]
    epistemic_note: str
    next_step: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


_DOMAIN_DEFINITIONS: tuple[tuple[str, str, tuple[int, ...], str], ...] = (
    (
        "Firmware Identification",
        "Phase 1A / A02",
        (3012,),
        "Verify firmware string against camera on-screen menu and physical model label.",
    ),
    (
        "Read-Only Status & Telemetry",
        "P0 / A04 / R05",
        (3014, 3017, 3024, 3037, 2016),
        "Review advertised subset and approve individual read-only queries in Phase 1B.",
    ),
    (
        "Recording Control & Profiles",
        "Q03 / Q04 / Q13 / U01",
        (2001, 2002, 2003, 2004, 2007, 2008),
        "Verify idle-state requirement and read-back semantics on spare SD in Phase 1B.",
    ),
    (
        "Independent Stream Quality Control",
        "L02 / L04 / L14 / D03",
        (2014, 2015, 2017, 2018),
        "Test whether live stream resolution/bitrate can adjust independently of recording in Phase 1B/2.",
    ),
    (
        "Remote File Listing & Single Delete",
        "Q12 / U03 / U05",
        (3015, 4003),
        "Verify read-only file listing in Phase 1B; check whether remote protect/lock API exists; keep format (3010) and delete-all (4004) permanently disabled.",
    ),
    (
        "Time Synchronization",
        "R06 / L08",
        (3005, 3006),
        "Test safe date/time sync at idle/segment boundary in Phase 1B/4.",
    ),
    (
        "Wi-Fi STA Mode (Share Coexistence)",
        "L01 / N01 / N02",
        (3032, 3033, 3018),
        "Do NOT touch until Phase 3 and only after physical AP recovery is verified; if unsupported, follow confirmed L01 (offline minimal firmware investigation).",
    ),
    (
        "LCD Sleep / System Power Control",
        "P1 (30s LCD sleep)",
        (3007,),
        "Verify whether candidate 3007 controls LCD sleep vs. full shutdown before any write.",
    ),
)


def evaluate_capabilities(
    firmware_resp: ParsedFirmwareResponse | None,
    commands_resp: ParsedCommandListResponse | None,
) -> dict[str, object]:
    """Build a structured, strictly honest capability assessment from 3012/3002 results."""
    advertised_set: set[int] = set()
    commands_available = False

    if commands_resp is not None and commands_resp.ok:
        advertised_set = set(commands_resp.advertised_commands)
        commands_available = True

    mapped_advertised: list[dict[str, object]] = []
    unknown_advertised: list[int] = []
    phase1b_readonly_candidates: list[dict[str, object]] = []
    forbidden_advertised: list[dict[str, object]] = []
    high_risk_network_advertised: list[dict[str, object]] = []

    for cid in sorted(advertised_set):
        ref = CANDIDATE_NOVATEK_CATALOG.get(cid)
        if ref is None:
            unknown_advertised.append(cid)
            continue

        entry = {
            "cmd_id": ref.cmd_id,
            "candidate_name": ref.candidate_name,
            "category": ref.category,
            "access_class": ref.access_class,
            "device_status": "ADVERTISED_UNVERIFIED",
            "v14_relevance": ref.v14_relevance,
            "safety_note": ref.safety_note,
        }
        mapped_advertised.append(entry)

        if ref.access_class == "read_only_phase1b":
            phase1b_readonly_candidates.append(entry)
        elif ref.access_class == "destructive_forbidden":
            forbidden_advertised.append(entry)
        elif ref.access_class == "network_high_risk":
            high_risk_network_advertised.append(entry)

    domain_assessments: list[dict[str, object]] = []
    for domain, req_ref, cand_ids, next_step in _DOMAIN_DEFINITIONS:
        if domain == "Firmware Identification":
            if firmware_resp is None:
                status = "NOT_RUN"
                note = "cmd=3012 was not executed."
            elif firmware_resp.ok:
                status = "OBSERVED_STRING_UNVERIFIED_AGAINST_MENU"
                note = (
                    f"Observed firmware string {firmware_resp.firmware_string!r} via cmd=3012. "
                    "Cross-check against physical camera menu screen and model label."
                )
            else:
                status = "UNAVAILABLE_ERROR"
                note = f"cmd=3012 failed: {firmware_resp.error}"

            adv = [c for c in cand_ids if c in advertised_set]
            miss = [c for c in cand_ids if c not in advertised_set]
            domain_assessments.append(
                CapabilityDomainAssessment(
                    domain=domain,
                    requirement_ref=req_ref,
                    status=status,
                    candidate_ids=list(cand_ids),
                    advertised_ids=adv,
                    missing_candidate_ids=miss,
                    epistemic_note=note,
                    next_step=next_step,
                ).to_dict()
            )
            continue

        if commands_resp is None:
            status = "NOT_RUN"
            note = "cmd=3002 was not executed; capability remains UNKNOWN."
            adv = []
            miss = list(cand_ids)
        elif not commands_available:
            status = "UNAVAILABLE_ERROR"
            note = f"cmd=3002 did not return a valid command list ({commands_resp.error}); capability remains UNKNOWN."
            adv = []
            miss = list(cand_ids)
        else:
            adv = [c for c in cand_ids if c in advertised_set]
            miss = [c for c in cand_ids if c not in advertised_set]
            if adv:
                status = "ADVERTISED_UNVERIFIED"
                note = (
                    f"Advertised {len(adv)}/{len(cand_ids)} candidate ID(s) in cmd=3002. "
                    "Advertisement is NOT proof of runtime behavior or SJ6 Legend support."
                )
            else:
                status = "NOT_ADVERTISED"
                note = (
                    "None of the documented Novatek candidate IDs appeared in cmd=3002. "
                    "Feature may be unsupported or use a non-standard/firmware-only interface."
                )

        domain_assessments.append(
            CapabilityDomainAssessment(
                domain=domain,
                requirement_ref=req_ref,
                status=status,
                candidate_ids=list(cand_ids),
                advertised_ids=adv,
                missing_candidate_ids=miss,
                epistemic_note=note,
                next_step=next_step,
            ).to_dict()
        )

    return {
        "epistemic_policy": (
            "All capabilities derived from cmd=3002 are ADVERTISED_UNVERIFIED only. "
            "No command is marked VERIFIED until empirically tested and approved in Phase 1B+."
        ),
        "firmware_string_observed": (
            firmware_resp.firmware_string
            if firmware_resp is not None and firmware_resp.ok
            else None
        ),
        "total_advertised_commands": len(advertised_set),
        "mapped_advertised_count": len(mapped_advertised),
        "unknown_advertised_count": len(unknown_advertised),
        "domain_assessments": domain_assessments,
        "phase1b_readonly_candidates": phase1b_readonly_candidates,
        "high_risk_network_advertised": high_risk_network_advertised,
        "forbidden_by_policy_advertised": forbidden_advertised,
        "mapped_advertised_commands": mapped_advertised,
        "unknown_advertised_ids": unknown_advertised,
    }
