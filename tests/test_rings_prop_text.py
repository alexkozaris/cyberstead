"""Property 13: Text validation accepts only clean text of the allowed length.

**Validates: Requirements 5.5, 15.6**
"""
import unicodedata

from hypothesis import given, strategies as st

from app.services.webrings import clean_text
from rings_helpers import PURE

raw_text = st.text(max_size=120)


@PURE
@given(raw_text, st.integers(1, 5), st.integers(5, 60), st.booleans())
def test_clean_text_output_is_clean_and_bounded(raw, min_len, max_len, multiline):
    text, error = clean_text(raw, min_len, max_len, multiline)
    if error is not None:
        assert text is None
        return
    assert error is None
    assert min_len <= len(text) <= max_len
    assert text == text.strip()
    for ch in text:
        if unicodedata.category(ch) == "Cc":
            assert multiline and ch == "\n"
    if not multiline:
        assert "\n" not in text
    else:
        assert "\n\n\n" not in text


@PURE
@given(raw_text, st.integers(1, 5), st.integers(5, 60), st.booleans())
def test_clean_text_is_idempotent(raw, min_len, max_len, multiline):
    text, error = clean_text(raw, min_len, max_len, multiline)
    if error is None:
        assert clean_text(text, min_len, max_len, multiline) == (text, None)


@PURE
@given(st.one_of(st.none(), st.integers(), st.lists(st.integers())))
def test_non_strings_are_rejected(value):
    assert clean_text(value, 1, 10) == (None, "Text is required.")
