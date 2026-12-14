#!/usr/bin/env python3
"""Build the static site in docs/ from content/.

  content/site.json          the home page: cover photos and labels, about
                             text, and the original sections in order
  content/chapters/*.json    one file per life chapter, ordered by "order"

Layouts
  "collage"  (chapter default) photos float at different sizes on white,
             some running off the page edge, like an editorial lookbook
  "flush"    photos edge to edge with no gaps, in pairs and trios
  "magazine" wide/single/pair/trio rows with margins and captions beside

A section or chapter can carry hand-written "rows" instead; row types:
  full, pair, trio (flush or magazine), wide, single (magazine),
  print (printed pages shown as objects on black), text.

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

import hashlib
def asset_v(name):
    """A short hash of an asset, added to its URL so browsers drop old copies."""
    h = hashlib.sha1((SRC / name).read_bytes())
    if name == "style.css":  # its font URLs carry the fonts' versions, so include them
        for f in sorted(SRC.glob("*.woff2")):
            h.update(f.read_bytes())
    return h.hexdigest()[:8]

e = lambda s: html.escape(s or "", quote=True)


# ---------------------------------------------------------------- helpers

def shape(p):
    if p.get("orientation"):
        return p["orientation"]
    r = p["w"] / p["h"]
    return "panorama" if r > 2 else "landscape" if r > 1.1 else "portrait" if r < 0.9 else "square"


def has_small(p):
    return (DOCS / "photos" / f"{p['file']}-sm.jpg").exists()


def img_tag(p, base, sizes="100vw", eager=False, cls=""):
    big = f"{base}photos/{p['file']}.jpg"
    srcset = ""
    if has_small(p):
        sw = round(p["w"] * 1200 / max(p["w"], p["h"]))
        srcset = f' srcset="{base}photos/{p["file"]}-sm.jpg {sw}w, {big} {p["w"]}w" sizes="{sizes}"'
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    styles = []
    if p.get("focus"):
        styles.append(f"object-position:{p['focus']}")
    if p.get("nudge"):  # a slightly-off crop: small zoom plus an uneven shift
        n = p["nudge"]
        styles.append(f"transform:scale({n['scale']}) translate({n['x']}%,{n['y']}%)")
    pos = f' style="{e(";".join(styles))}"' if styles else ""
    return (f'<img{c} src="{big}"{srcset} width="{p["w"]}" height="{p["h"]}"{pos} '
            f'alt="{e(p.get("alt"))}" {load}>')


def zoomable(p, base, sizes, eager=False):
    """An image that opens full size; a plain link without JavaScript."""
    return (f'<a class="zoom" href="{base}photos/{p["file"]}.jpg" data-caption="{e(p.get("caption"))}">'
            f'{img_tag(p, base, sizes, eager)}</a>')


def caption(p):
    return f'<figcaption>{e(p["caption"])}</figcaption>' if p.get("caption") else ""


# ---------------------------------------------------------------- automatic layouts

# Collage bands: (start column of 12, span, drop in vw). Start 1 or an end at
# column 13 runs the photo off the page edge, as in an editorial lookbook.
BANDS = [
    [(1, 4, 0), (6, 3, 9), (10, 4, 3)],
    [(2, 5, 0), (8, 4, 12)],
    [(5, 4, 4)],
    [(1, 3, 8), (5, 4, 0), (10, 3, 14)],
    [(3, 4, 0), (9, 4, 7)],
    [(7, 5, 0)],
    [(1, 5, 5), (8, 3, 0)],
]


def collage(photos):
    rows, i, b = [], 0, 0
    while i < len(photos):
        slots = BANDS[b % len(BANDS)]
        band = []
        for (start, span, drop) in slots:
            if i >= len(photos):
                break
            p = photos[i]
            s = shape(p)
            if s in ("landscape", "panorama"):
                span = min(span + 2, 7)
            if start + span > 13:
                start = 13 - span
            band.append({"photo": p, "start": start, "span": span, "drop": drop})
            i += 1
        rows.append({"type": "band", "items": band})
        b += 1
    return rows


def magazine(photos):
    """Wide landscapes that swing left and right, portraits in staggered
    pairs or beside captions, a full-bleed photo every few rows."""
    rows, i, swing, since_full = [], 0, 0, 0
    n = len(photos)
    while i < n:
        p = photos[i]
        s = shape(p)
        nxt = [shape(q) for q in photos[i + 1:i + 3]]
        if i == 0:
            rows.append({"type": "full", "photos": [p]} if s in ("landscape", "panorama")
                        else {"type": "single", "side": "right", "photos": [p]})
            i += 1
            continue
        if s == "panorama" or (s == "landscape" and since_full >= 4):
            rows.append({"type": "full", "photos": [p]}); since_full = 0; i += 1
            continue
        if s == "landscape":
            rows.append({"type": "wide", "side": "left" if swing % 2 == 0 else "right", "photos": [p]})
            swing += 1; i += 1; since_full += 1
            continue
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


def flush(photos):
    """Edge to edge: landscapes full width, portraits in pairs and trios."""
    rows, i, k = [], 0, 0
    while i < len(photos):
        p = photos[i]
        if shape(p) in ("landscape", "panorama"):
            rows.append({"type": "full", "photos": [p]}); i += 1
            continue
        run = []
        while i + len(run) < len(photos) and shape(photos[i + len(run)]) not in ("landscape", "panorama") and len(run) < 3:
            run.append(photos[i + len(run)])
        take = 3 if (len(run) == 3 and k % 2 == 1) else min(2, len(run))
        if take == 1:
            rows.append({"type": "pair", "photos": run[:1]})
        else:
            rows.append({"type": "trio" if take == 3 else "pair", "photos": run[:take]})
        i += take; k += 1
    return rows


LAYOUTS = {"collage": collage, "magazine": magazine, "flush": flush}


# ---------------------------------------------------------------- zine chapters

def off_centre(photos, seed):
    """Give every photo that has no hand-set crop a slightly-off one: a small
    zoom and an uneven shift, repeatable for the same chapter."""
    import random
    for p in photos:
        if p.get("nudge") or p.get("straight"):
            continue
        rng = random.Random(f"{seed}:{p['file']}")
        p["nudge"] = {"scale": round(rng.uniform(1.05, 1.12), 3),
                      "x": round(rng.choice([-1, 1]) * rng.uniform(1.2, 3.2), 1),
                      "y": round(rng.choice([-1, 1]) * rng.uniform(0.8, 2.6), 1)}


# Page kinds: bleed (photo fills the page), inset (photo inside wide margins),
# small (a small photo low in a corner), stack (two photos overlapping),
# text (title and words), blank. A landscape photo can run across a spread.
PORTRAIT_SPREADS = [
    ("bleed", 1, "bleed", 1),
    ("small", 1, "bleed", 1),
    ("stack", 2, "inset", 1),
    ("bleed", 1, "small", 1),
    ("inset", 1, "bleed", 1),
    ("blank", 0, "inset", 1),
]


def zine_spreads(photos):
    """Sequence photos into the spreads of a printed zine."""
    spreads, i, k = [], 0, 0
    n = len(photos)
    # opening: words on the left, the first photo on the right
    if n:
        first = photos[0]
        spreads.append({"left": {"kind": "text"},
                        "right": {"kind": "bleed", "photos": [first]}})
        i = 1
    while i < n:
        p = photos[i]
        if shape(p) in ("landscape", "panorama"):
            spreads.append({"full": {"kind": "bleed", "photos": [p]}})
            i += 1
            continue
        lk, ln, rk, rn = PORTRAIT_SPREADS[k % len(PORTRAIT_SPREADS)]
        k += 1
        need = ln + rn
        run = []
        while len(run) < need and i + len(run) < n and shape(photos[i + len(run)]) not in ("landscape", "panorama"):
            run.append(photos[i + len(run)])
        if len(run) < need:          # not enough portraits left for this spread
            if len(run) == 1:
                lk, ln, rk, rn = "blank", 0, "inset", 1
            elif len(run) == 2:
                lk, ln, rk, rn = "bleed", 1, "small", 1
            else:
                lk, ln, rk, rn = "stack", 2, "inset", 1
        spreads.append({"left": {"kind": lk, "photos": run[:ln]},
                        "right": {"kind": rk, "photos": run[ln:ln + rn]}})
        i += ln + rn
    return spreads


def render_page(pg, base, n, sec, side):
    kind = pg.get("kind", "blank")
    ps = pg.get("photos", [])
    num = f'<span class="pg-n">{n}</span>'
    if kind == "text":
        period = f'<p class="pg-period">{e(sec["period"])}</p>' if sec.get("period") else ""
        intro = f'<p class="pg-intro">{e(sec["intro"])}</p>' if sec.get("intro") else ""
        words = f'<p class="pg-intro">{e(pg["text"])}</p>' if pg.get("text") else ""
        return (f'<div class="pg pg-text {side}"><div class="pg-words">'
                f'<h2 id="h-{e(sec["slug"])}">{e(sec["title"])}</h2>{period}{intro}{words}</div>{num}</div>')
    figs = "".join(f'<figure class="pg-photo{" land" if p.get("orientation") == "landscape" else ""}">{zoomable(p, base, "(min-width: 760px) 50vw, 100vw")}</figure>' for p in ps)
    caps = " ".join(p["caption"] for p in ps if p.get("caption"))
    cap = f'<p class="pg-cap">{e(caps)}</p>' if caps else ""
    return f'<div class="pg pg-{kind} {side}">{figs}{cap}{num}</div>'


def resolve_spreads(spreads, photos):
    """Hand-written spreads name photos by their number in the chapter (1-based)."""
    def fix(pg):
        pg = dict(pg)
        pg["photos"] = [photos[x - 1] if isinstance(x, int) else x for x in pg.get("photos", [])]
        return pg
    out = []
    for sp in spreads:
        out.append({k: fix(v) for k, v in sp.items()})
    return out


def render_zine_chapter(sec, base):
    spreads = resolve_spreads(sec["spreads"], sec["photos"]) if sec.get("spreads") else zine_spreads(sec["photos"])
    out, n = [], 1
    for sp in spreads:
        if "full" in sp:
            out.append(f'<div class="spread full">{render_page(sp["full"], base, f"{n}–{n + 1}", sec, "both")}</div>')
        else:
            out.append(f'<div class="spread">{render_page(sp["left"], base, n, sec, "l")}'
                       f'{render_page(sp["right"], base, n + 1, sec, "r")}</div>')
        n += 2
    return f'<div class="zine-ch">{"".join(out)}</div>'



# ---------------------------------------------------------------- rendering

def render_rows(rows, base):
    out = []
    for r in rows:
        t = r["type"]
        ps = r.get("photos", [])
        if t == "text":
            out.append(f'<div class="row row-text"><p>{e(r["text"])}</p></div>')
        elif t == "band":
            figs = []
            for it in r["items"]:
                p = it["photo"]
                edge = " bleed-l" if it["start"] == 1 else " bleed-r" if it["start"] + it["span"] == 13 else ""
                edge += " land" if shape(p) in ("landscape", "panorama") else ""
                figs.append(f'<figure class="piece{edge}" style="--s:{it["start"]};--w:{it["span"]};--y:{it["drop"]}">'
                            f'{zoomable(p, base, f"(min-width: 760px) {round(it["span"] / 12 * 100)}vw, 70vw")}{caption(p)}</figure>')
            out.append(f'<div class="row band">{"".join(figs)}</div>')
        elif t == "print":
            figs = "".join(f'<figure class="object">{zoomable(p, base, "(min-width: 760px) 40vw, 80vw")}{caption(p)}</figure>' for p in ps)
            label = f'<p class="print-label">{e(r["label"])}</p>' if r.get("label") else ""
            out.append(f'<div class="row row-print">{label}<div class="objects">{figs}</div></div>')
        elif t == "full":
            p = ps[0]
            z = " zoomed" if r.get("zoom") else ""
            out.append(f'<figure class="row row-full{z}">{zoomable(p, base, "100vw")}{caption(p)}</figure>')
        elif t == "wide":
            p = ps[0]
            out.append(f'<figure class="row row-wide side-{r.get("side", "left")}">'
                       f'{zoomable(p, base, "(min-width: 760px) 84vw, 100vw")}{caption(p)}</figure>')
        elif t == "single":
            p = ps[0]
            out.append(f'<figure class="row row-single side-{r.get("side", "right")}">'
                       f'<div class="frame">{zoomable(p, base, "(min-width: 760px) 50vw, 100vw")}</div>{caption(p)}</figure>')
        elif t in ("pair", "trio"):
            cls = f"row row-{t}" + (" stagger" if r.get("stagger") else "") + (" solo" if len(ps) == 1 else "")
            vw = "33vw" if t == "trio" else "50vw"
            figs = "".join(f'<figure>{zoomable(p, base, f"(min-width: 760px) {vw}, 100vw")}{caption(p)}</figure>' for p in ps)
            out.append(f'<div class="{cls}">{figs}</div>')
    return "\n".join(out)


def render_spreads(photos, base):
    figs = "".join(f'<figure class="object spread">{zoomable(p, base, "(min-width: 1240px) 1100px, 92vw")}{caption(p)}</figure>' for p in photos)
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
            f'<div class="page">{zoomable(p, base, "(min-width: 760px) 36vw, 88vw")}</div>' if p
            else '<div class="page blank" aria-hidden="true"></div>' for p in g)
        out.append(f'<div class="opening">{cells}</div>')
    return f'<div class="zine">{"".join(out)}</div>'


def count_label(sec):
    n = len(sec["photos"])
    word = {"spreads": "spreads", "zine": "pages"}.get(sec.get("kind"), "photographs")
    return f"{n} {word[:-1] if n == 1 else word}"


def peek(sec, base):
    imgs = "".join(f'<img src="{base}photos/{p["file"]}{"-sm" if has_small(p) else ""}.jpg" alt="" loading="lazy">'
                   for p in sec["photos"][:3])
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


def section_html(sec, n, base):
    kind = sec.get("kind", "chapter")
    layout = sec.get("layout") or ("flush" if kind == "flush" else "collage")
    if kind == "chapter" and sec.get("crop", "off") == "off":
        off_centre(sec["photos"], sec["slug"])
    if kind == "chapter" and layout == "zine":
        tone = f' tone-{sec["tone"]}' if sec.get("tone") else ""
        return (f'<section class="section chapter-zine layout-zine{tone}" id="{e(sec["slug"])}" '
                f'aria-labelledby="h-{e(sec["slug"])}"><span class="s-n zine-n">{n}</span>'
                f'{render_zine_chapter(sec, base)}</section>')
    if kind == "spreads":
        inner = render_spreads(sec["photos"], base)
    elif kind == "zine":
        inner = render_zine(sec["photos"], base)
    else:
        inner = render_rows(sec.get("rows") or LAYOUTS[layout](sec["photos"]), base)
    dark = " dark" if kind in ("spreads", "zine") else ""
    intro = f'<p class="s-intro">{e(sec["intro"])}</p>' if sec.get("intro") else ""
    period = f'<span class="s-period">{e(sec["period"])}</span>' if sec.get("period") else ""
    return f"""<section class="section kind-{kind} layout-{layout}{dark}" id="{e(sec['slug'])}" aria-labelledby="h-{e(sec['slug'])}">
  <header class="s-head"><span class="s-n">{n}</span><h2 id="h-{e(sec['slug'])}">{e(sec['title'])}</h2>{period}{intro}</header>
  {inner}
</section>"""


def page(title, body, base, site, description="", home=False, ground=""):
    links = "".join(f'<li><a href="{e(l["url"])}">{e(l["label"])}</a></li>' for l in site.get("links", []))
    mast = "" if home else f"""<header class="masthead">
  <a class="name" href="{base}index.html">{e(site['title'])}</a>
  <nav aria-label="Site"><ul>
    <li><a href="{base}index.html#contents">Contents</a></li>
    <li><a href="#about">About</a></li>
  </ul></nav>
</header>"""
    cover = site["opening"][0] if isinstance(site["opening"], list) else site["opening"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description or site.get('description'))}">
<meta property="og:title" content="{e(title)}">
<meta property="og:image" content="https://{site.get('domain', '')}/photos/{cover['file']}.jpg">
<link rel="preload" href="{base}assets/dela-gothic-one-latin-400-normal.woff2?v={asset_v("dela-gothic-one-latin-400-normal.woff2")}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{base}assets/bodoni-moda-latin-400-normal.woff2?v={asset_v("bodoni-moda-latin-400-normal.woff2")}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{base}assets/schibsted-grotesk-latin-400-normal.woff2?v={asset_v("schibsted-grotesk-latin-400-normal.woff2")}" as="font" type="font/woff2" crossorigin>
<link rel="icon" href="{base}assets/favicon.ico" sizes="any">
<link rel="icon" href="{base}assets/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{base}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{base}assets/style.css?v={asset_v("style.css")}">
</head>
<body class="{'home' if home else 'inner'}{' ground-' + ground if ground else ''}">
<a class="skip" href="#main">Skip to the photographs</a>
{mast}
<main id="main">
{body}
</main>
<footer class="colophon" id="about">
  <h2 class="about-h">About</h2>
  <div class="about">{''.join(f'<p>{e(t)}</p>' for t in site.get('about', []))}</div>
  <ul class="links">{links}</ul>
</footer>
<dialog class="viewer" aria-label="Photograph">
  <button class="v-close" type="button">Close</button>
  <button class="v-prev" type="button" aria-label="Previous photograph">Previous</button>
  <figure><img alt=""><figcaption></figcaption></figure>
  <button class="v-next" type="button" aria-label="Next photograph">Next</button>
</dialog>
<script src="{base}assets/site.js?v={asset_v("site.js")}" defer></script>
</body>
</html>
"""


def cover_html(site, entries):
    ops = site["opening"] if isinstance(site["opening"], list) else [site["opening"]]
    photos = "".join(img_tag(p, "", f"(min-width: 760px) {100 // len(ops)}vw, 100vw", eager=(i == 0),
                             cls="second" if i else "") for i, p in enumerate(ops))
    lab = site.get("cover", {})
    nav = "".join(f'<li><a href="{h}">{e(s["title"])}</a></li>' for s, h in entries[:6])
    kana = f'<p class="kana" lang="ja">{e(lab["kana"])}</p>' if lab.get("kana") else ""
    kana += f'<p class="role">{e(lab["role"])}</p>' if lab.get("role") else ""
    tone = " tone-" + lab["tone"] if lab.get("tone") else ""
    return f"""<section class="cover n{len(ops)}{tone}" aria-label="Introduction">
  <div class="cover-photos">{photos}</div>
  <div class="cover-type">
    <p class="tl">{e(lab.get('top_left'))}</p>
    <nav class="tr" aria-label="Site"><a href="#contents">Contents</a> <a href="#about">About</a></nav>
    <div class="mid"><h1>{e(site['title'])}</h1>{kana}</div>
    {f'<ul class="bl">{nav}</ul>' if lab.get("nav") else ""}
    <p class="br">{e(lab.get('bottom_right'))}</p>
  </div>
</section>"""


def build():
    site = json.loads((CONTENT / "site.json").read_text())
    chapters = [json.loads(p.read_text()) for p in sorted((CONTENT / "chapters").glob("*.json"))]
    chapters = [c for c in chapters if not c.get("draft") and c.get("photos")]
    chapters.sort(key=lambda c: (c.get("order", 999), c["slug"]))

    for p in [DOCS / "index.html", DOCS / "404.html"]:
        p.unlink(missing_ok=True)
    shutil.rmtree(DOCS / "chapters", ignore_errors=True)
    shutil.rmtree(DOCS / "assets", ignore_errors=True)
    (DOCS / "assets").mkdir(parents=True)
    for f in SRC.iterdir():
        shutil.copy(f, DOCS / "assets" / f.name)
    # point the stylesheet's fonts at versioned URLs too
    css = (DOCS / "assets" / "style.css").read_text()
    for f in SRC.glob("*.woff2"):
        css = css.replace(f"url({f.name})", f"url({f.name}?v={asset_v(f.name)})")
    (DOCS / "assets" / "style.css").write_text(css)
    # browsers also ask for /favicon.ico at the root
    if (SRC / "favicon.ico").exists():
        shutil.copy(SRC / "favicon.ico", DOCS / "favicon.ico")
    (DOCS / ".nojekyll").write_text("")
    if site.get("domain"):
        (DOCS / "CNAME").write_text(site["domain"] + "\n")

    sections = [s for s in site["sections"] if s.get("photos")]
    entries = [(s, f"#{s['slug']}") for s in sections] + [(c, f"chapters/{c['slug']}/") for c in chapters]

    # ---- home
    body = [cover_html(site, entries),
            f"""<section class="intro" aria-label="About this site"><p>{e(site['tagline'])}</p></section>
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
    (DOCS / "index.html").write_text(page(site["title"], "\n".join(body), "", site, home=True))

    # ---- chapters
    for idx, c in enumerate(chapters):
        n = len(sections) + idx + 1
        base = "../../"
        if idx == 0:
            prev_href, prev_title = "../../index.html#" + sections[-1]["slug"], sections[-1]["title"]
        else:
            prev_href, prev_title = f"../{chapters[idx - 1]['slug']}/", chapters[idx - 1]["title"]
        nxt = chapters[idx + 1] if idx + 1 < len(chapters) else None
        nav = '<nav class="turn" aria-label="Chapters">'
        nav += f'<a class="back" href="{prev_href}"><span>Previous</span><strong>{e(prev_title)}</strong></a>'
        if nxt:
            nav += f'<a href="../{nxt["slug"]}/"><span>Next, chapter {n + 1}</span><strong>{e(nxt["title"])}</strong></a>'
        else:
            nav += '<a href="../../index.html#contents"><span>All chapters</span><strong>Contents</strong></a>'
        nav += "</nav>"
        body = section_html(c, n, base).replace('class="section', 'class="section chapter', 1) + nav
        (DOCS / "chapters" / c["slug"]).mkdir(parents=True, exist_ok=True)
        (DOCS / "chapters" / c["slug"] / "index.html").write_text(
            page(f"{c['title']} | {site['title']}", body, base, site, c.get("intro", ""),
                 ground=c.get("ground", "")))

    (DOCS / "404.html").write_text(page("Not found | " + site["title"],
        '<section class="missing"><h1>This page isn’t here.</h1><p><a href="/">Go to the contents</a></p></section>', "/", site))
    print(f"Built home + {len(chapters)} chapter page(s) into {DOCS}")


if __name__ == "__main__":
    build()
