"""The committed pages match the data, every file exists and every link is safe."""

import json
import re
from pathlib import Path

import pytest

import build

ROOT = Path(__file__).resolve().parent.parent
CONTENT = json.loads((ROOT / "data" / "content.json").read_text(encoding="utf-8"))
PAGES = build.pages()


@pytest.mark.parametrize("name", PAGES)
def test_page_is_current_and_well_formed(name: str) -> None:
    page = (ROOT / name).read_text(encoding="utf-8")
    assert page == PAGES[name], "run python build.py"
    assert not build.TOKEN.search(page)
    assert not re.search(r"\{[a-z0-9_]+\.[a-z0-9_]+", page)
    assert len(re.findall(r"<h1[ >]", page)) == 1
    images = re.findall(r"<img [^>]+>", page)
    assert images, name
    for i, image in enumerate(images):
        assert re.search(r'alt="[^"]{15,}"', image), image
        assert 'width="' in image and 'height="' in image, image
        if i == 0:
            assert 'loading="lazy"' not in image, image
        else:
            assert 'loading="lazy"' in image, image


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


def test_links_are_unique() -> None:
    for name, page in PAGES.items():
        for article in re.findall(r"<article\b[^>]*>.*?</article>", page, re.S):
            hrefs = re.findall(r'href="([^"]+)"', article)
            assert len(hrefs) == len(set(hrefs)), (name, hrefs)
    home_articles = re.findall(r"<article\b[^>]*>.*?</article>", PAGES["index.html"], re.S)
    all_hrefs = [u for art in home_articles for u in re.findall(r'href="([^"]+)"', art)]
    assert len(all_hrefs) == len(set(all_hrefs)), "duplicate link across project plates"


def test_plates_and_lines() -> None:
    metrics = json.loads((ROOT / "data" / "metrics.json").read_text(encoding="utf-8"))
    home = PAGES["index.html"]
    assert "assets/fig/" not in home
    for card in CONTENT["featured"] + CONTENT["more"]:
        assert len(card["photo"]["alt"]) >= 15, card["key"]
        assert card["photo"]["focus"], card["key"]
        stripped = build.TOKEN.sub("", card["line"])
        assert not re.search(r"\d", stripped), (card["key"], card["line"])
        rendered = build.fill(card["line"], metrics)
        assert len(rendered.split()) <= 24, (card["key"], rendered)
        assert f'src="assets/photos/{card["key"]}.jpg"' in home
        assert f'href="p/{card["key"]}/"' in home
        project_page = PAGES[f"p/{card['key']}/index.html"]
        assert f'src="../../assets/photos/{card["key"]}.jpg"' in project_page


def test_featured_grid_rhythm_scales() -> None:
    assert build.plate_slots(6) == ["wide", "major", "minor", "minor", "major", "wide"]
    assert build.plate_slots(7) == ["wide", "major", "minor", "minor", "major", "wide", "wide"]
    assert build.plate_slots(8) == [
        "wide",
        "major",
        "minor",
        "minor",
        "major",
        "wide",
        "major",
        "minor",
    ]


def test_unknown_metric_token_fails() -> None:
    with pytest.raises(KeyError):
        build.fill("{alm.not_a_metric}", {"projects": {"alm": {"metrics": {}}}})
    filled = build.fill("{ifrs17.x:abs}", {"projects": {"ifrs17": {"metrics": {"x": -12}}}})
    assert filled == "12"


def test_home_page_stays_light() -> None:
    used = set(re.findall(r'src="(assets/[^"]+)"', PAGES["index.html"]))
    sizes = [(f, (ROOT / f).stat().st_size) for f in used]
    assert all(size < 600_000 for _, size in sizes), sizes
    weight = sum(size for _, size in sizes)
    assert weight < 450_000 * len(sizes), f"{weight / 1e6:.1f} MB of pictures"
