"""Database constraint enforcement for the core models."""
import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    FRIENDSHIP_PENDING,
    Friendship,
    SiteNumberExhaustedError,
    User,
    Website,
    generate_site_number,
)


def make_site(name, site_number):
    user = User(username=name, password_hash="x")
    site = Website(owner=user, site_number=site_number, category="QuarterMile")
    db.session.add_all([user, site])
    db.session.commit()
    return site


def make_friendship(requester, addressee):
    low, high = sorted([requester.id, addressee.id])
    return Friendship(
        requester_id=requester.id,
        addressee_id=addressee.id,
        low_id=low,
        high_id=high,
        status=FRIENDSHIP_PENDING,
    )


@pytest.fixture
def sites(app):
    return make_site("alice", 1111), make_site("bob", 2222)


def assert_rejected(obj):
    db.session.add(obj)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_duplicate_friendship_rejected(sites):
    a, b = sites
    db.session.add(make_friendship(a, b))
    db.session.commit()
    assert_rejected(make_friendship(a, b))


def test_reverse_duplicate_friendship_rejected(sites):
    a, b = sites
    db.session.add(make_friendship(a, b))
    db.session.commit()
    assert_rejected(make_friendship(b, a))


def test_self_friendship_rejected(sites):
    a, _ = sites
    assert_rejected(make_friendship(a, a))


def test_one_homestead_per_user(app):
    site = make_site("carol", 3333)
    assert_rejected(Website(owner_id=site.owner_id, site_number=4444, category="QuarterMile"))


def test_unique_site_number(sites):
    user = User(username="dave", password_hash="x")
    db.session.add(user)
    db.session.commit()
    assert_rejected(Website(owner_id=user.id, site_number=1111))


def test_site_number_out_of_range_rejected(app):
    user = User(username="erin", password_hash="x")
    db.session.add(user)
    db.session.commit()
    assert_rejected(Website(owner_id=user.id, site_number=999, category="QuarterMile"))


def test_generate_site_number_avoids_taken_numbers(app):
    make_site("frank", 1000)
    # First draw collides (1000), second is free.
    draws = iter([0, 5])
    assert generate_site_number(randbelow=lambda n: next(draws)) == 1005


def test_generate_site_number_exhaustion(app):
    make_site("gina", 1000)
    make_site("hank", 1001)
    with pytest.raises(SiteNumberExhaustedError):
        generate_site_number(low=1000, high=1001, randbelow=lambda n: 0)
