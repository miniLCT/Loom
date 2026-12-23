from collections import Counter
import math
import re
from typing import Iterable


STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "over", "after",
    "about", "more", "what", "will", "have", "your", "their", "been", "they", "are",
    "was", "were", "has", "had", "not", "but", "can", "all", "new", "via", "how",
    "why", "who", "when", "where", "using", "based", "toward", "towards", "paper",
}


def tokenize_multilingual(text: str) -> list[str]:
    """Tokenize mixed English + Chinese text into informative word/bigram tokens."""
    if not text:
        return []
    lower = text.lower()
    tokens: list[str] = []

    # English alphanumeric terms (len >= 3)
    for w in re.findall(r"[a-z0-9][a-z0-9_-]{2,}", lower):
        if w not in STOPWORDS:
            tokens.append(w)

    # Chinese contiguous runs -> character bigrams (great for semantic overlap without jieba bloat)
    for chunk in re.findall(r"[\u4e00-\u9fff]{2,}", lower):
        if len(chunk) == 2:
            tokens.append(chunk)
        else:
            for i in range(len(chunk) - 1):
                tokens.append(chunk[i : i + 2])

    return tokens


def build_idf(docs_tokens: list[list[str]]) -> dict[str, float]:
    n = max(1, len(docs_tokens))
    df: Counter[str] = Counter()
    for toks in docs_tokens:
        for t in set(toks):
            df[t] += 1
    return {t: math.log((n + 1) / (cnt + 1)) + 1.0 for t, cnt in df.items()}


def to_tfidf_vector(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    if not tokens:
        return {}
    tf = Counter(tokens)
    total = len(tokens)
    return {t: (cnt / total) * idf.get(t, 1.5) for t, cnt in tf.items()}


def cosine_similarity(v1: dict[str, float], v2: dict[str, float]) -> float:
    if not v1 or not v2:
        return 0.0
    if len(v1) > len(v2):
        v1, v2 = v2, v1
    dot = sum(val * v2.get(k, 0.0) for k, val in v1.items())
    if dot <= 0.0:
        return 0.0
    n1 = math.sqrt(sum(v * v for v in v1.values()))
    n2 = math.sqrt(sum(v * v for v in v2.values()))
    if n1 == 0.0 or n2 == 0.0:
        return 0.0
    return dot / (n1 * n2)


def rank_semantic_matches(
    query_text: str,
    corpus: Iterable[tuple[str, str]],
    *,
    min_score: float = 0.06,
    limit: int = 10,
) -> list[tuple[str, float]]:
    """Rank (doc_id, doc_text) pairs by multilingual TF-IDF cosine similarity to query_text."""
    items = list(corpus)
    if not items or not query_text.strip():
        return []

    q_tokens = tokenize_multilingual(query_text)
    if not q_tokens:
        return []

    doc_tokens = [tokenize_multilingual(txt) for _, txt in items]
    idf = build_idf(doc_tokens + [q_tokens])
    q_vec = to_tfidf_vector(q_tokens, idf)

    scored: list[tuple[str, float]] = []
    q_lower = query_text.strip().lower()
    for (doc_id, doc_text), toks in zip(items, doc_tokens):
        sim = cosine_similarity(q_vec, to_tfidf_vector(toks, idf))
        # Direct substring boost for exact ticker/model/phrase recall
        if q_lower in doc_text.lower():
            sim = min(0.99, sim + 0.35)
        if sim >= min_score:
            scored.append((doc_id, round(sim, 3)))

    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:limit]
