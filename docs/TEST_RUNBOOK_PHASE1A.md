# TEST_RUNBOOK_PHASE1A.md — Step-by-Step Live SJ6 Legend Test Instructions (Windows)

Phase: **Phase 0 (Baseline Inventory) + Phase 1A (Read-Only Probe `A02` & Optional RTSP Check `A03`)**  
Safety guarantee: **Strictly read-only.** Only `cmd=3012` (firmware version) and `cmd=3002` (advertised command list) are queried. No writes, no settings changes, no SD formatting, no firmware flashing, and no changes to Showcase, Share, ChargeLimiter, or Shortcuts.

---

## Step 1 — Camera Bench Preparation (Do This BEFORE Turning Wi-Fi On)

1. **Back up your SD card first:** Remove the microSD card from your SJ6 Legend (while powered off), insert it into your Windows PC, and copy all existing footage to a safe backup folder outside this repository.
2. **Record physical inventory (without exposing serial numbers in Git):**
   - Check the physical camera label to confirm exact model: **SJ6 Legend** (not SJ6 Air or another variant).
   - Note the microSD card brand, capacity, and filesystem (`FAT32` / `exFAT`).
   - Confirm whether you have a **spare microSD card** available for future Phase 1B/2 write tests (not needed yet in Phase 1A).
3. **Power on the SJ6 Legend on stable bench power** (with battery removed, matching your normal setup) and check the camera's on-screen menu:
   - Navigate to **Settings → Version** and photograph or transcribe the exact **firmware version string and date**.
   - Note whether the camera automatically starts recording on power-on and whether Wi-Fi is already active or requires a physical button/menu press.
   - **Do NOT update, reset, or format the camera.**
4. **Leave the iPad untouched:** Do not disconnect or change Showcase, Share, ChargeLimiter, or Shortcuts. Note your installed Showcase/Share versions and Share hotspot band (2.4 GHz vs. 5 GHz) for `DEVICE_EVIDENCE.md`.

---

## Step 2 — Connect Windows PC to the SJ6 Legend Wi-Fi AP

1. Ensure the SJ6 Legend Wi-Fi AP is active (do not change any camera Wi-Fi settings or STA settings).
2. On your Windows laptop, open **Settings → Network & internet → Wi-Fi** and connect to your SJ6 Legend's Wi-Fi network (note the SSID name; **never** save or share the password in this repo).
   - *Note:* Connecting to the camera's local AP will temporarily disconnect your Windows laptop from the internet. That is expected.
3. Open **PowerShell** and confirm the camera's gateway IPv4 address:
   ```powershell
   ipconfig
   ```
   Look under your **Wireless LAN adapter Wi-Fi** section for **Default Gateway** (candidate is `192.168.1.254`). If your camera uses a different local IP, substitute it in the commands below.

---

## Step 3 — Run the Read-Only SJ6 Analyzer (Test `A02`)

Open **PowerShell** in the project directory:

```powershell
cd "<path-to-repo>"
```

> **Windows Note:** On this PC, running bare `python` hits the broken Microsoft Store alias (`WindowsApps\python.exe`), and PowerShell script policy blocks `.ps1` scripts. Use `.\run_analyzer.cmd` (works in both PowerShell and CMD without changing ExecutionPolicy) or invoke Python directly at `& "$env:LOCALAPPDATA\Python\bin\python.exe"`.

### Option A — Direct Read-Only Live Probe (Recommended)

Replace `192.168.1.254` only if `ipconfig` showed a different camera gateway IP:

```powershell
.\run_analyzer.cmd probe --ip 192.168.1.254 --timeout 5
```

What this does:
- Sends **exactly two** HTTP GET requests (`/?custom=1&cmd=3012` and `/?custom=1&cmd=3002`), no redirects, 5-second timeout, 256 KiB cap.
- Saves sanitized outputs into a timestamped folder under `evidence\live_probe_<UTC_TIMESTAMP>\`:
  - `firmware_3012.sanitized.xml`
  - `commands_3002.sanitized.xml`
  - `sj6_report.json`
  - `sj6_report.md`

### Option B — Manual `curl.exe` Capture + Offline Analysis (Fallback)

If you prefer capturing with Windows built-in `curl.exe` first and analyzing after reconnecting to normal Wi-Fi:

```powershell
mkdir private\raw_capture -Force
curl.exe --max-time 10 "http://192.168.1.254/?custom=1&cmd=3012" -o private\raw_capture\firmware.xml
curl.exe --max-time 10 "http://192.168.1.254/?custom=1&cmd=3002" -o private\raw_capture\commands.xml
```

Then (either now or after reconnecting to normal Wi-Fi) run offline analysis & sanitization:

```powershell
.\run_analyzer.cmd analyze-files --firmware-xml private\raw_capture\firmware.xml --commands-xml private\raw_capture\commands.xml
```

If either `3012` or `3002` times out, returns an error, or fails to connect: **stop and record the exact error message.** Do NOT guess or try other command IDs.

---

## Step 4 — Optional Read-Only Live RTSP Check (Test `A03`)

Still connected to the SJ6 Wi-Fi AP, verify whether the candidate RTSP stream works **read-only** (do NOT send any HTTP command to start/change streaming):

### Option 1 — Using Already-Installed `ffprobe` & `ffplay` (No Extra Install Needed)

Inspect stream metadata (codec, resolution, FPS):
```powershell
ffprobe -v error -rtsp_transport tcp -rw_timeout 5000000 -show_streams -show_format -print_format json "rtsp://192.168.1.254/sjcam.mov"
```

Or run the analyzer with the opt-in `--rtsp-probe` flag to include `ffprobe` metadata right inside `sj6_report.json` and `sj6_report.md`:
```powershell
.\run_analyzer.cmd probe --ip 192.168.1.254 --rtsp-probe --rtsp-path /sjcam.mov
```

To visually confirm live picture (close window with `q` or `Esc`):
```powershell
ffplay -rtsp_transport tcp -fflags nobuffer -flags low_delay "rtsp://192.168.1.254/sjcam.mov"
```

### Option 2 — Using VLC (If Installed)
- Open **VLC → Media → Open Network Stream**
- Enter: `rtsp://192.168.1.254/sjcam.mov`
- Record whether a live picture appears (and whether camera recording stayed active or stopped, if visible on the camera LCD).

---

## Step 5 — Reconnect Normal Wi-Fi & Review Sanitized Evidence

1. Disconnect from the SJ6 Legend Wi-Fi AP and reconnect your Windows laptop to your normal Wi-Fi.
2. Check the camera LCD/recording indicator to confirm no settings or recording behavior were altered.
3. Open the generated `sj6_report.md` and `firmware_3012.sanitized.xml` / `commands_3002.sanitized.xml` to double-check no Wi-Fi passwords, serial numbers, or private details appear.
4. Update `DEVICE_EVIDENCE.md` with:
   - Physical model label & on-screen menu firmware version/date
   - MicroSD card brand/capacity/filesystem & backup confirmation
   - Observed camera AP IP & whether Wi-Fi was active automatically or manually toggled
   - `3012` / `3002` results (and path to `evidence\live_probe_...\sj6_report.json`)
   - RTSP `ffprobe`/`ffplay`/VLC result (or `NOT RUN` / exact failure)
   - iPad Showcase/Share versions and Share hotspot band (2.4 GHz vs. 5 GHz)
5. Share the sanitized `sj6_report.json`, `sj6_report.md`, and updated `DEVICE_EVIDENCE.md` to clear **Checkpoint 1** before any Phase 1B queries are proposed.
