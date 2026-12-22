"""Measures search quality: python -m wingclause.evaluate

Hit@3 means the right rule was in the top 3 results.
"""

import json
from importlib.resources import files

from wingclause.search import RuleSearch, local_embedder


def load_questions() -> list[dict]:
    raw = files("wingclause").joinpath("data/questions.json").read_text(encoding="utf-8")
    return json.loads(raw)


def evaluate(search: RuleSearch, mode: str, questions: list[dict]) -> tuple[int, int, list[str]]:
    hit1 = hit3 = 0
    misses = []
    for q in questions:
        found = [rule.id for rule in search.search(q["question"], top=3, mode=mode)]
        hit1 += found[:1] == [q["rule"]]
        if q["rule"] in found:
            hit3 += 1
        else:
            misses.append(f'{q["question"]}\n    wanted {q["rule"]}, got {", ".join(found)}')
    return hit1, hit3, misses


def main() -> None:
    questions = load_questions()
    search = RuleSearch(local_embedder())
    print(f"{len(questions)} questions\n\nmode      hit@1  hit@3")
    for mode in ("keyword", "vector", "hybrid"):
        hit1, hit3, misses = evaluate(search, mode, questions)
        print(f"{mode:<9} {hit1:>5}  {hit3:>5}")
    if misses:
        print("\nHybrid misses:")
        print("\n".join(f"  - {m}" for m in misses))


if __name__ == "__main__":
    main()
