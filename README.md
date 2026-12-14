# mariamerkulova.com

Maria Merkulova's photography archive, served by GitHub Pages from the `docs/` folder.

## How it is put together

- `content/site.json` holds the home page: the opening photograph, the About text, and the three original sections in order (Fashion, Washington DC press work, the Abu Dhabi zine).
- `content/chapters/*.json` holds one file per life chapter. Each lists its photos and, optionally, hand-written `rows`; without rows the layout is worked out from the photos' shapes.
- `tools/process_batch.py` turns a folder of photos into web copies in `docs/photos/<slug>/`, removing all metadata (GPS included) and leaving the originals untouched.
- `build.py` writes every page into `docs/`. Run it after any change to `content/` or `src/`.

## Adding a chapter by hand

```
python3 tools/process_batch.py "/path/to/batch" --slug lisbon-2026
# write content/chapters/04-lisbon-2026.json from docs/photos/lisbon-2026/manifest.json
python3 build.py
git add -A && git commit -m "Add chapter: Lisbon" && git push
```

A chapter file looks like this:

```json
{
  "order": 4,
  "slug": "lisbon-2026",
  "title": "Lisbon",
  "period": "2024–2026",
  "note": "Photographs",
  "intro": "One or two sentences in Maria's words.",
  "photos": [{"file": "lisbon-2026/lisbon-2026-01", "w": 1600, "h": 2400, "alt": "…", "caption": ""}]
}
```

Row types for hand layouts: `full`, `wide` (side left/right), `single` (side left/right, caption beside), `pair` (optional `stagger`), `trio`, and `text`.

Set `"draft": true` on a chapter to keep it out of the build.
