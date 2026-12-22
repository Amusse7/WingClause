from wingclause.compensation import (
    DELAY_AMOUNTS,
    DENIED_BOARDING_AMOUNTS,
    REFUNDED_AMOUNTS,
)
from wingclause.rules import load_rules

RULES = {rule.id: rule for rule in load_rules()}


def test_every_rule_is_complete_and_unique():
    assert len(RULES) == len(load_rules())
    for rule in RULES.values():
        assert rule.section.startswith("s. ")
        assert rule.title and len(rule.text) > 60
        assert rule.url.startswith("https://otc-cta.gc.ca/")


def test_amounts_in_the_text_match_the_calculator():
    """The agent quotes the text and calls the calculator, so they must agree."""
    delay = RULES["delay-compensation"].text
    for table in DELAY_AMOUNTS.values():
        assert all(f"${amount:,}" in delay for _, amount in table)
    bumped = RULES["bumped-compensation"].text
    assert all(f"${amount:,}" in bumped for _, amount in DENIED_BOARDING_AMOUNTS)
    refund = RULES["refund-compensation"].text
    assert all(f"${amount}" in refund for amount in REFUNDED_AMOUNTS.values())
