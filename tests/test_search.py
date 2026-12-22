"""These use a tiny fake embedder, so they run fast and need no download."""

import pytest

from wingclause.evaluate import evaluate, load_questions
from wingclause.rules import load_rules
from wingclause.search import KeywordIndex, RuleSearch, VectorIndex, fuse, tokenize


def fake_embed(texts):
    """Three made-up 'meanings': sleeping, money, children."""
    groups = [("hotel", "sleep"), ("cash", "voucher"), ("child", "kid")]
    return [[0.01 + sum(t.lower().count(w) for w in g) for g in groups] for t in texts]


@pytest.fixture(scope="module")
def search():
    return RuleSearch(fake_embed)


def test_tokenize_drops_filler_words_and_plurals():
    assert tokenize("What are the Flights?") == ["flight"]


def test_keyword_search_finds_exact_words(search):
    assert search.search("overnight hotel", mode="keyword")[0].id == "hotel"


def test_keyword_search_returns_nothing_when_no_word_matches(search):
    assert search.search("xylophone", mode="keyword") == []


def test_keyword_search_values_rare_words_more():
    index = KeywordIndex(["flight flight late", "flight voucher", "flight late"])
    assert index.rank("flight voucher")[0] == 1


def test_vector_search_matches_meaning_without_shared_words():
    index = VectorIndex(["hotel room", "cash payment"], fake_embed)
    assert index.rank("somewhere to sleep") == [0, 1]


def test_fuse_prefers_items_both_searches_like():
    assert fuse([[0, 1, 2], [3, 1, 2]])[0] == 1


def test_search_respects_top_and_rejects_unknown_modes(search):
    assert len(search.search("compensation for a delay", top=2)) == 2
    with pytest.raises(ValueError):
        search.search("delay", mode="magic")


def test_every_question_points_to_a_real_rule_and_every_rule_is_tested():
    assert {q["rule"] for q in load_questions()} == {r.id for r in load_rules()}


def test_evaluate_counts_hits_and_misses(search):
    questions = [
        {"question": "overnight hotel", "rule": "hotel"},
        {"question": "overnight hotel", "rule": "baggage"},
    ]
    hit1, hit3, misses = evaluate(search, "keyword", questions)
    assert (hit1, hit3, len(misses)) == (1, 1, 1)
