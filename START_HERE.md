# START_HERE — Windows bench runbook

## 1. Run the offline checks now

Open PowerShell in the extracted project folder. The analyzer requires Python 3.11 or later and uses only the standard library.

```powershell
Set-Location -LiteralPath '<path-to-repo>'
py -3 --version
py -3 -m unittest discover -s tests -v
$offline = Join-Path $PWD ('evidence\offline-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
py -3 .\sj6_analyzer.py offline --out $offline
Get-Content -LiteralPath (Join-Path $offline 'report.json')
```

The bundled fixtures should report `3012: ok` and `3002: ok`. The sample version and IDs are simulated.

## 2. Prepare the first approval checkpoint

1. While parked or on the bench, confirm the physical model label says **SJ6 Legend**. Record the firmware version and date displayed in the menu if available. Record the board revision only if visible or already documented. Redact any serial number and identifiers from photos.
2. Back up existing recordings privately and verify that representative copies play. When handling media, first ensure the camera is fully off and the card is safe to remove. Record backup status, SD details and spare-card availability in [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md). Keep private photos and footage outside the shareable evidence.
3. Note the stable bench power source, battery status, existing camera AP availability and current recording indicator. The camera may independently start recording when powered. Use an existing spare card with no valuable clips if needed and stop preparation if continuing would risk footage or interrupt active recording. Record software versions and hotspot band from existing information where available.
4. Stop here until the owner approves the live bench probe. If the AP is off, or accessing it requires a camera mode or recording transition, report that condition at the checkpoint. This runbook assumes the camera AP is already active and the recording state can be left alone.

## 3. After approval, run A02 once

1. On the Windows laptop, disconnect other active network paths if needed to isolate the laptop on the camera AP. Join only the existing SJ6 Wi-Fi from Windows Settings. Leave the camera and the iPad setup alone. Enter the Wi-Fi password only in Windows Settings and keep it out of the evidence.
2. Run `ipconfig`. In the Wi-Fi adapter section, identify the AP gateway or use the camera address from existing trusted bench documentation. Proceed only if you can identify it as the camera. `192.168.1.254` is a candidate. If the address is unclear, stop and record why.
3. Run these commands. Enter the confirmed numeric camera IPv4 address at the prompt.

```powershell
$cameraIp = Read-Host 'Confirmed SJ6 Legend AP IPv4 address'
$live = Join-Path $PWD ('evidence\live-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
py -3 .\sj6_analyzer.py live --ip $cameraIp --confirm-bench --out $live
$probeExit = $LASTEXITCODE
Get-Content -LiteralPath (Join-Path $live 'report.json')
$probeExit
```

4. Confirm and record the LCD recording/mode indicator immediately before and after. If either query fails, keep the diagnostic and stop. Do not guess an IP or another command, reset the camera, or switch camera modes. Exit code `0` indicates two recognized replies, `1` indicates a failed probe, and `2` indicates CLI usage or output failure.
5. Record time and timezone, menu firmware, verified AP IP privately, power, card, operating mode and baseline/after-probe LCD indicators in the evidence sheet. Review `report.json` and the `*.sanitized.xml` files, then share those with the non-sensitive bench notes. Reconnect Windows to its normal network as needed. Stop pending review.

## 4. Optional A03 reference for a separately cleared playback check

The candidate is `rtsp://<confirmed-camera-ip>/sjcam.mov`. The analyzer makes no RTSP connection. If separately cleared to observe an already available stream in a stationary setup, enter that single URL in VLC under **Media > Open Network Stream**. In **Tools > Codec Information**, record the reported codec, dimensions and frame rate, including any fields unavailable. Stop VLC after observation and record the before/after camera indicator. Avoid saving video or screenshots. If the candidate fails or requires starting a stream or changing state on the camera, record the failure and stop. RTSP playback alone cannot establish sustained recording coexistence or capture-to-display latency.

## 5. Restore the SJ6 access point after switching camera Wi-Fi off

On the tested SJ6 Legend v1.4.9, swipe down from the top edge of the rear touchscreen and tap the Wi-Fi icon to turn the existing access point back on. Rejoin the same SJ6 network in Windows if needed. In the idle bench check, Windows recovered the camera route and the camera answered the verified read-only status query. Recovery after a change to Wi-Fi client mode remains unverified. See [DEVICE_EVIDENCE.md](DEVICE_EVIDENCE.md).
