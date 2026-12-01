"""Offline L03 v6 MIPS firmware patcher, verifier, and NVTPACK builder for SJCAM SJ6 Legend v1.4.9.

NO proprietary SJCAM firmware binaries are shipped with this tool. Provide your own
legally obtained stock SJCAM SJ6 Legend v1.4.9 SJ6CAM.bin via --stock.

Default mode is a read-only in-memory dry-run that verifies stock hashes, all 13
MIPS patch landmarks, NVTPACK checksums, and full BCL1 decode round-trip without
writing any files. Pass --out <dir> to emit SJCAM001.BIN, AUTOWIFI, and SHA256.txt.
"""

from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

BASE = 0x80000000
EXPECTED_BLOCK0_SHA256 = "2e27a57405adb4f014e5d8a2e288c33d4f536be26bb6707ea233cbe4da33fc4e"
EXPECTED_BIN_SHA256 = "7a69f22ac92bc2921adf2281d6334349ab8efde3a38bac5a47d49347b0df7901"
TABLE_ID = bytes.fromhex("90 be 27 88 cd 36 c2 4f a9 87 73 a8 48 4e 84 b1")

# Register indices
Z, AT, V0, V1, A0, A1, A2, A3 = 0, 1, 2, 3, 4, 5, 6, 7
T0, T1, T2, T3, T4, T5, T6, T7 = 8, 9, 10, 11, 12, 13, 14, 15
S0, S1, S2, S3, S4, S5, S6, S7 = 16, 17, 18, 19, 20, 21, 22, 23
SP, FP, RA = 29, 30, 31

# MIPS32 LE encoders
def NOP(): return 0x00000000
def J(tgt): return (2 << 26) | ((tgt & 0x0fffffff) >> 2)
def JAL(tgt): return (3 << 26) | ((tgt & 0x0fffffff) >> 2)
def JR(rs): return (rs << 21) | 8
def BEQ(rs, rt, pc, tgt): return (4 << 26) | (rs << 21) | (rt << 16) | (((tgt - (pc + 4)) >> 2) & 0xffff)
def BNE(rs, rt, pc, tgt): return (5 << 26) | (rs << 21) | (rt << 16) | (((tgt - (pc + 4)) >> 2) & 0xffff)
def ADDIU(rt, rs, imm): return (9 << 26) | (rs << 21) | (rt << 16) | (imm & 0xffff)
def SLTIU(rt, rs, imm): return (11 << 26) | (rs << 21) | (rt << 16) | (imm & 0xffff)
def ANDI(rt, rs, imm): return (12 << 26) | (rs << 21) | (rt << 16) | (imm & 0xffff)
def ORI(rt, rs, imm): return (13 << 26) | (rs << 21) | (rt << 16) | (imm & 0xffff)
def LUI(rt, imm): return (15 << 26) | (rt << 16) | (imm & 0xffff)
def LW(rt, rs, imm): return (35 << 26) | (rs << 21) | (rt << 16) | (imm & 0xffff)
def SW(rt, rs, imm): return (43 << 26) | (rs << 21) | (rt << 16) | (imm & 0xffff)
def SB(rt, rs, imm): return (40 << 26) | (rs << 21) | (rt << 16) | (imm & 0xffff)
def ADDU(rd, rs, rt): return (rs << 21) | (rt << 16) | (rd << 11) | 33


def split_addr(va):
    lo = va & 0xffff
    hi = (va >> 16) & 0xffff
    if lo >= 0x8000:
        hi = (hi + 1) & 0xffff
        lo = lo - 0x10000
    return hi, lo


# Cave A: Set_PowerOn_Mode dead duplicate printfs (0x1b8478..0x1b87ac, 820 bytes — PURE CODE!)
CAVE_A_BYPASS = 0x1B8478
CAVE_A_CODE   = 0x1B8480
CAVE_A_END    = 0x1B87AC

# Cave B: MobileLinkOK dead duplicate printfs (0x1bf18c..0x1bf26c, 224 bytes)
CAVE_B_BYPASS = 0x1BF18C
CAVE_STR      = 0x1BF1A0  # 32B cache line: "A:\AUTOWIFI\0" (read-only)
CAVE_DATA     = 0x1BF1C0  # 32B cache line: mutable L03_STATE / L03_TICKS / L03_ATTEMPT_TICKS (ZERO code!)
CAVE_B_CODE   = 0x1BF1E0  # fresh 32B cache line: Hook 3e (ModuleLink_OnChildClose timer restart)
CAVE_B_END    = 0x1BF26C

L03_STATE_VA   = BASE + CAVE_DATA + 0
L03_TICKS_VA   = BASE + CAVE_DATA + 4
L03_ATTEMPT_VA = BASE + CAVE_DATA + 8
L03_CONFIRM_VA = BASE + CAVE_DATA + 12   # set to 1 by Hook 5 (MovieExe_RecCB cb_code 6, elapsed_sec >= 1)
MARKER_VA      = BASE + CAVE_STR
MARKER_BYTES   = b"A:\\AUTOWIFI\x00"

L03_MAX_TICKS       = 24  # 24 * 500 ms = 12 s overall bounded budget
L03_ATTEMPT_WINDOW  = 6   # 6 * 500 ms = 3 s per-attempt window (allows 1s ISF_Media callback + SD margin)
L03_START_LIMIT_EXC = L03_MAX_TICKS - L03_ATTEMPT_WINDOW + 1  # 19: start only if L03_TICKS < 19 (<= 18)

# Verified v1.4.9 symbols
FN_UI_GETDATA           = 0x1E65D4
FN_FILESYS_OPEN         = 0x0F1C0C
FN_FILESYS_CLOSE        = 0x0F1BB4
FN_UX_POSTEVENT         = 0x0EF7F0
FN_UX_CLOSEWINDOW       = 0x265950
FN_UX_DEFAULTEVENT      = 0x26CD10
FN_IS_CARD_INSERTED     = 0x0C5A68
FN_IS_CARD_FULL         = 0x1F8628
FN_WIFIMOVIE_STATUS     = 0x1D26FC
FN_WIFIMOVIE_START      = 0x1D33EC
FN_WIFIMOVIE_STOP       = 0x1D3898
FN_MODULELINK_KEY_FN    = 0x1FE984
FN_MOBILELINK_KEY_FN    = 0x1D1F1C
FN_MOBILELINK_TMR_FN    = 0x1F9FC0
FN_GXTIMER_STOP         = 0x2152F8
FN_GXTIMER_START        = 0x215378
FN_SMEDIAREC_IS_OPEN    = 0x251850  # SMediaRecFSUti_IsActFileOpen(fileid) -> gpSMediaRecActfilehdl[fileid] != 0

VA_DEFERRED_WIFI_FLG    = 0x806DC5E0
VA_PRIMARY_MOVIE        = 0x80653004
VA_WIFI_REC_FLAG        = 0x806DCB21
VA_WIFI_REC_SEC         = 0x806DCB24
VA_MODULELINK_TMR_HDL   = 0x80634E20


class Asm:
    def __init__(self, start_off):
        self.start = start_off
        self.pc = start_off
        self.words = []
        self.labels = {}
        self.fixups = []

    def label(self, name):
        self.labels[name] = self.pc

    def emit(self, word):
        self.words.append(word)
        self.pc += 4

    def beq(self, rs, rt, name):
        self.fixups.append((len(self.words), self.pc, "beq", rs, rt, name))
        self.emit(0)

    def bne(self, rs, rt, name):
        self.fixups.append((len(self.words), self.pc, "bne", rs, rt, name))
        self.emit(0)

    def jal_label(self, name):
        self.fixups.append((len(self.words), self.pc, "jal", 0, 0, name))
        self.emit(0)

    def finalize(self):
        for idx, pc, kind, rs, rt, name in self.fixups:
            tgt = self.labels[name]
            if kind == "jal":
                self.words[idx] = JAL(tgt)
            else:
                self.words[idx] = (BEQ if kind == "beq" else BNE)(rs, rt, pc, tgt)
        return self.words


def build_caves():
    st_hi, st_lo = split_addr(L03_STATE_VA)
    tk_hi, tk_lo = split_addr(L03_TICKS_VA)
    at_hi, at_lo = split_addr(L03_ATTEMPT_VA)
    cf_hi, cf_lo = split_addr(L03_CONFIRM_VA)
    assert st_hi == tk_hi == at_hi == cf_hi, "All L03 state words must share hi16"
    mk_hi, mk_lo = split_addr(MARKER_VA)
    dw_hi, dw_lo = split_addr(VA_DEFERRED_WIFI_FLG)
    pm_hi, pm_lo = split_addr(VA_PRIMARY_MOVIE)
    wr_hi, wr_lo = split_addr(VA_WIFI_REC_FLAG)
    ws_hi, ws_lo = split_addr(VA_WIFI_REC_SEC)
    assert wr_hi == ws_hi
    tm_hi, tm_lo = split_addr(VA_MODULELINK_TMR_HDL)

    # ==================================================================
    # CAVE A (0x1b8480..0x1b87ac): pure executable code
    # ==================================================================
    a = Asm(CAVE_A_CODE)

    # Hook 1: L03_OnMovieOpen_Hook (called from 0x1cb6ec in UIFlowWndMovie_OnOpen)
    a.label("hook1")
    a.emit(ADDIU(SP, SP, -0x18))
    a.emit(SW(RA, SP, 0x14))
    a.emit(LUI(T0, st_hi))
    a.emit(LW(V0, T0, st_lo))
    a.bne(V0, Z, "h1_stock")
    a.emit(ADDIU(T1, Z, 3))          # delay slot: T1 = DONE (3)
    a.emit(SW(T1, T0, st_lo))        # default L03_STATE = DONE (fail-safe)
    a.emit(JAL(FN_UI_GETDATA))       # UI_GetData(0x7e) SD mounted?
    a.emit(ADDIU(A0, Z, 0x7E))
    a.emit(ADDIU(V1, Z, 1))
    a.bne(V0, V1, "h1_stock")
    a.emit(LUI(A0, mk_hi))           # delay slot (harmless on branch)
    a.emit(ADDIU(A0, A0, mk_lo))     # "A:\AUTOWIFI"
    a.emit(JAL(FN_FILESYS_OPEN))
    a.emit(ADDIU(A1, Z, 1))          # mode 1 (read-only open)
    a.beq(V0, Z, "h1_stock")
    a.emit(ADDU(A0, V0, Z))          # delay slot: a0 = handle
    a.emit(JAL(FN_FILESYS_CLOSE))
    a.emit(NOP())
    # Marker confirmed: arm BOOT_WIFI_PENDING (1), [0x806dc5e0]=1, return 0
    # (L03_TICKS & L03_ATTEMPT_TICKS are zeroed on cold boot and explicitly reset in Hook 2)
    a.emit(ADDIU(V1, Z, 1))
    a.emit(LUI(T0, st_hi))
    a.emit(SW(V1, T0, st_lo))
    a.emit(LUI(T0, dw_hi))
    a.emit(SW(V1, T0, dw_lo))
    a.emit(LW(RA, SP, 0x14))
    a.emit(ADDU(V0, Z, Z))
    a.emit(JR(RA))
    a.emit(ADDIU(SP, SP, 0x18))

    a.label("h1_stock")
    a.emit(LW(RA, SP, 0x14))
    a.emit(ADDIU(A0, Z, 0xA4))
    a.emit(J(FN_UI_GETDATA))         # tail-call UI_GetData(0xa4)
    a.emit(ADDIU(SP, SP, 0x18))

    # Hook 2: L03_OnWifiBgDone_Hook (jumped to from 0x1be070 in WiFiWait_OnBackgroundDone)
    a.label("hook2")
    a.emit(LUI(T0, st_hi))
    a.emit(LW(T1, T0, st_lo))
    a.bne(T1, V1, "h2_stock")        # V1 == 1 (BOOT_WIFI_PENDING)
    a.emit(ADDIU(T2, Z, 2))          # delay slot: T2 = AUTOREC_PENDING (2)
    a.bne(V0, V1, "h2_fail")         # Wi-Fi init failed?
    a.emit(SW(Z, T0, tk_lo))         # delay slot: reset L03_TICKS = 0
    # Wi-Fi OK: reset L03_ATTEMPT_TICKS=0, set L03_STATE=2, enter (PRIMARY_MODE_MOVIE, WIFI=1)
    a.emit(SW(Z, T0, at_lo))
    a.emit(SW(T2, T0, st_lo))
    a.emit(LUI(V0, pm_hi))
    a.emit(LW(A2, V0, pm_lo))        # PRIMARY_MODE_MOVIE
    a.emit(J(0x1BE0C0))
    a.emit(LUI(A0, 0x1001))          # delay slot: matches 0x1be0b8

    a.label("h2_fail")
    a.emit(ADDIU(T2, Z, 3))          # DONE
    a.emit(SW(T2, T0, st_lo))
    a.emit(JAL(FN_UX_CLOSEWINDOW))   # Ux_CloseWindow(s1, 0) -> returns to UIFlowWndMovie
    a.emit(ADDU(A1, Z, Z))
    a.emit(JAL(FN_UI_GETDATA))       # UI_GetData(0x45) Car Mode?
    a.emit(ADDIU(A0, Z, 0x45))
    a.beq(V0, Z, "h2_ret")
    a.emit(LUI(A0, 0x1106))
    a.emit(ORI(A2, A0, 0x0101))      # NVTEVT_KEY_PRESS
    a.emit(ORI(A0, A0, 0x010E))      # NVTEVT_KEY_SHUTTER2
    a.emit(JAL(FN_UX_POSTEVENT))
    a.emit(ADDIU(A1, Z, 1))
    a.label("h2_ret")
    a.emit(J(0x1BE044))
    a.emit(ADDU(SP, FP, Z))

    a.label("h2_stock")
    a.bne(V0, V1, "h2_stock_fail")
    a.emit(NOP())
    a.emit(J(0x1BE0B4))
    a.emit(NOP())
    a.label("h2_stock_fail")
    a.emit(J(0x1BE078))
    a.emit(ADDU(A0, S1, Z))

    # Hook 3a: L03_OnModuleLinkOpen_Hook (called from 0x1beb68 in ModuleLink_OnOpen)
    # Calls Ux_DefaultEvent, restores frame, and falls through to l03_try_start_rec!
    a.label("hook3")
    a.emit(ADDIU(SP, SP, -0x18))
    a.emit(SW(RA, SP, 0x14))
    a.emit(JAL(FN_UX_DEFAULTEVENT))
    a.emit(NOP())
    a.emit(LW(RA, SP, 0x14))
    a.emit(ADDIU(SP, SP, 0x18))

    # Shared recording state machine (called from Hook 3a, Hook 3b 0x1be5c0, and Hook 3d 0x1bff14)
    a.label("l03_try_start_rec")
    a.emit(ADDIU(SP, SP, -0x18))
    a.emit(SW(RA, SP, 0x14))
    a.emit(LUI(T0, st_hi))
    a.emit(LW(V0, T0, st_lo))
    a.emit(ADDIU(V1, Z, 4))
    a.beq(V0, V1, "h3_verify")       # state 4 == AUTOREC_VERIFYING
    a.emit(ADDIU(V1, Z, 2))          # delay slot: v1 = 2
    a.bne(V0, V1, "h3_done")         # only state 2 proceeds below
    a.emit(NOP())

    a.emit(JAL(FN_UI_GETDATA))       # UI_GetData(0x45) Car Mode ON?
    a.emit(ADDIU(A0, Z, 0x45))
    a.bne(V0, Z, "h3_rec_ok")
    a.emit(NOP())
    a.emit(JAL(FN_UI_GETDATA))       # Fallback: UI_GetData(0xa4) Quick Capture ON?
    a.emit(ADDIU(A0, Z, 0xA4))
    a.beq(V0, Z, "h3_mark_done")
    a.emit(NOP())
    a.label("h3_rec_ok")
    a.emit(JAL(FN_IS_CARD_INSERTED))
    a.emit(NOP())
    a.beq(V0, Z, "h3_mark_done")
    a.emit(ADDIU(A0, Z, 3))
    a.emit(JAL(FN_IS_CARD_FULL))     # 0x1f8628(3, 0) == 1 -> full
    a.emit(ADDU(A1, Z, Z))
    a.emit(ADDIU(V1, Z, 1))
    a.beq(V0, V1, "h3_mark_done")
    a.emit(NOP())
    a.emit(JAL(FN_WIFIMOVIE_STATUS)) # 0x1d26fc() == 1 -> live-view ready
    a.emit(NOP())
    a.emit(ADDIU(V1, Z, 1))
    a.bne(V0, V1, "h3_pend_tick")
    a.emit(LUI(T0, st_hi))           # delay slot: load hi(L03_STATE)
    # Only start a new attempt if >= 6 verification ticks remain (L03_TICKS < 19, i.e. <= 18)
    a.emit(LW(V0, T0, tk_lo))
    a.emit(SLTIU(T1, V0, L03_START_LIMIT_EXC))
    a.beq(T1, Z, "h3_mark_done")     # insufficient budget for a full 3s window -> DONE
    a.emit(SW(Z, T0, at_lo))         # delay slot: L03_ATTEMPT_TICKS = 0
    a.emit(SW(Z, T0, cf_lo))         # L03_REC_CONFIRMED = 0 (cleared before StartRec)
    a.emit(ADDIU(T1, Z, 4))
    a.emit(SW(T1, T0, st_lo))        # L03_STATE = 4 (AUTOREC_VERIFYING)
    a.emit(LUI(T0, wr_hi))
    a.emit(JAL(FN_WIFIMOVIE_START))  # FlowWiFiMovie_StartRec (0x1d33ec)
    a.emit(SB(V1, T0, wr_lo))        # delay slot: [0x806dcb21] = 1
    a.beq(Z, Z, "h3_done")           # stay in state 4 until MovieExe_RecCB (0x1f3038) confirms sec >= 1!
    a.emit(NOP())

    a.label("h3_verify")
    # ALWAYS check L03_REC_CONFIRMED (set by ISF_Media MovieExe_RecCB cb_code 6, sec >= 1) FIRST!
    a.emit(LUI(T0, st_hi))
    a.emit(LW(V0, T0, cf_lo))
    a.bne(V0, Z, "h3_mark_done")     # real ImageApp_NetMovie recording confirmed -> DONE (3)!
    a.emit(NOP())
    # Increment overall budget (L03_TICKS) and per-attempt timer (L03_ATTEMPT_TICKS) separately
    a.emit(LW(V0, T0, tk_lo))
    a.emit(LW(A0, T0, at_lo))
    a.emit(ADDIU(V0, V0, 1))
    a.emit(ADDIU(A0, A0, 1))
    a.emit(SW(V0, T0, tk_lo))
    a.emit(SW(A0, T0, at_lo))
    a.emit(SLTIU(V1, V0, L03_MAX_TICKS))
    a.beq(V1, Z, "h3_fail_cleanup")  # 10 s overall budget expired -> clean StopRec + DONE
    a.emit(SLTIU(V1, A0, L03_ATTEMPT_WINDOW))  # delay slot: attempt_ticks < 4 (< 2.0 s)?
    a.bne(V1, Z, "h3_done")          # keep waiting inside this attempt's 2 s window!
    a.emit(NOP())
    # Full 2.0 s elapsed for this attempt without opening a clip: clean StopRec + retry from state 2
    a.jal_label("l03_clean_stop_rec")
    a.emit(NOP())
    a.emit(LUI(T0, st_hi))
    a.emit(ADDIU(T1, Z, 2))
    a.beq(Z, Z, "h3_done")
    a.emit(SW(T1, T0, st_lo))        # delay slot: L03_STATE = AUTOREC_PENDING (2)

    a.label("h3_fail_cleanup")
    a.jal_label("l03_clean_stop_rec")
    a.emit(NOP())
    a.beq(Z, Z, "h3_mark_done")
    a.emit(NOP())

    a.label("h3_pend_tick")
    a.emit(LW(V0, T0, tk_lo))
    a.emit(ADDIU(V0, V0, 1))
    a.emit(SW(V0, T0, tk_lo))
    a.emit(SLTIU(V1, V0, L03_START_LIMIT_EXC))  # keep waiting only while ticks <= 16
    a.bne(V1, Z, "h3_done")
    a.emit(NOP())
    # fall through to h3_mark_done when fewer than 4 verification ticks remain!

    a.label("h3_mark_done")
    a.emit(LUI(T0, st_hi))
    a.emit(ADDIU(T1, Z, 3))
    a.emit(SW(T1, T0, st_lo))

    a.label("h3_done")
    a.emit(LW(RA, SP, 0x14))
    a.emit(JR(RA))
    a.emit(ADDIU(SP, SP, 0x18))

    # Shared helper: l03_clean_stop_rec (tail-calls FlowWiFiMovie_StopRec)
    a.label("l03_clean_stop_rec")
    a.emit(LUI(T0, wr_hi))
    a.emit(SB(Z, T0, wr_lo))         # [0x806dcb21] = 0
    a.emit(J(FN_WIFIMOVIE_STOP))     # FlowWiFiMovie_StopRec (0x1d3898)
    a.emit(SW(Z, T0, ws_lo))         # delay slot: [0x806dcb24] = 0

    # Shared helper: l03_cancel_and_stop (marks DONE and stops active Wi-Fi recording)
    a.label("l03_cancel_and_stop")
    a.emit(ADDIU(SP, SP, -0x18))
    a.emit(SW(RA, SP, 0x14))
    a.emit(LUI(T0, st_hi))
    a.emit(ADDIU(T1, Z, 3))
    a.emit(SW(T1, T0, st_lo))        # L03_STATE = DONE (3)
    a.emit(JAL(FN_WIFIMOVIE_STATUS))
    a.emit(NOP())
    a.emit(ADDIU(V1, Z, 2))
    a.bne(V0, V1, "cas_ret")
    a.emit(LW(RA, SP, 0x14))         # delay slot: restore ra on both paths
    a.emit(J(a.labels["l03_clean_stop_rec"]))  # tail-call FlowWiFiMovie_StopRec!
    a.emit(ADDIU(SP, SP, 0x18))      # delay slot: pop stack
    a.label("cas_ret")
    a.emit(JR(RA))
    a.emit(ADDIU(SP, SP, 0x18))

    # Hook 3c: hook3c (called from 0x1be608 in ModuleLink_OnTimer)
    # a0 = &timer_handle (0x80634e20). Do NOT stop timer while L03_STATE is 2 or 4!
    a.label("hook3c")
    a.emit(LUI(T0, st_hi))
    a.emit(LW(T1, T0, st_lo))
    a.emit(ADDIU(V0, Z, 2))
    a.beq(T1, V0, "h3c_keep")
    a.emit(ADDIU(V0, Z, 4))
    a.beq(T1, V0, "h3c_keep")
    a.emit(NOP())
    a.emit(J(FN_GXTIMER_STOP))
    a.emit(NOP())
    a.label("h3c_keep")
    a.emit(JR(RA))
    a.emit(NOP())

    # Hook 4: hook4 (called from 0x1be41c in ModuleLink_OnKeyUp, a0=1)
    a.label("hook4")
    a.emit(ADDIU(SP, SP, -0x18))
    a.emit(SW(RA, SP, 0x14))
    a.emit(SW(S0, SP, 0x10))
    a.jal_label("l03_cancel_and_stop")
    a.emit(ADDU(S0, A0, Z))          # delay slot: save a0
    a.emit(LW(RA, SP, 0x14))
    a.emit(ADDU(A0, S0, Z))
    a.emit(LW(S0, SP, 0x10))
    a.emit(J(FN_MODULELINK_KEY_FN))  # tail-call stock 0x1fe984(a0)
    a.emit(ADDIU(SP, SP, 0x18))

    # Hook 4b: hook4b (called from 0x1bfd68 in MobileLinkOK_OnKeyUp manual Wi-Fi exit)
    a.label("hook4b")
    a.emit(ADDIU(SP, SP, -0x18))
    a.emit(SW(RA, SP, 0x14))
    a.jal_label("l03_cancel_and_stop")
    a.emit(NOP())
    a.emit(LW(RA, SP, 0x14))
    a.emit(J(FN_MOBILELINK_KEY_FN))  # tail-call stock 0x1d1f1c()!
    a.emit(ADDIU(SP, SP, 0x18))

    # Hook 5: hook5_reccb (called from 0x1f3038 in MovieExe_RecCB cb_code 6: NVTEVT_CB_MOVIE_REC_ONE_SEC)
    # On entry: a0 = 0x14001f10, a1 = 1, a2 = elapsed_sec (s0).
    # When elapsed_sec >= 1, sets L03_REC_CONFIRMED (0x801bf1cc) = 1, then tail-calls Ux_PostEvent!
    a.label("hook5_reccb")
    a.beq(A2, Z, "h5_post")
    a.emit(LUI(T0, st_hi))           # delay slot (harmless on branch)
    a.emit(ADDIU(T1, Z, 1))
    a.emit(SW(T1, T0, cf_lo))        # L03_REC_CONFIRMED = 1!
    a.label("h5_post")
    a.emit(J(FN_UX_POSTEVENT))       # tail-call stock Ux_PostEvent(0x14001f10, 1, s0)
    a.emit(NOP())

    words_a = a.finalize()
    end_a = CAVE_A_CODE + len(words_a) * 4
    assert end_a <= CAVE_A_END, f"Cave A overflow: {end_a:#x} > {CAVE_A_END:#x} ({len(words_a)} instrs)"

    # ==================================================================
    # CAVE B CODE (0x1bf1e0..0x1bf26c): Hook 3d (MobileLinkOK_OnTimer) & Hook 3e (OnChildClose)
    # ==================================================================
    b = Asm(CAVE_B_CODE)

    # Hook 3d: hook3d (called from 0x1bff14 in MobileLinkOK_OnTimer 500ms case 0)
    # Runs l03_try_start_rec across the ModuleLink -> MobileLinkOK transition, then tail-calls 0x1f9fc0!
    b.label("hook3d")
    b.emit(ADDIU(SP, SP, -0x18))
    b.emit(SW(RA, SP, 0x14))
    b.emit(JAL(a.labels["l03_try_start_rec"]))
    b.emit(NOP())
    b.emit(LW(RA, SP, 0x14))
    b.emit(J(FN_MOBILELINK_TMR_FN))  # tail-call 0x1f9fc0() returning exact stock v0!
    b.emit(ADDIU(SP, SP, 0x18))

    # Hook 3e: hook3e (called from 0x1bea5c in ModuleLink_OnChildClose, a1=0x8103)
    # Calls Ux_DefaultEvent, then if L03_STATE in {2, 4} and [0x80634e20] == -1,
    # restarts the 500ms ModuleLink timer so early client disconnect doesn't stall verification!
    b.label("hook3e")
    b.emit(ADDIU(SP, SP, -0x18))
    b.emit(SW(RA, SP, 0x14))
    b.emit(JAL(FN_UX_DEFAULTEVENT))
    b.emit(NOP())
    b.emit(LUI(T0, st_hi))
    b.emit(LW(T1, T0, st_lo))
    b.emit(ADDIU(V0, Z, 2))
    b.beq(T1, V0, "h3e_check_tmr")
    b.emit(ADDIU(V0, Z, 4))
    b.bne(T1, V0, "h3e_ret")
    b.emit(NOP())
    b.label("h3e_check_tmr")
    b.emit(LUI(T0, tm_hi))
    b.emit(LW(V0, T0, tm_lo))
    b.emit(ADDIU(V1, Z, -1))
    b.bne(V0, V1, "h3e_ret")         # timer already running
    b.emit(LUI(A1, 0x8000))          # delay slot
    b.emit(ORI(A1, A1, 0x1005))      # NVTEVT_05SEC_TIMER (matches 0x1beb98)
    b.emit(ADDIU(A0, Z, 0x1F4))      # 500 ms
    b.emit(JAL(FN_GXTIMER_START))    # GxTimer_StartTimer(500, 0x80001005, 1)
    b.emit(ADDIU(A2, Z, 1))
    b.emit(LUI(T0, tm_hi))
    b.emit(SW(V0, T0, tm_lo))        # store handle into [0x80634e20]
    b.label("h3e_ret")
    b.emit(LW(RA, SP, 0x14))
    b.emit(JR(RA))
    b.emit(ADDIU(SP, SP, 0x18))

    words_b = b.finalize()
    end_b = CAVE_B_CODE + len(words_b) * 4
    assert end_b <= CAVE_B_END, f"Cave B overflow: {end_b:#x} > {CAVE_B_END:#x} ({len(words_b)} instrs)"

    labels = {}
    labels.update(a.labels)
    labels.update(b.labels)
    return words_a, end_a, words_b, end_b, labels


def checksum16(data, skip):
    words = (v for (v,) in struct.iter_unpack("<H", data))
    total = sum(i + (v if i * 2 != skip else 0) for i, v in enumerate(words))
    return -total & 0xffff


def verify_checksum16(data, offset):
    stored, = struct.unpack_from("<H", data, offset)
    actual = checksum16(data, offset)
    assert stored == actual, (hex(offset), hex(stored), hex(actual))


def bcl_decode(comp, expected_len):
    """Independent bounded BCL1 LZ77 decoder to verify compressed payload round-trip."""
    out = bytearray()
    n = len(comp)
    marker = comp[0]
    pos = 1
    while pos < n and len(out) < expected_len:
        sym = comp[pos]
        pos += 1
        if sym == marker:
            if pos >= n:
                raise ValueError("Truncated BCL1 marker")
            if comp[pos] == 0:
                out.append(marker)
                pos += 1
            else:
                length = 0
                while True:
                    b = comp[pos]
                    pos += 1
                    length = (length << 7) | (b & 0x7F)
                    if not (b & 0x80):
                        break
                offset = 0
                while True:
                    b = comp[pos]
                    pos += 1
                    offset = (offset << 7) | (b & 0x7F)
                    if not (b & 0x80):
                        break
                if offset <= 0 or offset > len(out):
                    raise ValueError(f"Out-of-bounds back-reference: offset={offset}, out={len(out)}")
                for _ in range(length):
                    out.append(out[-offset])
        else:
            out.append(sym)
    return bytes(out)


def disasm_word(pc, x):
    regs = "z at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra".split()
    op = x >> 26
    rs, rt, rd = regs[(x >> 21) & 31], regs[(x >> 16) & 31], regs[(x >> 11) & 31]
    n = x & 0xFFFF
    sn = n - 65536 if n >= 32768 else n
    if x == 0:
        return "nop"
    if op == 2:
        return f"j 0x{(x & 0x3FFFFFF) << 2:06x}"
    if op == 3:
        return f"jal 0x{(x & 0x3FFFFFF) << 2:06x}"
    if op == 4:
        return f"beq {rs},{rt} -> 0x{pc + 4 + 4 * sn:06x}"
    if op == 5:
        return f"bne {rs},{rt} -> 0x{pc + 4 + 4 * sn:06x}"
    if op == 15:
        return f"lui {rt},0x{n:04x}"
    if op in (9, 11, 12, 13, 35, 40, 43):
        m = {9: "addiu", 11: "sltiu", 12: "andi", 13: "ori", 35: "lw", 40: "sb", 43: "sw"}[op]
        return f"{m} {rt},{rs},{hex(n) if op in (12, 13) else hex(sn)}"
    if op == 0 and (x & 63) == 8:
        return f"jr {rs}"
    if op == 0 and (x & 63) == 33:
        return f"addu {rd},{rs},{rt}"
    return f"word 0x{x:08x}"


def unpack_block0_from_nvtpack(stock_bin: bytes) -> bytes:
    """Decompress NVTPACK partition 0 (BCL1) directly from stock SJ6CAM.bin."""
    if stock_bin[:4] != b"BCL1":
        raise ValueError("Input file does not start with BCL1 header.")
    raw_len, comp_len = struct.unpack_from(">II", stock_bin, 8)
    comp = stock_bin[16:16 + comp_len]
    return bcl_decode(comp, raw_len)


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Build and verify the L03 v6 Auto-Wi-Fi + Car-Mode Recording patch for SJCAM SJ6 Legend v1.4.9."
    )
    parser.add_argument(
        "--stock",
        type=Path,
        default=Path("v1.4.9/SJ6CAM.bin"),
        help="Path to stock SJCAM SJ6 Legend v1.4.9 SJ6CAM.bin (SHA-256 verified before patching).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional output directory to write SJCAM001.BIN, AUTOWIFI marker, and SHA256.txt (omit for dry-run).",
    )
    parser.add_argument(
        "--disasm",
        action="store_true",
        help="Print MIPS disassembly of assembled Cave A and Cave B payloads.",
    )
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    if not args.stock.is_file():
        raise SystemExit(
            f"Stock firmware not found: {args.stock}\n"
            f"Supply your own stock SJCAM SJ6 Legend v1.4.9 SJ6CAM.bin via --stock <path>."
        )

    stock_bin = args.stock.read_bytes()
    actual_bin_sha = sha256(stock_bin).hexdigest()
    if actual_bin_sha != EXPECTED_BIN_SHA256:
        raise SystemExit(
            f"Stock SJ6CAM.bin SHA-256 mismatch!\n"
            f"  Expected (v1.4.9): {EXPECTED_BIN_SHA256}\n"
            f"  Actual           : {actual_bin_sha}\n"
            f"Refusing to patch an unverified firmware image."
        )

    stock_b0 = unpack_block0_from_nvtpack(stock_bin)
    assert sha256(stock_b0).hexdigest() == EXPECTED_BLOCK0_SHA256, "Unpacked partition 0 SHA-256 mismatch!"
    verify_checksum16(stock_b0, 0x6E)

    # Verify exact stock instructions at all 13 patch sites before modifying in-memory copy
    expected_stock = {
        0x1B8478: 0x2624A98C, 0x1B847C: 0x24050C2C,  # Cave A bypass (Set_PowerOn_Mode)
        0x1BF18C: 0x2624A98C, 0x1BF190: 0x24050889,  # Cave B bypass (MobileLinkOK)
        0x1CB6EC: 0x0C079975, 0x1CB6F0: 0x240400A4,  # Hook 1
        0x1BE070: 0x10430010, 0x1BE074: 0x02202021,  # Hook 2
        0x1BEB68: 0x0C09B344, 0x1BEB6C: 0x34058100,  # Hook 3a (ModuleLink_OnOpen)
        0x1BE5C0: 0x0C0049A6, 0x1BE5C4: 0x248456F0,  # Hook 3b (ModuleLink_OnTimer 500ms)
        0x1BE608: 0x0C0854BE, 0x1BE60C: 0x24844E20,  # Hook 3c (ModuleLink_OnTimer GxTimer_StopTimer gate)
        0x1BFF14: 0x0C07E7F0, 0x1BFF18: 0x00000000,  # Hook 3d (MobileLinkOK_OnTimer 500ms)
        0x1BEA5C: 0x0C09B344, 0x1BEA60: 0x34058103,  # Hook 3e (ModuleLink_OnChildClose timer restart)
        0x1BE41C: 0x0C07FA61, 0x1BE420: 0x24040001,  # Hook 4  (ModuleLink_OnKeyUp)
        0x1BFD68: 0x0C0747C7, 0x1BFD6C: 0x00000000,  # Hook 4b (MobileLinkOK_OnKeyUp)
        0x1BF2C8: 0x0C0049A6, 0x1BF2CC: 0x24050899,  # Hook 4c (MobileLinkOK_OnKeyWIFI 0x11060420 OFF branch)
        0x1F3038: 0x0C03BDFC, 0x1F303C: 0x02003021,  # Hook 5  (MovieExe_RecCB cb_code 6 1-sec callback)
    }
    for off, exp in expected_stock.items():
        act, = struct.unpack_from("<I", stock_b0, off)
        assert act == exp, f"Stock mismatch at {off:#x}: {act:#x} != {exp:#x}"

    words_a, end_a, words_b, end_b, labels = build_caves()
    patched = bytearray(stock_b0)

    patched[CAVE_A_BYPASS:CAVE_A_END] = b"\x00" * (CAVE_A_END - CAVE_A_BYPASS)
    patched[CAVE_B_BYPASS:CAVE_B_END] = b"\x00" * (CAVE_B_END - CAVE_B_BYPASS)

    struct.pack_into("<II", patched, CAVE_A_BYPASS, J(CAVE_A_END), LUI(S0, 0x803C))
    struct.pack_into("<II", patched, CAVE_B_BYPASS, J(CAVE_B_END), NOP())

    for i, w in enumerate(words_a):
        struct.pack_into("<I", patched, CAVE_A_CODE + i * 4, w)
    patched[CAVE_STR:CAVE_STR + len(MARKER_BYTES)] = MARKER_BYTES
    for i, w in enumerate(words_b):
        struct.pack_into("<I", patched, CAVE_B_CODE + i * 4, w)

    struct.pack_into("<II", patched, 0x1CB6EC, JAL(labels["hook1"]), NOP())
    struct.pack_into("<II", patched, 0x1BE070, J(labels["hook2"]), ADDU(A0, S1, Z))
    struct.pack_into("<II", patched, 0x1BEB68, JAL(labels["hook3"]), ORI(A1, Z, 0x8100))
    struct.pack_into("<II", patched, 0x1BE5C0, JAL(labels["l03_try_start_rec"]), NOP())
    struct.pack_into("<II", patched, 0x1BE608, JAL(labels["hook3c"]), 0x24844E20)
    struct.pack_into("<II", patched, 0x1BFF14, JAL(labels["hook3d"]), NOP())
    struct.pack_into("<II", patched, 0x1BEA5C, JAL(labels["hook3e"]), ORI(A1, Z, 0x8103))
    struct.pack_into("<II", patched, 0x1BE41C, JAL(labels["hook4"]), ADDIU(A0, Z, 1))
    struct.pack_into("<II", patched, 0x1BFD68, JAL(labels["hook4b"]), NOP())
    struct.pack_into("<II", patched, 0x1BF2C8, JAL(labels["l03_cancel_and_stop"]), NOP())
    struct.pack_into("<II", patched, 0x1F3038, JAL(labels["hook5_reccb"]), 0x02003021)

    new_b0_cksum = checksum16(patched, 0x6E)
    struct.pack_into("<H", patched, 0x6E, new_b0_cksum)
    verify_checksum16(patched, 0x6E)

    assert patched[CAVE_DATA:CAVE_DATA + 32] == b"\x00" * 32
    assert (CAVE_STR & 31) == 0 and (CAVE_DATA & 31) == 0 and (CAVE_B_CODE & 31) == 0
    assert CAVE_B_BYPASS + 8 <= CAVE_STR and CAVE_STR + len(MARKER_BYTES) <= CAVE_DATA and CAVE_DATA + 32 <= CAVE_B_CODE
    assert len(patched) == len(stock_b0)

    print("In-memory L03 v6 patch assembled cleanly:")
    print(f"  Cave A code : 0x{CAVE_A_CODE:06x}..0x{end_a:06x} ({len(words_a)} instrs, {end_a - CAVE_A_CODE} / {CAVE_A_END - CAVE_A_CODE} bytes)")
    print(f"  Cave B code : 0x{CAVE_B_CODE:06x}..0x{end_b:06x} ({len(words_b)} instrs, {end_b - CAVE_B_CODE} / {CAVE_B_END - CAVE_B_CODE} bytes)")
    for k in ("hook1", "hook2", "hook3", "l03_try_start_rec", "l03_clean_stop_rec",
              "l03_cancel_and_stop", "hook3c", "hook3d", "hook3e", "hook4", "hook4b", "hook5_reccb"):
        print(f"  {k:20s}: 0x{labels[k]:06x}")
    print(f"  Marker string       : 0x{CAVE_STR:06x} ({MARKER_BYTES!r}; 32B isolated)")
    print(f"  State words (32B)   : STATE=0x{L03_STATE_VA:08x}, TICKS=0x{L03_TICKS_VA:08x}, ATTEMPT=0x{L03_ATTEMPT_VA:08x}, CONFIRM=0x{L03_CONFIRM_VA:08x}")
    print(f"  Patched block 0 cksum @ 0x6e: 0x{new_b0_cksum:04x}, SHA-256: {sha256(patched).hexdigest()}")

    bcl_cs = script_dir / "BclRoundTrip.cs"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        in_b0 = tmp_path / "b0.bin"
        out_bcl = tmp_path / "b0.bcl"
        in_b0.write_bytes(patched)
        ps_cmd = (
            f"Add-Type -Path '{bcl_cs}'; "
            f"$in = [IO.File]::ReadAllBytes('{in_b0}'); "
            f"$enc = [BclRoundTrip]::Encode($in); "
            f"[IO.File]::WriteAllBytes('{out_bcl}', $enc)"
        )
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"BCL1 encode via PowerShell failed: {res.stderr}")
        comp = out_bcl.read_bytes()

    pad = (-len(comp)) & 3
    comp_aligned = comp + b"\x00" * pad
    bcl_hdr = bytearray(stock_bin[:16])
    struct.pack_into(">I", bcl_hdr, 8, len(patched))
    struct.pack_into(">I", bcl_hdr, 12, len(comp_aligned))
    b0_pkg = bytearray(bcl_hdr + comp_aligned)
    struct.pack_into("<H", b0_pkg, 4, checksum16(b0_pkg, 4))

    orig_b0_size, = struct.unpack_from(">I", stock_bin, 12)
    orig_tbl_start = 16 + orig_b0_size
    orig_tbl = bytearray(stock_bin[orig_tbl_start:orig_tbl_start + 40])
    assert orig_tbl[:16] == TABLE_ID
    orig_b1_off, orig_b1_size, orig_b1_id = struct.unpack_from("<3I", orig_tbl, 28)
    assert orig_b1_off == orig_tbl_start + 40 and orig_b1_id == 1
    trailing = stock_bin[orig_b1_off:]

    new_b1_off = len(b0_pkg) + len(orig_tbl)
    struct.pack_into("<I", orig_tbl, 28, new_b1_off)
    struct.pack_into("<H", orig_tbl, 20, checksum16(orig_tbl, 20))

    rebuilt = bytes(b0_pkg) + bytes(orig_tbl) + trailing

    verify_checksum16(rebuilt[:len(b0_pkg)], 4)
    verify_checksum16(rebuilt[len(b0_pkg):len(b0_pkg) + 40], 20)
    verify_checksum16(rebuilt[new_b1_off:new_b1_off + orig_b1_size], 4)
    decoded_b0 = bcl_decode(comp, len(patched))
    assert decoded_b0 == bytes(patched), "BCL1 decode round-trip mismatch!"

    delta = len(rebuilt) - len(stock_bin)
    rebuilt_sha = sha256(rebuilt).hexdigest()
    print("In-memory NVTPACK envelope & BCL1 decode round-trip PASSED:")
    print(f"  Stock SJ6CAM.bin size  : {len(stock_bin):,} bytes")
    print(f"  Patched image size     : {len(rebuilt):,} bytes (delta {delta:+d} bytes)")
    print(f"  New block 1 offset     : 0x{new_b1_off:x} (stock 0x{orig_b1_off:x})")
    print(f"  Patched image SHA-256  : {rebuilt_sha}")

    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=True)
        out_bin = args.out / "SJCAM001.BIN"
        out_marker = args.out / "AUTOWIFI"
        out_sha = args.out / "SHA256.txt"
        out_bin.write_bytes(rebuilt)
        out_marker.write_bytes(b"")
        out_sha.write_text(
            f"{rebuilt_sha}  SJCAM001.BIN (L03 auto-Wi-Fi v6 for SJ6 Legend v1.4.9, {len(rebuilt)} bytes)\n"
            f"{EXPECTED_BIN_SHA256}  SJ6CAM.bin (stock v1.4.9 rollback, {len(stock_bin)} bytes)\n",
            encoding="utf-8",
        )
        assert sha256(out_bin.read_bytes()).hexdigest() == rebuilt_sha
        print(f"  Wrote verified firmware to : {out_bin}")
        print(f"  Wrote empty opt-in marker  : {out_marker}")
        print(f"  Wrote SHA-256 manifest     : {out_sha}")
    else:
        print("  Dry-run complete. NO firmware image was written to disk (pass --out <dir> to emit files).")

    if args.disasm:
        rev = {v: k for k, v in labels.items()}
        print("\n=== Disassembly of assembled L03 v6 Cave A ===")
        for i, w in enumerate(words_a):
            pc = CAVE_A_CODE + i * 4
            lbl = f"  <{rev[pc]}>" if pc in rev else ""
            print(f"  {pc:06x}: {w:08x}  {disasm_word(pc, w)}{lbl}")
        print("\n=== Disassembly of assembled L03 v6 Cave B ===")
        for i, w in enumerate(words_b):
            pc = CAVE_B_CODE + i * 4
            lbl = f"  <{rev[pc]}>" if pc in rev else ""
            print(f"  {pc:06x}: {w:08x}  {disasm_word(pc, w)}{lbl}")


if __name__ == "__main__":
    main()
