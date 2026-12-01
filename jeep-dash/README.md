# Jeep Dash viewer prototype

This standalone landscape iPad app opens the SJ6 Legend preview at `rtsp://192.168.1.254/sjcam.mov` on demand. Connect the iPad to the camera Wi-Fi in Settings, tap **Rear View**, and allow Local Network access when prompted. The mirrored image is a supplemental view for parked bench validation.

- **Rear View** opens one RTSP-over-TCP session. Connecting stays visible until the first decoded frame. **Close View** ends the session.
- **Refresh** clears the image, closes the old connection, and opens a replacement. The active session supplies all displayed frames. Repeated taps while closing coalesce into the same replacement.
- When a decoded frame stops arriving, the viewer clears the picture and enables Refresh after teardown. The watchdog uses a 450 ms threshold with display scheduling on top. Opening without a fresh frame times out after six seconds. iPad timing is pending measurement.
- **Return to CarPlay** closes the preview and shows how to switch back to Showcase manually. Backgrounding closes the preview too. Direct camera Wi-Fi and wireless CarPlay coexistence still need their own bench check.

## Build locally on a Mac

Open `JeepDash.xcodeproj` in Xcode 16.4 or compatible Xcode with iPadOS 18 device support. The device target is iPad, deployment target iPadOS 17.0. To compile without signing or installing, run from this directory on the Mac:

```sh
xcodebuild -project JeepDash.xcodeproj -target JeepDash \
  -configuration Debug -sdk iphoneos CODE_SIGNING_ALLOWED=NO build
```

Signing and installation on the owner’s iPad follow separate approval. The project uses UIKit, Network, Core Media, Core Video, Core Image, QuartzCore, and VideoToolbox from the Apple SDK. It has no external libraries or jailbreak dependencies. The connection requires Wi-Fi, resolves RTSP media controls only for the same camera and port, and keeps only the latest decoded picture in memory. RTSP playback requests are the only messages sent to the camera. Apple documents that outgoing local TCP connections require the Local Network permission. [Apple TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy)

## Build from Windows with GitHub Actions

Put the viewer directory and `.github/workflows/jeep-dash-ios.yml` in a private GitHub repository. From its **Actions** tab, choose **Build Jeep Dash for iPad**, then **Run workflow**. The workflow runs the timing checks, compiles the arm64 app with Xcode 16.4, and packages it as an unsigned IPA. Download the **JeepDash-unsigned** artifact after the run passes. It contains `JeepDash-unsigned.ipa` and `SHA256.txt`. Check the IPA on Windows with `Get-FileHash -Algorithm SHA256 .\JeepDash-unsigned.ipa`. [GitHub artifact downloads](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts)

## Bench acceptance after approval

1. Confirm that leaving the app idle opens no RTSP session. Perform initial launch on the camera AP and verify that denying or granting Local Network access produces the appropriate result.
2. With the camera recording on the spare SD card, open and close the preview three times. Record time to first visible fresh frame and confirm recording continuity.
3. While previewing, interrupt the iPad’s camera Wi-Fi route. Measure how quickly the picture clears. Rejoin camera Wi-Fi and tap Refresh. Also Refresh during active preview and check that each replacement starts after the previous session closes.
4. Confirm the camera saved a playable clip. Exercise the manual return to Showcase and check CarPlay and audio behavior separately.

## Rootless Sileo package

For the owner-confirmed rootless palera1n setup, run **Package Jeep Dash for rootless Sileo** with the ID of a successful unsigned iPad build. The workflow verifies the original IPA, signs only the existing Jeep Dash executable with pinned Procursus `ldid`, and uses `dpkg-deb` to build `local.sj6.jeepdash_0.1.7-1_iphoneos-arm64.deb`. Only the compiled app and Debian package metadata are included. The app installs under `/var/jb/Applications/JeepDash.app`. Its package scripts register or unregister only that app through the existing `uicache` tool. [Rootless package layout](https://theos.dev/docs/rootless) · [Sileo](https://getsileo.app/)

After installation is approved, transfer the `.deb` to Files on the iPad and open it in Sileo. Review the queue before confirming. It should contain only Jeep Dash if the existing jailbreak dependencies are available. Use Sileo to remove **Jeep Dash** if needed. The package depends on active rootless palera1n.

## Implementation notes

- The Windows-verified v6 stream is H.264 at 640 × 360 at 30 fps. The app handles a single H.264 RTP track in non-interleaved packetization mode, including single NAL units, STAP-A, and FU-A. It uses the camera’s previously observed `GET_PARAMETER` keepalive interval of about three seconds. The app’s native handshake, decoder, and rendering remain unverified on the iPad. [RTP format](https://www.rfc-editor.org/rfc/rfc6184) · [VideoToolbox decoder](https://developer.apple.com/documentation/videotoolbox/vtdecompressionsessiondecodeframe(_:samplebuffer:flags:infoflagsout:outputhandler:))
- Freshness measures the local delivery of decoded pictures. It cannot determine scene capture time or the delay already accumulated in the camera or socket.
- `tests/preview_timing.c` checks first-frame deadlines, stale blanking, and rejection of a pre-session frame using the same timing code as the viewer. Run with any C99 compiler, for example `cc -std=c99 -Wall -Werror tests/preview_timing.c -o /tmp/jeep-dash-timing && /tmp/jeep-dash-timing` on macOS.
- Windows verification passed seven C timing checks, 31 analyzer regression tests, and structural validation of the app plist and 37 Xcode project objects.
- Private GitHub Actions run `46295626631` passed the timing checks and built Jeep Dash 0.1.0 (1) with Xcode 16.4 for arm64 iPad. The downloaded unsigned IPA matched the build SHA-256.
- The owner confirmed rootless palera1n and selected Sileo. Private GitHub Actions run `46296622735` built and verified the rootless package from the unsigned IPA using Procursus `ldid` v2.1.5-procursus8 (AGPL-3.0-or-later, a build tool) and `dpkg-deb`. The downloaded package matched the SHA-256 and independently verified metadata, exact payload, arm64 code-signature structure, and two app-specific registration scripts.
- The owner reported a preview error on the iPad in 0.1.0. A Windows TCP probe against the SJ6 reproduced `PLAY /sjcam.mov` returning `404`. The camera accepted `PLAY /stream0/svc0//` and sent video RTP packets after `SETUP /stream0/svc0/track1`. Version 0.1.1 uses the advertised aggregate URI for playback, keepalive, and teardown. The macOS build runs `tests/rtsp_targets.m` against these URLs. Playback on the iPad still needs bench verification.
- The 0.1.1 iPad build (`46469116398`) passed seven timing checks and eight RTSP target checks. The rootless package build (`46469183915`) produced version 0.1.1-1. Windows verified the SHA-256 `5e09faa077aa7455302d7286eea224fd14e540fbdf319cf11fd2451f5f96953e`, the package contents, and the arm64 signature structure.
- The owner reported a first-frame timeout on the iPad and that Jeep Dash was absent from Local Network settings. Version 0.1.2 shows the result of the connection attempt, including an iPadOS Local Network denial when reported by Network.framework, the RTSP step awaiting a reply, and whether valid video packets reached the app. The cause still needs on-device verification. [Apple TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy)
- The 0.1.2 iPad build (`46472607971`) passed seven timing checks and eight RTSP target checks. The Sileo build (`46472716370`) produced version 0.1.2-1. Windows verified the SHA-256 `7ba53319fb911d9507108ffdf9c1a100140800de8284a0a263ac0c55d80aefb7`, package contents, permission description, and diagnostic strings in the bundled ARM64 executable.
- The iPad reported valid incoming RTP without a displayed frame in 0.1.2. A bounded Windows probe parsed 273 RTP packets into 195 H.264 access units, including 13 fragmented IDR frames. FFmpeg decoded all 195 reassembled units in memory with zero codec errors. No footage was retained. Version 0.1.3 lets VideoToolbox select its pixel format and preserves a decoder that accepted a frame but returned no image. Startup failures expose their Core Media or VideoToolbox status when available. The workflow replays two synthetic frames through the native decoder. iPad playback requires verification.
- The 0.1.3 iPad build (`46474931262`) passed seven timing checks, eight RTSP target checks, and the macOS decode replay at 640 × 360. The Sileo build (`46475030375`) produced version 0.1.3-1. Windows verified the SHA-256 `d56857a6a3b093e5266ceb82fc66a7cd5bb12402e7bb9e6262da1a990bb0be06`, package contents, and ARM64 signature structure.
- Version 0.1.4 (build 5) reports VideoToolbox submission and callback results separately, followed by a line of H.264 sample metadata. On the parked iPad, open Rear View once and capture both lines if decoding fails. The [Xcode 16.4 build](https://github.com/Aboodboudi/jeep-dash-ipad-build/actions/runs/46477282758) passed seven timing checks, eight RTSP target checks, a two-frame 640 × 360 synthetic decode replay and two injected failure checks. Windows passed 31 offline analyzer tests and verified the [rootless package](https://github.com/Aboodboudi/jeep-dash-ipad-build/actions/runs/46477389894/artifacts/15405048640) against SHA-256 `7618b3e65d6767bfc214986a06b575fc5384d94fe594043860189bc8e2f3ddd8`. The downloaded DEB is in `evidence/jeep-dash-cloud-build/run-46477389894/`. Its metadata, exact app payload, package scripts, ARM64 signature structure and diagnostic string were inspected.
- Version 0.1.5 (build 6) addresses the photographed 0.1.4 startup failure (submit 0, callback -12911). An isolated, synthetic High 5.1 keyframe checks the default decoder. A fresh camera keyframe then starts the system software decoder. Availability and performance on the iPad require a parked test. The [iPad build](https://github.com/Aboodboudi/jeep-dash-ipad-build/actions/runs/46478945200) passed both software-decoded frames and the unavailable-decoder replay. The [Sileo package run](https://github.com/Aboodboudi/jeep-dash-ipad-build/actions/runs/46479051834) produced SHA-256 `3dbc65458532ab10a215316670cca635bc3d9d870c34be82d400bcb13cc9ecd3`.
