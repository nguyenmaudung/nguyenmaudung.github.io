"""Render the home page and one page per project from data/*.json (standard library only).

Figures appear in the text as {project.metric} tokens, so none of them is typed by hand.
"""

import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://nguyenmaudung.github.io/"
TOKEN = re.compile(r"\{([a-z]+)\.([a-z0-9_]+)(:abs)?\}")
SIZES = {
    "life": (1200, 900),
    "pricing": (1200, 800),
    "reserving": (1200, 620),
    "risk": (1400, 620),
    "alm": (1100, 900),
}
SQUARE = (900, 900)


def fill(text: str, metrics: dict) -> str:
    """Replace {project.metric} tokens; an unknown token raises KeyError."""

    def value(match: re.Match[str]) -> str:
        number = metrics["projects"][match[1]]["metrics"][match[2]]
        if match[3]:
            number = abs(number)
        return f"{number:,}" if isinstance(number, int) else str(number)

    return TOKEN.sub(value, text)


def _text(text: str, metrics: dict) -> str:
    return escape(fill(text, metrics))


def _links(card: dict, metrics: dict, page: str = "") -> str:
    """The app first and as a button; everything else as plain links."""
    project = metrics["projects"].get(card["key"], {})
    links = {"Open the app": project.get("live"), "Code": project.get("repo")}
    links |= {"Runs without a server": project.get("browser")}
    extra = {k: v for k, v in card.get("links", {}).items() if k not in ("Live app", "Code")}
    fallback = card.get("links", {})
    links["Open the app"] = links["Open the app"] or fallback.get("Live app")
    links["Code"] = links["Code"] or fallback.get("Code")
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


def _figure(card: dict, base: str, eager: bool = False) -> str:
    width, height = SIZES.get(card["key"], SQUARE)
    lazy = "" if eager else ' loading="lazy"'
    caption = f'<figcaption>{escape(card["caption"])}</figcaption>' if "caption" in card else ""
    return (
        f'<figure><img src="{base}assets/fig/{card["key"]}.jpg" width="{width}" height="{height}"'
        f'{lazy} alt="{escape(card["alt"])}">{caption}</figure>'
    )


def _band(card: dict, metrics: dict, base: str = "", tag: str = "h3", eager: bool = False) -> str:
    facts = "".join(f"<li>{_text(f, metrics)}</li>" for f in card.get("facts", []))
    facts = f'<ul class="facts">{facts}</ul>' if facts else ""
    style = f"--ground:{card['ground']};--ink:{card['ink']}"
    return f"""
<article class="band {card.get("layout", "right")}" id="{card["key"]}" style="{style}">
  <div class="words">
    <p class="name">{escape(card["name"])}</p>
    <{tag}>{_text(card["finding"], metrics)}</{tag}>
    <p>{_text(card["what"], metrics)}</p>
    {facts}
    {_links(card, metrics)}
  </div>
  {_figure(card, base, eager)}
</article>"""


def _small(card: dict, metrics: dict) -> str:
    style = f"--ground:{card['ground']};--ink:{card['ink']}"
    return f"""
<article class="small" id="{card["key"]}" style="{style}">
  {_figure(card, "")}
  <p class="name">{escape(card["name"])}</p>
  <h3>{_text(card["finding"], metrics)}</h3>
  <p>{_text(card["what"], metrics)}</p>
  {_links(card, metrics)}
</article>"""


def _row(item: dict) -> str:
    title = " · ".join(x for x in (item["role"], item["where"]) if x)
    detail = f"<p>{escape(item['detail'])}</p>" if item.get("detail") else ""
    return f'<li><h3>{escape(title)}</h3><span>{escape(item["when"])}</span>{detail}</li>'


def _head(title: str, description: str, url: str, image: str, base: str) -> str:
    fonts = "https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400;600;800&display=swap"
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
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="627">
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
    hero = content["hero"]
    exams = "".join(f"<li>{escape(b)}</li>" for b in content["badges"])
    bands = "".join(_band(c, metrics) for c in content["featured"])
    small = "".join(_small(c, metrics) for c in content["more"])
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
    return f"""{_head(title, content["headline"], "", "assets/og.png", "")}
<body>
<a class="skip" href="#projects">Skip to the projects</a>
<header class="top">
  <a href="#top"><b>{escape(content["name"])}</b></a>
  <nav>{nav}</nav>
</header>
<main id="top">
<section class="hero">
  <figure>
    <img src="assets/fig/hero.jpg" width="2000" height="520" alt="{escape(hero["alt"])}">
    <figcaption>{escape(hero["caption"])}</figcaption>
  </figure>
  <div class="intro">
    <h1>{escape(content["name"])} <small>({escape(content["nickname"])})</small></h1>
    <div>
      <p class="lead">{escape(content["headline"])}.</p>
      <p>{escape(content["summary"])}</p>
      <ul class="exams">{exams}</ul>
      <p class="links"><a class="go" href="#projects">See the projects</a>
      {others}<a href="{email}">Email</a></p>
    </div>
  </div>
</section>
<section id="projects" aria-labelledby="h-projects">
  <div class="intro">
    <h2 id="h-projects">Five actuarial projects</h2>
    <p>{escape(content["disclosure"])} The pictures are drawn from each project's own data.</p>
  </div>{bands}
</section>
<section aria-labelledby="h-more">
  <div class="intro"><h2 id="h-more">Also built</h2><p></p></div>
  <div class="trio">{small}
  </div>
</section>
<section class="intro cv" id="experience" aria-labelledby="h-exp">
  <h2 id="h-exp">Experience</h2>
  <ul class="rows">{"".join(_row(e) for e in content["experience"])}</ul>
  <h2>Education</h2>
  <ul class="rows">{"".join(_row(e) for e in content["education"])}</ul>
  <h2>Honors</h2>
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
  <a href="https://github.com/nguyenmaudung/nguyenmaudung.github.io">Source of this page</a>
</footer>
</body>
</html>
"""


def render_project(card: dict, content: dict, metrics: dict) -> str:
    """Return the page of one project (also the link preview for it)."""
    finding = fill(card["finding"], metrics)
    title = f"{card['name']} by {content['name']}"
    wide = {**card, "layout": card.get("layout", "right")}
    url = f"p/{card['key']}/"
    return f"""{_head(title, finding + ".", url, f"assets/covers/{card['key']}.jpg", "../../")}
<body>
<header class="top">
  <a href="../../"><b>{escape(content["name"])}</b></a>
  <nav><a href="../../#projects">All projects</a></nav>
</header>
<main>{_band(wide, metrics, "../../", "h1", eager=True)}
<section class="intro">
  <h2>How it was built</h2>
  <p>{escape(content["disclosure"])}</p>
</section>
</main>
<footer><a href="../../">{escape(content["name"])}, actuarial portfolio</a></footer>
</body>
</html>
"""


def pages(root: Path = ROOT) -> dict[str, str]:
    """Every page of the site by its path."""
    content = json.loads((root / "data" / "content.json").read_text(encoding="utf-8"))
    metrics = json.loads((root / "data" / "metrics.json").read_text(encoding="utf-8"))
    out = {"index.html": render(content, metrics)}
    for card in content["featured"] + content["more"]:
        out[f"p/{card['key']}/index.html"] = render_project(card, content, metrics)
    return out


def build(root: Path = ROOT) -> None:
    for name, html in pages(root).items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
    print("pages written")
