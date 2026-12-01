"""Offline unit tests for the hardened L03 v3 automatic AP + Car Mode policy model."""

import unittest

from l03_autowifi_model import (
    BootState,
    L03_ATTEMPT_WINDOW,
    L03_MAX_START_TICKS,
    L03_MAX_TICKS,
    L03CameraModel,
    Mode,
    Window,
)


class L03AutoWifiModelTests(unittest.TestCase):
    def test_cold_boot_with_marker_starts_ap_rtsp_and_recording_before_client(self):
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        self.assertIs(cam.window, Window.WIFI_WAIT)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_PENDING)
        self.assertFalse(cam.recording)

        cam.wifi_bg_done(wifi_link_ok=True)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertIs(cam.mode, Mode.MOVIE_WIFI)
        self.assertIs(cam.window, Window.WIFI_MODULE_LINK)
        self.assertTrue(cam.wifi_ap_active)
        self.assertTrue(cam.netmovie_rtsp_ready)
        self.assertTrue(cam.recording)
        self.assertTrue(cam.clip_file_open)
        self.assertTrue(cam.wifi_rec_flag)
        self.assertEqual(cam.wifi_cmd_get_movie_status(), 2)

    def test_client_join_preserves_active_recording_without_mode_switch(self):
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True)
        cam.client_connects()
        self.assertIs(cam.window, Window.WIFI_MOBILE_LINK_OK)
        self.assertTrue(cam.recording)
        self.assertIn("mobile_link_ok_kept_movie_mode", cam.events)
        self.assertNotIn("mobile_link_ok_switched_to_movie", cam.events)

    def test_missing_marker_preserves_stock_car_mode_boot(self):
        cam = L03CameraModel(car_mode=True, marker_present=False)
        cam.cold_boot_movie_open()
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertIs(cam.mode, Mode.MOVIE_NORMAL)
        self.assertIs(cam.window, Window.MOVIE)
        self.assertFalse(cam.wifi_ap_active)
        self.assertTrue(cam.recording)

    def test_unmounted_sd_preserves_stock_boot(self):
        cam = L03CameraModel(car_mode=True, sd_mounted=False, marker_present=True)
        cam.cold_boot_movie_open()
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertIs(cam.window, Window.MOVIE)
        self.assertFalse(cam.wifi_ap_active)

    def test_wifi_init_failure_falls_back_to_normal_car_mode_recording(self):
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=False)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertIs(cam.mode, Mode.MOVIE_NORMAL)
        self.assertIs(cam.window, Window.MOVIE)
        self.assertFalse(cam.wifi_ap_active)
        self.assertTrue(cam.recording)
        self.assertIn("fallback_normal_shutter2_rec_start", cam.events)

    def test_wifi_init_failure_with_car_mode_off_stays_idle(self):
        cam = L03CameraModel(car_mode=False, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=False)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertIs(cam.window, Window.MOVIE)
        self.assertFalse(cam.recording)

    def test_car_mode_off_starts_ap_without_recording(self):
        cam = L03CameraModel(car_mode=False, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertTrue(cam.wifi_ap_active)
        self.assertTrue(cam.netmovie_rtsp_ready)
        self.assertFalse(cam.recording)

    def test_sd_full_skips_recording_but_keeps_ap_up(self):
        cam = L03CameraModel(car_mode=True, sd_full=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True)
        self.assertTrue(cam.wifi_ap_active)
        self.assertFalse(cam.recording)
        self.assertIn("skip_wifi_rec_sd_not_ready", cam.events)

    def test_manual_wifi_off_stops_recording_cleanly_and_does_not_retrigger_boot_wifi(self):
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True)
        cam.manual_module_link_wifi_off()
        self.assertIn("flow_wifi_movie_stop_rec", cam.events)
        self.assertIs(cam.window, Window.MOVIE)
        self.assertFalse(cam.wifi_ap_active)
        self.assertTrue(cam.recording)

    def test_subsequent_manual_wifi_toggle_uses_stock_behavior(self):
        cam = L03CameraModel(car_mode=False, marker_present=False)
        cam.cold_boot_movie_open()
        cam.manual_movie_wifi_on()
        cam.wifi_bg_done(wifi_link_ok=True)
        self.assertIs(cam.mode, Mode.PLAYBACK_WIFI)
        self.assertIs(cam.window, Window.WIFI_MODULE_LINK)
        self.assertFalse(cam.recording)

    def test_ap_ready_before_netmovie_init_does_not_cancel_retry_timer(self):
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=False, auto_open_clip_on_start=False)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_PENDING)
        self.assertTrue(cam.module_link_timer_active)

        cam.module_link_timer_tick(ap_ready=True, netmovie_ready_now=False)
        self.assertTrue(cam.return_btn_visible)
        self.assertTrue(cam.module_link_timer_active)

        cam.module_link_timer_tick(netmovie_ready_now=True)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_VERIFYING)
        self.assertTrue(cam.module_link_timer_active)

        cam.module_link_timer_tick(clip_opened=True)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertTrue(cam.recording)
        self.assertFalse(cam.module_link_timer_active)

    def test_delayed_readiness_3_ticks_still_gives_attempt_full_2s_window(self):
        """Regression for v3 Fix #2: 3 readiness ticks must NOT abort StartRec after 500ms."""
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        # OnOpen uses tick 1 (netmovie not ready)
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=False, auto_open_clip_on_start=False)
        self.assertEqual(cam.l03_ticks, 1)
        # 2 more readiness ticks -> total overall ticks = 3
        cam.module_link_timer_tick(ap_ready=True, netmovie_ready_now=False)
        cam.module_link_timer_tick(ap_ready=True, netmovie_ready_now=False)
        self.assertEqual(cam.l03_ticks, 3)

        # Now NetMovie becomes ready! StartRec fires and resets l03_attempt_ticks = 0.
        cam.module_link_timer_tick(ap_ready=True, netmovie_ready_now=True)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_VERIFYING)
        self.assertEqual(cam.l03_attempt_ticks, 0)
        self.assertEqual(cam.events.count("flow_wifi_movie_start_rec"), 1)

        # Next 5 verification ticks (0.5 s .. 2.5 s): MUST NOT abort early!
        for expected_attempt_ticks in range(1, L03_ATTEMPT_WINDOW):
            cam.module_link_timer_tick(ap_ready=True, clip_opened=False)
            self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_VERIFYING)
            self.assertEqual(cam.l03_attempt_ticks, expected_attempt_ticks)
            self.assertNotIn("autorec_stalled_retry", cam.events)

        # Final attempt tick (full 3.0 s elapsed): only now triggers clean retry!
        cam.module_link_timer_tick(ap_ready=True, clip_opened=False)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_PENDING)
        self.assertEqual(cam.l03_attempt_ticks, L03_ATTEMPT_WINDOW)
        self.assertIn("autorec_stalled_retry", cam.events)

        # Next tick retries and succeeds
        cam.auto_open_clip_on_start = True
        cam.module_link_timer_tick(ap_ready=True)
        self.assertEqual(cam.events.count("flow_wifi_movie_start_rec"), 2)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertTrue(cam.clip_file_open)
        self.assertFalse(cam.module_link_timer_active)

    def test_clip_already_open_on_4th_attempt_or_20th_overall_tick_is_never_interrupted(self):
        """Regression for v3 Fix #2: an already-open clip must never be stopped by retry or timeout."""
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=True, auto_open_clip_on_start=False)
        # Advance to tick 19 (1 tick before 10s timeout) with clip opening right before tick 20
        cam.l03_ticks = L03_MAX_TICKS - 1
        cam.l03_attempt_ticks = L03_ATTEMPT_WINDOW - 1
        cam.module_link_timer_tick(ap_ready=True, clip_opened=True)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertTrue(cam.clip_file_open)
        self.assertNotIn("flow_wifi_movie_stop_rec", cam.events)
        self.assertIn("clip_open_confirmed", cam.events)
        self.assertFalse(cam.module_link_timer_active)

    def test_early_client_join_before_recording_starts_completes_on_mobile_link_ok(self):
        """Regression for v3 Fix #1a: client joins in state 2 (PENDING) before NetMovie ready."""
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=False, auto_open_clip_on_start=False)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_PENDING)

        # Client connects early -> ModuleLink timer stops, MobileLinkOK 500ms timer starts!
        cam.client_connects()
        self.assertIs(cam.window, Window.WIFI_MOBILE_LINK_OK)
        self.assertFalse(cam.module_link_timer_active)
        self.assertTrue(cam.mobile_link_timer_active)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_PENDING)

        # MobileLinkOK 500ms timer tick 1: NetMovie becomes ready -> StartRec -> VERIFYING
        cam.mobile_link_timer_tick(netmovie_ready_now=True)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_VERIFYING)
        self.assertEqual(cam.events.count("flow_wifi_movie_start_rec"), 1)

        # MobileLinkOK 500ms timer tick 2: clip opens -> DONE!
        cam.mobile_link_timer_tick(clip_opened=True)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertTrue(cam.recording)
        self.assertTrue(cam.clip_file_open)
        self.assertIn("clip_open_confirmed", cam.events)

    def test_early_client_join_while_verifying_confirms_or_retries_on_mobile_link_ok(self):
        """Regression for v3 Fix #1b: client joins in state 4 (VERIFYING) before clip opens."""
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=True, auto_open_clip_on_start=False)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_VERIFYING)

        cam.client_connects()
        self.assertIs(cam.window, Window.WIFI_MOBILE_LINK_OK)
        self.assertFalse(cam.module_link_timer_active)
        self.assertTrue(cam.mobile_link_timer_active)

        # Full 2s window expires without clip -> retries cleanly on MobileLinkOK!
        for _ in range(L03_ATTEMPT_WINDOW):
            cam.mobile_link_timer_tick(clip_opened=False)
        self.assertIs(cam.l03_state, BootState.BOOT_WIFI_AUTOREC_PENDING)
        self.assertIn("autorec_stalled_retry", cam.events)

        cam.auto_open_clip_on_start = True
        cam.mobile_link_timer_tick()
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertTrue(cam.clip_file_open)
        self.assertEqual(cam.events.count("flow_wifi_movie_start_rec"), 2)

    def test_early_client_join_and_quick_disconnect_restarts_module_timer(self):
        """Regression for v3 Fix #1c: MobileLinkOK closes back to ModuleLink while VERIFYING."""
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=True, auto_open_clip_on_start=False)
        cam.client_connects()
        cam.mobile_link_timer_tick(clip_opened=False)
        cam.client_disconnects_to_module_link()
        self.assertIs(cam.window, Window.WIFI_MODULE_LINK)
        self.assertTrue(cam.module_link_timer_active)
        self.assertIn("child_close_restarted_module_timer", cam.events)

        cam.module_link_timer_tick(ap_ready=True, clip_opened=True)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertTrue(cam.clip_file_open)
        self.assertFalse(cam.module_link_timer_active)

    def test_timeout_cleanup_on_mobile_link_ok_prevents_false_rec_flag(self):
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=True, auto_open_clip_on_start=False)
        cam.client_connects()
        for _ in range(L03_MAX_TICKS + 5):
            cam.mobile_link_timer_tick(clip_opened=False)
        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertFalse(cam.clip_file_open)
        self.assertFalse(cam.ui_wifi_rec_state)
        self.assertEqual(cam.wifi_cmd_get_movie_status(), 1)
        self.assertIn("autorec_verify_timeout_cleanup", cam.events)

    def test_permanent_clip_open_failure_cleans_up_false_rec_flag_and_stops_timer(self):
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=True, auto_open_clip_on_start=False)

        for _ in range(L03_MAX_TICKS + 5):
            if not cam.module_link_timer_active:
                break
            cam.module_link_timer_tick(ap_ready=True, clip_opened=False)

        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertFalse(cam.module_link_timer_active)
        self.assertFalse(cam.clip_file_open)
        self.assertFalse(cam.ui_wifi_rec_state)
        self.assertFalse(cam.wifi_rec_flag)
        self.assertEqual(cam.wifi_cmd_get_movie_status(), 1)
        self.assertIn("autorec_verify_timeout_cleanup", cam.events)

    def test_permanent_netmovie_not_ready_times_out_and_stops_timer(self):
        cam = L03CameraModel(car_mode=True, marker_present=True)
        cam.cold_boot_movie_open()
        cam.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=False, auto_open_clip_on_start=False)

        for _ in range(L03_MAX_TICKS + 2):
            if not cam.module_link_timer_active:
                break
            cam.module_link_timer_tick(ap_ready=True, netmovie_ready_now=False)

        self.assertIs(cam.l03_state, BootState.DONE)
        self.assertFalse(cam.module_link_timer_active)
        self.assertFalse(cam.recording)
        self.assertIn("autorec_ready_timeout", cam.events)

    def test_manual_wifi_off_from_module_link_and_mobile_link_cancels_cleanly(self):
        # ModuleLink while verifying
        cam1 = L03CameraModel(car_mode=True, marker_present=True)
        cam1.cold_boot_movie_open()
        cam1.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=True, auto_open_clip_on_start=False)
        cam1.manual_module_link_wifi_off()
        self.assertIs(cam1.l03_state, BootState.DONE)
        self.assertFalse(cam1.module_link_timer_active)
        self.assertIs(cam1.window, Window.MOVIE)
        self.assertTrue(cam1.normal_recording)

        # MobileLinkOK while verifying
        cam2 = L03CameraModel(car_mode=True, marker_present=True)
        cam2.cold_boot_movie_open()
        cam2.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=True, auto_open_clip_on_start=False)
        cam2.client_connects()
        cam2.manual_mobile_link_wifi_off()
        self.assertIs(cam2.l03_state, BootState.DONE)
        self.assertFalse(cam2.mobile_link_timer_active)
        self.assertIn("flow_wifi_movie_stop_rec", cam2.events)
        self.assertIs(cam2.window, Window.MOVIE)
        self.assertTrue(cam2.normal_recording)

    def test_key_wifi_off_path_cancels_pending_and_verifying_l03_while_preserving_on_path(self):
        """Regression for v4 Fix #1: event 0x11060420 (KeyWIFI 0x1bf15c) OFF branch calls l03_cancel_and_stop."""
        # Case A: KeyWIFI OFF while state 2 (PENDING) on MobileLinkOK
        cam1 = L03CameraModel(car_mode=True, marker_present=True)
        cam1.cold_boot_movie_open()
        cam1.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=False, auto_open_clip_on_start=False)
        cam1.client_connects()
        self.assertIs(cam1.l03_state, BootState.BOOT_WIFI_AUTOREC_PENDING)
        cam1.manual_mobile_link_key_wifi()
        self.assertIs(cam1.l03_state, BootState.DONE)
        self.assertIn("key_wifi_off_teardown", cam1.events)
        self.assertIs(cam1.window, Window.MOVIE)
        self.assertTrue(cam1.normal_recording)

        # Case B: KeyWIFI OFF while state 4 (VERIFYING) on MobileLinkOK
        cam2 = L03CameraModel(car_mode=True, marker_present=True)
        cam2.cold_boot_movie_open()
        cam2.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=True, auto_open_clip_on_start=False)
        cam2.client_connects()
        self.assertIs(cam2.l03_state, BootState.BOOT_WIFI_AUTOREC_VERIFYING)
        cam2.manual_mobile_link_key_wifi()
        self.assertIs(cam2.l03_state, BootState.DONE)
        self.assertIn("flow_wifi_movie_stop_rec", cam2.events)
        self.assertIn("key_wifi_off_teardown", cam2.events)
        self.assertIs(cam2.window, Window.MOVIE)

        # Case C: KeyWIFI ON branch stays untouched
        cam3 = L03CameraModel(car_mode=False, marker_present=False)
        cam3.window = Window.WIFI_MOBILE_LINK_OK
        cam3.wifi_ap_active = False
        cam3.manual_mobile_link_key_wifi()
        self.assertTrue(cam3.wifi_ap_active)
        self.assertIn("key_wifi_on_stock", cam3.events)

    def test_last_eligible_start_tick_16_gets_full_2s_window_and_tick_17_or_19_refuses_start(self):
        """Regression for v4 Fix #2: tick 16 gets full 4 verification ticks; tick 17/19 does not start."""
        # Tick 16 (last eligible): starts and gets full 4 ticks (17, 18, 19, 20)
        cam1 = L03CameraModel(car_mode=True, marker_present=True)
        cam1.cold_boot_movie_open()
        cam1.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=False, auto_open_clip_on_start=False)
        cam1.l03_ticks = L03_MAX_START_TICKS  # 18
        cam1.module_link_timer_tick(ap_ready=True, netmovie_ready_now=True)
        self.assertIs(cam1.l03_state, BootState.BOOT_WIFI_AUTOREC_VERIFYING)
        self.assertEqual(cam1.events.count("flow_wifi_movie_start_rec"), 1)
        for _ in range(L03_ATTEMPT_WINDOW - 1):
            cam1.module_link_timer_tick(ap_ready=True, clip_opened=False)
            self.assertIs(cam1.l03_state, BootState.BOOT_WIFI_AUTOREC_VERIFYING)
        # On final verification tick (overall tick 24), 1s rec callback fires right on boundary -> confirmed!
        cam1.module_link_timer_tick(ap_ready=True, clip_opened=True)
        self.assertIs(cam1.l03_state, BootState.DONE)
        self.assertTrue(cam1.clip_file_open)
        self.assertNotIn("flow_wifi_movie_stop_rec", cam1.events)

        # Tick 17 and tick 19: fewer than 4 verification ticks left -> refuses to start truncated attempt
        for start_tick in (L03_MAX_START_TICKS + 1, L03_MAX_TICKS - 1):
            cam2 = L03CameraModel(car_mode=True, marker_present=True)
            cam2.cold_boot_movie_open()
            cam2.wifi_bg_done(wifi_link_ok=True, netmovie_ready_now=False, auto_open_clip_on_start=False)
            cam2.l03_ticks = start_tick
            cam2.module_link_timer_tick(ap_ready=True, netmovie_ready_now=True)
            self.assertIs(cam2.l03_state, BootState.DONE)
            self.assertEqual(cam2.events.count("flow_wifi_movie_start_rec"), 0)
            self.assertFalse(cam2.module_link_timer_active)
            self.assertIn("autorec_insufficient_budget_for_attempt", cam2.events)


    def test_car_mode_0x45_alone_and_quick_capture_0xa4_alone_both_trigger_wifi_rec(self):
        """Regression for v5 bench finding: Car Mode is FL 0x45 (quick_capture 0xa4 may be OFF)."""
        # Real bench config: Car Mode (0x45) ON, Quick Capture (0xa4) OFF
        cam1 = L03CameraModel(car_mode=True, quick_capture=False, marker_present=True)
        cam1.cold_boot_movie_open()
        cam1.wifi_bg_done(wifi_link_ok=True)
        self.assertIs(cam1.l03_state, BootState.DONE)
        self.assertTrue(cam1.recording)
        self.assertTrue(cam1.clip_file_open)

        # Quick Capture (0xa4) ON, Car Mode (0x45) OFF
        cam2 = L03CameraModel(car_mode=False, quick_capture=True, marker_present=True)
        cam2.cold_boot_movie_open()
        cam2.wifi_bg_done(wifi_link_ok=True)
        self.assertIs(cam2.l03_state, BootState.DONE)
        self.assertTrue(cam2.recording)
        self.assertTrue(cam2.clip_file_open)

        # Both OFF -> AP up, stays idle
        cam3 = L03CameraModel(car_mode=False, quick_capture=False, marker_present=True)
        cam3.cold_boot_movie_open()
        cam3.wifi_bg_done(wifi_link_ok=True)
        self.assertIs(cam3.l03_state, BootState.DONE)
        self.assertTrue(cam3.wifi_ap_active)
        self.assertFalse(cam3.recording)


if __name__ == "__main__":
    unittest.main()
