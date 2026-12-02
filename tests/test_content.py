"""Tests for the Markdown sanitisation pipeline."""

import pytest

from app.services.content import render_markdown


def _lower(md):
    return str(render_markdown(md)).lower()


@pytest.mark.parametrize("payload", [
    "<script>alert(1)</script>",
    '<img src="x" onerror="alert(1)">',
    '<p onclick="alert(1)">hi</p>',
    "[click](javascript:alert(1))",
    "[click](JaVaScRiPt:alert(1))",
    "[click](data:text/html;base64,PHNjcmlwdD4=)",
    '<a href="data:text/html,<script>alert(1)</script>">x</a>',
    '<iframe src="http://evil.example"></iframe>',
    "<style>body{display:none}</style>",
    '<p style="position:fixed">x</p>',
    "![x](javascript:alert(1))",
    '<img src="data:image/png;base64,AAAA" alt="x">',
])
def test_xss_payloads_neutralised(payload):
    out = _lower(payload)
    for bad in ("<script", "onerror", "onclick", "javascript:", "data:",
                "<iframe", "<style", "style=", "<img"):
        assert bad not in out, (bad, out)


def test_formatting_preserved():
    out = str(render_markdown(
        "# Title\n\n**bold** *em*\n\n- one\n- two\n\n[site](https://example.com)\n\n`code`"
    ))
    for fragment in ("<h1>Title</h1>", "<strong>bold</strong>", "<em>em</em>",
                     "<li>one</li>", "<code>code</code>", 'href="https://example.com"'):
        assert fragment in out


def test_links_get_rel_and_mailto_allowed():
    out = str(render_markdown("[a](https://example.com) [m](mailto:a@b.com)"))
    assert "noopener" in out and "nofollow" in out
    assert 'href="mailto:a@b.com"' in out


def test_image_becomes_link():
    out = str(render_markdown("![cat](https://example.com/c.gif)"))
    assert "<img" not in out
    assert '<a href="https://example.com/c.gif"' in out and "cat" in out


def test_empty_and_none():
    assert str(render_markdown(None)) == ""
    assert str(render_markdown("")) == ""
