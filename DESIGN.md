# Maria Merkulova — Photographs: Design Language

The design language of mariamerkulova.com. Every chapter and every change is composed against this file, with the design-superpowers plugin (`/design` to compose, `/design-review` to check). Values here are the real ones in `src/style.css`; change both together.

## 1. Visual Theme

A personal archive of photographs, not a sales site. White page, black type, the photographs doing the talking. Two references set the tone: Lola Fechino's portfolio (full-screen cover with the name set large over the photograph, fashion laid edge to edge, photos touching) and the Creme Curated editorial (white space, loose placement, printed matter shown as objects on black). Chapters of Maria's life are laid out as a printed zine: spreads of pages lying on a table.

Mood words: quiet, editorial, printed, slightly imperfect. Crops are deliberately a little off-centre, so pages feel hand-made rather than templated.

## 2. Color Palette

### Neutral scale (paper ground, the default)
| Token | Value | Use |
|---|---|---|
| `--paper` | `#ffffff` | page background |
| `--ink` | `#000000` | type |
| `--quiet` | `#6f6f6f` | captions, labels, page numbers |
| `--rule` | `#e2e2e2` | hairlines in the contents list |
| `--canvas` | `#ededea` | the "table" a zine chapter lies on |
| `--page` | `#ffffff` | a zine page |

### Night (printed matter shown as objects)
| Token | Value | Use |
|---|---|---|
| `--night` | `#000000` | band behind tearsheets and spreads |
| `--night-ink` | `#f1f1f1` | type on night |
| `--night-quiet` | `#9a9a9a` | captions on night |

### Off-black ground (a chapter may choose it: `"ground": "off-black"`)
| Token | Value |
|---|---|
| `--paper` / `--canvas` | `#121211` |
| `--page` | `#1a1a19` |
| `--ink` | `#ebe9e4` |
| `--quiet` | `#8d8b85` |
| `--rule` | `#2b2b29` |

### Semantic
`--focus: #2a5bd7` for keyboard focus only. No other accent colour: the photographs supply the colour.

## 3. Typography

| Role | Face | Size | Notes |
|---|---|---|---|
| Name on the cover | Dela Gothic One 400, uppercase | `clamp(2.6rem, 9.4vw, 11rem)`; 10.8vw on phones, 11vw on upright tablets | only for the name, the role line under it and the masthead name |
| Role line ("Photographer") | Dela Gothic One, uppercase | `clamp(0.95rem, 1.5vw, 1.5rem)` | tracking 0.04em |
| Section and chapter titles | Bodoni Moda 400 | `clamp(2.4rem, 6vw, 6rem)`; in a zine `clamp(2rem, 4.2vw, 3.8rem)` | line-height 1 |
| Contents entries | Bodoni Moda 400 | `clamp(2rem, 5.6vw, 5.5rem)` | italic on hover |
| Introduction lines | Bodoni Moda 400 | `clamp(1.35rem, 2.4vw, 2.1rem)` | |
| Body copy | Schibsted Grotesk 400 | 1rem / 1.55; zine intro `clamp(0.95rem, 1.15vw, 1.0625rem)` / 1.6 | max 30–34em per line |
| Captions, labels, page numbers | Schibsted Grotesk 400 | 0.6875–0.8125rem | `--quiet` colour |
| Japanese (when used) | Hiragino Sans / Noto Sans JP, regular weight only | — | never bold, never a high-contrast face |

Labels are sentence case. No tracked capitals as eyebrows, no monospace labels.

## 4. Components

- **Cover**: one photograph, full screen everywhere. Desktop and landscape tablets: landscape framing, name and role centred and lowered 140px. Phones: the whole face upright, name and role centred on the neck, 9% of the screen height above the bottom. Upright tablets (600–1199px, portrait): the photo fills the top 73%, the name sits left-aligned on a white band below it. Small labels in the corners invert against the photo.
- **Contents list**: numbered (chapters are a real sequence), serif titles, note and count on the right, three-photo peek on hover.
- **Flush grid** (fashion): pairs at 4:5, trios at 2:3, edge to edge, no gaps; full-width "zoomed" close crops at 16:9.
- **Print band**: tearsheets and spreads as objects on `--night`, label "In print".
- **Zine spread** (chapters): two A-ratio pages (1 : 1.414) side by side with a spine shadow, on `--canvas`. Page kinds: `text`, `bleed`, `inset`, `small`, `stack`, `stamp` (one small photo alone mid-page, the place for low-resolution files; a landscape keeps its 3:2 shape), `blank`; a landscape can run across a `full` spread.
- **Collage band**: photos floating at different sizes on white, some running off the page edge (the earlier chapter style, still available).
- **Favicon**: a white M in Dela Gothic One on black, the same face as the name on the cover.
- **Viewer**: full-screen photo on the page colour, arrow keys move within the section.

## 5. Layout

- 12-column grid, gutters `--gap: clamp(10px, 1.4vw, 20px)`, page margin `--pad: clamp(16px, 3.2vw, 48px)`.
- Vertical rhythm between sections `--space: clamp(64px, 11vw, 168px)`; between zine spreads `clamp(48px, 8vw, 128px)`.
- Zine page margins: `inset` photos sit 11% / 13% / 17% / 13% from the page edges; `small` photos 12% from the right and 13% from the bottom; text pages leave 14–18% on every side.

### Crops: slightly off-centre
Every chapter photo gets a small zoom (5–12%) and an uneven shift (1.2–3.2% across, 0.8–2.6% down or up), different for each photo and repeatable for the same chapter (`"crop": "off"`, the default). A photo can opt out with `"straight": true`, and a chapter with `"crop": "straight"`.

### Copy needs room
Every block of text must have space to breathe. Checked automatically by `tools/check_breathing.py` at 1440px and 390px:
- body copy and titles at least 32px (desktop) / 20px (phone) from any photo or other text block, and never on top of a photo unless the design deliberately places it there (cover, captions on bleed pages);
- captions at least 6px from their own photo;
- everything at least 16px (desktop) / 12px (phone) from the screen edge, and at least 8% of the page width from the edge of a zine page;
- paragraphs no longer than 80 characters per line.
A chapter is not published while this check reports a problem.

## 6. Depth

Flat. The only shadows are physical ones: the spine shadow inside a zine spread and the soft shadow under a spread lying on the canvas. No card shadows, no rounded corners anywhere.

## 7. Do's and Don'ts

### Do
- Let one photograph lead each spread; leave pages blank when the sequence needs a pause.
- Keep black-and-white and colour chapters consistent within themselves.
- Write chapter copy in Maria's own words, in full connected sentences.

### Don't
- Don't put text on a photo except where the components above allow it.
- Don't centre crops perfectly in chapters; don't crop faces at the eyes.
- Don't invent dates, places or captions; ask Maria.
- Don't add colours, typefaces or new components without updating this file.

## 8. Responsive

| Breakpoint | Change |
|---|---|
| 600–1199px, portrait | Cover: photo above, name on a white band below; bottom corner labels hidden. |
| < 760px | Cover shows the whole face upright, name on the neck; corner labels at the bottom hidden. Grids collapse to one column (flush pairs stay two-up). Zine spreads stack as single pages; blank pages are dropped; full spreads become 1.414:1. Collage pieces alternate left and right at 4/6 width. |
| ≥ 760px | The layouts as described above. |

## 9. Agent Prompt Guide

When laying out a new chapter:
1. Ask Maria the four questions: black-and-white or colour; paper or off-black ground; a description (her words) or none; standard zine layout or an experiment.
2. Default composition: `"layout": "zine"`, `"crop": "off"`, `"ground": "paper"`. Opening spread is the text page plus the strongest photo.
3. For an experiment, run `/creative` for two or three directions within this file's tokens, show them, and write the chosen one as explicit `"spreads"` (or rows for collage, flush or magazine).
4. Run `/design-review` (Visual Quality Inspector, UX Critic, A11y Auditor) on screenshots at 1440px and 390px, and `python3 tools/check_breathing.py` on the chapter page. Fix every P0–P1 finding and every breathing failure before publishing.
