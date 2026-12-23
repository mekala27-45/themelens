from __future__ import annotations

from collections import Counter

from .text import content_tokens, cosine, stem, tfidf_vectors

DEFAULT_SEED_THEMES: dict[str, tuple[str, ...]] = {
    "pricing": ("price", "pricing", "cost", "expensive", "cheap", "discount", "billing", "bill", "charge", "refund", "plan", "subscription", "invoice", "fee"),
    "onboarding": ("onboarding", "setup", "signup", "sign", "started", "tutorial", "guide", "welcome", "activation", "install", "first"),
    "performance": ("slow", "fast", "speed", "loading", "load", "lag", "timeout", "performance", "latency", "freeze", "frozen"),
    "support": ("support", "helpdesk", "ticket", "agent", "response", "chat", "email", "call", "resolved", "answer"),
    "reliability": ("crash", "bug", "error", "broken", "down", "outage", "fail", "failed", "sync", "lost", "data"),
    "usability": ("confusing", "easy", "intuitive", "design", "interface", "button", "navigation", "layout", "clunky", "simple", "dashboard"),
}


def _seed_index(seed_themes: dict[str, tuple[str, ...]]) -> dict[str, set[str]]:
    index: dict[str, set[str]] = {}
    for theme, words in seed_themes.items():
        for word in words:
            for token in content_tokens(word) or [stem(word.lower())]:
                index.setdefault(token, set()).add(theme)
    return index


def assign_seed_themes(
    docs: list[list[str]], seed_themes: dict[str, tuple[str, ...]]
) -> list[tuple[str, float, tuple[str, ...]]]:
    """Score each document against seed lexicons.

    A term shared by several themes counts less than a term owned by one
    theme, which keeps broad words from dragging responses around. Ties
    break on theme name so runs stay deterministic.
    """
    index = _seed_index(seed_themes)
    results: list[tuple[str, float, tuple[str, ...]]] = []
    for doc in docs:
        scores: Counter[str] = Counter()
        matched: dict[str, set[str]] = {}
        for token in doc:
            owners = index.get(token)
            if not owners:
                continue
            weight = 1.0 / len(owners)
            for theme in owners:
                scores[theme] += weight
                matched.setdefault(theme, set()).add(token)
        if not scores:
            results.append(("", 0.0, ()))
            continue
        best = min(scores, key=lambda t: (-scores[t], t))
        results.append((best, round(scores[best], 4), tuple(sorted(matched[best]))))
    return results


def cluster_emergent(
    docs: list[list[str]], indexes: list[int], min_cluster: int, threshold: float = 0.18
) -> dict[int, str]:
    """Greedy leader clustering over TF-IDF vectors for unseeded responses.

    Documents join the first centroid they resemble enough; otherwise they
    seed a new cluster. Clusters below the minimum size stay unclassified
    rather than inventing a theme from noise.
    """
    if not indexes:
        return {}
    vectors = tfidf_vectors([docs[i] for i in indexes])
    clusters: list[list[int]] = []
    centroids: list[dict[str, float]] = []
    for position, vector in enumerate(vectors):
        placed = False
        for slot, centroid in enumerate(centroids):
            if cosine(vector, centroid) >= threshold:
                clusters[slot].append(position)
                merged = Counter(centroid)
                for term, value in vector.items():
                    merged[term] += value / len(clusters[slot])
                centroids[slot] = dict(merged)
                placed = True
                break
        if not placed:
            clusters.append([position])
            centroids.append(dict(vector))
    assignment: dict[int, str] = {}
    for members in clusters:
        if len(members) < min_cluster:
            continue
        term_counts: Counter[str] = Counter()
        for member in members:
            term_counts.update(set(docs[indexes[member]]))
        top = [term for term, _ in sorted(term_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
        label = "emergent: " + " ".join(top)
        for member in members:
            assignment[indexes[member]] = label
    return assignment
