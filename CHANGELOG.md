# Changelog

All notable changes to `rodovid-studio` are documented in this file.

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
