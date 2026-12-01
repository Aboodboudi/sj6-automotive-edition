"""Check static landmarks in the audited v1.4.9 image. No device I/O."""

import hashlib
from pathlib import Path
import struct


EXPECTED_SHA256 = "2e27a57405adb4f014e5d8a2e288c33d4f536be26bb6707ea233cbe4da33fc4e"
LANDMARKS = {
    "UI queue and window dispatch": {
        0x0CEF3C: 0x0C03BDAD,  # Queue receive.
        0x0CF090: 0x0C0855C8,  # Application dispatch before window dispatch.
        0x0CEFB0: 0x0C099B7B,
        0x266E34: 0x0C099513,  # Active window lookup.
        0x266E50: 0x0C099B1F,
        0x266D9C: 0x0C099A58,  # Coordinate hit-test.
        0x266A88: 0x0C099A58,  # Recursive descent into child controls.
        0x266AC8: 0x0C09B398,
    },
    "Setup stop to DHCP stop": {
        0x6567FC: 0x14080093,
        0x656800: 0x801FB294,
        0x1FB2AC: 0x0C07AA20,
        0x1EA8B4: 0x0C0A7127,
        0x29C648: 0x0C002AEE,  # Waits on an IPC reply flag.
        0x29C6F8: 0xAC408E98,
        0x29C6FC: 0xAE208E8C,
    },
    "DHCP callback uses a shared slot": {
        0x29CF98: 0xAC518E9C,
        0x29D1EC: 0xAC518E9C,
        0x5EA908: 0x8029D5B4,
        0x29D5B8: 0x8C628E9C,
        0x29D5D0: 0x0040F809,
    },
    "L03 boot, auto-record, and Wi-Fi submode ordering": {
        0x0D0440: 0x0C09B3E0,  # System_OnBoot sends NVTEVT_SYSTEM_MODE (1 param, normal submode).
        0x1EFFC0: 0x0C033CFC,  # MovieMode_Open checks SysGetState(7) == 1 (SYS_SUBMODE_WIFI).
        0x1F000C: 0x3C048063,  # MovieMode_Open WiFiWait branch if [0x806dc300] != 0.
        0x1CB6EC: 0x0C079975,  # UIFlowWndMovie_OnOpen checks UI_GetData(0xa4) auto-record.
        0x1CB918: 0x0C03BDFC,  # UIFlowWndMovie_OnOpen posts Shutter2 (0x1106010e).
        0x1CB758: 0x8E02C5E0,  # UIFlowWndMovie_OnOpen checks [0x806dc5e0] deferred Wi-Fi.
        0x1CB8AC: 0x0C03BF5F,  # UIFlowWndMovie_OnOpen queues BKW item 0x12.
        0x1CA4CC: 0x1043001B,  # Movie Wi-Fi key stops active recording (0x0a) before Wi-Fi.
        0x1CA55C: 0xA043C5B4,  # Sets [0x806dc5b4]=1 to open Wi-Fi after stop.
        0x1F25C4: 0x0C033CFC,  # MovieExe_OnOpen branches on SysGetState(7)==1 to NetMovie.
        0x1D3418: 0x0C09B3E0,  # FlowWiFiMovie_StartRec sends 0x14001000 to CustomMovieObj.
        0x1F1EC0: 0x1043001B,  # MovieExe_OnRec branches on SysGetState(7)==1 to NetMovie_RecStart.
        0x1C160C: 0x1043002A,  # MobileLinkOK_OnOpen skips mode switch if already movie mode.
        0x1BE608: 0x0C0854BE,  # UIMenuWndWiFiModuleLink_OnTimer stops 500ms timer on AP ready.
        0x1BE54C: 0x0C0854BE,  # UIMenuWndWiFiModuleLink early-join handler stops timer before MobileLinkOK.
        0x1BE64C: 0x0C0854BE,  # UIMenuWndWiFiModuleLink_OnClose stops timer.
        0x1BEA5C: 0x0C09B344,  # UIMenuWndWiFiModuleLink_OnChildClose Ux_DefaultEvent site.
        0x1C176C: 0x0C0854DE,  # UIMenuWndWiFiMobileLinkOK_OnOpen starts 500ms timer [0x80636218].
        0x1BFF14: 0x0C07E7F0,  # UIMenuWndWiFiMobileLinkOK_OnTimer 500ms case 0 calls 0x1f9fc0.
        0x1BFD68: 0x0C0747C7,  # UIMenuWndWiFiMobileLinkOK_OnKeyUp manual Wi-Fi exit site.
        0x1BF2C8: 0x0C0049A6,  # UIMenuWndWiFiMobileLinkOK_OnKeyWIFI (0x11060420) OFF branch printf.
        0x1B92CC: 0x24040045,  # Car Mode enable writes UI_SetData(0x45, 1).
        0x1C7EC0: 0x24040045,  # UIFlowWndMovie auto-record checks UI_GetData(0x45) (Car Mode).
        0x1F2E14: 0x24C62F0C,  # MovieExe_OnOpen registers MovieExe_RecCB (0x1f2f0c) on ISF_Media.
        0x1F3038: 0x0C03BDFC,  # MovieExe_RecCB cb_code 6 posts NVTEVT_CB_MOVIE_REC_ONE_SEC (0x14001f10).
        0x25185C: 0x24423B1C,  # SMediaRecFSUti_IsActFileOpen reads gpSMediaRecActfilehdl[id].
        0x253B88: 0xAC620000,  # SMediaRecFSUti_OpenFile stores FileSys_OpenFile handle in table.
    },
    "STA Return guard, App inheritance, and Ux_PostEvent pool": {
        0x1BE410: 0x904278DD,  # UIMenuWndWiFiModuleLink_OnKeyUp gated by AP-ready [0x806e78dd].
        0x1BE5CC: 0x904378DD,  # UIFlowWndWifiLinkReturn visibility gated by [0x806e78dd].
        0x1EBA10: 0xA08278DD,  # Only nonzero writer of [0x806e78dd] is in AP-ready callback.
        0x65291C: 0x800D084C,  # App base[0] -> SystemObj.
        0x652920: 0x8065692C,  # App base[1] -> UISetupObj.
        0x0EF160: 0x240300FF,  # Ux_PostEvent message buffer pool depth = 255.
        0x0EF1C4: 0x240300FF,  # Ux_PostEvent mailbox envelope pool depth = 255.
    },
}


def main():
    import argparse
    from l03_patch_builder import unpack_block0_from_nvtpack

    parser = argparse.ArgumentParser(
        description="Verify all 54 static MIPS landmarks in stock SJCAM SJ6 Legend v1.4.9 firmware."
    )
    parser.add_argument(
        "--stock",
        type=Path,
        default=Path("v1.4.9/SJ6CAM.bin"),
        help="Path to stock SJ6CAM.bin (BCL1 NVTPACK) or uncompressed partition 0 binary.",
    )
    args = parser.parse_args()
    if not args.stock.is_file():
        raise SystemExit(f"Stock firmware not found: {args.stock}")

    raw = args.stock.read_bytes()
    image = unpack_block0_from_nvtpack(raw) if raw[:4] == b"BCL1" else raw
    if hashlib.sha256(image).hexdigest() != EXPECTED_SHA256:
        raise SystemExit("Input is not the audited v1.4.9 partition 0.")

    total = 0
    for group, landmarks in LANDMARKS.items():
        for offset, expected in landmarks.items():
            actual, = struct.unpack_from("<I", image, offset)
            if actual != expected:
                raise SystemExit(f"{group} at {offset:#x}: {actual:#x} != {expected:#x}")
        total += len(landmarks)
        print(f"{group}: {len(landmarks)} landmarks matched")
    print(f"Total verified: {total}/{total} landmarks")


if __name__ == "__main__":
    main()
