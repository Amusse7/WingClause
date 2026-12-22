"""Finds the rules that best match a question.

Two searches run side by side:
  * keyword (BM25): good at exact words such as "hotel" or "voucher"
  * vector:         good at meaning, so "bumped" can match "denied boarding"

Their rankings are merged with Reciprocal Rank Fusion (RRF), the same method
Azure AI Search uses for hybrid queries.
"""

import math
import re
from collections import Counter
from collections.abc import Callable, Sequence

from wingclause.rules import Rule, load_rules

Vector = Sequence[float]
Embedder = Callable[[list[str]], list[Vector]]

MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
_FILLER = (
    "a an and are as at be been but by can did do does for from had has have how i if in is it "
    "its me my of on or our so that the their them then they this to was we were what when where "
    "which who why will with would you your"
)
STOPWORDS = set(_FILLER.split())


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    # Dropping a final "s" lets "flights" match "flight".
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOPWORDS]


class KeywordIndex:
    """BM25: rewards rare words, and stops long entries from winning by length."""

    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(t)) for t in texts]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.average = sum(self.lengths) / len(self.lengths)
        seen_in = Counter(word for d in self.docs for word in d)
        n = len(texts)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in seen_in.items()}

    def rank(self, query: str) -> list[int]:
        scores = []
        for i, doc in enumerate(self.docs):
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.average)
            score = sum(
                self.idf[w] * doc[w] * (self.k1 + 1) / (doc[w] + norm)
                for w in tokenize(query)
                if w in doc
            )
            scores.append(score)
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        return [i for i in order if scores[i] > 0]


class VectorIndex:
    """Ranks by cosine similarity: how closely two vectors point the same way."""

    def __init__(self, texts: list[str], embed: Embedder):
        self.embed = embed
        self.vectors = [_unit(v) for v in embed(texts)]

    def rank(self, query: str) -> list[int]:
        q = _unit(self.embed([QUERY_PREFIX + query])[0])
        scores = [sum(a * b for a, b in zip(q, v, strict=True)) for v in self.vectors]
        return sorted(range(len(scores)), key=lambda i: -scores[i])


def _unit(vector: Vector) -> list[float]:
    length = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / length for x in vector]


def fuse(rankings: list[list[int]], k: int = 60) -> list[int]:
    """RRF: each list gives an item 1 / (k + position). Highest total wins."""
    scores: Counter[int] = Counter()
    for ranking in rankings:
        for position, item in enumerate(ranking, start=1):
            scores[item] += 1 / (k + position)
    return sorted(scores, key=lambda i: -scores[i])


def local_embedder() -> Embedder:
    """A small open-source model on your CPU. Downloads once, then works offline."""
    from fastembed import TextEmbedding

    model = TextEmbedding(MODEL_NAME)
    return lambda texts: [v.tolist() for v in model.embed(texts)]


class RuleSearch:
    def __init__(self, embed: Embedder, rules: list[Rule] | None = None):
        self.rules = rules or load_rules()
        texts = [f"{r.title}. {r.text}" for r in self.rules]
        self.keyword = KeywordIndex(texts)
        self.vector = VectorIndex(texts, embed)

    def search(self, query: str, top: int = 3, mode: str = "hybrid") -> list[Rule]:
        if mode == "keyword":
            order = self.keyword.rank(query)
        elif mode == "vector":
            order = self.vector.rank(query)
        elif mode == "hybrid":
            order = fuse([self.keyword.rank(query), self.vector.rank(query)])
        else:
            raise ValueError(f"unknown mode: {mode}")
        return [self.rules[i] for i in order[:top]]
