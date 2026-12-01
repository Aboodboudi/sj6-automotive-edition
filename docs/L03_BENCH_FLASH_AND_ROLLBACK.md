# L03 Experimental Auto-Wi-Fi — Bench Flash, Acceptance & Rollback Runbook

**Status:** Local bench build ready (offline-verified only). On-device firmware acceptance, runtime stability, and failed-boot recovery remain **unverified** until tested on the bench.  
**Scope:** Application firmware (`SJ6CAM.bin`) only. **NEVER copy or flash `LD96660A.bin` (bootloader).**

---

## 1. Local Build Artifacts & SHA-256 Verification

All firmware binaries stay outside Git under the ignored local folders:

| Role | Path | Size | Expected SHA-256 |
|---|---|---|---|
| **L03 Experimental Firmware (v6)** | `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (copy to SD as `SJCAM001.BIN`) | `4,082,108` bytes | `b29b41adfcf3f00d76de61b80f8e4c6fe3186a17a82e02c7b1e0be2979448855` |
| **Opt-in Marker (0 bytes)** | `evidence/fw-audit-149/l03-build/AUTOWIFI` | `0` bytes | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| **Stock Rollback Firmware** | `v1.4.9/SJ6CAM.bin` (untouched) | `4,081,668` bytes | `7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901` |
| **Stock Loader (DO NOT FLASH)** | `v1.4.9/LD96660A.bin` (untouched) | `62,652` bytes | `835f9b3176e81c97e3b40a1ae232ff558996966a4faf8263087b7adaec82d315` |

Optional PowerShell integrity check before copying to your spare SD card:

```powershell
Get-FileHash `
  'evidence\fw-audit-149\l03-build\SJ6CAM.bin', `
  'v1.4.9\SJ6CAM.bin' `
  -Algorithm SHA256
```

### What this L03 patch changes (and what it leaves alone)
- **Opt-in gated by `AUTOWIFI` file on SD root:** If `AUTOWIFI` is deleted from the SD card root, the camera boots with stock v1.4.9 behavior (no auto-Wi-Fi).
- **One-shot on cold boot with open-clip confirmation & early-join survival:** When `AUTOWIFI` is present on a mounted SD card at boot, the patch starts Wi-Fi AP once, enters `PRIMARY_MODE_MOVIE` + `SYS_SUBMODE_WIFI = 1` (enabling RTSP + recording), keeps recording startup/verification running across AP-ready and across early client transitions (`WiFiModuleLink` ↔ `WiFiMobileLinkOK`), gives each start attempt a full 2-second verification window inside a bounded 10-second overall budget, and only marks boot recording complete after `SMediaRecFSUti_IsActFileOpen(0)` confirms a clip file handle opened (clearing recording flags cleanly on timeout so HTTP `2016` never reports a false recording).
- **Fallback if Wi-Fi fails:** If Wi-Fi initialization fails on boot, it closes the Wi-Fi wait window and triggers normal Car Mode recording.
- **Safe manual Wi-Fi off:** Turning Wi-Fi off manually via the camera UI/key stops active recording cleanly first and does **not** re-trigger auto-Wi-Fi until the next reboot.
- **Unchanged:** Bootloader (`LD96660A.bin`), Wi-Fi SSID/password, Car Mode menu setting, Showcase/Share/iPad setup.

---

## 2. Pre-Flash Safety Checklist (Complete Before Step 3)

Confirm all 5 items before touching the camera:

- [ ] **Important footage backed up** from your main SD card.
- [ ] **Spare microSD card ready** (recommended ≤ 32 GB, formatted **FAT32**, freshly emptied). Do not flash using your main SD card if it still holds unbacked footage.
- [ ] **Stable bench USB power** (wall USB adapter, 5 V ≥ 2 A, firmly seated cable — **NOT** a flaky vehicle port or laptop sleep port). Because the SJ6 has **no battery**, losing power mid-flash can brick it.
- [ ] **Car Mode confirmed ON** in camera settings (so automatic recording can be verified on cold boot).
- [ ] **Stock `v1.4.9/SJ6CAM.bin` verified present** on your PC for rollback.

---

## 3. Step 3 — Bench Flash Procedure (Operator-Executed)

1. **Power OFF** the SJ6 Legend completely (unplug USB power).
2. Insert the **spare FAT32 microSD card** into your PC.
3. Copy **ONLY** these two files to the **root folder** of the spare microSD card (for example `E:\`):
   - `evidence/fw-audit-149/l03-build/SJ6CAM.bin` → `<SD_ROOT>\SJ6CAM.bin`
   - `evidence/fw-audit-149/l03-build/AUTOWIFI` → `<SD_ROOT>\AUTOWIFI`
   - **Double-check:** Do **NOT** copy `LD96660A.bin`.
4. Safely eject the microSD card from Windows and insert it into the powered-off SJ6 Legend.
5. Connect the SJ6 Legend to **stable wall USB bench power**.
6. **Do NOT press any buttons or unplug power while flashing:**
   - Watch the status LEDs / screen. On Novatek/SJCAM cameras, flashing typically blinks LEDs with a blank screen for ~15–45 seconds, then reboots automatically into normal UI.
   - Wait a full **60 seconds** after LED blinking stops and the screen settles before touching anything.
7. **Observe what happened:**
   - **Case A — Flashed and rebooted:** After reboot, check whether Wi-Fi starts automatically and recording begins. Unplug power, inspect the SD card on PC, and confirm `SJ6CAM.bin` was deleted by the camera (if it is still there, delete `SJ6CAM.bin` manually so it does not re-flash on every reboot, while keeping `AUTOWIFI`).
   - **Case B — Booted straight into normal stock screen in ~5 seconds (ignored `SJ6CAM.bin`):** Check the SD card on PC — if `SJ6CAM.bin` is still present untouched, your unit's onboard loader may look for `SJCAM001.BIN` instead of `SJ6CAM.bin`. Stop and report this before renaming anything (do not flash `LD96660A.bin`).
   - **Case C — Black screen / boot loop after 90+ seconds:** Proceed immediately to **Section 5 (Rollback)**.

---

## 4. Step 4 — Bench Acceptance Checks (After Successful Flash)

Run these checks on the bench with **no button presses on the camera**:

| Check | Procedure | Pass Criterion |
|---|---|---|
| **L03-1 Cold boot #1–#3** | Unplug USB for 5 s, plug back in. Repeat **3 times** hands-off. | On every boot: Wi-Fi AP comes up automatically (`192.168.1.254`) AND recording starts automatically without pressing any camera button. Record approximate seconds to AP and seconds to REC. |
| **L03-2 Live API + RTSP check** | Connect Windows laptop to the SJ6 AP (`192.168.1.254`). Check recording status (`?custom=1&cmd=2016`) and open `rtsp://192.168.1.254/sjcam.mov` (VLC / FFmpeg). | `2016` reports active recording (`Value=1`), live video streams cleanly, and recording does **not** stop when the client connects or disconnects. |
| **L03-3 Clip integrity** | Let recording run ≥ 1 minute (or across a loop rollover), turn Wi-Fi off or stop recording cleanly, then inspect the SD card on PC. | Finalized `.MP4`/`.MOV` clips play back cleanly with audio/video intact; no corrupt prior clips. |
| **L03-4 Soft rollback (`AUTOWIFI` removed)** | Delete `AUTOWIFI` from SD root, insert SD card, and power on the camera. | Camera boots in stock behavior: Car Mode recording starts automatically, Wi-Fi stays OFF until manually toggled. |
| **L03-5 Manual Wi-Fi toggle while `AUTOWIFI` present** | Put `AUTOWIFI` back, boot into auto-Wi-Fi + REC, then manually turn Wi-Fi OFF on the camera. | Active recording stops cleanly, camera returns to normal Movie view, and Wi-Fi stays OFF (does not loop back into auto-Wi-Fi until the next reboot). |

---

## 5. Rollback & Recovery Procedures

### A. Soft Rollback (Disable Auto-Wi-Fi Immediately — No Reflash Needed)
1. Power off the camera and remove the SD card.
2. Delete `<SD_ROOT>\AUTOWIFI` on your PC (or insert any SD card that does not contain `AUTOWIFI`).
3. Reinsert the SD card and power on. Auto-Wi-Fi is completely disabled; stock behavior resumes.

### B. Full Stock Firmware Rollback (Restore Original v1.4.9)
1. Power off the camera and remove the spare FAT32 SD card.
2. Delete any `AUTOWIFI` or patched `SJ6CAM.bin` on the SD card.
3. Copy the untouched stock firmware from your PC:
   - `v1.4.9/SJ6CAM.bin` (SHA-256 `7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901`) → `<SD_ROOT>\SJ6CAM.bin`
   - **Do NOT copy `LD96660A.bin`.**
4. Insert the SD card into the powered-off SJ6 and connect stable bench USB power. Wait 60 seconds for the reflash and reboot to finish, then confirm `SJ6CAM.bin` is removed from the SD card.

### C. Failed-Boot Recovery Note (Unverified Limitation)
- If the camera fails to boot the patched application, try placing untouched stock `v1.4.9/SJ6CAM.bin` on a freshly formatted **FAT32 ≤ 32 GB** microSD card and powering on.
- If the onboard loader does not pick up `SJ6CAM.bin`, test copying the exact same stock `v1.4.9/SJ6CAM.bin` renamed to `SJCAM001.BIN` (and if needed, `FW96660A.BIN`), which are the pre-app loader filenames observed in archived `LD96660A.bin`.
- **Known limitation:** On-device failed-boot recovery has not been experimentally proven on this specific board revision. Never flash `LD96660A.bin`.
