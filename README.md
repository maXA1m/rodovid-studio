# rodovid-studio

English | [Українська](README.uk.md) | [Polski](README.pl.md)

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/maXA1m/rodovid-studio?color=3E5566)](https://github.com/maXA1m/rodovid-studio/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

**Open-source, AI-first genealogy studio** for researching your family history in real archives, turning verified records and GEDCOM trees into printable A4 family history books, and building an offline family web atlas you can share with relatives.

> **Why `rodovid-studio`?** Most genealogy tools lock you into a cloud subscription, drop raw tables into dated reports, or lack Central-Eastern European archival tooling. `rodovid-studio` keeps your entire research archive in plain, auditable local JSON, equips coding assistants with parallel research tools, and outputs museum-grade A4 monographs and zero-CDN web atlases.

- **Live demo atlas:** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/)
- **Printable A4 family history books (zero layout drift):** quiet monochrome typography (`IBM Plex Sans`, Arctic Slate & Glacial Ice Blue), wide book margins, full-bleed historical chapter prologues, registry-driven pedigree trees, lifespan timelines, migration maps with geographic uncertainty halos, and **1-command `rodovid quick-book`** monographs from any `.ged` file or case (`en`, `uk`, `pl`).
- **Parallel AI research harness:** file-locked atomic `rodovid patch --auto-ids` (with automatic validator rollback), branch task locks (`rodovid lock`), weakest-link blast-radius wave planning (`rodovid gaps`), respectful archive pacing (`rodovid archives`), and unindexed metric-book column strip slicing (`rodovid scan-triage`).
- **Flagship Ukraine, Poland, Post-USSR & Diaspora pack:** historical jurisdiction-to-archive routing (`e-Arkhiv`, `TsDIAK`, `TsDIAL`, `AGAD`, `Szukaj w Archiwach`, `Geneteka`, **`Pamyat Naroda` / `OBD Memorial`**, **`DuckArchive Inspector`** (`inspector.duckarchive.com`), `PRA.in.ua`, `Ridni.org`, `Open List`, `Yandex Archives`, `Familio`, `VGD`, `FamilySearch`, `Arolsen`, and US/Canada/Brazil/Argentina diaspora portals), cross-script surname/patronymic matrices, and exact Julian ↔ Gregorian dual-date conversion.
- **Grounded in primary evidence:** separates people, sources (`independence_group` copy-chain checks), verbatim transcriptions (`locator_bbox` handwriting crops rendered directly into PDF plates & Web Atlas Lightbox), and links (`supported` vs. `candidate`) with `SHA-256` scan integrity and isolated DNA tooling.
- **Private by default, warm and complete for family:** keep family research in an external private folder (`--dir ~/my-family`) or local `personal/*` branch; living relatives stay fully visible in family books and offline atlases by default (EXIF/GPS stripped automatically; opt-in `--hide-living` for public demos).

## Visual preview

![Printable PDF family chronicle pages preview](docs/assets/pdf-monograph-preview.jpg)

## Quick start

### Option A — 10-second monograph from an existing GEDCOM (`.ged`)

```bash
pip install -e .
rodovid quick-book path/to/family.ged --lang en   # supports en, uk, pl
```

Instantly compiles a print-ready A4 PDF chronicle with your generational tree, lifespan chart, registry directory, and a weakest-link verification roadmap—automatically verified by `rodovid audit-pdf`.

### Option B — Full AI-assisted archival research workspace

> **Keep family data private:** Click **"Use this template" → Create a new repository → Private** instead of forking publicly (public forks on GitHub cannot be made private).

Clone your private repository (or install `rodovid-studio` and scaffold an external `--dir` workspace), open it in your assistant (Antigravity, Claude Code, Codex, or Cursor), and paste:

```text
Read AGENTS.md.
Create a Python virtual environment, upgrade pip, install the project with `pip install -e .`, and run `rodovid install-hooks`.
Run `rodovid init <slug> --lang en` (or `--lang uk` / `--lang pl`) to create a local personal/<slug> workspace,
then start the family intake interview with me in my language.
```

## What's inside

Each domain lives in `skills/` together with its guide (`SKILL.md`), scripts, data catalogs, and co-located JSON locale bundles (`i18n/`):

```text
rodovid-studio/
├── AGENTS.md                   # Agent entry guide and privacy guardrails
├── pyproject.toml              # Package setup and `rodovid` CLI
├── skills/
│   ├── registry/               # Evidence validator, chronology checks, SHA-256 hashing, catalog
│   ├── book_builder/           # Printable A4 PDF engine, quick-book, diagrams, plates, audit-pdf, i18n/
│   ├── family_tree/            # Auto-derived tree, EN/UK/PL kinship explorer, GEDCOM bridge, i18n/
│   ├── web_atlas/              # Offline static web atlas (local fonts, Ctrl+K search, crops, i18n/)
│   ├── dna/                    # Optional isolated DNA clustering, segment overlaps & private briefs
│   └── research/               # Multi-agent harness, post-USSR/CEE/Diaspora portals, scan-triage, dates
├── engine/                     # Shared CLI, constants, JSON i18n loader, privacy checker, IBM Plex Sans
├── cases/
│   ├── _template/              # Empty English starter case
│   ├── _template_uk/           # Empty Ukrainian starter case
│   └── _template_pl/           # Empty Polish starter case
└── examples/
    └── sample-family/          # 100% fictional family powering the live demo
```

## Useful commands

```bash
rodovid init --dir ~/my-family --lang en --title "Family" # Standalone private workspace (or `init <slug>`)
rodovid quick-book path/to/tree.ged --lang en             # 1-command A4 monograph + verification plan (en|uk|pl)
rodovid validate <case_dir> --hashes                      # Check records, chronology, independence_group & SHA-256
rodovid patch <case_dir> delta.json --auto-ids            # Parallel-agent safe atomic delta patch with rollback
rodovid lock claim <case_dir> L0001 --owner agent-1       # Coordinate parallel subagents across branches
rodovid gaps <case_dir>                                   # Rank weakest links by blast radius & plan next wave
rodovid archives check https://pamyat-naroda.ru           # Check archive access mode & pacing rules
rodovid jurisdiction --region "Podolia" --year 1895       # Historical jurisdiction -> modern archive custodian router
rodovid name-variants "Ковальський" --given "Іван"        # Cross-script surname, given-name & patronymic matrix
rodovid dates 1896-10-14 --from julian                    # Exact Julian <-> Gregorian dual-calendar conversion
rodovid scan-triage scans/book.pdf --out /tmp/triage      # Slice unindexed scans into ruler-marked column strips
rodovid hash-scan <case_dir> scans/record.png             # Prepare a 6-field scan entry for sources.json
rodovid evidence-catalog <case_dir>                       # Export a pure-fact and scan index
rodovid audit-pdf <case_dir>/exports/<book>.pdf           # Verify PDF page fill, margins & editorial rules
rodovid build-site <case_dir> [--lang pl] [--hide-living] # Build the offline web atlas in web/
rodovid gedcom export <case_dir> exports/family.ged       # Export or import GEDCOM 5.5.1 / 7.0 (.ged) trees
rodovid kinship <case_dir> P0001 P0007                    # Resolve EN/UK/PL kinship title & weakest link
rodovid check-privacy                                     # Verify zero private leaks & i18n/template parity
rodovid self-test --strict-main                           # Run the full test & deterministic eval suite
```

## Languages & Easy Localization

- **3 built-in starter languages:** English (`en`), Ukrainian (`uk`), and Polish (`pl`)—complete with starter templates (`cases/_template/`, `cases/_template_uk/`, `cases/_template_pl/`), localized `quick-book` PDFs, traditional kinship terms (e.g., Ukrainian `вуйко`/`стрийко`, Polish `wuj`/`stryj`/`brat stryjeczny`), dual-calendar months, and Web Atlas UI.
- **Zero-code language extension:** all localized strings live in co-located JSON files next to their modules (`engine/i18n/`, `skills/book_builder/i18n/`, `skills/family_tree/i18n/`, `skills/family_tree/i18n/kinship/`, `skills/web_atlas/i18n/`, `skills/research/data/date_locales.json`), automatically checked for key parity by `rodovid check-privacy`.
- `IBM Plex Sans` covers Latin (including Polish diacritics) and Cyrillic scripts out of the box (drop a matching TTF into `engine/fonts/` for Greek, Hebrew, Arabic, or CJK).

## Privacy

`.gitignore` on `main` excludes every personal folder under `cases/*` (except the three empty templates) along with scans, raw DNA exports, PDFs, and built websites. Run `rodovid install-hooks` to block accidental pushes of `personal/*` branches to public remotes (opt in your own private template backup remote once with `git config rodovid.privateRemote origin`). See [SECURITY.md](SECURITY.md).

## License

Code, templates, example case, and documentation are released under the [MIT License](LICENSE), `Copyright (c) 2026 Max Mironenko`. Any family data you add stays private and belongs to you. Fonts are `IBM Plex Sans` under SIL OFL 1.1 (`engine/fonts/OFL.txt`).
