"""Neighbourhood Watch: deterministic Homestead recommendations.

No AI, no embeddings. score = TAG_WEIGHT * |shared tags| + CATEGORY_BONUS if
the Neighbourhood matches. Results sort by (-score, id). If there are too few
scored results (or the requester has no metadata), the list is padded with the
most recently published Homesteads.

`score_candidates` is pure (works on any objects with id, tags, category,
published_at). `recommend` is the thin DB-loading wrapper.
"""
from dataclasses import dataclass, field

from ..models import Website

TAG_WEIGHT = 3
CATEGORY_BONUS = 1
DEFAULT_LIMIT = 6
RECENT_EXPLANATION = "Recently opened"


@dataclass(frozen=True)
class Recommendation:
    website: object
    score: int
    shared_tags: tuple = field(default_factory=tuple)
    same_category: bool = False
    explanation: str = RECENT_EXPLANATION


def normalise_tags(tags):
    """Lower-case, strip and deduplicate tags, ignoring non-string or empty values."""
    seen = set()
    for tag in tags or []:
        if isinstance(tag, str):
            cleaned = " ".join(tag.lower().split())
            if cleaned:
                seen.add(cleaned)
    return seen


def explain(shared_tags, same_category, category=None):
    if shared_tags:
        return "You both like: " + ", ".join(shared_tags)
    if same_category:
        return f"Also in {category}" if category else "Same Neighbourhood"
    return RECENT_EXPLANATION


def score_candidates(own_id, own_tags, own_category, candidates, limit=DEFAULT_LIMIT):
    """Rank candidates for a requester. Pure function, no DB access.

    ``own_id`` is None for anonymous requesters. Candidates that are the
    requester's own site or are unpublished are skipped.
    """
    if limit <= 0:
        return []

    my_tags = normalise_tags(own_tags)
    usable = [
        c for c in candidates
        if c.id != own_id and getattr(c, "is_published", True)
    ]

    scored = []
    if my_tags or own_category:
        for c in usable:
            shared = tuple(sorted(my_tags & normalise_tags(c.tags)))
            same_category = bool(own_category) and c.category == own_category
            score = TAG_WEIGHT * len(shared) + (CATEGORY_BONUS if same_category else 0)
            if score > 0:
                scored.append(Recommendation(
                    website=c,
                    score=score,
                    shared_tags=shared,
                    same_category=same_category,
                    explanation=explain(shared, same_category, c.category),
                ))
        scored.sort(key=lambda r: (-r.score, r.website.id))
        scored = scored[:limit]

    if len(scored) < limit:
        chosen = {r.website.id for r in scored}
        recent = [c for c in usable if c.id not in chosen]
        # Newest first; unknown dates last; id breaks ties consistently.
        recent.sort(key=lambda c: (
            c.published_at is None,
            -c.published_at.timestamp() if c.published_at else 0,
            c.id,
        ))
        for c in recent[: limit - len(scored)]:
            scored.append(Recommendation(website=c, score=0))

    return scored


def recommend(website=None, limit=DEFAULT_LIMIT):
    """Return Recommendations for ``website`` (None for anonymous visitors)."""
    candidates = Website.query.filter(Website.is_published.is_(True)).all()
    if website is None:
        return score_candidates(None, [], None, candidates, limit)
    return score_candidates(website.id, website.tags, website.category, candidates, limit)
