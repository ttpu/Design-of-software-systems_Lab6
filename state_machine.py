"""State machine of a Ride (see diagrams/state_ride.png).

Every arrow of the diagram is one entry of ALLOWED.
The start dot is the state NEW, the end dot is the state CLOSED.
"""
from enum import Enum


class State(Enum):
    NEW = "NEW"                        # start dot
    ACTIVE = "ACTIVE"
    RETURN_REFUSED = "RETURN_REFUSED"
    REDIRECTED = "REDIRECTED"
    FINISHED = "FINISHED"
    CLOSED = "CLOSED"                  # end dot


# (state, event): next state, one entry per arrow of the diagram
ALLOWED = {
    (State.NEW, "take_bike"): State.ACTIVE,
    (State.ACTIVE, "return_ok"): State.FINISHED,
    (State.ACTIVE, "return_full"): State.RETURN_REFUSED,
    (State.RETURN_REFUSED, "return_ok"): State.FINISHED,
    (State.RETURN_REFUSED, "return_full"): State.REDIRECTED,
    (State.REDIRECTED, "return_ok"): State.FINISHED,
    (State.REDIRECTED, "return_full"): State.REDIRECTED,
    (State.FINISHED, "receipt_printed"): State.CLOSED,
}


class RideMachine:
    def __init__(self):
        self.state = State.NEW
        self.failed_returns = 0

    def fire(self, event, **facts):
        key = (self.state, event)
        if key not in ALLOWED:
            raise ValueError(f"{event} not allowed in {self.state.name}")

        # guard of the arrow: a method called guard_<event>
        guard = getattr(self, "guard_" + event)
        if not guard(**facts):
            raise ValueError(f"{event} refused in {self.state.name}: guard is false")

        old = self.state
        self.state = ALLOWED[key]
        print(f"  {old.name} --{event}--> {self.state.name}")
        getattr(self, "action_" + event)()  # action of the arrow
        return self.state

    # ---- guards ----
    def guard_take_bike(self, has_active_ride=False, bike_free=True):
        return (not has_active_ride) and bike_free

    def guard_return_ok(self, dock_is_free=False):
        return dock_is_free

    def guard_return_full(self, dock_is_free=True):
        return not dock_is_free

    def guard_receipt_printed(self):
        return True

    # ---- actions ----
    def action_take_bike(self):
        print("    action: start clock")

    def action_return_ok(self):
        print("    action: dock bike, charge fee")

    def action_return_full(self):
        self.failed_returns += 1
        print(f"    action: add_failed_return() -> {self.failed_returns}")
        if self.failed_returns >= 2:
            print("    action: offer redirect")

    def action_receipt_printed(self):
        print("    action: print receipt")


def main():
    print("Happy path (two refused returns, then success):")
    ride = RideMachine()
    ride.fire("take_bike", has_active_ride=False, bike_free=True)
    ride.fire("return_full", dock_is_free=False)
    ride.fire("return_full", dock_is_free=False)
    ride.fire("return_ok", dock_is_free=True)
    ride.fire("receipt_printed")

    print()
    print("Forbidden event (return_ok before the bike was taken):")
    ride = RideMachine()
    try:
        ride.fire("return_ok", dock_is_free=True)
    except ValueError as error:
        print("  ValueError:", error)

    print()
    print("Guard is false (rider already has an active ride):")
    ride = RideMachine()
    try:
        ride.fire("take_bike", has_active_ride=True, bike_free=True)
    except ValueError as error:
        print("  ValueError:", error)


if __name__ == "__main__":
    main()
