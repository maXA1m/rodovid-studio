# Changelog

All notable changes to `rodovid-studio` are documented in this file.

## [1.1.0] — Parallel AI Research, CEE/Post-USSR Pack, Quick-Book & Trilingual JSON i18n

### Parallel Multi-Agent Research & Evidence Hardening
- **Atomic delta patching & locks:** added `rodovid patch <case> delta.json --auto-ids` (file-locked staging, `$temp_id` allocation, full validation & rollback on error) and `rodovid lock claim|release|list` for multi-agent coordination.
- **Weakest-link planning & archive pacing:** added `rodovid gaps` (ranks unproven links by upstream ancestor blast radius, skips already-logged searches and active locks) and `rodovid archives check|list` with curated portal access/pacing rules.
- **Evidence integrity & chronology:** added `independence_group` copy-chain checks, normalized `locator_bbox` claim coordinates, biological chronology checks (`impossible_lifespan`, `impossible_parent_age`, `posthumous_parent_gap`), and automatic EXIF/GPS stripping on exported JPEGs.
- **External private workspaces & family-first privacy:** added `rodovid init --dir <path>` for standalone private directories outside the engine checkout; kept full living relatives' names/dates visible by default in family books and atlases with an opt-in `--hide-living` flag for public demos.

### Flagship Ukraine, Poland, Post-USSR & Diaspora Pack
- **Historical jurisdiction router (`rodovid jurisdiction`):** routes pre-1918 Ukrainian gubernias, Eastern Galicia, Volhynia, Bukovina/Transcarpathia, Congress/Partition Poland, WWII/repressions, post-USSR archives, and Americas diaspora regions to modern custodians.
- **Post-USSR & DuckArchive portals:** added `Pamyat Naroda` (`pamyat-naroda.ru`, `obd-memorial.ru`, `podvignaroda.ru`), `DuckArchive Inspector` (`https://inspector.duckarchive.com/en`), `PRA.in.ua`, `Ridni.org`, `Open List / Memorial`, `Yandex Archives`, `Familio`, and `VGD Forum` to `archives_catalog.json` and `cee_jurisdictions.json`.
- **Cross-script name matrix & dual-calendar dates:** added `rodovid name-variants` (Ukrainian, pre-1918 Cyrillic, KMU, Polish, German/Austrian, Latin, phonetic diaspora spellings + given names & patronymics) and `rodovid dates` (exact JDN Julian ↔ Gregorian conversion across EN/UK/PL).
- **Unindexed metric-book triage (`rodovid scan-triage`):** slices dense multi-page scans/PDFs into ruler-marked column contact sheets for fast AI transcription and `locator_bbox` capture.

### Books, Web Atlas & Trilingual JSON Localization (`en`, `uk`, `pl`)
- **One-command monographs (`rodovid quick-book`):** compiles a Palette 4 A4 PDF chronicle directly from any `.ged` file or case directory with `audit-pdf` verification.
- **Registry-driven book bridge & Web Atlas upgrades:** added `rail_tree_from_registry`, `lifespan_chart_from_registry`, `plate_from_claim`, migration map geographic uncertainty halos, Web Atlas `locator_bbox` Lightbox crops, and interactive EN/UK/PL kinship & weakest-link exploration (`rodovid kinship`, `tree_explorer.js`).
- **Externalized JSON i18n & Polish (`pl`) support:** moved all hardcoded locale strings out of Python & JS into co-located `i18n/<lang>.json` bundles (`engine/i18n/`, `skills/book_builder/i18n/`, `skills/family_tree/i18n/`, `skills/family_tree/i18n/kinship/`, `skills/web_atlas/i18n/`, `skills/research/data/date_locales.json`), centralized shared domain constants in `engine/constants.py`, added `README.pl.md` and `cases/_template_pl/`, and added `docs/assets/social-preview.png`.
- **Windows hook reliability:** fixed `pre-push` Python discovery in `engine/hooks.py` to check worktree common `.venv` paths and skip the Windows Store `python3` alias stub.

## [1.0.0] — Initial Public Release

### Architecture & Skills Registry
- Organized the studio into a skills-first plugin architecture (`plugin.json`, `.agents/skills.json`, `skills/<feature>/SKILL.md`) covering `registry`, `book_builder`, `family_tree`, `web_atlas`, `dna`, and `research`.
- Added `pyproject.toml` and unified `rodovid` CLI (`init`, `validate`, `hash-scan`, `evidence-catalog`, `build-site`, `audit-pdf`, `gedcom`, `dna-*`, `check-privacy`, `install-hooks`, `self-test`).

### Features
- **Clean-room English Registry (`skills/registry/`):** native structural validator with actionable `fix_hint` output, `SHA-256` scan hashing, permissive JSON Schema (`additionalProperties: true`), and evidence catalog exporter.
- **Modular Editorial Book Builder (`skills/book_builder/`):** split into `styles`, `layout`, `diagrams`, `prologues`, and `audit_pdf` (`IBM Plex Sans`, Arctic Slate & Glacial Ice Blue palette, 210 mm full-bleed prologues, collision-free trees, lifespans, convergence graphs, and global/Ukraine migration maps).
- **Isolated Family Tree & GEDCOM Bridge (`skills/family_tree/`):** auto-derives web trees directly from `data/people.json` + `data/links.json`, provides an isolated interactive Tree Explorer widget, and supports GEDCOM 5.5.1 / 7.0 import and export.
- **Offline Interactive Web Atlas (`skills/web_atlas/`):** zero-CDN static site generator with local fonts, Bento metrics, `Ctrl+K` instant search, native `<dialog>` lightbox, bilingual `en`/`uk` UI, and automatic DNA source filtering.
- **Isolated DNA Toolkit (`skills/dna/`):** shared-match clustering, chromosome segment triangulation overlaps, and cross-platform `IBM Plex Sans` private DNA briefs.
- **Fictional Showcase & GitHub Pages (`examples/sample-family/`):** 100% synthetic 6-generation reference case with automated GitHub Pages preview.
