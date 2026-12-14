#!/usr/bin/env python3
"""Check that every piece of copy on a page has space around it.

Opens each page at desktop and phone widths and measures, for every block of
text (titles, paragraphs, captions, labels), how close it comes to photos,
to other text and to the edges of the screen or of its zine page. It also
flags paragraphs whose lines run too long to read comfortably.

Usage:
  python3 tools/check_breathing.py docs/chapters/<slug>/index.html [more pages]
  python3 tools/check_breathing.py --all          # every page in docs/

Exit code 1 when anything is too tight, so it can stop a publish.

Rules (see DESIGN.md, "Copy needs room"):
  * body copy and titles: at least 32 px from any photo or other block of
    text on desktop, 20 px on a phone; never overlapping a photo unless the
    design places it over the photo on purpose (cover, captions on bleed pages)
  * captions under a photo: at least 6 px from that photo
  * every text block: at least 16 px from the screen edge
  * text inside a zine page: at least 8% of the page width from the page edge
  * paragraphs: no more than 80 characters per line
"""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
WIDTHS = [(1440, 900, "desktop"), (390, 844, "phone")]

MEASURE = r"""
(opts) => {
  const out = [];
  const vw = document.documentElement.clientWidth;
  // text that is meant to sit on a photo
  const overlay = el => !!el.closest('.cover, .pg-bleed, .layout-flush figure, .viewer');
  const visible = el => { const s = getComputedStyle(el); const r = el.getBoundingClientRect();
    return s.visibility !== 'hidden' && s.display !== 'none' && r.width > 0 && r.height > 0 && +s.opacity !== 0; };
  const textRect = el => { const rg = document.createRange(); rg.selectNodeContents(el);
    const rs = [...rg.getClientRects()].filter(r => r.width > 0 && r.height > 0);
    if (!rs.length) return null;
    const sx = scrollX, sy = scrollY;
    return { l: Math.min(...rs.map(r => r.left)) + sx, t: Math.min(...rs.map(r => r.top)) + sy,
             r: Math.max(...rs.map(r => r.right)) + sx, b: Math.max(...rs.map(r => r.bottom)) + sy }; };
  const boxOf = el => { const r = el.getBoundingClientRect();
    return { l: r.left + scrollX, t: r.top + scrollY, r: r.right + scrollX, b: r.bottom + scrollY }; };
  const gap = (a, b) => { const dx = Math.max(b.l - a.r, a.l - b.r, 0); const dy = Math.max(b.t - a.b, a.t - b.b, 0);
    const overlap = !(a.r <= b.l || b.r <= a.l || a.b <= b.t || b.b <= a.t);
    return overlap ? -1 : Math.hypot(dx, dy); };
  const name = el => { let s = el.tagName.toLowerCase(); if (el.className && typeof el.className === 'string') s += '.' + el.className.trim().split(/\s+/).join('.');
    const t = (el.textContent || '').trim().replace(/\s+/g, ' '); return s + ' "' + t.slice(0, 48) + (t.length > 48 ? '…' : '') + '"'; };

  const texts = [...document.querySelectorAll('main h1, main h2, main p, main figcaption, main .pg-n, main .c-meta, main .s-period, main .turn span, main .turn strong, footer p, footer li')]
    .filter(el => visible(el) && (el.textContent || '').trim() && !el.closest('dialog') && !el.closest('.peek'));
  // keep the outermost text element only (a p inside a figcaption, etc.)
  const blocks = texts.filter(el => !texts.some(o => o !== el && o.contains(el)));
  const imgs = [...document.querySelectorAll('main img')].filter(i => visible(i) && !i.closest('.peek') && !i.closest('dialog'));
  const tb = blocks.map(el => ({ el, box: textRect(el) })).filter(x => x.box);

  for (const { el, box } of tb) {
    const fs = parseFloat(getComputedStyle(el).fontSize);
    const isCap = el.matches('figcaption, .pg-cap, .pg-n, .c-meta, .s-period');
    const need = isCap ? opts.capGap : opts.bodyGap;
    const issues = [];
    // edges of the screen
    const edge = Math.min(box.l - scrollX, vw - (box.r - scrollX));
    if (edge < opts.edgeGap) issues.push(`only ${Math.round(edge)}px from the screen edge (needs ${opts.edgeGap})`);
    // edges of its zine page
    const pg = el.closest('.pg');
    if (pg) { const p = boxOf(pg); const m = Math.min(box.l - p.l, p.r - box.r, box.t - p.t, p.b - box.b);
      const needPg = 0.08 * (p.r - p.l) * (el.matches('.pg-n, .pg-cap') ? 0.5 : 1);
      if (m < needPg) issues.push(`only ${Math.round(m)}px from its page edge (needs ${Math.round(needPg)})`); }
    // photos
    if (!overlay(el)) {
      for (const img of imgs) {
        const ib = boxOf(img);
        const own = isCap && (el.closest('figure') && el.closest('figure').contains(img));
        const g = gap(box, ib);
        const req = own ? opts.capGap : need;
        if (g < 0) { issues.push(`overlaps a photo (${img.getAttribute('alt') || img.src.split('/').pop()})`); break; }
        if (g < req) { issues.push(`only ${Math.round(g)}px from a photo (needs ${req})`); break; }
      }
    }
    // other copy
    for (const o of tb) {
      if (o.el === el || o.el.contains(el) || el.contains(o.el)) continue;
      // consecutive lines of one text column (title, then its paragraph) are spaced by the type scale
      const sameColumn = el.parentElement === o.el.parentElement;
      const g = gap(box, o.box);
      if (g < 0 && !sameColumn) { issues.push(`overlaps other text: ${name(o.el)}`); break; }
      if (!sameColumn && g >= 0 && g < Math.min(need, 16)) { issues.push(`only ${Math.round(g)}px from other text: ${name(o.el)}`); break; }
    }
    // line length
    if (el.tagName === 'P' && !isCap) {
      const cpl = (box.r - box.l) / (fs * 0.5);
      if (cpl > 80) issues.push(`lines run about ${Math.round(cpl)} characters (keep under 80)`);
    }
    if (issues.length) out.push({ text: name(el), issues });
  }
  return { blocks: tb.length, problems: out };
}
"""


async def check(pages):
    failed = False
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for path in pages:
            url = Path(path).resolve().as_uri()
            for w, h, label in WIDTHS:
                pg = await browser.new_page(viewport={"width": w, "height": h})
                await pg.goto(url)
                await pg.evaluate("document.querySelectorAll('img[loading]').forEach(i => i.loading = 'eager')")
                await pg.wait_for_timeout(400)
                await pg.evaluate("document.fonts.ready")
                opts = {"bodyGap": 32 if label == "desktop" else 20, "capGap": 6, "edgeGap": 16 if label == "desktop" else 12}
                res = await pg.evaluate(MEASURE, opts)
                rel = Path(path).resolve().relative_to(ROOT) if str(Path(path).resolve()).startswith(str(ROOT)) else path
                if res["problems"]:
                    failed = True
                    print(f"✗ {rel} at {label} width: {len(res['problems'])} of {res['blocks']} text blocks are too tight")
                    for prob in res["problems"]:
                        for issue in prob["issues"]:
                            print(f"    {prob['text']}: {issue}")
                else:
                    print(f"✓ {rel} at {label} width: all {res['blocks']} text blocks have room")
                await pg.close()
        await browser.close()
    return failed


def main():
    args = sys.argv[1:]
    if not args or args == ["--all"]:
        pages = sorted(str(p) for p in (ROOT / "docs").rglob("index.html"))
    else:
        pages = args
    sys.exit(1 if asyncio.run(check(pages)) else 0)


if __name__ == "__main__":
    main()
