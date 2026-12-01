"""Offline checks for dispatcher policy. The events are simulated."""
import unittest

from station_trial_model import State, Trial


class StationTrialTests(unittest.TestCase):
    def setUp(self):
        self.trial = Trial()

    def begin(self, now=0):
        self.assertTrue(self.trial.begin(now, 10, idle=True, marker_present=True))
        return self.trial.generation

    def test_missing_marker_and_unavailable_card(self):
        for marker in (False, None):
            with self.subTest(marker=marker):
                self.assertFalse(self.trial.begin(0, 10, idle=True, marker_present=marker))
                self.assertIs(self.trial.state, State.AP)

    def test_recording_prevents_join(self):
        self.assertFalse(self.trial.begin(0, 10, idle=False, marker_present=True))
        self.assertIs(self.trial.state, State.AP)

    def test_authentication_failure_requests_ap_restore(self):
        self.trial.station_event(self.begin(), "failed", 1)
        self.assertIs(self.trial.state, State.RESTORING_AP)

    def test_missing_lease_times_out_after_association(self):
        generation = self.begin()
        self.trial.station_event(generation, "associated", 3)
        self.assertIs(self.trial.state, State.DHCP)
        self.trial.timer_event(generation, 9)
        self.assertIs(self.trial.state, State.DHCP)
        self.trial.timer_event(generation, 10)
        self.assertIs(self.trial.state, State.RESTORING_AP)

    def test_confirmed_lease_can_arrive_without_association_event(self):
        generation = self.begin()
        self.trial.station_event(generation, "lease_acquired", 4)
        self.trial.timer_event(generation, 10)
        self.assertIs(self.trial.state, State.STATION)

    def test_lease_at_deadline_cannot_confirm_join(self):
        self.trial.station_event(self.begin(), "lease_acquired", 10)
        self.assertIs(self.trial.state, State.RESTORING_AP)

    def test_manual_return_before_or_after_lease(self):
        for joined in (False, True):
            with self.subTest(joined=joined):
                generation = self.begin()
                if joined:
                    self.trial.station_event(generation, "lease_acquired", 2)
                self.trial.restore()
                self.trial.station_event(generation, "lease_acquired", 3)
                self.assertIs(self.trial.state, State.RESTORING_AP)
                self.trial.ap_result(self.trial.generation, ready=True)
                self.assertIs(self.trial.state, State.AP)

    def test_stale_timer_and_lease_do_not_affect_next_attempt(self):
        previous = self.begin()
        self.trial.restore()
        self.trial.ap_result(self.trial.generation, ready=True)
        current = self.begin(now=5)
        self.trial.timer_event(previous, 10)
        self.trial.station_event(previous, "lease_acquired", 11)
        self.assertIs(self.trial.state, State.ASSOCIATING)
        self.trial.timer_event(current, 15)
        self.assertIs(self.trial.state, State.RESTORING_AP)

    def test_failed_ap_restore_requires_fresh_confirmation(self):
        self.begin()
        self.trial.restore()
        failed = self.trial.generation
        self.trial.ap_result(failed, ready=False)
        self.assertIs(self.trial.state, State.AP_UNAVAILABLE)
        self.trial.restore()
        self.trial.ap_result(failed, ready=True)
        self.assertIs(self.trial.state, State.RESTORING_AP)
        self.trial.ap_result(self.trial.generation, ready=True)
        self.assertIs(self.trial.state, State.AP)


if __name__ == "__main__":
    unittest.main()
