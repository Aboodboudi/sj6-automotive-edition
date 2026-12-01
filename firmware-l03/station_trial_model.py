"""Host-only model of a temporary SJ6 station session. No firmware or network I/O."""

from enum import Enum, auto


class State(Enum):
    AP = auto()
    ASSOCIATING = auto()
    DHCP = auto()
    STATION = auto()
    RESTORING_AP = auto()
    AP_UNAVAILABLE = auto()


class Trial:
    def __init__(self):
        self.state = State.AP
        self.generation = 0
        self.deadline = None

    def begin(self, now, timeout, *, idle, marker_present=False):
        if (self.state is not State.AP or not idle
                or marker_present is not True or timeout <= 0):
            return False
        self.generation += 1
        self.deadline = now + timeout
        self.state = State.ASSOCIATING
        return True

    def check_timeout(self, now):
        if self.deadline is not None and now >= self.deadline:
            self.restore()

    def timer_event(self, generation, now):
        if generation == self.generation:
            self.check_timeout(now)

    def station_event(self, generation, event, now):
        if generation != self.generation:
            return
        self.check_timeout(now)
        if generation != self.generation:
            return
        if event == "associated" and self.state is State.ASSOCIATING:
            self.state = State.DHCP
        elif event == "lease_acquired" and self.state in (State.ASSOCIATING, State.DHCP):
            self.deadline = None
            self.state = State.STATION
        elif event == "failed" and self.state in (State.ASSOCIATING, State.DHCP, State.STATION):
            self.restore()

    def restore(self):
        if self.state not in (State.AP, State.RESTORING_AP):
            self.generation += 1
            self.deadline = None
            self.state = State.RESTORING_AP

    def ap_result(self, generation, ready):
        if generation == self.generation and self.state is State.RESTORING_AP:
            self.state = State.AP if ready else State.AP_UNAVAILABLE
