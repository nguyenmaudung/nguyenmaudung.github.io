"""The committed page matches the data, every image exists and every link is safe."""

import json
import re
from pathlib import Path

import pytest

import build

ROOT = Path(__file__).resolve().parent.parent


def test_committed_page_is_up_to_date() -> None:
    content = json.loads((ROOT / "data" / "content.json").read_text(encoding="utf-8"))
    metrics = json.loads((ROOT / "data" / "metrics.json").read_text(encoding="utf-8"))
    assert (ROOT / "index.html").read_text(encoding="utf-8") == build.render(content, metrics)


def test_no_token_is_left_unfilled() -> None:
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    assert not build.TOKEN.search(page)


def test_unknown_metric_token_fails() -> None:
    with pytest.raises(KeyError):
        build.fill("{alm.not_a_metric}", {"projects": {"alm": {"metrics": {}}}})


def test_local_files_exist_and_links_are_https() -> None:
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    for target in re.findall(r'(?:href|src)="([^"]+)"', page):
        if target.startswith(("https://", "mailto:")):
            continue
        assert not target.startswith("http:"), target
        assert (ROOT / target).is_file(), target
