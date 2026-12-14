#!/usr/bin/env python3
"""Build the static site in docs/ from content/.

  content/site.json          the home page: opening photo, about text and the
                             three original sections (fashion, DC, Abu Dhabi)
  content/chapters/*.json    one file per life chapter, ordered by "order"

A chapter lists its photos; if it has no "rows", the layout is worked out
from the photos' shapes (see autolayout). Write "rows" by hand to override.

Row types: full, wide, single, pair, trio, text.
Run:  python3 build.py
"""
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
CONTENT = ROOT / "content"
SRC = ROOT / "src"

e = lambda s: html.escape(s or "", quote=True)


# ---------------------------------------------------------------- helpers

def shape(p):
    if p.get("orientation"):
        return p["orientation"]
    r = p["w"] / p["h"]
    return "panorama" if r > 2 else "landscape" if r > 1.1 else "portrait" if r < 0.9 else "square"


def has_small(p):
    return (DOCS / "photos" / f"{p['file']}-sm.jpg").exists()


def img_tag(p, base, sizes="100vw", eager=False):
    big = f"{base}photos/{p['file']}.jpg"
    if has_small(p):
        srcset = f' srcset="{base}photos/{p["file"]}-sm.jpg {round(p["w"] * 1200 / max(p["w"], p["h"]))}w, {big} {p["w"]}w" sizes="{sizes}"'
    else:
        srcset = ""
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img src="{big}"{srcset} width="{p["w"]}" height="{p["h"]}" '
            f'alt="{e(p.get("alt"))}" {load}>')


def zoomable(p, base, sizes, eager=False):
    """An image that opens full size; plain link without JavaScript."""
    cap = e(p.get("caption"))
    return (f'<a class="zoom" href="{base}photos/{p["file"]}.jpg" data-caption="{cap}">'
            f'{img_tag(p, base, sizes, eager)}</a>')


def caption(p):
    return f'<figcaption>{e(p["caption"])}</figcaption>' if p.get("caption") else ""


# ---------------------------------------------------------------- layout

def autolayout(photos):
    """Magazine rhythm from photo shapes: big openers, wide landscapes that
    swing left and right, portraits in staggered pairs or beside captions,
    and a full-bleed photo every few rows to let the page breathe."""
    rows, i, swing, since_full = [], 0, 0, 0
    n = len(photos)
    while i < n:
        p = photos[i]
        s = shape(p)
        nxt = [shape(q) for q in photos[i + 1:i + 3]]
        if i == 0:
            if s in ("landscape", "panorama"):
                rows.append({"type": "full", "photos": [p]}); since_full = 0
            else:
                rows.append({"type": "single", "side": "right", "photos": [p]})
            i += 1
            continue
        if s == "panorama" or (s == "landscape" and since_full >= 4):
            rows.append({"type": "full", "photos": [p]}); since_full = 0; i += 1
            continue
        if s == "landscape":
            if nxt[:1] == ["landscape"] and len(rows) % 4 == 3:
                rows.append({"type": "pair", "photos": [p, photos[i + 1]]}); i += 2
            else:
                rows.append({"type": "wide", "side": "left" if swing % 2 == 0 else "right", "photos": [p]})
                swing += 1; i += 1
            since_full += 1
            continue
        # portrait or square
        if len(nxt) == 2 and all(x in ("portrait", "square") for x in nxt) and len(rows) % 3 == 2:
            rows.append({"type": "trio", "photos": photos[i:i + 3]}); i += 3
        elif nxt[:1] and nxt[0] in ("portrait", "square"):
            rows.append({"type": "pair", "stagger": swing % 2 == 0, "photos": photos[i:i + 2]}); i += 2
            swing += 1
        else:
            rows.append({"type": "single", "side": "left" if swing % 2 == 0 else "right", "photos": [p]})
            swing += 1; i += 1
        since_full += 1
    return rows


def render_rows(rows, base):
    out = []
    for r in rows:
        t = r["type"]
        ps = r.get("photos", [])
        if t == "text":
            out.append(f'<div class="row row-text"><p>{e(r["text"])}</p></div>')
        elif t == "full":
            p = ps[0]
            out.append(f'<figure class="row row-full">{zoomable(p, base, "100vw")}{caption(p)}</figure>')
        elif t == "wide":
            p = ps[0]
            out.append(f'<figure class="row row-wide side-{r.get("side", "left")}">'
                       f'{zoomable(p, base, "(min-width: 760px) 84vw, 100vw")}{caption(p)}</figure>')
        elif t == "single":
            p = ps[0]
            out.append(f'<figure class="row row-single side-{r.get("side", "right")}">'
                       f'<div class="frame">{zoomable(p, base, "(min-width: 760px) 42vw, 100vw")}</div>'
                       f'{caption(p)}</figure>')
        elif t == "pair":
            cls = "row row-pair stagger" if r.get("stagger") else "row row-pair"
            figs = "".join(f'<figure>{zoomable(p, base, "(min-width: 760px) 46vw, 100vw")}{caption(p)}</figure>' for p in ps)
            out.append(f'<div class="{cls}">{figs}</div>')
        elif t == "trio":
            figs = "".join(f'<figure>{zoomable(p, base, "(min-width: 760px) 30vw, 100vw")}{caption(p)}</figure>' for p in ps)
            out.append(f'<div class="row row-trio">{figs}</div>')
    return "\n".join(out)


def render_spreads(photos, base):
    figs = "".join(f'<figure class="spread">{zoomable(p, base, "(min-width: 1240px) 1152px, 100vw")}{caption(p)}</figure>' for p in photos)
    return f'<div class="spreads">{figs}</div>'


def render_zine(photos, base):
    """Pages bound like a booklet: cover alone on the right, then facing
    pages, and the back cover alone on the left."""
    pages = list(photos)
    groups = [[None, pages[0]]] if pages else []
    rest = pages[1:]
    while rest:
        groups.append(rest[:2]); rest = rest[2:]
    if groups and len(groups[-1]) == 1:
        groups[-1] = [groups[-1][0], None]
    out = []
    for g in groups:
        cells = "".join(
            f'<div class="page">{zoomable(p, base, "(min-width: 760px) 40vw, 92vw")}</div>' if p else '<div class="page blank" aria-hidden="true"></div>'
            for p in g)
        out.append(f'<div class="opening">{cells}</div>')
    return f'<div class="zine">{"".join(out)}</div>'


# ---------------------------------------------------------------- pages

def count_label(sec):
    n = len(sec["photos"])
    kind = sec.get("kind", "chapter")
    word = {"spreads": "spreads", "zine": "pages"}.get(kind, "photographs")
    if n == 1:
        word = word[:-1]
    return f"{n} {word}"


def peek(sec, base):
    picks = sec["photos"][:3]
    imgs = "".join(
        f'<img src="{base}photos/{p["file"]}{"-sm" if has_small(p) else ""}.jpg" alt="" loading="lazy">' for p in picks)
    return f'<span class="peek" aria-hidden="true">{imgs}</span>'


def contents(entries, base):
    items = []
    for n, (sec, href) in enumerate(entries, start=1):
        note = f'<span>{e(sec.get("note"))}</span>' if sec.get("note") else ""
        items.append(
            f'<li><a href="{href}"><span class="c-n">{n}</span>'
            f'<span class="c-title">{e(sec["title"])}</span>'
            f'<span class="c-meta">{note}<span>{count_label(sec)}</span></span>{peek(sec, base)}</a></li>')
    return f'<ol class="contents">{"".join(items)}</ol>'


def page(title, body, base, site, description=""):
    links = "".join(f'<li><a href="{e(l["url"])}">{e(l["label"])}</a></li>' for l in site.get("links", []))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description or site.get('description'))}">
<meta property="og:title" content="{e(title)}">
<meta property="og:image" content="https://{site.get('domain', '')}/photos/{site['opening']['file']}.jpg">
<link rel="preload" href="{base}assets/schibsted-grotesk-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{base}assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to the photographs</a>
<header class="masthead">
  <a class="name" href="{base}index.html">{e(site['title'])}</a>
  <nav aria-label="Site"><ul>
    <li><a href="{base}index.html#contents">Contents</a></li>
    <li><a href="{base}index.html#about">About</a></li>
  </ul></nav>
</header>
<main id="main">
{body}
</main>
<footer class="colophon" id="about">
  <div class="about">{''.join(f'<p>{e(t)}</p>' for t in site.get('about', []))}</div>
  <ul class="links">{links}</ul>
</footer>
<dialog class="viewer" aria-label="Photograph">
  <button class="v-close" type="button">Close</button>
  <button class="v-prev" type="button" aria-label="Previous photograph">Previous</button>
  <figure><img alt=""><figcaption></figcaption></figure>
  <button class="v-next" type="button" aria-label="Next photograph">Next</button>
</dialog>
<script src="{base}assets/site.js" defer></script>
</body>
</html>
"""


def section_html(sec, n, base):
    kind = sec.get("kind", "chapter")
    if kind == "spreads":
        inner = render_spreads(sec["photos"], base)
    elif kind == "zine":
        inner = render_zine(sec["photos"], base)
    else:
        inner = render_rows(sec.get("rows") or autolayout(sec["photos"]), base)
    intro = f'<p class="s-intro">{e(sec["intro"])}</p>' if sec.get("intro") else ""
    period = f'<span class="s-period">{e(sec["period"])}</span>' if sec.get("period") else ""
    return f"""<section class="section kind-{kind}" id="{e(sec['slug'])}" aria-labelledby="h-{e(sec['slug'])}">
  <header class="s-head"><span class="s-n">{n}</span><h2 id="h-{e(sec['slug'])}">{e(sec['title'])}</h2>{period}{intro}</header>
  {inner}
</section>"""


def build():
    site = json.loads((CONTENT / "site.json").read_text())
    chapters = [json.loads(p.read_text()) for p in sorted((CONTENT / "chapters").glob("*.json"))]
    chapters = [c for c in chapters if not c.get("draft")]
    chapters.sort(key=lambda c: (c.get("order", 999), c["slug"]))

    # clean generated html (photos stay)
    for p in [DOCS / "index.html", DOCS / "404.html"]:
        p.unlink(missing_ok=True)
    shutil.rmtree(DOCS / "chapters", ignore_errors=True)
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    for f in SRC.iterdir():
        shutil.copy(f, DOCS / "assets" / f.name)
    (DOCS / ".nojekyll").write_text("")
    if site.get("domain"):
        (DOCS / "CNAME").write_text(site["domain"] + "\n")

    sections = [s for s in site["sections"] if s.get("photos")]
    entries = [(s, f"#{s['slug']}") for s in sections] + [(c, f"chapters/{c['slug']}/") for c in chapters]

    # ---- home
    op = site["opening"]
    body = [f"""<section class="opening-spread" aria-label="Introduction">
  <div class="o-photo">{img_tag(op, '', '(min-width: 760px) 58vw, 100vw', eager=True)}</div>
  <div class="o-text"><h1>{e(site['title'])}</h1><p>{e(site['tagline'])}</p></div>
</section>
<section class="toc" id="contents" aria-labelledby="h-contents">
  <h2 id="h-contents" class="toc-h">Contents</h2>
  {contents(entries, '')}
</section>"""]
    for n, s in enumerate(sections, start=1):
        body.append(section_html(s, n, ""))
    if chapters:
        c = chapters[0]
        body.append(f'<nav class="turn" aria-label="Next chapter"><a href="chapters/{c["slug"]}/">'
                    f'<span>Next, chapter {len(sections) + 1}</span><strong>{e(c["title"])}</strong></a></nav>')
    (DOCS / "index.html").write_text(page(site["title"], "\n".join(body), "", site))

    # ---- chapters
    for idx, c in enumerate(chapters):
        n = len(sections) + idx + 1
        base = "../../"
        prev_href, prev_title = (("../../index.html#" + sections[-1]["slug"], sections[-1]["title"]) if idx == 0
                                 else (f"../{chapters[idx - 1]['slug']}/", chapters[idx - 1]["title"]))
        nxt = chapters[idx + 1] if idx + 1 < len(chapters) else None
        nav = f'<nav class="turn" aria-label="Chapters">'
        nav += f'<a class="back" href="{prev_href}"><span>Previous</span><strong>{e(prev_title)}</strong></a>'
        if nxt:
            nav += f'<a href="../{nxt["slug"]}/"><span>Next, chapter {n + 1}</span><strong>{e(nxt["title"])}</strong></a>'
        else:
            nav += f'<a href="../../index.html#contents"><span>All chapters</span><strong>Contents</strong></a>'
        nav += "</nav>"
        body = section_html(c, n, base).replace('class="section', 'class="section chapter', 1) + nav
        (DOCS / "chapters" / c["slug"]).mkdir(parents=True, exist_ok=True)
        (DOCS / "chapters" / c["slug"] / "index.html").write_text(
            page(f"{c['title']} | {site['title']}", body, base, site, c.get("intro", "")))

    (DOCS / "404.html").write_text(page("Not found | " + site["title"],
        '<section class="missing"><h1>This page isn’t here.</h1><p><a href="/">Go to the contents</a></p></section>', "/", site))
    print(f"Built home + {len(chapters)} chapter page(s) into {DOCS}")


if __name__ == "__main__":
    build()
