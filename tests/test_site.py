"""The committed pages match the data, every file exists and every link is safe."""

import re
from pathlib import Path

import pytest

import build

ROOT = Path(__file__).resolve().parent.parent
PAGES = build.pages()


@pytest.mark.parametrize("name", PAGES)
def test_page_is_current_and_well_formed(name: str) -> None:
    page = (ROOT / name).read_text(encoding="utf-8")
    assert page == PAGES[name], "run python build.py"
    assert not build.TOKEN.search(page)
    assert len(re.findall(r"<h1[ >]", page)) == 1
    for image in re.findall(r"<img [^>]+>", page):
        assert re.search(r'alt="[^"]{15,}"', image) and 'width="' in image, image


@pytest.mark.parametrize("name", PAGES)
def test_local_files_exist_and_links_are_https(name: str) -> None:
    page = PAGES[name]
    for target in re.findall(r'(?:href|src)="([^"]+)"', page):
        if target.startswith(("https://", "mailto:", "#")):
            continue
        assert not target.startswith("http:"), target
        path = ((ROOT / name).parent / target.split("#")[0]).resolve()
        assert path.exists(), target
    image = re.search(r'og:image" content="([^"]+)"', page)[1]
    assert (ROOT / image.removeprefix(build.SITE)).is_file()


def test_unknown_metric_token_fails() -> None:
    with pytest.raises(KeyError):
        build.fill("{alm.not_a_metric}", {"projects": {"alm": {"metrics": {}}}})


def test_home_page_stays_light() -> None:
    used = set(re.findall(r'src="(assets/[^"]+)"', PAGES["index.html"]))
    weight = sum((ROOT / f).stat().st_size for f in used)
    assert weight < 2_000_000, f"{weight / 1e6:.1f} MB of pictures"
