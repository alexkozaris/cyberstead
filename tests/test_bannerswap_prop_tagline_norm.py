"""Property 8: Tagline normalisation accepts only short plain text.

**Validates: Requirements 4.4**
"""
import re
import unicodedata

from hypothesis import given, settings, strategies as st

from app.services import classification

# Mix of ordinary text, whitespace runs and control characters, up to a bit
# beyond the 60-character limit so both sides of the boundary are exercised.
_alphabet = st.one_of(
    st.characters(blacklist_categories=("Cs",)),
    st.sampled_from([" ", "\t", "\n", "\r", "\x00", "\x07", "\x1b", "\x7f"]),
)
_taglines = st.text(alphabet=_alphabet, min_size=0, max_size=90)


def _expected(raw):
    """Independent statement of the rule: normalise whitespace, then check."""
    text = " ".join(raw.split())
    if not 1 <= len(text) <= 60:
        return None
    if any(unicodedata.category(ch) == "Cc" for ch in text):
        return None
    return text


@settings(max_examples=300, deadline=None)
@given(_taglines)
def test_tagline_accepted_iff_short_plain_text(raw):
    result = classification._normalise_tagline(raw)
    expected = _expected(raw)

    assert result == expected
    if result is not None:
        assert 1 <= len(result) <= 60
        assert result == re.sub(r"\s+", " ", result).strip()
        assert not any(unicodedata.category(c) == "Cc" for c in result)


@settings(max_examples=100, deadline=None)
@given(st.one_of(st.none(), st.integers(), st.lists(st.text()), st.dictionaries(st.text(), st.text())))
def test_non_string_tagline_is_rejected(raw):
    assert classification._normalise_tagline(raw) is None


@settings(max_examples=100, deadline=None)
@given(_taglines)
def test_validate_response_carries_normalised_tagline(raw):
    data = {"tags": ["classic cars"], "summary": "Added a turbo section.",
            "tagline": raw}
    result = classification.validate_response(data)

    assert result.ok is True
    assert result.tagline == _expected(raw)
