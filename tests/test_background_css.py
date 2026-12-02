"""Every background key must have a matching CSS rule and any local tile it uses."""

import re
from pathlib import Path

import pytest

from app.services.customisation import OPTIONS

STATIC = Path(__file__).resolve().parent.parent / "app" / "static"
CSS = (STATIC / "css" / "homestead.css").read_text()


@pytest.mark.parametrize("key", OPTIONS["background"])
def test_background_key_has_css_rule(key):
    match = re.search(r"body\.bg-" + re.escape(key) + r"\s*\{([^}]*)\}", CSS)
    assert match, f"homestead.css has no 'body.bg-{key}' rule"
    body = match.group(1)
    assert "background-image" in body
    assert "http://" not in body and "https://" not in body
    if key == "solid":
        assert "none" in body
    else:
        assert "none" not in body.split("background-image")[1].split(";")[0]
    for ref in re.findall(r'url\("\.\./([^"]+)"\)', body):
        assert (STATIC / ref).is_file(), f"missing background asset {ref}"
