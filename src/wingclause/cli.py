"""Try the calculator from a terminal: wingclause --hours 7 --airline large"""

import argparse

from wingclause.compensation import calculate_compensation


def main() -> None:
    p = argparse.ArgumentParser(description="Minimum APPR compensation for one passenger")
    p.add_argument("--event", default="delay", choices=["delay", "cancellation", "denied_boarding"])
    p.add_argument("--airline", default="large", choices=["large", "small"])
    p.add_argument(
        "--cause", default="within_control", choices=["within_control", "safety", "outside_control"]
    )
    p.add_argument("--hours", type=float, required=True, help="hours late at the destination")
    p.add_argument("--notice-days", type=float, default=0)
    p.add_argument("--refunded", action="store_true")
    a = p.parse_args()
    try:
        d = calculate_compensation(
            a.event, a.airline, a.cause, a.hours, a.notice_days, a.refunded
        )
    except ValueError as error:
        p.error(str(error))
    print(f"${d.amount_cad:,} CAD  (APPR {d.section})\n{d.reason}")


if __name__ == "__main__":
    main()
