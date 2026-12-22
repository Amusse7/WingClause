"""Compensation owed under the Air Passenger Protection Regulations (APPR).

Later, the AI agent calls `calculate_compensation` as a tool. The model decides
WHEN to call it, but the dollar amount always comes from this code.
"""

from dataclasses import dataclass
from typing import Literal

Event = Literal["delay", "cancellation", "denied_boarding"]
Airline = Literal["large", "small"]
Cause = Literal["within_control", "safety", "outside_control"]

# Each row is (hours late at the destination, minimum amount in CAD), highest first.
DELAY_AMOUNTS = {
    "large": [(9, 1000), (6, 700), (3, 400)],
    "small": [(9, 500), (6, 250), (3, 125)],
}
REFUNDED_AMOUNTS = {"large": 400, "small": 125}
DENIED_BOARDING_AMOUNTS = [(9, 2400), (6, 1800), (0, 900)]
MAX_NOTICE_DAYS = 14


@dataclass(frozen=True)
class Decision:
    amount_cad: int
    section: str
    reason: str

    @property
    def eligible(self) -> bool:
        return self.amount_cad > 0


def _amount_for(hours: float, table: list[tuple[int, int]]) -> int:
    return next((amount for minimum, amount in table if hours >= minimum), 0)


def calculate_compensation(
    event: Event,
    airline: Airline,
    cause: Cause,
    hours_late: float,
    notice_days: float = 0,
    refunded: bool = False,
) -> Decision:
    """Return the minimum compensation for one passenger.

    hours_late:  how late the passenger reached their final destination.
    notice_days: how many days before departure they were told (0 = same day).
    refunded:    True if they took a refund instead of a new flight. For delays and
                 cancellations this pays a flat amount, so hours_late is ignored.
    """
    if event not in ("delay", "cancellation", "denied_boarding"):
        raise ValueError(f"unknown event: {event}")
    if airline not in ("large", "small"):
        raise ValueError(f"unknown airline size: {airline}")
    if cause not in ("within_control", "safety", "outside_control"):
        raise ValueError(f"unknown cause: {cause}")
    if not hours_late >= 0 or not notice_days >= 0:  # also rejects NaN
        raise ValueError("hours_late and notice_days must be zero or more")

    if cause == "outside_control":
        return Decision(0, "s. 10", "The cause was outside the airline's control.")
    if cause == "safety":
        return Decision(0, "s. 11", "The disruption was required for safety.")

    if event == "denied_boarding":
        amount = _amount_for(hours_late, DENIED_BOARDING_AMOUNTS)
        return Decision(amount, "s. 20(1)", f"Denied boarding, {hours_late:g} hours late.")

    if notice_days > MAX_NOTICE_DAYS:
        return Decision(0, "s. 12", "The passenger was told more than 14 days before departure.")
    if refunded:
        return Decision(REFUNDED_AMOUNTS[airline], "s. 19(2)", "The passenger chose a refund.")

    amount = _amount_for(hours_late, DELAY_AMOUNTS[airline])
    if amount == 0:
        return Decision(0, "s. 19(1)", "The passenger arrived less than 3 hours late.")
    return Decision(amount, "s. 19(1)", f"Arrived {hours_late:g} hours late on a {airline} airline.")
