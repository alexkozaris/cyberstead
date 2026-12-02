"""Markdown -> sanitised HTML pipeline for Homestead content."""

import re

import markdown
import nh3
from markupsafe import Markup

ALLOWED_TAGS = {
    "p", "br", "hr",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "strong", "em", "b", "i", "u", "s",
    "code", "pre", "blockquote",
    "ul", "ol", "li",
    "a",
    "table", "thead", "tbody", "tr", "th", "td",
    "center",
}
ALLOWED_ATTRIBUTES = {"a": {"href", "title"}}
ALLOWED_URL_SCHEMES = {"http", "https", "mailto"}
LINK_REL = "noopener noreferrer nofollow"

_IMG_TAG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_SRC_ATTR = re.compile(r"""\bsrc\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
_ALT_ATTR = re.compile(r"""\balt\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)


def _image_to_link(match: re.Match) -> str:
    """Replace an <img> tag with a plain link to its source (Req 5.6).

    Attribute values are already HTML-escaped in the source markup. Scheme
    filtering happens later in nh3.
    """
    tag = match.group(0)
    src = _SRC_ATTR.search(tag)
    if not src:
        return ""
    url = src.group(1) if src.group(1) is not None else src.group(2)
    alt = _ALT_ATTR.search(tag)
    text = ""
    if alt:
        text = alt.group(1) if alt.group(1) is not None else alt.group(2)
    text = text.strip() or "image"
    return f'<a href="{url}">{text}</a>'


def render_markdown(md: str | None) -> Markup:
    """Render Markdown to sanitised HTML. Output is safe to mark as Markup."""
    html = markdown.markdown(md or "", extensions=["extra", "sane_lists"])
    html = _IMG_TAG.sub(_image_to_link, html)
    clean = nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=ALLOWED_URL_SCHEMES,
        link_rel=LINK_REL,
    )
    return Markup(clean)
