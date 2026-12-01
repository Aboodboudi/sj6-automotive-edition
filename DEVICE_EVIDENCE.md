# DEVICE_EVIDENCE.md — fill in before advancing

| Item | Observed value / evidence |
|---|---|
| Exact camera model label | SJ6 Legend (owner report; verify label) |
| Firmware version / date from menu | v1.4.9, October 30, 2017 on the owner-provided Version screen. 3012 previously corroborated the version. |
| Hardware revision / board identifier | Unknown. Owner checked the visible label and found only SJ6 Legend. |
| Battery | Removed (owner report) |
| Automatic power-on/record | Working (owner report) |
| Current SD brand/capacity/filesystem | UNKNOWN |
| Spare SD and footage backup | UNKNOWN |
| Camera AP IP | Owner used the confirmed camera address privately for A02. |
| 3012 result | HTTP 200, camera status 0. A reply field matched v1.4.9 after the parser update. |
| 3002 result | HTTP 200 and 74 identical advertised IDs in the idle and recording runs. |
| RTSP URL / codec / FPS | rtsp://192.168.1.254/sjcam.mov over TCP, H.264, 640 × 360, reported 30 fps. 91 frames decoded in A03. |
| 2016 recording indication | A04 PASS on v1.4.9. 0 idle and 1 recording across two tested cycles, with local playback confirmed for the second clip. |
| Simultaneous recording / RTSP | Ten-minute preliminary Dual Mode PASS on v1.4.9 with shorter viewer keepalive. 18,228 frames decoded over 600.9 seconds and five SD clips played normally. The longest D01 attempt decoded for 51 minutes and 11.5 seconds before an RTSP read timeout. The one-hour threshold remains unverified. |
| STA support / AP recovery | UNKNOWN |
| Matching stock firmware / SHA256 | UNKNOWN |
| Recovery procedure | UNKNOWN |
| iPad | iPad 7 Wi-Fi / iPadOS 18.7.10 (owner report) |
| Jailbreak type | palera1n; rootless assumed, verify |
| Showcase and Share versions | UNKNOWN |
| Share band / camera DHCP lease | UNKNOWN |
| CarPlay / Uconnect audio | Existing working setup; baseline before camera tests |

Do not put passwords, serial numbers, or private footage in Git. Store sanitized evidence in evidence/ (raw private captures separately). Mark unsupported vs untested explicitly.

## Phase 0 checkpoint record

A02 read-only checks are complete as of 28 Nov 2026. Open baseline items are shown below. Keep later tests at their approval gates.

| Bench field | Observation |
|---|---|
| Label checked and firmware version/date transcribed | Owner reports SJ6 Legend and menu v1.4.9. The visible label reads SJ6 Legend. The Version screen shows October 30, 2017. |
| Existing AP observed, camera IPv4 confirmed privately | A02 reports reviewed from the owner's runs on the existing AP. |
| Stable bench power and recording indicator before/after | Power details pending. Owner saw no change when idle and no visible interruption during the recording run. |
| Original footage backup verified, test card details | Pending |
| Test date/time/timezone and elapsed query time | See A02 run details below. |
| A02 sanitized report location and transport | Local evidence folders listed below. HTTP TCP/80. |
| A03 optional stream metadata and exact URL, if authorized | PASS. See the A03 live playback evidence below. |

Keep the hardware revision and matching recovery procedure unknown until independently confirmed. Existing public update instructions establish candidate update paths only.

## Owner-reported A02 bench observations — 28 November 2026

1. The camera displayed firmware **v1.4.9** and a camera clock date of **1/1/2026**. The clock date is separate from the firmware build date, which remains unknown.
2. The owner reported running the PowerShell probe while the camera was idle and seeing no visible camera state change.
3. The owner manually started video recording, repeated the Windows connection and probe steps, and observed that recording continued without visible interruption.
4. The recording observation is limited to the probe interval.

### A02 local artifact review

The analyzer reports were reviewed directly on Windows. The run order below follows the owner's account. Transport was HTTP TCP/80. Bench power, card details and physical revision are still pending.

| Run | Evidence folder | 3002 | 3012 |
|---|---|---|---|
| Idle, 13:39 Oman time | evidence/live-20261128-133954 | HTTP 200, recognized list, 36.0 ms | HTTP 200, 217 bytes, unexpected schema, 2758.0 ms |
| Recording, 13:41 Oman time | evidence/live-20261128-134125 | HTTP 200, recognized list, 37.4 ms | HTTP 200, 217 bytes, unexpected schema, 42.2 ms |

The two sanitized command lists are identical. A02 is partially verified. The 3002 reply is observed in both conditions. The 3012 reply was rejected by the parser and no response XML was retained. Firmware v1.4.9 remains a menu observation. The owner saw no interruption during the recording probe. Advertisement does not establish operational support.

### A02 version reply structure

The owner completed the version-only probe at 13:54 Oman time. The report in evidence/version-20261128-135437 records HTTP 200, 217 bytes and 39.9 ms over TCP/80. The XML had a Function root, one matching Cmd, one Status, five direct String fields, and no nested or additional direct fields. The diagnostic withheld field values, including the camera status value. This confirmed why the single-String parser could reject this reply. The updated parser accepts the five-field structure when the camera status is zero and tests the menu value by exact field comparison. The updated parser has passed offline fixtures. Its live verification is pending.


### A02 version parser verification

At 13:58 Oman time the owner reran only 3012 while idle. In evidence/version-20261128-135843, report.json and 3012.sanitized.xml record HTTP 200, camera status 0 and a 32.6 ms response. The updated parser accepted all five fields and confirmed that a full field matched the menu version v1.4.9. The five original values were withheld and the canonical project-version field remains unidentified. Combined with both observed 3002 replies, this completes A02. Stream behavior and other advertised operations remain untested.


### A03 live playback — 28 November 2026

The owner connected Windows to the existing SJ6 Wi-Fi and to internet over Ethernet. The Windows route table put the camera's directly connected subnet on Wi-Fi and the internet default route on Ethernet. The camera address 192.168.1.254 was the Wi-Fi gateway and DHCP server on the owner-confirmed camera network. The RTSP connection was bound to the camera-facing Wi-Fi address.

| Local evidence | Observed result |
|---|---|
| evidence/rtsp-20261128-141759-963744/describe.json | 14:17 Oman time. The candidate endpoint returned RTSP 200 and described an H.264 video stream. |
| evidence/rtsp-20261128-141853-226090/playback.json | 14:18. OPTIONS and DESCRIBE succeeded. The validation relay initially declined the camera's same-peer track URI because it was outside the initial path rule. The attempt ended before SETUP. |
| evidence/rtsp-20261128-141955-650638/playback.json | 14:19. OPTIONS, DESCRIBE, SETUP and PLAY each returned RTSP 200. FFprobe decoded 91 H.264 frames at 640 × 360, with 30/1 fps reported, in a roughly three-second sample. FFprobe exited successfully and sent TEARDOWN. |

Playback used one Wi-Fi-bound camera connection, interleaved RTP over TCP and a temporary loopback relay for FFprobe. The relay allowed same-peer RTSP track control and refused redirects. Reports retained metadata only. The test verified decoding on Windows. Camera LCD state, UDP playback, sustained recording with preview, latency and iPad behavior were outside this observation.

### A04 baseline — 28 November 2026

The owner approved A04 and confirmed that existing footage is backed up. A spare SD card has yet to be confirmed. One parameterless read of 2016 from Windows over the camera-facing Wi-Fi returned HTTP 200, device status 0 and elapsed recording time 0 seconds in 45.2 ms at 14:23 Oman time. The LCD was not independently observed for this reading. Evidence is in evidence/a04-20261128-142325-133302-baseline.json. The probe sent no recording or SD commands. The primary analyzer allowlist is unchanged. A04 remains in progress.

### A04 active recording samples — 28 November 2026

After the owner reported video recording had started, three parameterless 2016 reads returned HTTP 200, device status 0 and raw Value 1. Values stayed at 1 over 13.46 seconds despite the platform guide describing an elapsed-seconds counter. Keep the timer interpretation unverified on v1.4.9. Evidence filenames are below.

| Oman time | Raw Value | Query elapsed | Local artifact |
|---|---|---|---|
| 14:25:55 | 1 | 36.1 ms | evidence/a04-20261128-142555-312764-active-1.json |
| 14:25:59 | 1 | 17.8 ms | evidence/a04-20261128-142559-350134-active-2.json |
| 14:26:08 | 1 | 20.6 ms | evidence/a04-20261128-142608-775940-active-3.json |

The report key device_elapsed_recording_seconds reflects the platform description. Interpret these samples as raw response values. A04 is in progress pending the post-stop read and owner confirmation of clip playback.

### A04 post-stop sample — 28 November 2026

The owner reported stopping the recording. At 14:26:41 Oman time, one 2016 read returned HTTP 200, device status 0 and raw Value 0 in 23.2 ms. The local artifact is evidence/a04-20261128-142641-169707-post.json. The observed sequence was 0 before, 1 throughout the sampled recording interval, and 0 after the owner stopped. This correlates with the owner-reported recording state on v1.4.9 for this single cycle. The value stayed at 1 throughout the active samples and does not substantiate an elapsed-time counter. Playback of the finalized clip and behavior near loop boundaries are unverified.

The owner reported that local playback was unavailable with the SJ6 Wi-Fi connected. The Windows status probe is complete, so the owner can check the finalized clip in local playback after turning off the camera's Wi-Fi with recording stopped. The clip remains unverified until the owner reports the playback result.

### A04 repeat recording cycle — 28 November 2026

The owner reported independently formatting the original card after backing up its contents. They used the camera controls to record and stop one identifiable clip. The Windows probe sent only 2016 status reads. Each response was HTTP 200 and device status 0.

| Oman time | Camera state reported by owner | Raw Value | Query elapsed | Local artifact |
|---|---|---|---|---|
| 14:31:07 | Idle before recording | 0 | 36.6 ms | evidence/a04-20261128-143107-528430-pre.json |
| 14:31:28 | Recording | 1 | 24.0 ms | evidence/a04-20261128-143128-866156-active-1.json |
| 14:31:32 | Recording | 1 | 19.7 ms | evidence/a04-20261128-143132-891270-active-2.json |
| 14:31:55 | Stopped | 0 | 39.7 ms | evidence/a04-20261128-143155-763885-post.json |

The status pattern repeated. After disconnecting camera Wi-Fi for local playback, the owner confirmed that the finalized clip played normally. A04 passed under the tested conditions.


### Short recording and preview overlap — 28 November 2026

The owner selected the backed-up original card and started recording on the SJ6. Ethernet provided internet access and Wi-Fi reached the camera. At 14:37:17 Oman time, Windows opened rtsp://192.168.1.254/sjcam.mov over RTSP/RTP TCP for a roughly three-second preview sample. FFprobe decoded 91 H.264 frames at 640 × 360, with a reported 30 fps. The camera returned 2016 Value 1 before preview, during media packet reception and after RTSP teardown. The during-preview HTTP read completed between observed video packets. OPTIONS, DESCRIBE, SETUP, PLAY and TEARDOWN each returned RTSP 200. No footage was retained by Windows.

Local evidence: evidence/overlap-20261128-143717-581355.json. This confirms short overlap of an active recording indication and decodable preview. Local playback of the new SD clip is pending. Sustained operation, loop transitions and D01 remain untested.

The owner confirmed normal playback of the finalized overlap clip on the camera. The short overlap check is complete.

### Ten-minute Dual Mode preview observation — 28 November 2026

The owner approved a ten-minute preliminary run on the backed-up original card and reported a three-minute loop setting. The owner operated the camera's recording button. The first Windows attempt ended at about six seconds because the relay timed out waiting for viewer control messages. After fixing that local timeout, the next attempt decoded 294 frames and still ended early. In both attempts, the camera reported recording immediately after preview ended.

The third attempt ran from 14:45 to 14:55 Oman time. The camera did not declare an RTSP session timeout in its reply. The Windows relay supplied a six-second timeout to the viewer only, causing FFmpeg to send RTSP keepalives at approximately three-second intervals. The camera accepted the keepalives. No camera setting changed.

| Measure | Result |
|---|---|
| Observed decoder progress | 600.9 seconds, 18,228 decoded frames, exit status 0 |
| Longest observed gap between video packets at the relay | 0.182 seconds |
| Recording status samples | 12 successful 2016 reads, all Value 1, including the reads before and after preview |
| Preview capture | Metadata only. No frames saved |
| SD rollover and playback | Owner saw five new clips: four around 3:00 and a 0:14 tail. The owner confirmed all five played normally on the camera. |

Local evidence: evidence/dual-20261128-144528-041689/summary.json and events.jsonl. Earlier attempts are in evidence/dual-20261128-144354-055882 and evidence/dual-20261128-144418-835724. The preview and recording-indication portion of the test passed with the adjusted viewer keepalive. The owner completed the SD check and the preliminary run passed. End-to-end display latency and D01 one-hour reliability remain unverified.


After stopping, the owner reported five clips from the run, four approximately three minutes each and a fourteen-second final clip. They total approximately 12 minutes and 14 seconds, consistent with recording starting before the uninterrupted preview sample. The visible segment count and durations indicate four rollovers. The owner confirmed normal in-camera playback of all five clips.


### D01 one-hour attempts — 28 November 2026

The owner reported the spare card installed and started recording from the camera. Windows used Ethernet for internet and Wi-Fi for the SJ6. Both attempts used the existing RTSP/TCP endpoint and the viewer keepalive validated in the 10-minute run.

| Attempt, Oman time | Time from connection attempt to exit | Frames decoded | Recording indication | Relay diagnostic |
|---|---|---|---|---|
| 15:07:33–15:08:53 | 80.6 seconds | 2,058 | 4 samples, all Value 1 | Response rejected |
| 15:09:46–15:12:05 | 138.9 seconds | 3,783 | 5 samples, all Value 1 | Unexpected RTSP status line |

Local reports are evidence/dual-20261128-150733-141949/summary.json and evidence/dual-20261128-150946-678406/summary.json. The camera returned RTSP 200 for the parsed setup and keepalive exchanges. The Windows relay rejected a response in both attempts. In the retry, the rejection came from the status-line parser. The recording indicator remained active after each attempt. The test did not retain raw response or video content, and the evidence does not determine whether the camera response or the relay framing was the cause. No settings were changed. The owner was told to stop recording. The owner later confirmed the card was empty before recording and that the newest clip played.

D01 is incomplete because neither uninterrupted observation reached one hour. The earlier 10-minute result still stands. Before another hour-long run, use a short, narrowly bounded compatibility check to distinguish the Windows reader from a camera stream interruption. Keep the verified camera destination and privacy bounds. Treat a quality reduction as a separate option only if tested evidence points to camera resource limits.

The owner found 23 clips on the card, each approximately three minutes long, for an inventory total of about 69 minutes. The owner confirmed the card was empty at the start and the newest clip played normally. This confirms about 69 minutes of new SD footage by reported clip durations. Only the newest clip's playback is confirmed. The Windows preview attempts still ended before one hour.

### Short RTSP relay isolation — 28 November 2026

The owner approved a short diagnostic. Both runs targeted the same camera endpoint with the same Windows FFmpeg player and shorter viewer keepalive. The camera returned the idle indication before, during and after both runs.

| Local artifact | Windows data handling | Result |
|---|---|---|
| evidence/rtsp-diagnostic-20261128-161506-912038/summary.json | Relay parsed RTSP and interleaved RTP throughout. | Exited early after 44.5 seconds of decoder observation and 1,175 frames. The rejected start line was 154 bytes with 87 nonprintable bytes and no RTSP prefix. Only the shape was retained. |
| evidence/rtsp-diagnostic-20261128-161626-651606/summary.json | Relay verified the four setup replies, then let FFmpeg parse the stream bytes. The connection stayed pinned to the camera, with redirects and Location headers refused. | Decoder advanced for 180.6 seconds, reaching 5,588 frames. The final progress sample was still advancing. FFmpeg returned code 1 after requested shutdown. No detailed shutdown error was captured in this run. |

The relay rejection reproduced while idle. Passing the post-setup stream to FFmpeg avoided that early termination for the entire three-minute window. This points to the relay parser as a contributor but does not establish the origin of the unusual bytes or rule out other stream interruptions. No frames or raw replies were saved. Future runs now count player errors by fixed category and distinguish quit from forced termination. The revised path has yet to be checked while recording. D01 remains incomplete.

### RTSP relay diagnostic while recording

At 16:22 Oman time the owner started recording and confirmed stopping afterward. The three-minute Windows diagnostic used the same verified RTSP endpoint and passed the stream to FFmpeg after setup. The decoder advanced for 180.6 seconds and reached 5,588 frames. All five 2016 samples, including the final sample after viewer shutdown and before the owner's stop, returned Value 1.

The player did not exit within five seconds of the requested quit and Windows forcibly closed it. It returned exit code 1 with no categorized decoder errors. The final progress sample was advancing when the timed window ended. The forced closure occurred afterward. The diagnostic verified three minutes of decoding during recording with this viewer path. Graceful viewer shutdown and one-hour continuity remain open.

Local evidence: evidence/rtsp-diagnostic-20261128-162203-982405/summary.json and events.jsonl.


### D01 retry after RTSP relay changes — 28 November 2026

The owner began recording and Windows retried the existing preview endpoint using the revised relay. All 2016 samples indicated recording throughout both Windows attempts, including after each preview closed.

| Local report | Result |
|---|---|
| evidence/dual-20261128-163028-046170/summary.json | The preview ended after approximately 105 seconds from the connection attempt. It decoded 3,091 frames. The outbound relay rejected a viewer message. |
| evidence/dual-20261128-163356-736797/summary.json | After the relay was updated to allow the player's standard RTSP replies on the established session, the preview decoded 91,477 frames over 3,071.5 seconds. Frame counts advanced in each reported interval. FFmpeg logged 17 decode-category and 13 other error lines. The relay recorded a camera-facing read timeout at the end. The Windows process exited normally from the OS perspective, before the intended duration. |

The successful setup for the longer attempt began at approximately 16:34 Oman time. The preview ended at 17:25. All 54 sampled recording indications, including the one immediately after preview ended, were active. The owner then stopped recording, and a final status read at 17:26 returned Value 0. That report is evidence/a04-20261128-172624-963578-post.json. No camera settings were changed. Clip playback for these retries has not been checked.

D01 remains incomplete. The sustained result is longer than the earlier attempts and proves that the revised Windows preview can run during recording for the observed interval. The timeout's underlying cause is unverified. A short connection-recovery diagnostic would provide evidence about whether the preview can be reopened promptly while recording continues. An hour-long uninterrupted rerun and any recording or quality changes require the applicable approval.

### D04/D05 Windows preflight — 28 November 2026

The owner confirmed stable bench power, battery removed, SJ6 Legend v1.4.9, LCD idle, the existing camera AP and a spare SD card with existing recordings backed up. Windows selected Wi-Fi source 192.168.1.33 for 192.168.1.254 and Ethernet for the default internet route. The approved idle preflight returned 2016 Value 0, HTTP 200 and device status 0 in 46.2 ms at 17:38 Oman time. See `evidence/a04-20261128-173818-499463-pre.json`.

The synthetic FFmpeg/Tk sequence completed after correcting a Tk image-format selector. Its successful artifact is `evidence/q15-synthetic-20261128-173944-013086.jsonl`. It used generated video and did not contact the camera. Then the idle camera sequence completed in 10.5 seconds with all 11 status reads at 0, six successful RTSP/TCP handshakes and six confirmed local viewer/socket closures. The artifact is `evidence/q15-idle-20261128-173952-014237.jsonl`.

| Idle Windows action | First decoded frame | First window update with a fresh frame |
|---|---:|---:|
| Rear View, opens 1–3 | 1,035.7 / 910.7 / 861.4 ms | 1,054.6 / 923.2 / 874.8 ms |
| Continuous preview start | 983.1 ms | 990.0 ms |
| Refresh while live | 1,230.0 ms | 1,248.6 ms |
| Refresh after viewer-side frame interruption | 1,642.8 ms | 1,648.5 ms |

The window showed Preview unavailable and cleared the last image 501.4 ms after the last delivered decoded frame. The test induced the failure by discarding frames inside the viewer. It did not drop camera Wi-Fi. Each replacement opened after the old Windows decoder and camera-facing TCP socket closed. FFmpeg exited with code 0 for all six sessions. The relay logged socket closure during shutdown. The pass-through path did not verify a camera TEARDOWN acknowledgment. The Windows timings measure scripted viewer actions, decoder output and the first Tk window update. Capture-to-display latency and iPad behavior remain unmeasured.

### D04/D05 Windows sequence during recording — 28 November 2026

The owner started recording with the camera button. The Windows sequence started at 17:40:58 Oman time and completed in 9.5 seconds. All 11 read-only recording indication samples returned HTTP 200, camera status 0 and 2016 Value 1, including while each D04 preview was open and after it closed, while the preview was unavailable, and after recovery and final viewer close. After the owner stopped recording from the camera, a separate read at 17:41:24 returned Value 0 in 35.7 ms. See `evidence/q15-recording-20261128-174058-911277.jsonl` and `evidence/a04-20261128-174124-103546-post.json`.

| Windows action during recording | First decoded frame | First window update with a fresh frame |
|---|---:|---:|
| Rear View, opens 1–3 | 615.5 / 930.2 / 937.5 ms | 623.0 / 948.4 / 949.7 ms |
| Continuous preview start | 859.2 ms | 875.6 ms |
| Refresh while live | 1,204.5 ms | 1,222.7 ms |
| Refresh after viewer-side frame interruption | 1,069.1 ms | 1,082.6 ms |

The scripted repeated Refresh and overlapping reconnect requests coalesced into the existing replacement. Each replacement started after the previous Windows session closed and displayed a frame from the replacement decoder. All six RTSP handshakes returned 200 for OPTIONS, DESCRIBE, SETUP and PLAY. The six decoder processes exited 0, with local TCP closure verified before any subsequent session. When frame delivery was interrupted within the viewer, the unavailable label was visible and the image was cleared 508.2 ms after the last delivered frame. This sample is above the provisional 500 ms stale-blanking target and is specific to the Windows harness. No frame, footage or raw protocol body was retained.

The owner confirmed that the finalized 24-second clip played normally on the camera. The clip was left on the card. This completes the short Windows recording and playback check shared by D04 and D05. The recorded timing and status samples do not resolve D01's long-run timeout or establish capture-to-display latency.

### D02 Windows Wi-Fi loss and recovery — 28 November 2026

The owner confirmed the bench and approved D02. The battery-less SJ6 Legend v1.4.9 was on stable bench power with the backed-up spare SD and its existing AP active. Windows selected Wi-Fi source 192.168.1.33 for the camera at 192.168.1.254 and Ethernet for its preferred default route. The preflight at 18:46:12 Oman time returned 2016 Value 0 in 25.6 ms. The owner started recording with the camera button.

The owner disconnected only the laptop from the SJ6 Wi-Fi. The local route lookup lost the camera subnet and selected the Ethernet default route. Windows made no camera queries during the outage. The viewer showed Preview unavailable and blanked 504.4 ms after its last decoded frame, 4.4 ms beyond the provisional 500 ms target. The interrupted decoder required forced shutdown. Local decoder and socket closure were verified before opening the replacement.

The owner rejoined the SJ6 AP and Windows again selected Wi-Fi source 192.168.1.33. Manual Refresh opened a new RTSP/TCP session and delivered the first decoded frame in 762.0 ms and the first fresh window update in 779.4 ms. These times start at Refresh after the route was restored. The new session closed normally on exit. The read-only 2016 query returned Value 1 before the interruption, after fresh video returned and after leaving the viewer. The samples bracket the outage. Local playback provides the separate SD check.

Local artifacts are `evidence/a04-20261128-184612-594742-pre.json` and `evidence/d02-20261128-184642-578685/events.jsonl`. The Windows sequence exited 0. It tested manual reconnect and Refresh on the existing AP. Automatic reconnect and iPad behavior remain unverified.

At 18:49:32, after the owner stopped recording with the camera button, 2016 returned Value 0 in 29.4 ms. See `evidence/a04-20261128-184932-183091-post.json`.

The owner confirmed the finalized 2:45 clip played normally on the camera. D02 passed for manual Windows reconnection and Refresh after the laptop lost the camera Wi-Fi path. The playback report and status reads support recording continuity in this run. Frame-by-frame SD continuity and automatic reconnect remain unmeasured.

### D02 idle stale-blanking retest — 28 November 2026

The owner replied "approve idle retest". With the 450 ms Windows watchdog, the laptop again lost and restored its route to the SJ6 AP while Ethernet remained available. The preview blanked and showed unavailable 451.5 ms after the last decoded frame, meeting the 500 ms target in this idle run. Local closure of the interrupted session was verified after forced player shutdown. On the restored route, manual Refresh delivered a decoded frame in 801.8 ms and a fresh window update in 809.8 ms. The replacement closed normally. All three 2016 samples returned Value 0. The camera stayed idle throughout the approved test. The runner exited 0. Local evidence is `evidence/d02-20261128-185340-524687/events.jsonl`.

### D02 stale-blanking retest during recording — 28 November 2026

The owner replied "approve recording retest" and operated the SJ6 recording button. Windows verified the existing camera Wi-Fi path and Ethernet default route. The preflight returned 2016 Value 0. While recording, the owner disconnected only the laptop from the camera AP. The tuned watchdog blanked the preview 454.6 ms after the last decoded frame. The interrupted player required forced closure and both local sockets closed before replacement. The owner rejoined the same AP. Manual Refresh delivered a decoded frame in 900.2 ms and displayed a fresh picture in 914.9 ms. The replacement closed normally.

All three 2016 observations during the test indicated recording, including after recovery and viewer exit. The owner stopped the recording and the final 2016 read returned Value 0. Windows exited 0. The artifacts are `evidence/d02-20261128-185608-261595/events.jsonl`, `evidence/a04-20261128-185552-825016-pre.json` and `evidence/a04-20261128-185716-590672-post.json`.

The owner confirmed the finalized 1:07 clip played normally on the camera. This completes the tuned Windows stale-blanking retest during recording. Idle and recording met the provisional 500 ms target in their respective retests. Automatic reconnect and iPad behavior remain unverified.

### N01 AP recovery precheck — 28 November 2026

The owner approved the idle AP recovery check. At 18:59:32 Oman time, the camera at 192.168.1.254 returned 2016 Value 0 over Wi-Fi from 192.168.1.33. Ethernet remained the laptop's preferred default route. The owner turned off camera Wi-Fi locally while leaving the camera powered. Windows lost the directly connected Wi-Fi route to the camera and selected the Ethernet default route. No camera request was sent in that state.

The owner restored the same AP by swiping down from the top edge of the rear touchscreen and tapping the Wi-Fi icon to switch it on. The same icon switches it off. Windows re-established the directly connected Wi-Fi route from the same source address. At 19:01:02 the camera again returned 2016 Value 0, HTTP 200 and camera status 0, in 31.8 ms. See `evidence/a04-20261128-185932-256547-pre.json` and `evidence/a04-20261128-190102-274699-post.json`. The tested AP toggle restored access after turning AP off. Recovery from STA mode and joining a separate hotspot remain unverified.

### N01 client-mode evidence review

The saved idle and recording 3002 replies advertise 3018 and omit 3032 and 3033. The [Novatek platform guide](https://cdn.shopify.com/s/files/1/0878/4732/files/Survey3-WIFI-Manual.pdf) describes 3032 as supplying network credentials, 3033 as choosing AP or station mode and 3018 as reconnecting after the mode selection. The advertisement therefore supplies no device-specific evidence for the two steps that configure station mode. Absence from the list alone does not establish lack of support. Inspect the stock SJ6 menu for a client or join-network control before proposing any network change. The AP recovery test covered the touchscreen on/off toggle, with return from STA still unknown.

The owner inspected the idle SJ6 Legend v1.4.9 menus and reported that the only Wi-Fi settings offered changes to the network name or password. The separate swipe-down icon toggles Wi-Fi. No client-mode or join-network control was observed. Together with the missing station configuration commands in the saved capability list, this leaves no verified stock path for a controlled STA trial. Device-level STA support remains unknown. No network settings were changed.

### F01 offline firmware and recovery review — 28 November 2026

The [SJ6 Legend user manual](https://static.sjcam.com/shop/uploads/2022/11/SJ6-LEGEND-user-manual-2022.11.28.pdf) describes joining the camera's network from a phone or tablet. The [manufacturer download center](https://www.sjcam.com/download/) lists a Legend manual. The [manufacturer update article](https://support.sjcam.com/support/solutions/articles/9000005700--how-do-i-update-the-firmware-for-my-camera-) provides general update guidance. These sources did not establish STA support, the matching v1.4.9 stock image for this hardware, or recovery after a failed update. The regional firmware index returned HTTP 502 during this review.

F01 image audit is blocked on hardware identification and a matching stock image with a manufacturer-supported recovery procedure. The menu version alone cannot establish the hardware match. The next evidence is the model and any revision marking readable on the exterior label or original packaging, followed by manufacturer confirmation of the matching image, STA support and recovery procedure. No image was downloaded or applied.

The owner checked the visible label and reported only **SJ6 Legend**, with no model code or hardware revision shown. No serial number was collected. Manufacturer confirmation is needed for revision identification, stock client-mode support, the matching stock image and failed-update recovery. F01 and the N01 station trial remain blocked.

The owner reports this camera is out of manufacturer support. The manufacturer-confirmation path is unavailable to the project for now. Keep the camera on its current stock firmware under the L07 fallback. N01 remains blocked on a verified client-mode entry point and return path. F01 remains blocked on board identification, the matching stock image and failed-update recovery. N02 Share coexistence remains unverified. Standalone direct-AP preview is verified on Windows.

### L01 workaround investigation — iPad hotspot remains the target

The owner requested continuing development toward the SJ6 joining the iPad's Share hotspot, including a firmware change if evidence supports one. The [regional SJ6 Legend catalog](https://sjcam.ru/catalog/camers/sjcam-sj6-legend/) lists a v1.4.9 candidate, separate v1.5.1 downloads by LCD revision, and v1.5.2 for units without HDMI. The archived v1.4.9 release notes document an SSID change fix. No reviewed release note verifies STA on this unit. The v1.4.9 package is an offline-analysis candidate, with exact hardware match and recovery still unknown. No firmware artifact was retrieved.

The [Share project documentation](https://github.com/amineross/share#readme) describes DHCP and host/client reachability, plus a compatibility setting for 2.4 GHz on newer systems. This supports a future test plan, with installed behavior and Showcase coexistence pending. The next offline evidence is an exterior port check and a locally supplied archived v1.4.9 package. Compare the stock image with only plausible later candidates for station-mode code and a return-to-AP path. Record provenance and hashes. A string or shared platform reference alone will not establish a reachable implementation. N01 and the flash gate remain open.

### F01 local v1.4.9 package inspection

The owner supplied the local `v1.4.9` directory. Archive provenance and applicability to the exact board remain unverified. Input SHA-256 values:

| File | Bytes | SHA-256 |
|---|---:|---|
| `SJ6CAM.bin` | 4,081,668 | `7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901` |
| `LD96660A.bin` | 32,768 | `835f9b3176e81c97e3b40a1ae232ff558996966a4faf8263087b7adaec82d315` |

Read-only inspection of a copy with [NTKFWinfo 8.0, pinned revision](https://github.com/EgorKin/Novatek-FW-info/tree/9c7b654628a5b8c8b5b87f705049f03aa0a9127a) identified a legacy NVTPACK container. The header/table and both BCL1 block checksums matched. The two blocks unpacked to 6,880,852 and 1,891,532 bytes. The input copy hash still matched afterward. The supplied loader was fingerprinted and left untouched. Tool and extracted firmware remain under ignored local `evidence/fw-audit-149/`.

Block 0 has a Wi-Fi command table referencing help text for AP, station and P2P modes alongside site survey and network credential settings. Other strings identify a station-status callback, DHCP client routines and WPA2 options. An aligned pointer in the table resolves to the mode help text. This is evidence of Wi-Fi client components in the supplied image. It does not show a reachable handler through the shipping touchscreen or HTTP interface, association to a hotspot, or a verified return to AP. Trace the table handlers and callers offline next. The board match, failed-update recovery, signature requirements and repack round trip remain open. No firmware or settings were applied.

### F01 station-handler and HTTP registration trace

Read-only inspection of little-endian MIPS instructions in the first unpacked block confirmed that the internal Wi-Fi mode table entry points to code. The handler parses mode and security arguments, then calls an indexed setting writer and two routines that store values in memory. The adjacent credential entries call separate network setters. Exact aligned references to those three handler addresses were found only in the internal command table by the pointer/direct-call scan. Indirect calls and how the internal command table is reached in the shipping product remain open.

A separate 74-entry table in the same block contains exactly the same command ID set as the saved live 3002 reply. Its records are 20 bytes apart and terminate with a zero ID. The table includes 3018 and omits 3032 and 3033. This corroborates the correspondence of the supplied image with the live HTTP command list, with exact board identity still unverified. It strongly narrows the stock HTTP path: the internal station setters are present but the documented station configuration commands are absent from the matching registration table. Follow the mode-setting consumers and network startup/return-to-AP logic offline before considering a firmware change. No camera requests or firmware edits were made.

### F01 Wi-Fi startup mode trace

The internal Wi-Fi mode handler writes the same indexed setting that a setup event handler, identified by its `SetupExe_OnWifiStart` diagnostic, reads. The setup event table references the startup handler. The handler branches for mode 0 and mode 1. In the mode 1 branch it checks that both stored network fields are nonempty, calls the same SSID and passphrase setters identified in the internal command table, and proceeds to the call identified by its diagnostics as `UINet_WifiInit`. That routine branches separately on the mode argument. There is also post-initialization logic keyed by the internal mode variable. This ties the station setting to executable startup logic in the supplied image.

The invalid-credential branch logs an error and rejoins the common startup path. This trace has not established that any failure path resets the selected mode to AP. The owner-tested swipe-down toggle recovered AP after Wi-Fi was switched off in AP mode only. The next offline check is mode persistence and behavior when the hotspot is absent or authentication fails, including where a physical return-to-AP action could be implemented. Successful association, DHCP, RTSP over STA, automatic fallback and flash recovery remain unverified. No device requests or binary modifications were made.

### F01 station failure and persistence trace

The mode setter and getter directly access an in-memory settings table. A Wi-Fi stop handler reads that selection to shut down the network and clears a separate state field. The inspected stop handler does not reset the selected mode. The startup handler's missing-credential branch logs an error, and its initializer-failure branch clears a separate status field. Neither inspected branch writes AP mode back to the selected-mode field. The station-status callback and DHCP client path contain status/error handling, but the traced paths have not established a return to AP on association, authentication or DHCP failure. The presence of an AP-ready callback does not establish fallback. The settings table's persistence backing and cold-start defaults have not been verified. A touchscreen toggle or power cycle is therefore not a verified exit from STA.

For a possible firmware workaround, the initial design would keep AP as the default and use a temporary station attempt. Verify association and DHCP within a bounded window, return to AP on failure, and expose a local AP return action even after a successful join. Verify that restarting starts in AP before considering any persistent station selection. This is a design proposal, not implemented behavior. No image was edited or sent to the camera. A verified stock recovery image and failed-update recovery still gate any live firmware test.

### F01 loader and recovery review

NTKFWinfo identified the supplied 32,768-byte `LD96660A.bin` as a bootloader image and recalculated its outer checksum as 0x45D3, matching the stored value. The local copy retained the input SHA-256. The tool's extraction yielded 22,640 bytes from a compressed block that its metadata display described as 25,484 bytes unpacked. Treat the extraction as incomplete until the mismatch is explained. It exposed SD filesystem and update filename strings, including `SJCAM001.BIN`. That is evidence of update handling in the supplied loader. Whether this is the loader currently on the camera, and whether it can run after an application update fails, remain unknown.

The [regional firmware archive](https://sjcam.ru/firmware/) and [regional FAQ](https://sjcam.ru/faq/) describe update troubleshooting, including an alternate filename. They do not establish a recovery procedure for this exact board after a failed boot. F01 and F02 remain gated by hardware identification and a verified rollback path. Check whether the owner unit has HDMI and record where the v1.4.9 files came from before comparing firmware variants. The supplied loader was neither edited nor applied.

### F01 hardware and archive provenance update

The owner confirmed an HDMI port and identified [Action Camera Finder's v1.4.9 listing](https://www.actioncamerafinder.com/camera/firmware/sjcam-sj6-legend-action-camera-firmware-updates-and-downloads) as the source of both local files. Record them as third-party mirrors. Their hashes identify the supplied copies. There is no manufacturer hash or exact board match for either copy.

The [regional SJ6 Legend catalog](https://sjcam.ru/catalog/camers/sjcam-sj6-legend/) lists v1.5.2 for the no-HDMI variant. Exclude it from this unit's candidate firmware set. The HDMI port does not resolve the LCD revision that distinguishes the two v1.5.1 packages. Prioritize the catalog's v1.5.0 and a separately sourced regional v1.4.9 package for offline comparison. Compare the v1.4.9 application hash, enumerate the v1.5.0 HTTP command table, and trace station and AP startup only if there is an actionable difference. Neither package is cleared for live use.

### F01 v1.5.0 offline comparison

The owner supplied the extracted regional v1.5.0 package. The 4,169,500-byte application SHA-256 is `b8fed2abd767dcb89c5f77eb673846424ab3176010710ef323653db412e60321`. The macOS metadata file was excluded. Using the same pinned NTKFWinfo version, the application header and both compressed checksums matched. Block 0 expanded to 7,096,868 bytes and differed from v1.4.9. Block 1 expanded to 1,891,532 bytes and matched v1.4.9 byte for byte by SHA-256. The working input copy retained the source hash. Artifacts are in the ignored local `evidence/fw-audit-150/` directory.

The v1.5.0 application has the same 74 HTTP command IDs as v1.4.9 and the saved camera response. The table includes 3018 and omits 3032 and 3033. The internal mode handler, station-status and DHCP diagnostics, and registered Wi-Fi startup handler are present in both images. In the compared 113-word startup region, conditional branch encodings and their positions matched. The comparison found no new client configuration entry or changed decision in that startup region. It did not compare every downstream callback. The v1.5.0 comparison provides no evidence of a stock workaround. Continue investigating a temporary station path on v1.4.9 offline, with exact board and failed-update recovery still gating any live firmware test.

### F01 native Wi-Fi callback trace

In the unpacked v1.4.9 application, the network initializer computes a reference to the station-status callback. The callback dispatches several status values. Their association and authentication meanings are not yet established. A distinct DHCP routine has separate client and server paths. The client path runs against the wireless interface, checks the result, reads and formats the leased IPv4 address on success, and has a separate error branch. These are candidate observation points for the temporary trial. The setup event table also registers both Wi-Fi start and stop handlers. The trace does not yet connect the physical touchscreen action to those event producers in STA mode.

Software timer diagnostics include open, configure, start and stop operations. Timer callback context, ownership and availability on the Wi-Fi path remain unverified. The next static checks are the event producers for the touchscreen toggle, station status codes and timer callback context. No files were patched and no camera actions were taken.

### F01 setup events and lease completion

The v1.4.9 setup event table binds separate start and stop Wi-Fi events. Static references include multiple callers posting those events through the same dispatcher, and one sequence that posts stop followed by start. This gives a candidate way to reuse the firmware's existing restart sequence. The trace has not established which caller is driven by the touchscreen or whether it remains available in STA mode. Restarting Wi-Fi alone does not establish a return to AP because the stop handler leaves the selected mode unchanged.

The DHCP client path checks the acquisition result before reading and formatting the leased IPv4 address. Use the confirmed lease path as the candidate success signal for a temporary trial rather than declaring success from a station status code alone. The individual association and authentication callback codes remain unverified. Timer-start diagnostics validate an opened timer ID. The timer's callback context and safe handoff to the setup dispatcher still need tracing before integration.

No firmware changes, repack or device requests were made. The current evidence supports an offline integration design with existing setup event dispatch, a lease-confirmed success state and an explicit AP-mode selection before the restart. Hardware recovery and exact board match gate any live firmware trial.

### F01 unchanged application block round trip

A local C# implementation of the BCL LZ matching and encoding rules recompressed the existing v1.4.9 application block 0 from its unpacked bytes. It produced 2,917,857 bytes, identical to the corresponding prefix of the stored payload. The stored payload contains three additional zero alignment bytes. Substituting the re-encoded bytes and retaining the original alignment and metadata reconstructed the complete 4,081,668-byte image byte for byte. SHA-256 matched `7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901`. The alternate pinned Python compressor run was stopped before completion after the local encoder matched. Local encoder and payload are in ignored `evidence/fw-audit-149/`.

This verifies an unchanged block 0 compression round trip. It does not verify new metadata for a changed-size payload, checksums for an edited application, signature rules, or device acceptance. The original files stayed unchanged. The exact hardware match and recovery after failed boot remain unverified.

### F01 changed-size application envelope check

Local `evidence/fw-audit-149/verify_envelope.py` independently checked the first BCL block, partition table, second BCL block and unpacked first-block checksums for the supplied v1.4.9 and v1.5.0 images. In memory only, it substituted each stock application block into the other version's envelope, recalculated the first-block checksum, second-block offset and table checksum, and retained the unchanged second block and trailer. Both directions reproduced the target supplied image byte for byte and matched its SHA-256. An intentionally corrupted table offset was rejected.

The changed-size check validates the legacy envelope rules against two known examples. It uses existing stock blocks and writes no firmware file. It does not establish signature policy, modified payload acceptance, the exact board match, or recovery after a failed boot. Those remain gates for any device trial.

### F01 loader decoded-length follow-up

An independent bounded BCL decoder consumed all 15,543 bytes of the supplied loader's declared compressed payload and reproduced the same 22,640 bytes as NTKFWinfo. Back-references remained in bounds. A separate encoder reproduced the stored 15,543-byte payload with SHA-256 `073f600d90ce113b4aca7f7fda7da5e03c0e872910b53b50086e70ba77891afa`. Bytes after the compressed block in the loader file are zero. The BCL header still declares 25,484 output bytes. The shorter extraction is reproducible from this file and is not evidence of the first tool stopping early. Loader behavior for the remaining 2,844 bytes and its relationship to the onboard loader are unknown.

The offline result identifies the supplied loader's payload. It does not establish failed-boot recovery, since the loader currently on the device and its entry conditions have not been verified. No loader image was created, copied to the camera or applied.

### F01 owner Version screen and archived image match

The owner-provided Version screen shows model SJ6 LEGEND, version V1.4.9, date 10 30 2017 and manufacturer SJCAM. No hardware revision is shown in the visible fields. This is the Version screen date, separate from the previously reported camera clock. Only transcribed fields are recorded. The photo remains outside Git.

The unpacked block 0 of the supplied v1.4.9 image contains both `V1.4.9` and `Oct 30 2017` in the same region. The compared v1.5.0 block does not contain that date. In conjunction with the exact 74-command HTTP table match, this strengthens the match between the archived v1.4.9 application and the installed firmware. It does not establish a byte-for-byte device readback, the exact hardware or onboard loader revision, or recovery after a failed boot.

### F01 archived loader SD update path

Static MIPS tracing of the supplied loader connected `SJCAM001.BIN` to code that copies it into the same filename buffer later passed to the candidate file-open routine. The successful-open branch reads image data, checks the BCL1 magic and uses the packed-length field. This corroborates an implemented loader-side update path and explains why the regional FAQ mentions the alternate filename. It is stronger evidence than filename strings alone.

The trace does not establish that this copy of the loader is installed, that its SD path is selected after a failed application boot, or that it can restore the exact board from the supplied stock image. No update, cable mode change or bench recovery test was performed. The failed-boot recovery gate remains open.

### F01 archived loader pre-application ordering

The supplied loader's own startup routine initializes the update filename and reaches a conditional SD-open path before the subsequent image-loading paths. That early path can reject the card or candidate and continue without processing an update. File discovery and the initial BCL1 checks are in the loader code, so this archived implementation does not rely on the main application's menu to perform those steps. The exact branch conditions for this hardware and the final application handoff remain unverified.

This is static evidence about the archived loader. There is no verified readback tying it to the device's onboard loader and no evidence of reaching the SD path after a failed application boot on this unit. Do not treat the archive instructions as device recovery validation. F01 hardware identification and F02 recovery remain gated. No bench action, readback, firmware write or camera configuration change was performed.

### F01 read-only onboard identification check

At the owner's request, Windows verified the existing camera Wi-Fi route and issued two bounded parameterless HTTP reads over TCP/80 at 20:32 Oman time. Command 3012 returned HTTP 200 and device status 0 in 31.7 ms. Among its five String fields, the allowlisted comparisons matched v1.4.9 and October 30, 2017. No explicit board revision or loader label matched. The five raw values were not retained or printed.

Command 3022 is documented as a project-defined hardware capability query in [Novatek section 5.3.22](https://cdn.shopify.com/s/files/1/0878/4732/files/Survey3-WIFI-Manual.pdf#page=38), appears in the saved live capability list, and its matching archived handler passes a literal 1 to the numeric reply routine. The live read returned HTTP 200, device status 0 and Value 1 in 20.7 ms. This is a capability value with no established mapping to a hardware revision. It does not identify the onboard loader. The production analyzer allowlist was unchanged. Local sanitized evidence is `evidence/hardware-query-20261128-203228-961225.json`. No write, recording or Wi-Fi transition command was sent. F01 board/loader identity and F02 failed-boot recovery remain open.

### F01 non-writing loader identification review

The public [SJ6 Legend manual](https://static.sjcam.com/shop/uploads/2022/11/SJ6-LEGEND-user-manual-2022.11.28.pdf), [regional update FAQ](https://sjcam.ru/faq/) and [Novatek Wi-Fi guide](https://cdn.shopify.com/s/files/1/0878/4732/files/Survey3-WIFI-Manual.pdf) did not establish a read-only onboard loader identifier or a failed-boot recovery mode for this SJ6 revision. Related Novatek boot material describes other chipset families and cannot verify this board. Normal USB detection alone would not demonstrate failed-boot recovery. No live camera request or USB mode change was made.

An optional SD marker can serve as a nonpersistent station opt-in after a patched application boots. It cannot substitute for loader-level rollback. The remaining evidence is revision-specific onboard loader identification and a demonstrated or documented recovery path. Do not initiate a live firmware trial from the current evidence.

### F01 SD marker readiness trace

Static v1.4.9 tracing identified the FileSys_StatFile wrapper. It checks for an initialized filesystem dispatch table before calling its stat implementation and returns an error when the dispatch table is absent. FileSys_WaitFinishEx also has an uninitialized guard. Filesystem-init callers handle error returns. The inspected beginning of the Wi-Fi start handler has no direct call to either filesystem wrapper. This does not rule out an earlier initialized mount or an indirect synchronization dependency.

The marker design must therefore keep AP when SD readiness or marker existence cannot be confirmed. Prefer a nonblocking check when the owner explicitly requests the idle station trial, after SD readiness. Avoid delaying boot or treating a statistics error as positive opt-in. Resolving the stat argument layout and proving per-card readiness are still required before wiring firmware. No live requests or card changes were made.

### F01 SD marker file-check contract

Static tracing found an existing local read sequence in the v1.4.9 application that calls FileSys_OpenFile with a pathname and mode value 1, branches away on a null handle, then calls FileSys_ReadFile and FileSys_CloseFile. The open wrapper returns null if the filesystem dispatch table is uninitialized. A separate call site uses the same open mode to read a named SD file. This corroborates mode 1 as a candidate for a non-creating read, though the backend flag mapping should be checked before deployment. The metadata-only stat wrapper has not yielded a verified caller argument layout.

For a marker presence check, prefer the metadata-only path if its contract can be proven. Otherwise the observed open/null-check/close pattern is a candidate. Only a confirmed result with a successfully closed handle should permit an idle trial. No marker, firmware image or settings were sent to the camera. A touchscreen event that can request the temporary trial remains to be identified.

### F01 Wi-Fi key event trace

The v1.4.9 application registers a UI handler identified by its diagnostic as UIMenuWndWiFiMobileLinkOK_KeyWIFI. Its branches post both existing setup events for Wi-Fi start and stop. A separate event-table path associated with the archived HTTP reconnect registration can post stop followed by start. This separates a UI key-event candidate from the stock HTTP reconnect path. The static trace has not proven that the swipe-down icon on the owner's camera dispatches this exact UI event, nor that it stays available in STA mode.

Keep the existing Wi-Fi toggle behavior intact. A separate local Join hotspot action and a Return to camera Wi-Fi action would provide explicit scope for the SD-gated test. Both require verified UI dispatch and the existing idle guard. No UI controls were changed and no device requests were issued.

### F01 Wi-Fi window routing

The archived v1.4.9 application has separate Wi-Fi Wait, Module Link and Mobile Link OK window descriptors. Two code paths reference the Mobile Link OK descriptor, which is the context associated with the previously found Wi-Fi key handler. The inspected handler branches on runtime state before posting start or stop. The trace has not established that the Mobile Link OK window is shown during a pending or failed STA connection. Do not rely on that window as the sole way to return to AP.

For the temporary station design, put Join hotspot behind the idle and SD-marker checks, and keep Return to camera Wi-Fi in a top-level local control that is reachable independently of association or DHCP. Keep automatic timeout fallback as a separate path. Those controls remain design requirements pending an identified, verified UI hook. No device actions were taken.

### F01 local UI route and station completion trace

Static trace of v1.4.9 unpacked block 0, SHA-256 `2e27a57405adb4f014e5d8a2e288c33d4f536be26bb6707ea233cbe4da33fc4e`. Addresses below are block offsets. Stored pointers use base `0x80000000`. The local read-only probes are `evidence/fw-audit-149/local_route_probe.py` and `local_dis.py`. The former finds pointer/short instruction pairs for manual verification. The latter shows selected little-endian MIPS instructions and leaves unsupported encodings as raw words.

- **Movie to Wait.** Code at `0x1effc0–0x1f0048` takes a runtime branch that opens `UIFlowWndMovie` (descriptor `0x640930`) or opens Wi-Fi Wait (`0x634a64`) and queues background item `0x12`. A separate route at `0x1c2fc8`, called by the UI-state dispatcher branch at `0x1e2fa0`, closes `UIFlowWndMovie_Hw_Tab` (`0x640288`) before taking that same Wait path. This gives a movie-side candidate for a separate Join hotspot action and evidence that the ordinary movie tab may be gone while Wi-Fi starts. The exact touchscreen producer and reachability under STA remain open.
- **Wait to Module Link to Mobile Link OK.** Wait table `0x634aa0` has local event forwarding, including event `0x1106010e`, plus background-completion handler `0x1bdfd8`. For item `0x12`, one branch closes Wait and opens Module Link (`0x1be078–0x1be088`). The other posts a state transition. Module Link has a key handler at `0x1be3d4` with runtime guards and an event handler at `0x1be52c` that opens Mobile Link OK. A route based on Wait alone would lose coverage when its window closes. A candidate Return design needs an independently reachable local input or explicit coverage in every pending, failed and joined UI state. Neither route is verified on the camera.
- **DHCP completion.** The station startup branch registers callback `0x1ebcc0` at `0x1eb034`. The callback checks type 1 and a nonzero second argument before posting UI event `0x8000e023` with zero payload at `0x1ebd18`. A zero second argument takes the failure diagnostic; it does not post completion there. The event is also posted by a separate branch at `0x1ebc24`. The Module Link event table binds it at `0x634e10` to the Mobile Link OK transition. Mobile Link OK also handles it at `0x635f08`. A bare UI event can neither prove a station lease nor carry a trial generation. The candidate success source is the station callback's nonzero-address branch, correlated to the actual originating station attempt. The archive has not established an attempt token or callback quiescence after stop, so tagging a late callback with the current generation at receipt would be insufficient.
- **Timer and dispatch.** Task creation at `0x37c8` passes `0x16058` and the name `SwTimer_Task`. Its loop exits the timer critical section at `0x161c0`, then invokes the selected callback at `0x16234` with the timer ID in the first argument. This callback runs from the software timer task. `Ux_PostEvent` at `0x0ef7f0` constructs a queue message, has allocation and send error paths, and returns without exposing a reliable delivery acknowledgement on all branches. The DHCP callback provides a stock example of handing off a network result this way. Timer-task compatibility with that queue, delivery under load and a consumer available across UI transitions are still open. A firmware timeout handler should hand work to the serialized dispatcher and must account for a failed handoff. The archive does not yet establish that contract.

The host model treats association as optional progress, requires a confirmed current lease before declaring STA, and rejects stale timer and lease events by generation. This tests the intended semantics. No native authentication code mapping, AP return, queue delivery or hardware recovery was verified. Keep F01/F02 and N01 gated.

The shared local event `0x1106010e` is registered on Movie, Wait and Mobile Link OK. Its Mobile Link OK handler at `0x1bfb2c` identifies itself with the stock shutter diagnostic. Wait delegates that event through `0x26cd10`. Its presence across windows is unsuitable evidence for an independent Return action because it overlaps the owner's recording control.

### F01 common UI dispatch and DHCP stop ownership

The main UI loop receives from the Ux queue at `0x0cef3c`. In the inspected path it offers the `0x1xxxxxxx` event family to application dispatch (`0x0cf090`, then `0x215720`). Events left unhandled can reach window dispatch at `0x0cefb0`. A second receive loop at `0x0cf228` also uses application dispatch and adds input filtering. Normal window dispatch at `0x266dec` resolves the active window. Coordinate input in the `0x11070000–0x1107ffff` range reaches `0x266960`, which checks the window rectangle and descends into child controls before dispatch. This identifies a common consumer before window hit-testing. It does not establish that a given touch target or gesture is available across all Wi-Fi screens. A separate Return control would still need demonstrated availability across the inspected loops and Wi-Fi states, including whether a stock transition blocks input.

Setup event `0x14080093` binds to `0x1fb294` at table slot `0x6567fc`. This handler invokes Wi-Fi teardown at `0x1fb2ac`, which reaches `Dhcp_Client_Stop` at `0x1ea8b4`. The stop routine exchanges IPC messages and waits on reply flags. It clears state at `0x807f8e98` and `0x807f8e8c` on the inspected return path. Start stores the client callback in a different slot, `0x807f8e9c`, at `0x29cf98` or `0x29d1ec`. The separate `DhcpIpc_RcvTsk` reads that slot at message dispatch (`0x29d5b8`) and invokes it with four words loaded from the shared response area at offsets `0x44–0x50`. The inspected client callback case has no attempt comparison before invocation. The stock stop wait establishes that control replies are awaited. The response ordering and callback drain across stop/start remain unproven. A new callback pointer or generation assigned at receipt cannot by itself identify the origin of a late message. The next trace should follow the shared response producer and IPC ordering, including whether paired messages share an ordered transport and when the peer can still publish client results.

The common UI receive loop is a candidate for serialized timeout and completion handling. The trace still lacks timer-task delivery under queue saturation and a verified independent Return input. Continue using the host model for policy only. Local `check_dispatch_landmarks.py` checks the block hash and 20 static instructions/table words. It passed on Windows Python 3.14.6, and all nine station model tests passed again. No device requests or device changes occurred.

### L03 owner-reported Wi-Fi startup behavior

The owner reports that camera Wi-Fi stays off after restart and must be activated manually. The existing bench check verified AP recovery using the local toggle while idle. Wi-Fi activation during recording and repeatable ignition-cycle behavior have not been verified. A direct-AP Rear View flow depends on the camera AP already being active. The L03 offline investigation now has an owner-reported trigger. Trace Wi-Fi startup ordering and recording independence before proposing any camera-side change.

### L03 stock Wi-Fi start entry points

The owner confirmed that manual activation is impractical and automatic AP startup after power restoration is required for the direct-AP Rear View workflow. The v1.4.9 table at `0x6567f4` binds start event `0x14080092` to `0x1fb304`. Background item `0x12` at `0x6569d0` maps to `0x1fc0c0`, which calls `0x0ce1c8` before dispatching the same setup event. The Wi-Fi Wait paths already queue this item. Other observed event producers are the Mobile Link OK toggle, a stop/start sequence, and a diagnostic command. None of these traced producers establishes an ignition-boot trigger or a supported persistent setting. The start handler itself does work before network initialization, including calls at `0x1fb318–0x1fb328`. Calling it unconditionally at boot would skip proof of boot readiness and recording independence.

The next offline checkpoint is to locate the automatic-recording startup path and look for a point where the setup dispatcher is ready and AP startup can occur without delaying or interrupting recording. This is a candidate for L03 and leaves the separate Share STA investigation open. Acceptance requires AP availability after restart without a physical control action, automatic recording and a playable finalized clip through AP startup, and direct RTSP access. Exact board, onboard loader, viable failed-boot recovery and separate approval still gate any camera-side firmware trial.

### L03 Car Mode recording baseline

The owner confirmed Car Mode is already enabled and is what starts recording automatically. Keep Car Mode enabled for the future AP-on-boot acceptance check. This is an owner report of the working recording baseline.

Offline, the v1.4.9 movie path at `0x1cb22c` calls the routine associated with `FlowMovie_StartRec` (`0x1cc1bc`). Its normal branch dispatches movie record event `0x14001000` at `0x1cc210`. The event table at `0x653108` binds it to `0x1f1e64`. This gives a concrete recording-side anchor. The link from the Car Mode menu setting and power-on trigger to this route, and a safe AP startup point after recording initialization, remain unverified. No live commands or setting changes were made.

### L03 recording startup and AP ordering follow-up

The v1.4.9 movie record request `0x14001000` enters `0x1f1e64`. It checks a runtime pointer and dispatches different downstream calls according to current mode. Its request handling is insufficient to establish that recording is active or that the first clip has opened. The native `Movie_RecordCB` at `0x1f2f0c` posts distinct movie UI events. One branch carries a value with `0x14001f10`, consumed separately in Movie and Mobile Link OK. Its success and rollover semantics still need tracing before it can be used as a readiness signal. Another callback branch posts `0x14001f13` from the slow-card path. Its Movie handler at `0x1c99f8` sets an internal recording configuration flag and posts a marked shutter-family event. Exclude that path as an ignition trigger. The Car Mode menu setting has yet to be connected to an exact cold-boot producer in the archive.

The stock Wi-Fi start setup handler at `0x1fb304` first calls application/IPCs and AP preparation routines, then invokes the network initializer. It also calls a GPIO-setting path selected by a camera setting. These are additional startup dependencies beyond queue readiness. The ordinary Wi-Fi background path uses the Wi-Fi Wait window, which can lead to a UI transition. Before proposing a camera patch, trace the producer of a verified recording-active signal, the dependencies required by AP startup, and a way to start AP without driving the stock Wi-Fi window transition. A candidate must preserve Car Mode recording and must not re-trigger on clip rollover. Hardware identity and failed-boot recovery remain separate gates.

The nine existing host-only station model tests passed again. No camera or other device I/O was performed.

### L03 recorder callback value and rollover

The jump table at `0x407f14` maps native movie callback code 6 to `0x1f302c`. This case forwards its value with UI event `0x14001f10`. The Movie handler at `0x1c9a48` gates on UI state, updates display state and stores the value via `0x1cbe2c`. In a particular movie mode, it compares the stored value with 180, 300 or 600 selected from setting index `0x23`, and at equality posts a shutter-family event. Mobile Link OK routes the same message through its own state-gated UI handler. The values and comparisons are consistent with recording progress and duration handling. The exact value units and its native producer remain unverified. This is insufficient as a first-clip-open signal, and reacting to every event could start Wi-Fi repeatedly.

Keep the AP start proposal single-shot per cold boot. Trace native writer-open or first-write success, and check it against the stock active-recording state and Wi-Fi dependencies before choosing a hook. No device I/O. The existing static check again matched 20 words and the host station model passed all nine tests. Neither test exercises automatic AP startup.

### L03 native recording file readiness trace

The movie file setup path calls `0x127dc0` and stores its result as a context consumed by `0x12871c`. The traced constructor validates arguments and allocates descriptor state. Obtaining that context is insufficient to establish that the recording file exists or that a write succeeded.

The native recorder path at `0x253b78` calls `FileSys_OpenFile` with mode `0x22` and stores the returned handle. The caller branch at `0x253a84` checks the handle and has a separate error path. A later I/O wrapper, `SMediaRecFSUti_ReadWriteConti` at `0x252fb8`, checks for a handle and invokes `FileSys_WriteFile` at `0x252ffc`. Its caller at `0x255dd4` branches on a zero result for normal continuation and takes an error path for a nonzero result. That return is stronger evidence of recorder I/O than the constructor or elapsed-progress events. The wrapper has several callers. The trace has yet to establish which successful write belongs to the first Car Mode movie payload, whether the byte count proves a nonempty write on the onboard filesystem, and how recording-active state is synchronized with it. A zero result alone is insufficient evidence of a finalized or playable clip.

Next, trace the save queue entry and media type for the `0x255dd4` call, and correlate it with the cold-boot Car Mode state. A candidate AP startup notification should be issued once per boot from the serialized application path, outside filesystem and recorder callbacks. No camera changes or device I/O. The local static check matched 20 landmarks and nine existing host-only station tests passed. These regressions do not exercise AP-on-boot or recording coexistence.

### L03 boot, automatic recording, and Wi-Fi startup ordering trace — 29 November 2026

Static trace of v1.4.9 unpacked block 0 (SHA-256 `2e27a57405adb4f014e5d8a2e288c33d4f536be26bb6707ea233cbe4da33fc4e`):

- **No stock boot-time Wi-Fi setting exists.** All eight `BKG_PostEvent(0x12)` callers (`0x0d2ff0`, `0x1c3030`, `0x1c3cf4`, `0x1c8568`, `0x1c9e68`, `0x1ca51c`, `0x1cb8ac`, `0x1f0020`) and all four `0x14080092` (`SetupExe_OnWifiStart`) loaders (`0x0d377c`, `0x1bf290`, `0x1c05cc`, `0x1fc0d4`) are triggered by user keys, touch controls, mode-switch handoffs (`[0x806dc300]`, `[0x806dc5e0]`), HTTP 3018 reconnect, or diagnostic console commands. `System_OnBoot` (`0x0d0218`) waits for SD mount (`0x0d02c8` -> `0x0d0608`), loads settings, and sends `NVTEVT_SYSTEM_MODE (0x10010002)` with one parameter (`PRIMARY_MODE_MOVIE` `[0x80653004]`, normal submode `0`) at `0x0d0440`. `A:\engmode` (`0x1d49a4`) is an engineering/calibration file check, not a Wi-Fi auto-start path.
- **Why stock Wi-Fi cannot simply be toggled after recording starts.** `MovieExe_OnOpen` (`0x1f2598`) branches on `SysGetState(7) == 1` (`SYS_SUBMODE_WIFI`) at `0x1f25c4` -> `0x1f2be8` and `0x1f2968` -> `0x1f2c1c` to initialize the `ImageApp_NetMovie` RTSP+recording pipeline instead of the normal `ImageApp_CamMovie` pipeline. When a user triggers Wi-Fi from `UIFlowWndMovie` while recording (`[0x806dc85c] == 0x0a`), `0x1ca4cc` -> `0x1ca53c` explicitly posts Shutter2 (`0x1106010e`) to stop recording first and sets `[0x806dc5b4] = 1` so `UIMenuWndWiFiWait` + `BKW 0x12` opens only after recording stops. `UIMenuWndWiFiWait_OnBackgroundDone` (`0x1bdfd8`) then posts `NVTEVT_SYSTEM_MODE(PRIMARY_MODE_MOVIE, SYS_SUBMODE_WIFI=1)` at `0x1be0b4`, closing normal Movie mode and reopening it in Wi-Fi submode.
- **Automatic recording path and Wi-Fi submode compatibility.** In normal Movie mode, `UIFlowWndMovie_OnOpen` (`0x1cb4b8`) runs `sdio wait_finish` (`0x1cb668`) and `NVTEVT_FILEID_RESET` (`0x1cb988`), then checks `UI_GetData(0xa4)` (auto-record / Car Mode) at `0x1cb6ec` and posts Shutter2 (`0x1106010e`) at `0x1cb918`. It also already contains a deferred Wi-Fi branch (`[0x806dc5e0]` at `0x1cb758` -> `0x1cb8a0` opens `WiFiWait` and queues `BKW 0x12`). In `SYS_SUBMODE_WIFI = 1`, `MovieMode_Open` (`0x1effc0` -> `0x1bbe98`) opens `UIMenuWndWiFiModuleLink` (`0x634d50`) instead of `UIFlowWndMovie`, so `UI_GetData(0xa4)` never runs in stock firmware. However:
  1. `UIMenuWndWiFiModuleLink` (`0x634da0`) already registers all five Wi-Fi movie recording storage/loop handlers (`0x1be4b4`–`0x1be528`: `OnStorageSlow`, `OnMovieWrError`, `OnMovieFull`, `OnLoopRecFull`).
  2. `FlowWiFiMovie_StartRec` (`0x1d33ec`) only sets `UI_SetData(0x92, 1)` and sends `NVTEVT_EXE_MOVIE_REC_START (0x14001000)` to `CustomMovieObj` (`0x653170`), where `MovieExe_OnRec` (`0x1f1e64`) runs FileDB prep (`0x1f1794`) and branches on `SysGetState(7) == 1` (`0x1f1ec0`) to `ImageApp_NetMovie_RecStart` (`0x218e58`) — requiring no connected client or `UIMenuWndWiFiMobileLinkOK`.
  3. When a client later connects and `UIMenuWndWiFiModuleLink` (`0x1be52c`) opens `UIMenuWndWiFiMobileLinkOK` (`0x635ea8`), `UIMenuWndWiFiMobileLinkOK_OnOpen` (`0x1c160c`) checks `SysGetState(2) == PRIMARY_MODE_MOVIE` and skips any mode switch, preserving an active recording across client connection.
- **Candidate L03 boot-patch ordering (design only; gated).** Trigger a one-shot boot Wi-Fi start (`WiFiWait` + `BKW 0x12`) after `sdio wait_finish` and `NVTEVT_FILEID_RESET` in `UIFlowWndMovie_OnOpen` (suppressing the normal-mode Shutter2 only during that boot attempt). When `BKW 0x12` succeeds (`UI_GetData(0x91) == 1`) and `UIMenuWndWiFiModuleLink` opens in `SYS_SUBMODE_WIFI = 1`, auto-start recording via `0x1d33ec` if `UI_GetData(0xa4) != 0` and SD is ready. If `BKW 0x12` fails (`UI_GetData(0x91) != 1`), fall back to normal `UIFlowWndMovie` and post Shutter2 so recording still starts independently of Wi-Fi. No firmware was edited or flashed; F01 board/loader identity and F02 failed-boot recovery remain open gates.

### F01 STA Return-guard, App inheritance, `Ux_PostEvent` bounds, and CPU2 `dhcpipc` lead — 29 November 2026

- **Why stock ModuleLink Return is blocked in STA mode.** `UIMenuWndWiFiModuleLink` (`0x634d50`) clears `[0x806e78dd]` on open (`0x1beaa0`) and hides `UIFlowWndWifiLinkReturn` (`0x634d1c`, rect `(270,190,309,229)`). Both `UIMenuWndWiFiModuleLink_OnKeyUp` (`0x1be3d4`, bound to `0x11060112`/`0x11060103`/`0x11060416`) at `0x1be410` and the Return-button reveal timer (`0x1be57c`) at `0x1be5cc` require `[0x806e78dd] != 0`. The only nonzero writer of `[0x806e78dd]` is `0x1eba10` inside the AP-ready callback (`"^RAP ready, total period = %d us\r\n"`). In STA mode that flag stays 0, disabling both the stock Return button and key-exit handler.
- **Cross-window `0x1xxxxxxx` App dispatch & `Ux_PostEvent` queue bounds.** App base-type table `0x65291c` maps type `0x200` (`UISetupObj`) -> `SystemObj` (`0x0d084c`) and type `0x201` (`CustomMovieObj`) -> `UISetupObj` (`0x65692c`). Both Ux receive loops (`0x0ceec4` and `0x0cf13c`) offer `0x1xxxxxxx` events to App Dispatch (`0x215720` -> `Ux_SendEventInternal` `0x26ce60`) before active-window dispatch, making `UISetupObj`/`SystemObj` a cross-window consumer for serialized timer/return events (unlike `0x8000xxxx` events such as `0x80001000`, which skip App Dispatch). `Ux_PostEvent` (`0x0ef7f0`) uses `loc_cpu`/`unl_cpu` and non-blocking `snd_mbx` (`0x00afc8`) with two 255-entry pools (`0x0ef160`, `0x0ef1c4`), so it is callable from `SwTimer_Task`, but returns `void` and silently drops events on pool exhaustion (`Error - 1` / `Error - 2`). `GxTimer` (`0x215540`) holds 5 slots.
- **CPU2 `dhcpipc` peer located.** Unpacked block 1 (`SJ6CAM.bin-uncomp_partitionID1`, eCos) loads at `0x8f600000` and contains the peer `UDHCP IPC thread`, `DhcpCli01`, `dhcp_ipc_rcv_main_func`, and `DHCPCli IP=0x%x, %s` (referenced at `b1+0x07ff40`). Full CPU2 stop-vs-callback ordering trace remains open for the next STA checkpoint.
- Local `check_dispatch_landmarks.py` was expanded to 40 static landmarks and passed on Windows Python 3.14.6. No firmware, SD card, camera, or iPad action occurred.

### L03 Step 1 offline patch design, model, and in-memory envelope dry-run — 29 November 2026

- **Mode IDs and submode switching verified.** Static inspection confirmed `[0x80653004]` = `PRIMARY_MODE_MOVIE` (`'MOVIE'`), `[0x806563a8]` = `PRIMARY_MODE_PHOTO` (`'PHOTO'`), and `[0x80656594]` = `PRIMARY_MODE_PLAYBACK` (`'PLAYBACK'`). Stock `UIMenuWndWiFiWait_OnBackgroundDone` (`0x1be0bc`) switches into `PRIMARY_MODE_PLAYBACK` with `SYS_SUBMODE_WIFI = 1` until a client joins. `System_ChangeMode` (`0x1aee4c`) unconditionally closes the current mode (`0x1aec8c`), promotes `[0x8069771c]` -> `[0x80697714]` (`SYS_STATE_CURRSUBMODE`), and opens the target mode (`0x1aed6c`), so switching directly from `(PRIMARY_MODE_MOVIE, 0)` to `(PRIMARY_MODE_MOVIE, 1)` cleanly initializes `ImageApp_NetMovie` (RTSP + recording) before any client connects.
- **No cryptographic signature strings found in archived loader or envelope.** Inspected `LD96660A.bin-uncomp_partitionID0` and block 0 header (`0x00..0x100`, unpacked length `0x0068fe54` at `0x68`, 16-bit checksum at `0x6e`). Only legacy 16-bit additive word checksums were observed in the archived artifacts. Device-side acceptance of an edited image and exact onboard loader match remain unverified.
- **Isolated code cave and four minimal MIPS32 hooks.** `Set_PowerOn_Mode` (`0x1b8444`) contains 47 consecutive duplicate debug `printf` calls (`0x1b8478..0x1b8758`) with zero code branches targeting `0x1b8478..0x1b8720`. Bypassing `0x1b8478` -> `0x1b86c8` provides:
  - `0x1b8480..0x1b8664` (121 instructions, 484/512 bytes): Hook 1 (`0x1b8480`, called from `UIFlowWndMovie_OnOpen` `0x1cb6ec`, gates one-shot boot Wi-Fi on SD mounted `UI_GetData(0x7e)==1` and removable `A:\AUTOWIFI` via `FileSys_OpenFile` mode 1 + `FileSys_CloseFile`, arming `[0x806dc5e0]=1`); Hook 2 (`0x1b850c`, from `UIMenuWndWiFiWait_OnBackgroundDone` `0x1be070`, switches directly to `PRIMARY_MODE_MOVIE` + `SYS_SUBMODE_WIFI=1` on success, or closes `WiFiWait` and posts Shutter2 for Car Mode fallback on failure); Hook 3 (`0x1b858c`, from `UIMenuWndWiFiModuleLink_OnOpen` `0x1beb68`, starts Wi-Fi movie recording via `0x1d33ec` + `[0x806dcb21]=1` when Car Mode is enabled and SD/movie status are ready); Hook 4 (`0x1b8618`, from `UIMenuWndWiFiModuleLink_OnKeyUp` `0x1be41c`, calls `0x1d3898` to finalize active recording if the owner turns Wi-Fi off manually).
  - `0x1b8680..0x1b869f` (dedicated 32-byte cache line): `"A:\AUTOWIFI\0"`.
  - `0x1b86a0..0x1b86bf` (dedicated 32-byte cache line, zero code): 4-byte `L03_STATE` (`0x801b86a0`, cold-boot zero).
- **Offline verification results (all local under ignored `evidence/fw-audit-149/`):**
  - `test_l03_autowifi_model.py`: **10/10 unit tests OK** (cold-boot AP+RTSP+recording, client join without mode switch, absent marker, unmounted SD, Wi-Fi init failure fallback, Car Mode off, SD full, manual Wi-Fi off stopping recording without re-triggering boot Wi-Fi, and subsequent stock manual toggle).
  - `l03_patch_dryrun.py --disasm`: assembled all 121 MIPS instructions, verified all 5 stock hook sites and 32-byte cache-line isolation, updated block 0 checksum (`0x9c82`, patched block 0 SHA-256 `9997ba92fe2c804f7341b47dce8a62d8db9e66db7de2a70d64ff5eb476e5c458`), compressed with `BclRoundTrip.cs`, independently decoded back byte-for-byte with Python `bcl_decode`, and verified all NVTPACK envelope checksums and block 1 offset (`0x2c86f4`, dry-run size `4,081,884` bytes, `+216` bytes vs stock, dry-run SHA-256 `366d121f15281b20b24d54336f6412846d4e913bff5cff4e50a7ff168d705553`). **No firmware image was written to disk or SD card.** Step 2 (F01/F02 recovery gate and explicit owner approval) remains required before building or flashing any binary.

### L03 Step 2 — async `OnTimer` retry addition, local bench build, and `NTKFWinfo` check — 29 November 2026

- **Owner risk acknowledgment & scope.** Following Step 1 review, the owner explicitly acknowledged the unverified PCB/LCD revision and unverified failed-boot recovery risks (`"Strat step 2 i agree on the risk"`, recorded in `OWNER_DECISIONS.md`). Loader (`v1.4.9/LD96660A.bin`) and stock application (`v1.4.9/SJ6CAM.bin`) remain completely untouched; no files were written to any SD card or sent to the camera.
- **Hardening added before local build (`Hook 3b` async retry).** Added a 5th hook at `UIMenuWndWiFiModuleLink_OnTimer` (`0x1be5c0`, 500 ms tick, replacing a stock debug `printf`) branching to shared helper `l03_try_start_rec` (`0x1b85b4`) so if `ImageApp_NetMovie_Open` finishes asynchronously after `UIMenuWndWiFiModuleLink_OnOpen`, recording still starts cleanly as soon as `0x1d26fc() == 1` (`MOVREC_STATUS_OPENED_NOT_RECORD`) without duplicating start calls. Expanded cave usage to `0x1b8480..0x1b86a0` (136 MIPS instructions, 544/576 bytes, bypass `0x1b8478 -> 0x1b8708`), `"A:\AUTOWIFI\0"` on dedicated 32-byte cache line `0x1b86c0..0x1b86df`, and mutable 4-byte `L03_STATE` on dedicated 32-byte cache line `0x1b86e0..0x1b86ff` (zero code).
- **Offline verification & independent `NTKFWinfo` check:**
  - `evidence/fw-audit-149/test_l03_autowifi_model.py`: **11/11 unit tests OK** (added async-open delayed retry test).
  - `evidence/fw-audit-149/l03_patch_dryrun.py --disasm --build-local`: verified all 6 stock hook sites (`0x1b8478`, `0x1cb6ec`, `0x1be070`, `0x1beb68`, `0x1be5c0`, `0x1be41c`), updated block 0 checksum @ `0x6e` (`0x353e`, patched block 0 SHA-256 `4833052029851ef681df575658bdb96fa92ac60a03a18a979e9c60eff34ff5dc`), compressed with `BclRoundTrip.cs`, independently decoded byte-for-byte with Python `bcl_decode`, and wrote local ignored artifact `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,081,876` bytes, `+208` bytes vs stock, SHA-256 `30b68c5ae24b68204e3922d2e40072b410f6579e03ce6567fce6ffe37467ea39`) plus 0-byte `AUTOWIFI` marker template and `SHA256.txt`.
  - Independent `NTKFWinfo.py -i` (run on a temp copy in `TemporaryDirectory` so `l03-build/` stayed clean): `NVTPACK_FW_HDR` found, 2 partitions, `4,081,876` bytes; header/table `ORIG_CRC:0xB8DB CALC_CRC:0xB8DB`; Partition 0 `0x00000000-0x002C86C4` (`2,918,084` bytes, `ORIG_CRC:0x3619 CALC_CRC:0x3619`, `BCL1[LZ] 6,880,852 -> 2,918,068`); Partition 1 `0x002C86EC-0x003E48D2` (`1,163,750` bytes, `ORIG_CRC:0xD74C CALC_CRC:0xD74C`, `BCL1[LZ] 1,891,532 -> 1,163,734`).
  - Untouched stock hashes re-verified: `v1.4.9/SJ6CAM.bin` (`7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901`), `v1.4.9/LD96660A.bin` (`835f9b3176e81c97e3b40a1ae232ff558996966a4faf8263087b7adaec82d315`).
- **Remaining unverified on-device items:** Exact onboard loader update filename (`SJ6CAM.bin` vs `SJCAM001.BIN`), edited-image device acceptance, live Wi-Fi AP + `ImageApp_NetMovie` recording coexistence across cold boots, and failed-boot recovery (F02). Bench procedure and rollback steps documented in `docs/L03_BENCH_FLASH_AND_ROLLBACK.md`.

### L03 Step 2 v2 hardening (review findings fixed offline) — 29 November 2026

Independent review of the initial Step 2 build (`30b68c5a...`) identified two genuine Car Mode recording risks before any bench flash occurred:
1. **AP-ready timer cancellation race (`0x1be608`).** Stock `UIMenuWndWiFiModuleLink_OnTimer` (`0x1be57c`) calls `GxTimer_StopTimer(&[0x80634e20])` (`0x2152f8`) at `0x1be608` as soon as AP-ready flag `[0x806e78dd] == 1`. If `ImageApp_NetMovie` was still initializing or a clip had not opened yet when AP became ready, the 500 ms retry timer was cancelled prematurely.
2. **Premature `DONE` before clip open (`l03_try_start_rec`).** The initial build set `L03_STATE = 3 (DONE)` before calling `FlowWiFiMovie_StartRec` (`0x1d33ec`), never confirming an open clip file. Furthermore, `WiFiCmd_GetMovieStatus` (`0x1d26fc`) returns `2` whenever `SMediaRec_IsRecording() == 1` (already true during Wi-Fi live view) AND `UI_GetData(0x92) == 1` (set unconditionally by `FlowWiFiMovie_StartRec` at `0x1d3400`), so status `2` alone does not prove a clip opened.

**Verified static fix & v2 build (offline only; no SD/camera/iPad action):**
- Verified `SMediaRecFSUti_IsActFileOpen(UINT32 fileid)` at `0x251850`, which checks `gpSMediaRecActfilehdl[fileid]` (`0x806f3b1c + fileid*4`), written nonzero exclusively after `FileSys_OpenFile(..., 0x22)` succeeds at `0x253b78 -> 0x253b88` and cleared on init (`0x252cb4`) and close (`0x25191c`).
- Added **Hook 3c (`0x1be608` -> `0x1b86dc`)**: keeps the 500 ms `UIMenuWndWiFiModuleLink` timer alive while `L03_STATE` is `2 (AUTOREC_PENDING)` or `4 (AUTOREC_VERIFYING)` without delaying the stock Return button reveal (`0x1be5dc..0x1be5f0`), then tail-calls `GxTimer_StopTimer` (`0x2152f8`) normally once `L03_STATE == 3 (DONE)`.
- Added **`AUTOREC_VERIFYING (4)` + bounded 20-tick (10 s) confirmation/retry (`L03_TICKS` at `0x801b8784`)**: `l03_try_start_rec` transitions to state `4` before `FlowWiFiMovie_StartRec` and only marks `DONE (3)` once `SMediaRecFSUti_IsActFileOpen(0)` (`0x251850(0)`) returns nonzero. If a clip does not open within 4 ticks (2 s), it performs a clean `FlowWiFiMovie_StopRec` (`0x1d3898`, clearing `UI_SetData(0x92)` and `[0x806dcb21]`) and retries from state `2`; if 20 ticks (10 s) expire without an open clip, it executes clean `StopRec` (preventing false HTTP `2016` active-recording reports) and marks `DONE (3)` so the timer stops cleanly. Hook 4 (`0x1be41c`) also marks `L03_STATE = 3` on manual Wi-Fi exit.
- Cave expanded inside `Set_PowerOn_Mode` dead duplicate `printf`s (`0x1b8478..0x1b87ac`, bypass `j 0x1b87ac; lui s0, 0x803c` preserving `s0` from `0x1b8760`): `0x1b8480..0x1b8754` (181 instructions, 724/736 bytes), `"A:\AUTOWIFI\0"` at `0x1b8760` (32B isolated), `L03_STATE`/`L03_TICKS` at `0x1b8780` (32B isolated, zero code).
- **Offline verification:** `check_dispatch_landmarks.py` **43/43 matched**; `test_l03_autowifi_model.py` **15/15 OK** (added regressions for AP-ready-before-init timer retention, async clip open, stalled 2 s retry, 10 s timeout cleanup preventing false `2016`, and manual exit while verifying); `l03_patch_dryrun.py --build-local` passed `bcl_decode` round-trip and replaced local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,000` bytes, `+332` bytes vs stock, block 0 checksum `0xd782`, block 0 SHA-256 `7e08ba266effc2f8a9e533395e13ea40c70a9829132f2eb8667542e595639bd2`, image SHA-256 `e7d7bad0918bc19547e32583ce2dbfe38be4031a60e03365ee06f072421b36c6`); independent `NTKFWinfo.py -i` on temp copy matched all CRCs (`0xB85F`, `0x2527`, `0xD74C`). Stock `v1.4.9/SJ6CAM.bin` and `LD96660A.bin` remain untouched. Bench hardware results remain NOT RUN.

### L03 Step 2 v3 hardening — early client join survival & separate per-attempt window — 29 November 2026

Verified and fixed two additional review findings against stock v1.4.9 disassembly before any bench flash occurred:
1. **Early client join (`ModuleLink` ↔ `MobileLinkOK`) survival.** Confirmed stock `0x1be54c` (`0x8000e023` client-connect handler) and `0x1be64c` (`ModuleLink_OnClose`) stop `[0x80634e20]` outside Hook 3c (`0x1be608`). Verified `UIMenuWndWiFiMobileLinkOK_OnOpen` (`0x1c176c`) unconditionally starts its own 500 ms timer `[0x80636218]` (`0x80001005`), dispatching `case 0` to `0x1bff14` (`jal 0x1f9fc0`). Added:
   - **Hook 3d (`0x1bff14` → `0x1bf1e0`)**: runs `l03_try_start_rec()` on `MobileLinkOK`'s 500 ms timer, then tail-calls `0x1f9fc0()` returning exact stock `v0`, so both `AUTOREC_PENDING (2)` and `AUTOREC_VERIFYING (4)` survive early client join seamlessly.
   - **Hook 3e (`0x1bea5c` → `0x1bf1fc`)**: in `UIMenuWndWiFiModuleLink_OnChildClose`, restarts `[0x80634e20]` (`GxTimer_StartTimer(500, 0x80001005, 1)`) if `MobileLinkOK` closes back to `ModuleLink` while `L03_STATE` is still `2` or `4` and `[0x80634e20] == -1`.
   - **Hook 4b (`0x1bfd68` → `0x1b8788`)**: in `UIMenuWndWiFiMobileLinkOK_OnKeyUp`, shares `l03_cancel_and_stop` (`0x1b86f4`) with Hook 4 to mark `L03_STATE = 3 (DONE)` and cleanly stop active recording before tail-calling `0x1d1f1c()`.
2. **Separate per-attempt window (`L03_ATTEMPT_TICKS`) vs overall 10-second budget (`L03_TICKS`).** Split the shared counter into `L03_TICKS` (`0x801bf1c4`, overall 20-tick / 10 s budget) and `L03_ATTEMPT_TICKS` (`0x801bf1c8`, reset to `0` on every `FlowWiFiMovie_StartRec` call, checked `< 4` for a full 2.0 s window per attempt even after delayed readiness ticks). `h3_verify` checks `SMediaRecFSUti_IsActFileOpen(0)` (`0x251850(0)`) first, ensuring neither retry nor timeout can interrupt a recording whose clip has already opened.
- **Two-cave cache-line-isolated layout:** Cave A (`0x1b8480..0x1b87a4`, 201/203 instrs, pure code, bypass `0x1b8478 → 0x1b87ac` preserving `s0 = 0x803c0000`); Cave B (`0x1bf18c..0x1bf26c` dead duplicate `printf`s in `MobileLinkOK`, bypass `0x1bf18c → 0x1bf26c`, `"A:\AUTOWIFI\0"` at `0x1bf1a0` 32B isolated, `L03_STATE`/`L03_TICKS`/`L03_ATTEMPT_TICKS` at `0x1bf1c0` 32B isolated with zero code, Hook 3d + Hook 3e at `0x1bf1e0..0x1bf260`, 32/35 instrs).
- **Offline verification:** `check_dispatch_landmarks.py` **49/49 matched**; `test_l03_autowifi_model.py` **20/20 OK**; `test_station_trial_model.py` **9/9 OK**; `tests/` **31/31 OK**. Rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,060` bytes, `+392` bytes vs stock, block 0 checksum `0xac16`, block 0 SHA-256 `6494c8f2a6495f8a9cc3fc32084229517a0ebe7284f028050cc90627ca9ec209`, image SHA-256 `3d538d6228c7ffe1169de3d8f35c815a9acfa11c005fad0eba4d2991ae2313a4`), verified `bcl_decode` round-trip and independent `NTKFWinfo.py -i` CRCs (`0xB823`, `0x4997`, `0xD74C`). Stock `v1.4.9/SJ6CAM.bin` and `LD96660A.bin` remain untouched.
- **Remaining policy note / hardware gaps:** If Wi-Fi comes up (`SYS_SUBMODE_WIFI = 1`) and `ImageApp_NetMovie` fails permanently to open a clip across the entire 10-second budget (or SD is full/missing), the patch leaves Wi-Fi AP up and clears `UI_SetData(0x92) = 0` (so HTTP `2016` honestly reports idle rather than a false recording) instead of tearing down Wi-Fi automatically. Exact hardware revision, live on-device acceptance, and failed-boot recovery remain unverified until bench testing.

### L03 Step 2 v4 hardening — `KeyWIFI` OFF hook & guaranteed 2 s attempt budget — 29 November 2026

Applied the two practical pre-flash review fixes (skipping a theoretical microsecond cross-task TOCTOU lock that stock `SMediaRec` does not provide):
1. **Hook 4c (`0x1bf2c8` → `l03_cancel_and_stop` `0x1b86f8`):** Replaced the debug `printf` on the Wi-Fi OFF branch (`0x1bf2c4`) of `UIMenuWndWiFiMobileLinkOK_OnKeyWIFI` (`0x1bf15c`, event `0x11060420`) with `jal l03_cancel_and_stop; nop` (0 extra cave bytes), cancelling pending/verifying L03 and cleanly stopping active recording before Wi-Fi teardown while leaving the Wi-Fi ON branch (`0x1bf278`) untouched.
2. **Guaranteed 2-second attempt window (`L03_START_LIMIT_EXC = 17`):** `l03_try_start_rec` and `h3_pend_tick` only start or wait for a new attempt while `L03_TICKS <= 16` (ensuring at least 4 verification ticks = 2.0 s remain inside the 20-tick / 10 s overall budget). Tick 16 gets a full 4-tick verification window; ticks 17–19 refuse to start a truncated attempt and transition cleanly to `DONE`.
- **Offline verification:** `check_dispatch_landmarks.py` **50/50 matched**; `test_l03_autowifi_model.py` **22/22 OK**; `test_station_trial_model.py` **9/9 OK**; Cave A `202/203` instrs (`808/812` bytes), Cave B `32/35` instrs (`128/140` bytes); rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,064` bytes, `+396` bytes vs stock, block 0 checksum `0xc1ab`, block 0 SHA-256 `3d7f8012cf7144693f2324a49606d83f1e412704383bf52311b248b87366e8e4`, image SHA-256 `f7aae9f653904f4a907e432adb2703b31961f366fe3619cd1d6161efe55ce761`); `bcl_decode` round-trip and independent `NTKFWinfo.py -i` CRCs (`0xB81F`, `0x8C00`, `0xD74C`) all matched. Stock `v1.4.9/SJ6CAM.bin` and `LD96660A.bin` remain untouched. Ready for operator bench test (`docs/L03_BENCH_FLASH_AND_ROLLBACK.md`).

### L03 v4 bench flash evidence & v5 Car Mode (`0x45`) fix — 29 November 2026

**Real hardware observations on owner's battery-less SJ6 Legend (64 GB FAT32 spare microSD `E:`, stable wall USB bench power):**
1. **Loader filename confirmed on-device:** Placing `SJ6CAM.bin` on `E:` was ignored completely (camera booted straight into stock Car Mode and recorded `2016_0101_000003_001.MP4`, `279 MB`). Renaming the exact same v4 image (`f7aae9f6...`) to **`SJCAM001.BIN`** triggered the onboard bootloader update cleanly (flashed and rebooted; `SJCAM001.BIN` was **not** auto-deleted by the camera and had to be deleted manually afterward).
2. **Hands-off cold-boot Auto-Wi-Fi + live RTSP verified on hardware:** Across two hands-off cold boots with `E:\AUTOWIFI` present (and `SJCAM001.BIN` removed), the SJ6 automatically started its Wi-Fi AP (`192.168.1.254`), Windows connected automatically, `HTTP 3012` returned `HTTP 200` (`68.3 ms`, `V1.4.9` / `Oct 30 2017` confirmed), and `ffmpeg -rtsp_transport tcp -i rtsp://192.168.1.254/sjcam.mov -t 2 -f null -` decoded cleanly (`exit 0`) on both boots.
3. **Car Mode flag discrepancy diagnosed on-device:** Even after re-enabling Car Mode (without SD card) and rebooting with `AUTOWIFI`, `HTTP 2016` returned honest idle (`Value=0`, `81.4 ms` and `16.4 ms`). Static check proved that SJ6 Legend v1.4.9 **Car Mode** is **`FL 0x45`** (`UI_SetData(0x45, 1)` at `0x1b92c8`, auto-record checked at `0x1c7ec0`/`0x1c802c`), whereas `0xa4` (checked by v4) is the separate Quick Capture setting.

**L03 v5 build (offline verified; ready for bench retest):**
- Updated `l03_try_start_rec` to check **`UI_GetData(0x45)` (Car Mode) OR `UI_GetData(0xa4)` (Quick Capture)** and updated `Hook 2` (`h2_fail`) to check `UI_GetData(0x45)`. Added clean tail-calls in `h1_stock`, `l03_cancel_and_stop`, and `hook4` so Cave A stays `203/203` instrs (`812/812` bytes) and Cave B stays `32/35` instrs (`128/140` bytes).
- **Offline verification:** `check_dispatch_landmarks.py` **52/52 matched**; `test_l03_autowifi_model.py` **23/23 OK**; STA **9/9 OK**; rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,088` bytes, `+420` bytes vs stock, block 0 checksum `0xcfe0`, block 0 SHA-256 `db559b1830794d752f0be405c5d70d02fbf47518083590b92aabd0a6591fa716`, image SHA-256 `0bdeb4ec2102458cf542de4c22608f25bd9a0304d48bce67f9806f376bd2f95b`); `bcl_decode` round-trip and independent `NTKFWinfo.py -i` CRCs (`0xB807`, `0xC2D3`, `0xD74C`) all matched. Stock `v1.4.9/SJ6CAM.bin` and `LD96660A.bin` remain untouched.

### L03 v5 bench evidence & v6 `MovieExe_RecCB` (`0x1f3038`) confirmation fix — 29 November 2026

**Real hardware observation on v5 (`0bdeb4ec...`):**
- v5 flashed cleanly as `E:\SJCAM001.BIN`, booted hands-off into Auto-Wi-Fi AP + live RTSP (`rtsp://192.168.1.254/sjcam.mov`, `3.99 s`, `ffmpeg` exit `0`), **and** automatically started Car Mode recording on cold boot!
- Owner-approved read-only `HTTP 3015` file listing revealed **five consecutive ~2.7 MB MP4 clips** (`2016_0101_000045_002.MP4` through `006.MP4`, `2.68–2.73 MB` each, spaced 3–4 s apart), followed by `HTTP 2016 = 0`.
- **Root cause proven:** `FlowWiFiMovie_StartRec` (`0x1d33ec`) started real `ImageApp_NetMovie` recording every single time, but `SMediaRecFSUti_IsActFileOpen(0)` (`0x251850`, checking legacy `gpSMediaRecActfilehdl[0]` at `0x806f3b1c`) returned `0` because `ImageApp_NetMovie` writes via `ISF_Media` (`0x80657da8`), causing `h3_verify` to stop our own working recording every 2 seconds until the 10-second timeout!

**L03 v6 fix (offline verified; ready for bench retest):**
- Confirmed `MovieExe_OnOpen` (`0x1f2e08..0x1f2e1c`) registers `MovieExe_RecCB` (`0x1f2f0c`) directly on `ISF_Media` (`0x80657da8`), and `cb_code 6` (`0x1f3038`) fires every 1 second of real active recording with `a2 = s0` (elapsed seconds).
- Added **Hook 5 (`0x1f3038` → `hook5_reccb` `0x1b8790`, 6 instrs):** sets `L03_REC_CONFIRMED` (`0x801bf1cc`, inside Cave B's 32B isolated data cache line) = `1` whenever `elapsed_sec >= 1`, then tail-calls `Ux_PostEvent(0x14001f10, 1, s0)`.
- Updated `l03_try_start_rec` to clear `L03_REC_CONFIRMED = 0` before `FlowWiFiMovie_StartRec`, check `L03_REC_CONFIRMED != 0` in `h3_verify` (works regardless of active UI window or `SMediaRec` slot), and use a 6-tick (3.0 s) per-attempt window inside a 24-tick (12.0 s) overall budget (`L03_START_LIMIT_EXC = 19`).
- **Offline verification:** `check_dispatch_landmarks.py` **54/54 matched**; `test_l03_autowifi_model.py` **23/23 OK**; STA **9/9 OK**; Cave A `202/203` instrs (`808/812` bytes), Cave B `32/35` instrs (`128/140` bytes); rebuilt local ignored `evidence/fw-audit-149/l03-build/SJ6CAM.bin` (`4,082,108` bytes, `+440` bytes vs stock, block 0 checksum `0xb484`, block 0 SHA-256 `eb335cf480d83343e8f6105ab6a6d1beaf5e3de5310440c4f30414dd03a6cf10`, image SHA-256 `b29b41adfcf3f00d76de61b80f8e4c6fe3186a17a82e02c7b1e0be2979448855`); `bcl_decode` round-trip and independent `NTKFWinfo.py -i` CRCs (`0xB7F3`, `0x230F`, `0xD74C`) all matched. Stock `v1.4.9/SJ6CAM.bin` and `LD96660A.bin` untouched.

### L03 v6 bench PASS — hands-off cold-boot Auto-Wi-Fi + live RTSP + continuous Car Mode recording — 29 November 2026

On the owner's battery-less SJ6 Legend (64 GB FAT32 spare microSD `E:` with `AUTOWIFI` present and `SJCAM001.BIN` deleted, stable wall USB bench power, completely hands-off cold boot):
- **Wi-Fi AP (`192.168.1.254`):** came up automatically on cold boot; Windows connected automatically.
- **Continuous automatic Car Mode recording (`HTTP 2016`):**
  - `t0_before_rtsp`: `HTTP 200`, `98.7 ms`, `Status=0`, **`Value=1`**
  - `rtsp_3s` (`ffmpeg -rtsp_transport tcp -i rtsp://192.168.1.254/sjcam.mov -t 3 -f null -`): **`exit=0`**, `elapsed=3.84 s`, zero stderr errors
  - `t1_after_rtsp`: `HTTP 200`, `33.7 ms`, `Status=0`, **`Value=1`**
  - `t2_plus_5s` (+5 s later): `HTTP 200`, `22.0 ms`, `Status=0`, **`Value=1`**
- Remaining Step 4 bench verification items: 3-minute loop clip rollover & local playback check, 2 additional hands-off cold-boot repeats (3/3 total), and `AUTOWIFI` soft-rollback / stock `SJCAM001.BIN` rollback verification.

### L03 v6 3-minute loop rollover check PASS — 29 November 2026

After ~4+ minutes of uninterrupted hands-off recording on the same boot:
- `HTTP 2016`: `HTTP 200`, `89.8 ms`, `Status=0`, **`Value=1`** (still actively recording).
- `HTTP 3015` (SD file list): `HTTP 200`, `total_files=2`:
  - `2016_0101_000056_001.MP4` (`458,073,391` bytes, `00:00:56` → `00:03:56`, **exact 3:00 finalized segment**)
  - `2016_0101_000357_002.MP4` (`195,297,280` bytes, `00:03:57` → `00:05:12`, rolled over cleanly and continuing to record)
- Live RTSP (`rtsp://192.168.1.254/sjcam.mov`, 2 s TCP decode): **`ffmpeg` exit `0`**, zero stderr errors across the rollover.
- Remaining Step 4 checks: local playback check of finalized `2016_0101_000056_001.MP4`, 2 more hands-off cold-boot repeats (3/3), and optional `AUTOWIFI` soft-rollback test.

### L03 v6 repeatability (3/3 hands-off cold boots after abrupt power cuts) PASS — 29 November 2026

Completed two additional hands-off cold reboots on the battery-less SJ6 Legend after abrupt USB power cuts during active recording (total **3/3 hands-off cold boots passed**):
- **Boot #2:** AP up automatically; recording started at `00:00:07` (`2016_0101_000007_003.MP4`, grew to `155,451,392` bytes); `HTTP 2016 = 1` before (`158.6 ms`) and after (`13.8 ms`) 2 s live RTSP (`ffmpeg` exit `0`); prior `_001.MP4` (`458 MB`) and `_002.MP4` (`324 MB`) untouched.
- **Boot #3:** AP up automatically; recording started at `00:00:07` (`2016_0101_000007_004.MP4`, `96,731,136` bytes); `HTTP 2016 = 1` before (`72.1 ms`) and after (`78.0 ms`) 2 s live RTSP (`ffmpeg` exit `0`); all prior clips (`_001`–`_003`) preserved with collision-free sequence numbering.
- Remaining optional verification: local playback confirmation of finalized `2016_0101_000056_001.MP4` (`458 MB`) and optional `AUTOWIFI` soft-rollback / stock `SJCAM001.BIN` rollback verification.

### 30 November 2026 — Jeep Dash decoder diagnostics

The owner confirmed Sileo shows Jeep Dash 0.1.3-1 and transcribed the H.264 decode failure as VideoToolbox `-1211`. The combined error line leaves the failing stage unknown. On-device split-status evidence from 0.1.4-1 is pending.

### 30 November 2026 — iPad decoder callback and software recovery

The owner supplied a photo of the 0.1.4-style diagnostic. It reads `VideoToolbox submit 0 · callback -12911` and `640x360 · profile/level 100/51 · IDR · 36616 bytes · NAL 5 · PTS 3814527897/90000`. The image shows no camera picture. Xcode 16.4 identifies the status as `kVTVideoDecoderMalfunctionErr`. This observation supersedes the earlier transcription for current diagnosis. The live sample contents, cause and recording continuity during this attempt are unknown. Only the transcribed diagnostic was added to the project.

### 30 November 2026 - iPad software-requested decode and control both failed

Owner photo shows the 0.1.5-specific display. Live: submit 0, callback -12911, flags 0; 640x360, profile/level 100/51, IDR, 35812 bytes, NAL 5, PTS 905064560/90000, SPS/PPS 21/4 bytes. Synthetic default-session control: submit 0, callback -12911, flags 0; 640x360, 100/51, IDR, 90 bytes, NAL 5, PTS 905019560/90000, SPS/PPS 25/5 bytes. The app requested software-only decoding for the live retry. The screen identifies the request and callback outcome only. No live picture or recording continuity verified.

### 30 November 2026 - iPad Files MP4 playback

Owner reports the videos and colors moved after the two private comparison downloads. Recorded as owner-observed motion for the High 5.1 and Constrained Baseline 3.0 MP4s in the requested Files test. The two clips played through the system file player. Their first-frame timing, individual frame output and direct VideoToolbox behavior were not measured.

### 1 December 2026 — Jeep Dash 0.1.6-1 zero-based PTS iPad check

Owner photo of Jeep Dash 0.1.6-1 (`d825777c...`) on iPad 7 (iPadOS 18.7.10, rootless palera1n) shows `Preview unavailable`:
- Live: `Software decoder submit 0 · callback -12911 · flags 0`, `640x360 · profile/level 100/51 · IDR · 40183 bytes · NAL 5 · PTS 0/90000 (RTP 2153448155) · SPS/PPS 21/4 bytes`.
- Synthetic control: `VideoToolbox submit 0 · callback -12911 · flags 0`, `640x360 · profile/level 100/51 · IDR · 90 bytes · NAL 5 · PTS 0/90000 (RTP 2153403155) · SPS/PPS 25/5 bytes`.

Both live and synthetic High 5.1 IDRs still fail inside direct `VTDecompressionSessionDecodeFrameWithOutputHandler` at `PTS 0/90000`, ruling out raw RTP timestamps and SJ6 bitstream framing as the cause. Next diagnostic/fix: `0.1.7-1` renders `CMSampleBufferRef` directly via `AVSampleBufferDisplayLayer` (`AVSampleBufferVideoRenderer`) with `AVSampleBufferVideoRendererDidFailToDecodeNotification` reporting.

### 1 December 2026 — Jeep Dash 0.1.7-1 live iPad streaming PASS (owner observed)

Owner installed Jeep Dash 0.1.7-1 (`c289299e...`, `AVSampleBufferDisplayLayer` / `AVSampleBufferVideoRenderer`) via Sileo on iPad 7 (iPadOS 18.7.10, rootless palera1n) over SJ6 Legend (L03 v6) direct Wi-Fi AP and confirmed live Rear View streaming works cleanly (initially needed one Refresh on the first open, then confirmed working normally). Formal bench timings (first-frame time, Wi-Fi-drop blanking time, 3× open/close, and finalized SD clip playback check) and CarPlay/Share coexistence remain separate verification items.
