---
name: web-atlas
description: >-
  Generate and QA self-contained offline interactive family web atlases
  (local IBM Plex Sans fonts, Bento metrics, Family Tree Explorer, full-bleed
  historical prologue carousel, Ctrl+K instant search, native dialog lightbox,
  and i18n). Use when configuring web_config.json, adding UI languages, or
  building cases/<slug>/web/.
---

# Web Atlas Skill

Builds a zero-dependency, offline static HTML/CSS/JS family atlas into `cases/<slug>/web/` (gitignored).

## 1. Key Behavior
- **Zero external requests:** bundles `IBM Plex Sans` TTFs into `web/fonts/` and optimizes images locally into `web/assets/`.
- **Single source of truth for the family tree:** if `web_config.json` omits `"tree"` (or leaves it empty `{}`), `build_site.py` automatically derives the generational tree from `data/people.json` + `data/links.json` via `skills.family_tree.derive_tree_from_registry()` and mounts `skills/family_tree/explorer/tree_explorer.js`. Explicit `"tree"` blocks in `web_config.json` override the auto-derived tree.
- **Privacy filtering:** `exclude_source_keywords` in `web_config.json` (default `["dna", "private"]`) strips sensitive sources before writing `index.html`.
- **i18n:** UI strings live in `skills/web_atlas/i18n/` (`en.json`, `uk.json`). Set `"lang"` in `web_config.json`; add a new language by adding `<lang>.json` with the exact keys of `en.json`.

## 2. `web_config.json` Schema (Permissive)
```json
{
  "lang": "en",
  "title": "Family Name",
  "subtitle": "Branches, regions, and period covered.",
  "book_labels": { "main_book": "Main Chronicle" },
  "books_pdf": [{ "label": "Family Chronicle (PDF)", "file": "Family_Chronicle_rev1.pdf" }],
  "exclude_source_keywords": ["dna", "private"],
  "tree": {},
  "gallery": [],
  "medals": []
}
```

## 3. Commands & Visual QA
```bash
# Build offline web atlas into cases/<slug>/web/ (or --out custom_dir)
rodovid build-site cases/<slug>
```
Verify:
- Local `IBM Plex Sans` fonts load from `web/fonts/`.
- Empty sections hide cleanly when no items exist.
- All images load (`naturalWidth > 0`), Ctrl+K search navigates smoothly, Lightbox arrow keys work, and excluded DNA/private sources do not appear.
