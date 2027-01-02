"""Render the home page and one page per project from data/*.json (standard library only).

Figures appear in the text as {project.metric} tokens, so none of them is typed by hand.
"""

import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://nguyenmaudung.github.io/"
TOKEN = re.compile(r"\{([a-z][a-z0-9_]*)\.([a-z0-9_]+)(:abs|:pct|:pct1)?\}")
SIZES = {
    "typhoon": (1200, 830),
    "life": (1200, 900),
    "pricing": (1200, 800),
    "reserving": (1200, 620),
    "risk": (1400, 620),
    "ifrs17": (1200, 760),
    "alm": (1100, 900),
    "brailleguard": (1200, 800),
}
SQUARE = (900, 900)
PHOTO_SIZE = (1344, 756)
OG_SIZE = (1200, 627)
RHYTHM = ("wide", "major", "minor", "minor", "major")
DATASET_URL = "https://github.com/IlyaOvodov/AngelinaDataset"
LICENCE_URL = "https://creativecommons.org/licenses/by/4.0/"
REPO_URL = "https://github.com/nguyenmaudung/nguyenmaudung.github.io"


def fill(text: str, metrics: dict) -> str:
    """Replace {project.metric} tokens; an unknown token raises KeyError."""

    def value(match: re.Match[str]) -> str:
        number = metrics["projects"][match[1]]["metrics"][match[2]]
        fmt = match[3]
        if fmt == ":abs":
            number = abs(number)
        elif fmt == ":pct":
            return f"{number:.0%}"
        elif fmt == ":pct1":
            return f"{number:.1%}"
        return f"{number:,}" if isinstance(number, int) else str(number)

    return TOKEN.sub(value, text)


def plate_slots(count: int) -> list[str]:
    """Assign 12-column magazine widths: full, 7+5, 5+7, repeating without orphans."""
    slots = [RHYTHM[i % len(RHYTHM)] for i in range(count)]
    if count and count % len(RHYTHM) in (2, 4):
        slots[-1] = "wide"
    return slots


def _text(text: str, metrics: dict) -> str:
    return escape(fill(text, metrics))


def _project_urls(card: dict, metrics: dict) -> tuple[str | None, str | None]:
    project = metrics["projects"].get(card["key"], {})
    fallback = card.get("links", {})
    live = project.get("live") or fallback.get("Live app")
    code = project.get("repo") or fallback.get("Code")
    return live, code


def _links(card: dict, metrics: dict) -> str:
    """The app first and as a button; everything else as plain links."""
    project = metrics["projects"].get(card["key"], {})
    live, code = _project_urls(card, metrics)
    links = {"Open the app": live, "Code": code, "Runs without a server": project.get("browser")}
    extra = {k: v for k, v in card.get("links", {}).items() if k not in ("Live app", "Code")}
    links |= extra
    out = []
    for label, url in links.items():
        if url:
            css = ' class="go"' if label == "Open the app" else ""
            name = f"{label}: {card['name']}"
            out.append(
                f'<a{css} href="{escape(url)}" aria-label="{escape(name)}">{escape(label)}</a>'
            )
    return f'<p class="links">{"".join(out)}</p>'


def _plate_links(card: dict, metrics: dict) -> str:
    """Plain Live app and Code links under a home-page plate."""
    live, code = _project_urls(card, metrics)
    out = []
    for label, url in (("Live app", live), ("Code", code)):
        if url:
            name = f"{label}: {card['name']}"
            out.append(f'<a href="{escape(url)}" aria-label="{escape(name)}">{label}</a>')
    return f'<p class="plate-links">{"".join(out)}</p>'


def _photo(card: dict, base: str, eager: bool = False) -> str:
    photo = card["photo"]
    width, height = PHOTO_SIZE
    lazy = "" if eager else ' loading="lazy"'
    focus = escape(photo.get("focus", "50% 50%"))
    return (
        f'<img src="{base}assets/photos/{card["key"]}.jpg" width="{width}" height="{height}"'
        f'{lazy} alt="{escape(photo["alt"])}" style="object-position:{focus}">'
    )


def _plate(card: dict, metrics: dict, slot: str = "", eager: bool = False) -> str:
    cls = f"plate {slot}".strip()
    href = f"p/{card['key']}/"
    return f"""
<article class="{cls}" id="{card["key"]}">
  <div class="plate-head">
    <figure class="frame">{_photo(card, "", eager)}</figure>
    <p class="name">{escape(card["name"])}</p>
    <h3><a href="{href}">{_text(card["finding"], metrics)}</a></h3>
  </div>
  <p class="line">{_text(card["line"], metrics)}</p>
  {_plate_links(card, metrics)}
</article>"""


def _figure(card: dict, base: str, root: Path, eager: bool = False) -> str:
    fig_path = root / "assets" / "fig" / f"{card['key']}.jpg"
    if not card.get("alt") or not fig_path.is_file():
        return ""
    width, height = card.get("fig_size") or SIZES.get(card["key"], SQUARE)
    lazy = "" if eager else ' loading="lazy"'
    caption = f"<figcaption>{escape(card['caption'])}</figcaption>" if "caption" in card else ""
    return (
        f'<figure><img src="{base}assets/fig/{card["key"]}.jpg" width="{width}" height="{height}"'
        f'{lazy} alt="{escape(card["alt"])}">{caption}</figure>'
    )


def _band(
    card: dict,
    metrics: dict,
    base: str = "",
    tag: str = "h3",
    eager: bool = False,
    root: Path = ROOT,
) -> str:
    facts = "".join(f"<li>{_text(f, metrics)}</li>" for f in card.get("facts", []))
    facts = f'<ul class="facts">{facts}</ul>' if facts else ""
    style = f"--ground:{card['ground']};--ink:{card['ink']}"
    fig = _figure(card, base, root, eager)
    layout = card.get("layout", "right") if fig else "solo"
    fig_block = f"\n  {fig}" if fig else ""
    return f"""
<article class="band {layout}" id="{card["key"]}" style="{style}">
  <div class="words">
    <p class="name">{escape(card["name"])}</p>
    <{tag}>{_text(card["finding"], metrics)}</{tag}>
    <p>{_text(card["what"], metrics)}</p>
    {facts}
    {_links(card, metrics)}
  </div>{fig_block}
</article>"""


def _row(item: dict) -> str:
    title = " · ".join(x for x in (item["role"], item["where"]) if x)
    detail = f"<p>{escape(item['detail'])}</p>" if item.get("detail") else ""
    return f"<li><h3>{escape(title)}</h3><span>{escape(item['when'])}</span>{detail}</li>"


def _photo_note() -> str:
    return (
        "Photographs were generated with Gemini (Nano Banana) and show no real place. "
        "The braille photograph is real: "
        f'<a href="{DATASET_URL}">Angelina Braille Images Dataset</a>, Ilya Ovodov, '
        f'<a href="{LICENCE_URL}">CC BY 4.0</a>, cropped. '
        "Charts on the project pages are drawn from each project's own data; "
        "the MathForge sketch is an illustration."
    )


def _head(
    title: str,
    description: str,
    url: str,
    image: str,
    base: str,
    image_size: tuple[int, int] = OG_SIZE,
) -> str:
    fonts = "https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400;600;700&display=swap"
    width, height = image_size
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}{url}">
<meta property="og:image" content="{SITE}{image}">
<meta property="og:image:width" content="{width}">
<meta property="og:image:height" content="{height}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{base}assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{escape(fonts)}">
<link rel="stylesheet" href="{base}assets/style.css">
</head>"""


def render(content: dict, metrics: dict) -> str:
    """Return the home page."""
    links = content["links"]
    exams = "".join(f"<li>{escape(b)}</li>" for b in content["badges"])
    featured = content["featured"]
    slots = plate_slots(len(featured))
    plates = "".join(
        _plate(card, metrics, slot, eager=(i == 0))
        for i, (card, slot) in enumerate(zip(featured, slots, strict=True))
    )
    more = "".join(_plate(card, metrics) for card in content["more"])
    honors = "".join(f"<li><h3>{escape(h)}</h3></li>" for h in content["honors"])
    title = f"{content['name']}, actuarial portfolio"
    others = (
        f'<a href="{escape(links["linkedin"])}">LinkedIn</a>'
        f'<a href="{escape(links["github"])}">GitHub</a>'
    )
    email = escape(links["email"])
    nav = (
        '<a href="#projects">Projects</a><a href="#experience">Experience</a>'
        '<a href="#contact">Contact</a>'
    )
    return f"""{_head(title, content["headline"], "", "assets/og.jpg", "")}
<body>
<a class="skip" href="#projects">Skip to the projects</a>
<header class="top">
  <a href="#top"><b>{escape(content["name"])}</b></a>
  <nav>{nav}</nav>
</header>
<main id="top">
<section class="opening">
  <h1>{escape(content["name"])} <small>({escape(content["nickname"])})</small></h1>
  <div>
    <p class="lead">{escape(content["headline"])}.</p>
    <p>{escape(content["summary"])}</p>
    <ul class="exams">{exams}</ul>
    <p class="links"><a class="go" href="#projects">See the projects</a>
    {others}<a href="{email}">Email</a></p>
  </div>
</section>
<section id="projects" aria-labelledby="h-projects">
  <div class="section-head">
    <h2 id="h-projects">Actuarial projects</h2>
    <p>How these were built: {escape(content["disclosure"])}</p>
  </div>
  <div class="plates">{plates}
  </div>
</section>
<section aria-labelledby="h-more">
  <div class="section-head">
    <h2 id="h-more">Projects I started</h2>
    <p>{escape(content["more_intro"])}</p>
  </div>
  <div class="trio">{more}
  </div>
</section>
<section class="intro cv" id="experience" aria-labelledby="h-exp">
  <h2 id="h-exp">Experience</h2>
  <ul class="rows">{"".join(_row(e) for e in content["experience"])}</ul>
  <h2>Education</h2>
  <ul class="rows">{"".join(_row(e) for e in content["education"])}</ul>
  <h2>Honors and leadership</h2>
  <ul class="rows">{honors}</ul>
  <h2>{escape(content["skills_title"])}</h2>
  <p>{escape(", ".join(content["skills"]))}</p>
</section>
<section class="contact" id="contact" aria-labelledby="h-contact">
  <h2 id="h-contact">Questions about a number? Ask me how it was worked out.</h2>
  <p class="links"><a class="go" href="{email}">Email me</a>{others}</p>
</section>
</main>
<footer>
  <p><a href="{REPO_URL}">Source of this page</a></p>
  <p class="credit">{_photo_note()}</p>
</footer>
</body>
</html>
"""


def render_project(card: dict, content: dict, metrics: dict, root: Path = ROOT) -> str:
    """Return the page of one project (also the link preview for it)."""
    finding = fill(card["finding"], metrics)
    title = f"{card['name']} by {content['name']}"
    wide = {**card, "layout": card.get("layout", "right")}
    url = f"p/{card['key']}/"
    cover = f"assets/covers/{card['key']}.jpg"
    if (root / cover).is_file():
        image, image_size = cover, OG_SIZE
    else:
        image, image_size = f"assets/photos/{card['key']}.jpg", PHOTO_SIZE
    band = _band(wide, metrics, "../../", "h1", eager=False, root=root)
    return f"""{_head(title, finding + ".", url, image, "../../", image_size)}
<body>
<header class="top">
  <a href="../../"><b>{escape(content["name"])}</b></a>
  <nav><a href="../../#projects">All projects</a></nav>
</header>
<main>
<figure class="banner">{_photo(card, "../../", eager=True)}</figure>{band}
<section class="intro">
  <h2>How it was built</h2>
  <p>{escape(content["disclosure"][0].upper() + content["disclosure"][1:])}</p>
</section>
</main>
<footer>
  <p><a href="../../">{escape(content["name"])}, actuarial portfolio</a></p>
  <p class="credit">{_photo_note()}</p>
</footer>
</body>
</html>
"""


def pages(root: Path = ROOT) -> dict[str, str]:
    """Every page of the site by its path."""
    content = json.loads((root / "data" / "content.json").read_text(encoding="utf-8"))
    metrics = json.loads((root / "data" / "metrics.json").read_text(encoding="utf-8"))
    out = {"index.html": render(content, metrics)}
    for card in content["featured"] + content["more"]:
        out[f"p/{card['key']}/index.html"] = render_project(card, content, metrics, root)
    return out


def build(root: Path = ROOT) -> None:
    for name, html in pages(root).items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
    print("pages written")
