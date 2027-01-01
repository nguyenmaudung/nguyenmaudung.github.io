"""Render index.html from data/content.json and data/metrics.json (standard library only).

Metrics appear in the content as {project.name} tokens, so no project figure is typed by hand.
"""

import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOKEN = re.compile(r"\{([a-z]+)\.([a-z0-9_]+)(:abs)?\}")


def fill(text: str, metrics: dict) -> str:
    """Replace {project.metric} tokens; an unknown token raises KeyError."""

    def value(match: re.Match[str]) -> str:
        number = metrics["projects"][match[1]]["metrics"][match[2]]
        if match[3]:
            number = abs(number)
        return f"{number:,}" if isinstance(number, int) else str(number)

    return TOKEN.sub(value, text)


def _links(links: dict[str, str]) -> str:
    return "".join(
        f'<a class="btn" href="{escape(url)}">{escape(label)}</a>' for label, url in links.items()
    )


def _chips(chips: list[str], metrics: dict, css: str = "chip") -> str:
    return "".join(f'<li class="{css}">{escape(fill(chip, metrics))}</li>' for chip in chips)


def _shot(key: str, title: str, url: str) -> str:
    image = f"assets/img/{key}.jpg"
    if not (ROOT / image).is_file():
        return ""
    return (
        f'<a class="shot" href="{escape(url)}"><img src="{image}" loading="lazy" '
        f'alt="Screenshot of {escape(title)}"></a>'
    )


def _featured(card: dict, metrics: dict) -> str:
    project = metrics["projects"][card["key"]]
    links = {"Live app": project["live"], "Code": project["repo"]}
    if "browser" in project:
        links["Runs in your browser"] = project["browser"]
    return f"""
    <article class="card featured">
      {_shot(card["key"], card["title"], project["live"])}
      <div class="body">
        <p class="question">{escape(card["question"])}</p>
        <h3>{escape(card["title"])}</h3>
        <p>{escape(card["what"])}</p>
        <ul class="chips">{_chips(card["chips"], metrics)}</ul>
        <ul class="topics">{_chips(card["topics"], metrics, "topic")}</ul>
        <div class="actions">{_links(links)}</div>
      </div>
    </article>"""


def _more(card: dict, metrics: dict) -> str:
    return f"""
    <article class="card">
      {_shot(card["key"], card["title"], card["links"]["Live app"])}
      <div class="body">
        <h3>{escape(card["title"])}</h3>
        <p>{escape(card["what"])}</p>
        <ul class="chips">{_chips(card["chips"], metrics)}</ul>
        <div class="actions">{_links(card["links"])}</div>
      </div>
    </article>"""


def _experience(item: dict) -> str:
    where = f' · {escape(item["where"])}' if item["where"] else ""
    when = f'<span class="when">{escape(item["when"])}</span>' if item["when"] else ""
    return f"<li><span>{escape(item['role'])}{where}</span>{when}</li>"


def render(content: dict, metrics: dict) -> str:
    """Return the complete page."""
    title = f"{content['name']} · actuarial portfolio"
    description = content["headline"]
    badges = "".join(f'<li class="badge">{escape(b)}</li>' for b in content["badges"])
    contact = _links(
        {
            "LinkedIn": content["links"]["linkedin"],
            "GitHub": content["links"]["github"],
            "Email": content["links"]["email"],
        }
    )
    featured = "".join(_featured(c, metrics) for c in content["featured"])
    more = "".join(_more(c, metrics) for c in content["more"])
    experience = "".join(_experience(e) for e in content["experience"])
    honors = "".join(f"<li>{escape(h)}</li>" for h in content["honors"])
    skills = "".join(f'<li class="topic">{escape(s)}</li>' for s in content["skills"])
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
<meta property="og:url" content="https://nguyenmaudung.github.io/">
<meta property="og:image" content="https://nguyenmaudung.github.io/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="627">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<header class="hero">
  <div class="wrap">
    <p class="eyebrow">Portfolio</p>
    <h1>{escape(content["name"])} <span>({escape(content["nickname"])})</span></h1>
    <p class="headline">{escape(content["headline"])}</p>
    <p class="summary">{escape(content["summary"])}</p>
    <ul class="badges">{badges}</ul>
    <div class="actions">{contact}</div>
  </div>
</header>
<main class="wrap">
  <section aria-labelledby="featured">
    <h2 id="featured">Actuarial projects</h2>
    <div class="grid one">{featured}
    </div>
  </section>
  <section aria-labelledby="more">
    <h2 id="more">Also built</h2>
    <div class="grid three">{more}
    </div>
  </section>
  <section class="columns">
    <div>
      <h2>Experience</h2>
      <ul class="list">{experience}</ul>
      <h2>Honors</h2>
      <ul class="list">{honors}</ul>
    </div>
    <div>
      <h2>{escape(content["skills_title"])}</h2>
      <ul class="topics">{skills}</ul>
    </div>
  </section>
</main>
<footer class="wrap">
  <p>{escape(content["disclosure"])}</p>
  <p><a href="https://github.com/nguyenmaudung/nguyenmaudung.github.io">Source of this page</a></p>
</footer>
</body>
</html>
"""


def build(root: Path = ROOT) -> str:
    """Render from the data files and write index.html."""
    content = json.loads((root / "data" / "content.json").read_text(encoding="utf-8"))
    metrics = json.loads((root / "data" / "metrics.json").read_text(encoding="utf-8"))
    page = render(content, metrics)
    (root / "index.html").write_text(page, encoding="utf-8", newline="\n")
    return page


if __name__ == "__main__":
    build()
    print("index.html written")
