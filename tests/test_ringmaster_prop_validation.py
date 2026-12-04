"""Property 8: Validation never admits an unsent or unaccepted member.

**Validates: Requirements 5.3, 5.4, 5.8, 5.9, 13.2.8**
"""
from hypothesis import given, strategies as st
from app.models import Webring, WebringMembership
from app.services import ringmaster, webrings
from rings_helpers import DB_BACKED, PURE, make_site, reset_db

json_values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False) | st.text(max_size=20),
    lambda children: st.lists(children, max_size=4)
    | st.dictionaries(st.text(max_size=8), children, max_size=4),
    max_leaves=20,
)
sent_sets = st.sets(st.integers(min_value=1000, max_value=1012), max_size=10)
site_values = st.one_of(st.integers(min_value=990, max_value=1020), st.booleans(), st.text(max_size=4), st.none())
members = st.lists(
    st.fixed_dictionaries(
        {"site": site_values, "reason": st.text(max_size=40) | st.just("A fine shared reason")},
        optional={"status": st.just("accepted"), "friend": st.booleans()},
    ) | json_values,
    max_size=14,
)
proposals = st.lists(
    st.fixed_dictionaries(
        {"name": st.text(max_size=70) | st.just("Valid Ring Name"),
         "description": st.text(max_size=320) | st.just("A valid description of a ring."),
         "members": members},
        optional={"category": st.just("MoshPit"), "neighbourhood": st.just("QuarterMile")},
    ) | json_values,
    max_size=8,
)


def check(result, sent):
    found, rejections = result
    assert len(found) <= ringmaster.MAX_WEBRINGS
    names = set()
    for proposal in found:
        numbers = [n for n, _ in proposal["members"]]
        assert len(numbers) == len(set(numbers))
        assert ringmaster.MIN_MEMBERS <= len(numbers) <= ringmaster.MAX_MEMBERS
        assert all(n in sent and type(n) is int for n in numbers)
        assert webrings.clean_text(proposal["name"], 3, 60)[0] == proposal["name"]
        for _, reason in proposal["members"]:
            assert webrings.clean_text(reason, 5, 200)[0] == reason
        key = webrings.normalise_name(proposal["name"])
        assert key not in names
        names.add(key)
    assert all(isinstance(r, str) for r in rejections)


@PURE
@given(json_values, sent_sets)
def test_arbitrary_json_never_raises_or_admits_unsent(data, sent):
    check(ringmaster.validate_proposals(data, sent, [], []), sent)


@PURE
@given(proposals, sent_sets)
def test_valid_looking_proposals_with_extra_keys(items, sent):
    check(ringmaster.validate_proposals({"webrings": items, "status": "x"}, sent, [], []), sent)


@DB_BACKED
@given(st.lists(st.integers(min_value=0, max_value=7), max_size=14))
def test_creation_produces_only_invited_rows_for_sent_sites(app, picks):
    reset_db()
    sites = [make_site(n) for n in range(6)]
    sent = {s.site_number for s in sites}
    by_number = {s.site_number: s for s in sites}
    items = [{
        "name": "Stored Ring", "description": "A ring that gets stored for real.",
        "members": [{"site": 1000 + p, "reason": "Shares an interest", "status": "accepted"} for p in picks],
    }]
    found, _ = ringmaster.validate_proposals({"webrings": items}, sent, [], [])
    for proposal in found:
        webrings.create_ai_webring(
            proposal["name"], proposal["description"],
            [(by_number[n], r) for n, r in proposal["members"]],
        )
    rows = WebringMembership.query.all()
    assert all(m.status == "invited" for m in rows)
    assert {m.website_id for m in rows} <= {s.id for s in sites}
    assert all(w.origin == "ai" and w.creator_id is None for w in Webring.query.all())
