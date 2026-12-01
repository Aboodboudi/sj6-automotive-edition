# REFERENCES.md — starting evidence
Reviewed 28 Nov 2026. Verify again at implementation time; do not treat platform or community information as device-specific proof.

- SJCAM official downloads: https://www.sjcam.com/download/ — exact model/hardware version required for firmware.
- SJCAM help manuals: https://support.sjcam.com/support/solutions/folders/9000083040
- SJCAM regional firmware archive: https://support.sjcam.ru/firmware/ — candidate stock artifacts only; verify revision and provenance with manufacturer.
- Novatek NT9666x Wi-Fi Command User Guide (2016-04-06): https://www.mputek.store/filedown/Survey3-WIFI-Manual.pdf — platform movie state transitions, RTSP interruption at recording start/stop, idle-state settings, STA commands 3032/3033/3018. Text retrieved; page screenshot requests returned 502, so visual page verification unavailable.
- Community command list: https://github.com/nutsey/novatek-web-api-commands/blob/command-list/nt-web-api-commands.txt — candidate IDs only. Never sweep IDs; many commands mutate or format/update.
- Showcase: https://github.com/amineross/showcase — receiver and integration reference; leave installed instance unchanged.
- Share: https://github.com/amineross/share — local DHCP, host/client reachability, no internet routing; coexistence must be tested on actual device.
- ChargeLimiter: https://github.com/lich4/ChargeLimiter — existing independent charging project, not modified.
- Theos Linux/Windows (WSL): https://theos.dev/docs/installation-linux and rootless https://theos.dev/docs/rootless — later native build only, verify SDK/toolchain and package scheme.
- OpenAI Codex workflow: https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex — AGENTS.md and phased evidence workflow.

Optional offline firmware tooling to investigate, not certified for this hardware: https://github.com/EgorKin/Novatek-FW-info ; https://dc.str2b.dev/ ; https://ghidra-sre.org/ . Verify their provenance, licensing, tool support and actual format before use. No flash tools required for first phases.

## Phase 0/1A source review

- The original Novatek reference mirror returned HTTP 502. The [manufacturer-hosted MAPIR copy of the Novatek guide](https://cdn.shopify.com/s/files/1/0878/4732/files/Survey3-WIFI-Manual.pdf) documents parameterless 3002 (§5.3.2, repeated `Cmd` elements) and 3012 (§5.3.12, `Cmd`, `Status` and `String`). This is platform documentation.
- The [SJCAM Legend manual](https://support.sjcam.com/support/solutions/articles/9000107294-official-manual-for-the-sj6-legend-firmware-v1-4-6) is firmware-version specific. The [SJCAM download center](https://www.sjcam.com/download) directs owners to exact model and hardware-specific firmware guidance. The regional archive lists model-specific update candidates. Exact board match, stock SHA-256 and recovery for this unit remain unknown. No image was acquired.
- The [Share source and README](https://github.com/amineross/share) describe local DHCP and reachability. The [Showcase source and README](https://github.com/amineross/showcase) describe the iPhone joining the receiver hotspot. Neither establishes compatibility of this camera with the owner's installed setup.
