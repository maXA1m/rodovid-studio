---
name: book-builder
description: >-
  Author, typeset, and QA minimalist editorial PDF monographs and historical
  prologues (`IBM Plex Sans`, Palette 4 Arctic Slate & Glacial Ice Blue). Use
  when creating or updating book scripts, archival plates, vector diagrams,
  historical context prologues (`--with-history`), or running post-build PDF QA.
---

# Book Builder Skill

Typesets minimalist documentary PDF monographs from `cases/<slug>/books/*.py` using `skills.book_builder`.

## 1. Editorial Principles
- Write warm, clear, literary-documentary prose accessible to relatives with no genealogy background.
- **Zero internal jargon or AI clutter in final PDFs:** never print design-system names, verification formulas, raw record IDs (`P0001`, `S0011`, `DGS ...`), or inline archive shelfmarks inside narrative prose. Place exact citations under Appendix plates or in the final Sources list.
- **No AI symbols:** avoid `→`, `×`, `|`, and `[HYPOTHESIS]` in prose, headings, trees, and tables.
- **Narrative order:** closest fully proven generations first, moving deeper into earlier centuries; separate unproven working hypotheses clearly in a dedicated closing section or ice-blue callout.
- Respect all family-specific restrictions in `cases/<slug>/editorial_rules.md` (language, naming, excluded topics such as DNA or unverified rumors).

## 2. Visual System (Palette 4 — Zero Green)
- **Layout:** `28 mm` book margins, generous `#FFFFFF` whitespace, zero header/footer rules, zero gray gallery boxes.
- **Typeface (`engine/fonts/IBMPlexSans-*.ttf`, SIL OFL 1.1):**
  - Cover & `h1`: `IBM Plex Sans Light` (`300`)
  - Subheadings (`h2`), table headers, quiet kickers: `IBM Plex Sans Medium` (`500`)
  - Body text: `IBM Plex Sans Regular` (`400`), **unified `9.9 pt`** across both main chapters and historical prologues
  - Captions & quotes: `IBM Plex Sans Italic` (`400i`)
- **Colors:** headings `#1D1D1F`, body `#2F3236`, muted `#767B82`, hairlines `#E3E7EB`, primary accent `#3E5566` (Arctic Slate), hypotheses `#6B95B5` / `#F2F7FB` / `#DCEAF5` (Glacial Ice Blue), neutral surface `#F7F9FB`.

## 3. Historical Context Prologues (`--with-history`)
Keep history strictly separated from family biography as a **strictly 1.00-page** opening prologue before a chapter.
1. **Two editions from one script:** base chronicle (`<book>_revN.pdf`) and extended edition (`--with-history`, loading `cases/<slug>/history_blocks/*.json` where `"approved_by_user": true`).
2. **Mandatory 4-step owner approval:**
   - Share a review brief (draft prose, `Myth & Fact`, 1–2 `Meanwhile` options, clickable academic/archival sources, and 2–3 public-domain image candidates).
   - Let the owner edit/select.
   - Save approved JSON in `cases/<slug>/history_blocks/` and verified image in `cases/<slug>/history_assets/`.
   - Rebuild with `--with-history` and visually inspect the rendered PNG via `pymupdf`.
3. **Layouts:** `"layout": "full"` for edge-to-edge `210 mm` landscape banners with optional vector map `callouts`; `"layout": "side_by_side"` for vertical documents.

## 4. Python API (`from skills.book_builder import ...`)
Always call `set_case_dir(CASE_DIR)` before loading images or history blocks.
- **Typography & layout (`styles.py`, `layout.py`):** `make_styles`, `make_page_decorator`, `minimal_table`, `quiet_note`, `gallery_plate` (Glacial Ice Band `highlight_boxes`, `show_ref=False` in prose), `gallery_plate_side`, `gallery_plate_pair`, `medals_showcase`.
- **Vector diagrams (`diagrams.py`):** `make_rail_tree`, `make_lifespan_chart` (use `open_end=True` for "after YYYY" instead of faking death dates), `make_convergence_graph`, `make_migration_map` (auto-detects Ukraine or global graticule; pass `border_lonlat` for custom regions and `uncertainty_km` / `approx=True` on pins for dashed Glacial Ice geographic uncertainty halos).
- **Registry-driven helpers (`registry_bridge.py`, `quick_book.py`):** `rail_tree_from_registry`, `lifespan_chart_from_registry`, `plate_from_claim` (auto-crops & highlights `claims.json` `locator_bbox`), and `rodovid quick-book <tree.ged|case_dir>` for instant A4 monographs without writing Python boilerplate.
- **Prologues (`prologues.py`):** `load_approved_history_blocks`, `render_history_prologue`.

## 5. Mandatory Post-Build PDF Audit
Run immediately after every PDF build:
```bash
rodovid audit-pdf cases/<slug>/exports/<book>.pdf --render-flagged /tmp/pdf_qa
```
- Every narrative/document page must clear `>= 65%` vertical fill (excluding intentional cover/closing pages) with zero raw IDs, zero AI symbols, and zero green ink.
- **Resolution policy:** fix sparse pages by **preferring meaningful, verified content** (archival scans, verbatim excerpts, biographical facts, collateral notes, or grounded historical context) over cutting good prose—strictly without AI filler or cluttered micro-boxes.
