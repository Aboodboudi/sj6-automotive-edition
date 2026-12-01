"""Host-only model of the L03 v3 cold-boot automatic AP + Car Mode recording policy.

No camera, SD card, or firmware I/O. Models all v3 v1.4.9 hook sites:
  1.  UIFlowWndMovie_OnOpen (0x1cb6ec)
  2.  UIMenuWndWiFiWait_OnBackgroundDone (0x1be070)
  3a. UIMenuWndWiFiModuleLink_OnOpen (0x1beb68)
  3b. UIMenuWndWiFiModuleLink_OnTimer (0x1be5c0, 500 ms tick)
  3c. UIMenuWndWiFiModuleLink_OnTimer GxTimer_StopTimer gate (0x1be608)
  3d. UIMenuWndWiFiMobileLinkOK_OnTimer 500 ms tick (0x1bff14, early client join survival)
  3e. UIMenuWndWiFiModuleLink_OnChildClose timer restart (0x1bea5c, early disconnect survival)
  4.  UIMenuWndWiFiModuleLink_OnKeyUp manual Wi-Fi exit (0x1be41c)
  4b. UIMenuWndWiFiMobileLinkOK_OnKeyUp manual Wi-Fi exit (0x1bfd68)
"""

from enum import IntEnum


L03_MAX_TICKS = 24        # 24 x 500 ms = 12 s overall bounded budget
L03_ATTEMPT_WINDOW = 6    # 6 x 500 ms = 3 s per-attempt window (1s callback + margin)
L03_MAX_START_TICKS = L03_MAX_TICKS - L03_ATTEMPT_WINDOW  # 18: last tick with >= 6 ticks left


class BootState(IntEnum):
    INIT = 0
    BOOT_WIFI_PENDING = 1
    BOOT_WIFI_AUTOREC_PENDING = 2
    DONE = 3
    BOOT_WIFI_AUTOREC_VERIFYING = 4


class Mode(IntEnum):
    MOVIE_NORMAL = 0
    PLAYBACK_WIFI = 1
    MOVIE_WIFI = 2


class Window(IntEnum):
    MOVIE = 0
    WIFI_WAIT = 1
    WIFI_MODULE_LINK = 2
    WIFI_MOBILE_LINK_OK = 3


class L03CameraModel:
    def __init__(self, *, car_mode=True, quick_capture=False, sd_mounted=True,
                 sd_ready=True, sd_full=False, marker_present=True):
        self.car_mode = car_mode              # UI_GetData(0x45) FL_CAR_MODE
        self.quick_capture = quick_capture    # UI_GetData(0xa4) Quick Capture
        self.sd_mounted = sd_mounted
        self.sd_ready = sd_ready
        self.sd_full = sd_full
        self.marker_present = marker_present

        self.l03_state = BootState.INIT
        self.l03_ticks = 0                # overall 10 s budget counter
        self.l03_attempt_ticks = 0        # per-attempt 2 s counter (reset on StartRec)
        self.mode = Mode.MOVIE_NORMAL
        self.window = Window.MOVIE
        self.wifi_ap_active = False
        self.ap_ready_flag = False        # [0x806e78dd]
        self.return_btn_visible = False
        self.module_link_timer_active = False  # [0x80634e20] != -1
        self.mobile_link_timer_active = False  # [0x80636218] != -1
        self.netmovie_rtsp_ready = False
        self.netmovie_ready_now = False   # MovRec_IsRecording() == 1 (live view)
        self.ui_wifi_rec_state = False    # UI_GetData(0x92)
        self.clip_file_open = False       # SMediaRecFSUti_IsActFileOpen(0) [0x806f3b1c]
        self.normal_recording = False
        self.wifi_rec_flag = False        # [0x806dcb21]
        self.deferred_wifi_flag = False   # [0x806dc5e0]
        self.auto_open_clip_on_start = True
        self.events = []

    @property
    def recording(self):
        """True only when actual recording is active (normal mode or confirmed open clip)."""
        return self.normal_recording or self.clip_file_open

    def wifi_cmd_get_movie_status(self):
        """Mirrors v1.4.9 WiFiCmd_GetMovieStatus (0x1d26fc) / HTTP 2016."""
        if self.mode is not Mode.MOVIE_WIFI or not self.netmovie_ready_now:
            return 0
        return 2 if self.ui_wifi_rec_state else 1

    def cold_boot_movie_open(self):
        """Simulates UIFlowWndMovie_OnOpen with Hook 1."""
        self.mode = Mode.MOVIE_NORMAL
        self.window = Window.MOVIE
        auto_rec = self._hook1_on_movie_open()
        if auto_rec:
            self.normal_recording = True
            self.events.append("normal_shutter2_rec_start")
        if self.deferred_wifi_flag:
            self.deferred_wifi_flag = False
            self.window = Window.WIFI_WAIT
            self.events.append("open_wifi_wait_and_bkw_0x12")

    def _hook1_on_movie_open(self):
        if self.l03_state != BootState.INIT:
            return self.car_mode
        self.l03_state = BootState.DONE
        if not self.sd_mounted:
            return self.car_mode
        if not self.marker_present:
            return self.car_mode
        self.l03_state = BootState.BOOT_WIFI_PENDING
        self.l03_ticks = 0
        self.l03_attempt_ticks = 0
        self.deferred_wifi_flag = True
        return False

    def wifi_bg_done(self, wifi_link_ok, *, netmovie_ready_now=True,
                     auto_open_clip_on_start=True):
        """Simulates UIMenuWndWiFiWait_OnBackgroundDone with Hook 2."""
        assert self.window is Window.WIFI_WAIT
        self.auto_open_clip_on_start = auto_open_clip_on_start
        if self.l03_state != BootState.BOOT_WIFI_PENDING:
            if wifi_link_ok:
                self.wifi_ap_active = True
                self.mode = Mode.PLAYBACK_WIFI
                self.netmovie_rtsp_ready = False
                self._enter_module_link(netmovie_ready_now=False)
            else:
                self.wifi_ap_active = False
                self._enter_module_link(netmovie_ready_now=False)
            return

        if wifi_link_ok:
            self.l03_state = BootState.BOOT_WIFI_AUTOREC_PENDING
            self.l03_ticks = 0
            self.l03_attempt_ticks = 0
            self.wifi_ap_active = True
            self.mode = Mode.MOVIE_WIFI
            self.netmovie_rtsp_ready = True
            self.events.append("switch_movie_wifi_submode")
            self._enter_module_link(netmovie_ready_now=netmovie_ready_now)
        else:
            self.l03_state = BootState.DONE
            self.wifi_ap_active = False
            self.window = Window.MOVIE
            self.events.append("fallback_close_wifi_wait")
            if self.car_mode:
                self.normal_recording = True
                self.events.append("fallback_normal_shutter2_rec_start")

    def _enter_module_link(self, *, netmovie_ready_now=True):
        """Simulates UIMenuWndWiFiModuleLink_OnOpen with Hook 3a."""
        self.window = Window.WIFI_MODULE_LINK
        self.ap_ready_flag = False
        self.return_btn_visible = False
        self.module_link_timer_active = True
        self.mobile_link_timer_active = False
        self.netmovie_ready_now = netmovie_ready_now
        self.try_start_wifi_rec()

    def _clean_stop_rec(self):
        """Mirrors l03_clean_stop_rec -> FlowWiFiMovie_StopRec (0x1d3898)."""
        self.wifi_rec_flag = False
        self.ui_wifi_rec_state = False
        self.clip_file_open = False
        self.events.append("flow_wifi_movie_stop_rec")

    def _cancel_and_stop(self):
        """Mirrors l03_cancel_and_stop shared by Hook 4 and Hook 4b."""
        self.l03_state = BootState.DONE
        if self.wifi_cmd_get_movie_status() == 2:
            self._clean_stop_rec()

    def module_link_timer_tick(self, *, ap_ready=None, netmovie_ready_now=None,
                               clip_opened=None):
        """Simulates one 500 ms tick of UIMenuWndWiFiModuleLink_OnTimer (0x1be57c).

        Includes Hook 3b (0x1be5c0) and Hook 3c (0x1be608 GxTimer_StopTimer gate).
        """
        assert self.window is Window.WIFI_MODULE_LINK
        if not self.module_link_timer_active:
            return
        if ap_ready is not None:
            self.ap_ready_flag = ap_ready
        if netmovie_ready_now is not None:
            self.netmovie_ready_now = netmovie_ready_now
        if clip_opened is not None:
            self.clip_file_open = clip_opened

        # Hook 3b at 0x1be5c0
        self.try_start_wifi_rec()

        # Stock 0x1be5cc..0x1be60c + Hook 3c at 0x1be608
        if self.ap_ready_flag:
            self.return_btn_visible = True
            if self.l03_state not in (
                BootState.BOOT_WIFI_AUTOREC_PENDING,
                BootState.BOOT_WIFI_AUTOREC_VERIFYING,
            ):
                self.module_link_timer_active = False
                self.events.append("module_link_timer_stopped")
            else:
                self.events.append("module_link_timer_kept_for_l03")

    def mobile_link_timer_tick(self, *, netmovie_ready_now=None, clip_opened=None):
        """Simulates one 500 ms tick of UIMenuWndWiFiMobileLinkOK_OnTimer (0x1bff14, Hook 3d)."""
        assert self.window is Window.WIFI_MOBILE_LINK_OK
        if not self.mobile_link_timer_active:
            return
        if netmovie_ready_now is not None:
            self.netmovie_ready_now = netmovie_ready_now
        if clip_opened is not None:
            self.clip_file_open = clip_opened

        # Hook 3d at 0x1bff14
        self.try_start_wifi_rec()

    def try_start_wifi_rec(self):
        """Mirrors hardened v3 l03_try_start_rec with separate overall & per-attempt counters."""
        if self.l03_state == BootState.BOOT_WIFI_AUTOREC_VERIFYING:
            # Always check open clip FIRST so neither retry nor timeout can interrupt an open clip
            if self.clip_file_open:
                self.l03_state = BootState.DONE
                self.events.append("clip_open_confirmed")
                return
            self.l03_ticks += 1
            self.l03_attempt_ticks += 1
            if self.l03_ticks >= L03_MAX_TICKS:
                self._clean_stop_rec()
                self.l03_state = BootState.DONE
                self.events.append("autorec_verify_timeout_cleanup")
                return
            if self.l03_attempt_ticks >= L03_ATTEMPT_WINDOW:
                self._clean_stop_rec()
                self.l03_state = BootState.BOOT_WIFI_AUTOREC_PENDING
                self.events.append("autorec_stalled_retry")
            return

        if self.l03_state != BootState.BOOT_WIFI_AUTOREC_PENDING:
            return
        if not (self.car_mode or self.quick_capture):
            self.l03_state = BootState.DONE
            return
        if not self.sd_ready or self.sd_full:
            self.l03_state = BootState.DONE
            self.events.append("skip_wifi_rec_sd_not_ready")
            return
        if self.clip_file_open:
            self.l03_state = BootState.DONE
            self.events.append("clip_open_confirmed")
            return
        if self.wifi_cmd_get_movie_status() != 1:
            self.l03_ticks += 1
            if self.l03_ticks > L03_MAX_START_TICKS:
                self.l03_state = BootState.DONE
                self.events.append("autorec_ready_timeout")
            return

        # Require at least L03_ATTEMPT_WINDOW (4) verification ticks remaining in the 20-tick budget
        if self.l03_ticks > L03_MAX_START_TICKS:
            self.l03_state = BootState.DONE
            self.events.append("autorec_insufficient_budget_for_attempt")
            return

        # NetMovie is live-view ready (status == 1): reset per-attempt counter & rec_confirmed, enter VERIFYING
        self.l03_attempt_ticks = 0
        self.l03_state = BootState.BOOT_WIFI_AUTOREC_VERIFYING
        self.wifi_rec_flag = True
        self.ui_wifi_rec_state = True
        self.events.append("flow_wifi_movie_start_rec")
        if self.auto_open_clip_on_start:
            self.clip_file_open = True
            self.l03_state = BootState.DONE
            self.events.append("clip_open_confirmed")

    def client_connects(self):
        """Simulates 0x8000e023 (0x1be54c stops ModuleLink timer) -> MobileLinkOK_OnOpen (0x1c176c starts MobileLink timer)."""
        assert self.window is Window.WIFI_MODULE_LINK
        self.module_link_timer_active = False   # stock 0x1be54c
        self.window = Window.WIFI_MOBILE_LINK_OK
        self.mobile_link_timer_active = True    # stock 0x1c176c (500ms 0x80001005)
        if self.mode is not Mode.MOVIE_WIFI:
            self.mode = Mode.MOVIE_WIFI
            self.netmovie_rtsp_ready = True
            self.events.append("mobile_link_ok_switched_to_movie")
        else:
            self.events.append("mobile_link_ok_kept_movie_mode")

    def client_disconnects_to_module_link(self):
        """Simulates MobileLinkOK_OnClose (0x1c1444 stops MobileLink timer) -> ModuleLink_OnChildClose (Hook 3e at 0x1bea5c)."""
        assert self.window is Window.WIFI_MOBILE_LINK_OK
        self.mobile_link_timer_active = False   # stock 0x1c1444
        self.module_link_timer_active = False   # stock 0x1bea38
        self.window = Window.WIFI_MODULE_LINK
        if self.l03_state in (
            BootState.BOOT_WIFI_AUTOREC_PENDING,
            BootState.BOOT_WIFI_AUTOREC_VERIFYING,
        ):
            self.module_link_timer_active = True  # Hook 3e restarts 500ms timer
            self.events.append("child_close_restarted_module_timer")

    def manual_module_link_wifi_off(self):
        """Simulates UIMenuWndWiFiModuleLink_OnKeyUp with Hook 4 (0x1be41c)."""
        assert self.window is Window.WIFI_MODULE_LINK
        self.module_link_timer_active = False
        self._cancel_and_stop()
        self.wifi_ap_active = False
        self.netmovie_rtsp_ready = False
        self.netmovie_ready_now = False
        self.events.append("wifi_stop_to_normal_movie")
        self.cold_boot_movie_open()

    def manual_mobile_link_wifi_off(self):
        """Simulates UIMenuWndWiFiMobileLinkOK_OnKeyUp with Hook 4b (0x1bfd68)."""
        assert self.window is Window.WIFI_MOBILE_LINK_OK
        self.mobile_link_timer_active = False
        self._cancel_and_stop()
        self.wifi_ap_active = False
        self.netmovie_rtsp_ready = False
        self.netmovie_ready_now = False
        self.events.append("mobile_wifi_stop_to_normal_movie")
        self.cold_boot_movie_open()

    def manual_mobile_link_key_wifi(self):
        """Simulates event 0x11060420 -> UIMenuWndWiFiMobileLinkOK_OnKeyWIFI (0x1bf15c) with Hook 4c (0x1bf2c8)."""
        assert self.window is Window.WIFI_MOBILE_LINK_OK
        if self.wifi_ap_active:
            # OFF branch (0x1bf2c4): Hook 4c at 0x1bf2c8 calls l03_cancel_and_stop before WifiStop!
            self._cancel_and_stop()
            self.mobile_link_timer_active = False
            self.wifi_ap_active = False
            self.netmovie_rtsp_ready = False
            self.netmovie_ready_now = False
            self.events.append("key_wifi_off_teardown")
            self.cold_boot_movie_open()
        else:
            # ON branch (0x1bf278): stock path untouched
            self.wifi_ap_active = True
            self.events.append("key_wifi_on_stock")

    def manual_movie_wifi_on(self):
        """Simulates manual swipe-down Wi-Fi ON after cold boot."""
        assert self.window is Window.MOVIE
        if self.normal_recording:
            self.normal_recording = False
            self.events.append("manual_stop_rec_before_wifi")
        self.window = Window.WIFI_WAIT
        self.events.append("manual_open_wifi_wait")
