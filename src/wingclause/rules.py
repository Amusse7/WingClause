"""Loads the rule entries that the agent will search and cite."""

import json
from dataclasses import dataclass
from importlib.resources import files


@dataclass(frozen=True)
class Rule:
    id: str
    section: str
    title: str
    text: str
    url: str


def load_rules() -> list[Rule]:
    raw = files("wingclause").joinpath("data/rules.json").read_text(encoding="utf-8")
    return [Rule(**item) for item in json.loads(raw)]
