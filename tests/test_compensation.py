import pytest

from wingclause.compensation import calculate_compensation


@pytest.mark.parametrize(
    ("airline", "hours", "expected"),
    [
        ("large", 2.99, 0), ("large", 3, 400), ("large", 5.99, 400),
        ("large", 6, 700), ("large", 8.99, 700), ("large", 9, 1000),
        ("small", 2.99, 0), ("small", 3, 125), ("small", 6, 250), ("small", 9, 500),
    ],
)  # fmt: skip
@pytest.mark.parametrize("event", ["delay", "cancellation"])
def test_amount_changes_exactly_at_each_threshold(event, airline, hours, expected):
    decision = calculate_compensation(event, airline, "within_control", hours)
    assert decision.amount_cad == expected
    assert decision.eligible == (expected > 0)


@pytest.mark.parametrize(("hours", "expected"), [(0, 900), (5.99, 900), (6, 1800), (9, 2400)])
@pytest.mark.parametrize("airline", ["large", "small"])
def test_denied_boarding_is_the_same_for_every_airline(airline, hours, expected):
    decision = calculate_compensation("denied_boarding", airline, "within_control", hours)
    assert decision.amount_cad == expected


@pytest.mark.parametrize("event", ["delay", "cancellation", "denied_boarding"])
@pytest.mark.parametrize(("cause", "section"), [("safety", "s. 11"), ("outside_control", "s. 10")])
def test_nothing_is_owed_for_safety_or_outside_causes(event, cause, section):
    decision = calculate_compensation(event, "large", cause, 12)
    assert (decision.amount_cad, decision.section) == (0, section)


def test_fourteen_days_notice_still_qualifies_but_more_does_not():
    assert calculate_compensation("delay", "large", "within_control", 9, 14).amount_cad == 1000
    assert calculate_compensation("delay", "large", "within_control", 9, 14.5).amount_cad == 0


@pytest.mark.parametrize(("airline", "expected"), [("large", 400), ("small", 125)])
def test_taking_a_refund_pays_a_flat_amount(airline, expected):
    decision = calculate_compensation("cancellation", airline, "within_control", 20, refunded=True)
    assert (decision.amount_cad, decision.section) == (expected, "s. 19(2)")


@pytest.mark.parametrize("hours", [-1, float("nan")])
def test_bad_hours_are_rejected(hours):
    with pytest.raises(ValueError):
        calculate_compensation("delay", "large", "within_control", hours)


@pytest.mark.parametrize(
    "args", [("strike", "large", "safety"), ("delay", "huge", "safety"), ("delay", "large", "luck")]
)
def test_unknown_values_are_rejected(args):
    with pytest.raises(ValueError):
        calculate_compensation(*args, 5)
