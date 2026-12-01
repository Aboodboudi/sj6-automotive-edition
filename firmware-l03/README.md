# L03 v6 Firmware Patcher — SJCAM SJ6 Legend (v1.4.9)

Offline MIPS patch assembler, landmark verifier, NVTPACK/BCL1 packager, and host-side state-machine test suite for adding **hands-off cold-boot Wi-Fi AP + automatic Car Mode loop recording** to a stock **SJCAM SJ6 Legend v1.4.9** camera.

> **No proprietary firmware is included in this repository.** You must supply your own stock SJCAM SJ6 Legend v1.4.9 `SJ6CAM.bin`. The builder refuses to run unless both the input `SJ6CAM.bin` SHA-256 and all 13 stock MIPS patch sites match exactly.

---

## Architecture (L03 v6)

L03 v6 uses two strictly verified dead-code caves inside NVTPACK partition 0, with **32-byte cache-line isolation** between executable code, read-only string data, and mutable state words:

- **Cave A (`0x1b8478..0x1b87ac` in `Set_PowerOn_Mode`, `202/203` instructions):** Pure executable MIPS32 code implementing Hooks 1, 2, 3a, 3b (`l03_try_start_rec`), `l03_clean_stop_rec`, `l03_cancel_and_stop`, 3c, 4, 4b, and 5 (`hook5_reccb`).
- **Cave B (`0x1bf18c..0x1bf26c` in `UIMenuWndWiFiMobileLinkOK_OnKeyWIFI`):**
  - `0x1bf1a0..0x1bf1bf` (32 B): Read-only opt-in marker string `"A:\AUTOWIFI\0"`.
  - `0x1bf1c0..0x1bf1df` (32 B, zero code): Mutable state words (`L03_STATE`, `L03_TICKS`, `L03_ATTEMPT_TICKS`, `L03_REC_CONFIRMED`).
  - `0x1bf1e0..0x1bf26b` (`32/35` instructions): Hook 3d (`MobileLinkOK_OnTimer` 500 ms tick) and Hook 3e (`ModuleLink_OnChildClose` timer restart on early client disconnect).
- **Car Mode detection:** Checks `UI_GetData(0x45) || UI_GetData(0xa4)` (in v1.4.9, `0x45` is Car Mode and `0xa4` is Quick Capture).
- **Active recording confirmation (`ISF_Media`):** Hook 5 (`0x1f3038` inside `MovieExe_RecCB` `cb_code 6`, registered on `ISF_Media`) sets `L03_REC_CONFIRMED = 1` once `elapsed_sec >= 1`. Each start attempt has a bounded 3-second (`6 × 500 ms`) confirmation window within a 12-second (`24 × 500 ms`) overall budget.
- **Manual Wi-Fi exit hooks:** Hooks 4 (`0x1be41c`), 4b (`0x1bfd68`), and 4c (`0x1bf2c8`) cancel L03 and cleanly stop recording if the user manually turns Wi-Fi off.

---

## Requirements

- **Python 3.10+** (standard library only; zero `pip` dependencies)
- **Windows PowerShell** (to invoke `BclRoundTrip.cs` for fast BCL1 LZ77 re-encoding of partition 0)
- **Stock SJCAM SJ6 Legend v1.4.9 `SJ6CAM.bin`** with exact SHA-256:
  ```text
  7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901
  ```

---

## Building & Verifying

```powershell
# 1. Run all 32 host-side unit tests (no firmware image needed)
python -m unittest discover -s firmware-l03 -p "test_*.py" -v

# 2. Verify all 54 static MIPS landmarks against your stock v1.4.9 SJ6CAM.bin
python firmware-l03/check_dispatch_landmarks.py --stock path\to\SJ6CAM.bin

# 3. Dry-run assembly, checksum check, and BCL1 round-trip decode (writes nothing)
python firmware-l03/l03_patch_builder.py --stock path\to\SJ6CAM.bin

# 4. Generate flash-ready artifacts in build/l03-v6/
python firmware-l03/l03_patch_builder.py --stock path\to\SJ6CAM.bin --out build\l03-v6
```

Expected verified output SHA-256 for `build\l03-v6\SJCAM001.BIN` (`4,082,108` bytes):
```text
b29b41adfcf3f00d76de61b80f8e4c6fe3186a17a82e02c7b1e0be2979448855
```

---

## Bench Flashing & Setup Notes

1. Use a **spare FAT32 microSD card** and **stable 5 V wall USB power** (never flash on unstable vehicle ignition power).
2. Copy **`SJCAM001.BIN`** (note: the SJ6 Legend onboard loader looks for `SJCAM001.BIN` and ignores `SJ6CAM.bin`) and the 0-byte **`AUTOWIFI`** marker file to the root of the FAT32 microSD card.
3. Insert the card and apply power. Wait for the update LED sequence to complete and reboot automatically (do not unplug mid-flash).
4. **Delete `SJCAM001.BIN` from the microSD card immediately after flashing** — the SJ6 Legend does **not** auto-delete the update file and would re-flash on every reboot if left on the card.
5. Configure camera settings once (press Wi-Fi button to exit Wi-Fi or boot briefly without the SD card):
   - **Car Mode** → `ON`
   - **Loop Recording** → `3 min` (or preferred)
   - **Auto Power Off** → **`OFF`** *(required so stock v1.4.9 does not shut the camera down while recording in Wi-Fi mode without a connected client)*

---

## Two-Level Rollback

1. **Instant Soft Rollback (no re-flash):** Delete the 0-byte `AUTOWIFI` file from the microSD card root. L03 skips activation and boots 100% stock.
2. **Full Stock Firmware Rollback:** Copy your original stock v1.4.9 `SJ6CAM.bin` (SHA-256 `7a69f22a...`) onto a FAT32 microSD card renamed to **`SJCAM001.BIN`**, remove `AUTOWIFI`, apply stable 5 V USB power, wait for flash + reboot, then delete `SJCAM001.BIN`.
