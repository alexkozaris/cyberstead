"""Tests for services/recommendations.py (Neighbourhood Watch). Requirements 14, 20.2."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.extensions import db
from app.models import User, Website
from app.services.recommendations import (
    CATEGORY_BONUS,
    RECENT_EXPLANATION,
    TAG_WEIGHT,
    recommend,
    score_candidates,
)

NOW = datetime(2024, 1, 1, tzinfo=timezone.utc)


def site(id, tags=(), category=None, days_ago=0, published=True):
    return SimpleNamespace(
        id=id, tags=list(tags), category=category,
        published_at=NOW - timedelta(days=days_ago) if published else None,
        is_published=published,
    )


def ids(recs):
    return [r.website.id for r in recs]


# ---- pure scoring ----

def test_more_shared_tags_rank_higher():
    cands = [site(1, ["a"]), site(2, ["a", "b"]), site(3, ["x"])]
    recs = score_candidates(99, ["a", "b"], None, cands)
    assert ids(recs)[:2] == [2, 1]
    assert recs[0].score == 2 * TAG_WEIGHT
    assert recs[1].score == TAG_WEIGHT


def test_tags_are_normalised_before_comparison():
    recs = score_candidates(99, ["  Classic   Cars "], None, [site(1, ["classic cars", "CLASSIC CARS"])])
    assert recs[0].shared_tags == ("classic cars",)
    assert recs[0].score == TAG_WEIGHT


def test_neighbourhood_bonus_is_smaller_than_a_shared_tag():
    cands = [site(1, [], "MoshPit"), site(2, ["a"], "QuarterMile")]
    recs = score_candidates(99, ["a"], "MoshPit", cands)
    assert ids(recs)[:2] == [2, 1]
    assert recs[1].score == CATEGORY_BONUS
    assert recs[1].same_category is True
    assert CATEGORY_BONUS < TAG_WEIGHT


def test_category_bonus_adds_to_tag_score():
    recs = score_candidates(99, ["a"], "MoshPit", [site(1, ["a"], "MoshPit")])
    assert recs[0].score == TAG_WEIGHT + CATEGORY_BONUS


def test_own_and_unpublished_sites_excluded():
    cands = [site(1, ["a"]), site(2, ["a"], published=False), site(3, ["a"])]
    recs = score_candidates(1, ["a"], None, cands)
    assert ids(recs) == [3]


def test_equal_scores_ordered_by_id_regardless_of_input_order():
    cands = [site(5, ["a"]), site(2, ["a"]), site(9, ["a"])]
    assert ids(score_candidates(99, ["a"], None, cands)) == [2, 5, 9]
    assert ids(score_candidates(99, ["a"], None, list(reversed(cands)))) == [2, 5, 9]


def test_explanations():
    cands = [site(1, ["b", "a"], "MoshPit"), site(2, [], "MoshPit"), site(3, ["z"], "Other")]
    recs = {r.website.id: r for r in score_candidates(99, ["a", "b"], "MoshPit", cands)}
    assert recs[1].explanation == "You both like: a, b"
    assert recs[2].explanation == "Also in MoshPit"
    assert recs[3].explanation == RECENT_EXPLANATION
    assert recs[3].score == 0


def test_limit_applies_and_non_positive_limit_is_empty():
    cands = [site(i, ["a"]) for i in range(1, 10)]
    assert len(score_candidates(99, ["a"], None, cands, limit=3)) == 3
    assert score_candidates(99, ["a"], None, cands, limit=0) == []


def test_no_metadata_falls_back_to_most_recent():
    cands = [site(1, days_ago=5), site(2, days_ago=1), site(3, days_ago=3)]
    recs = score_candidates(99, [], None, cands)
    assert ids(recs) == [2, 3, 1]
    assert all(r.score == 0 and r.explanation == RECENT_EXPLANATION for r in recs)


def test_anonymous_gets_recent_sites_including_all_published():
    cands = [site(1, ["a"], days_ago=2), site(2, ["a"], days_ago=1), site(3, published=False)]
    assert ids(score_candidates(None, [], None, cands)) == [2, 1]


def test_scored_results_padded_with_recent_without_duplicates():
    cands = [site(1, ["a"], days_ago=9), site(2, days_ago=1), site(3, days_ago=2)]
    recs = score_candidates(99, ["a"], None, cands, limit=3)
    assert ids(recs) == [1, 2, 3]
    assert [r.score for r in recs] == [TAG_WEIGHT, 0, 0]


def test_recent_fallback_ties_break_by_id():
    cands = [site(4, days_ago=1), site(2, days_ago=1)]
    assert ids(score_candidates(None, [], None, cands)) == [2, 4]


# ---- DB-backed ----

def make_site(n, tags=(), category=None, published=True, days_ago=0):
    user = User(username=f"user{n}", password_hash="x")
    db.session.add(user)
    db.session.flush()
    w = Website(
        owner_id=user.id, site_number=1000 + n, title=f"Site {n}",
        tags=list(tags), category=category or f"none-{n}", is_published=published,
        published_at=NOW - timedelta(days=days_ago) if published else None,
    )
    db.session.add(w)
    db.session.commit()
    return w


def test_recommend_ranks_and_excludes_own_and_unpublished(app):
    me = make_site(1, ["cars", "turbo"], "QuarterMile")
    best = make_site(2, ["cars", "turbo"], "QuarterMile")
    some = make_site(3, ["cars"], "ObscurityDept")
    make_site(4, ["cars", "turbo"], "QuarterMile", published=False)
    recs = recommend(me)
    assert ids(recs)[:2] == [best.id, some.id]
    assert me.id not in ids(recs)
    assert all(r.website.is_published for r in recs)
    assert recs[0].explanation == "You both like: cars, turbo"


def test_recommend_respects_limit(app):
    me = make_site(1, ["a"])
    for n in range(2, 8):
        make_site(n, ["a"])
    assert len(recommend(me, limit=2)) == 2


def test_recommend_user_without_metadata_gets_recent(app):
    me = make_site(1)
    old = make_site(2, ["a"], days_ago=10)
    new = make_site(3, ["b"], days_ago=1)
    assert ids(recommend(me)) == [new.id, old.id]


def test_recommend_anonymous(app):
    a = make_site(1, ["a"], days_ago=3)
    b = make_site(2, ["b"], days_ago=1)
    make_site(3, ["c"], published=False)
    assert ids(recommend(None)) == [b.id, a.id]
