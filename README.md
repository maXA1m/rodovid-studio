# rodovid-studio

English | [Українська](README.uk.md) | [Polski](README.pl.md)

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/maXA1m/rodovid-studio?color=3E5566)](https://github.com/maXA1m/rodovid-studio/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

Free, open-source genealogy studio for researching your family history with an AI assistant, turning archival records and GEDCOM trees into printable A4 family history books, and creating an offline family atlas you can share with relatives.

Most genealogy platforms lock your tree behind a subscription, export dated tables, and offer little help with Central and Eastern European archives. Rodovid Studio keeps your entire archive locally on your computer, pairs coding assistants with real archival research tools, and produces clean, book-quality chronicles and offline family websites.

- **Live demo atlas:** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/)
- **Printable heirloom books:** quiet monochrome typography, wide book margins, full-page historical chapter prologues, generational trees, lifespan timelines, migration maps, and instant A4 monographs from any GEDCOM file.
- **AI-assisted archival research:** coordinate research across branches without losing track of sources, slice dense unindexed parish books for easier reading, and prioritize the weakest links in your tree first.
- **Built for Ukraine, Poland, Post-USSR, and Diaspora archives:** routes historical regions to modern custodians across Ukrainian state archives, Polish state archives and Geneteka, Pamyat Naroda, DuckArchive Inspector, PRA, Ridni, Open List, Yandex Archives, Familio, VGD, FamilySearch, Arolsen, and Americas immigration portals, alongside cross-script surname matrices and exact Julian-to-Gregorian date conversion.
- **Grounded in primary evidence:** separates people, archival sources, verbatim transcriptions, and family relationships, verifies every scan against corruption, and embeds cropped handwriting highlights right into your book and web atlas.
- **Private by default, warm and complete for family:** keep personal research in a standalone local folder or private branch; living relatives stay fully visible in your family books and offline atlas while GPS photo metadata is stripped automatically and an optional privacy mode masks living people for public demos.

## Visual preview

![Printable PDF family chronicle pages preview](docs/assets/pdf-monograph-preview.jpg)

## Quick start

### Option A — Build an A4 chronicle in seconds from an existing GEDCOM tree

```bash
pip install -e .
rodovid quick-book path/to/family.ged --lang en
```

This creates a print-ready A4 PDF chronicle with your generational tree, lifespan chart, family directory, and a step-by-step verification roadmap in English, Ukrainian, or Polish.

### Option B — Start a full AI-assisted research studio

> **Keep family data private:** Click **Use this template → Create a new repository → Private** instead of forking publicly, because public forks on GitHub cannot be switched to private later.

Clone your private repository, open it in Antigravity, Claude Code, Codex, or Cursor, and paste:

```text
Read AGENTS.md.
Create a Python virtual environment, upgrade pip, install the project with `pip install -e .`, and run `rodovid install-hooks`.
Run `rodovid init <slug> --lang en` (or `--lang uk` / `--lang pl`) to create a local personal/<slug> workspace,
then start the family intake interview with me in my language.
```

## What's inside

```text
rodovid-studio/
├── AGENTS.md                   # Assistant entry guide and privacy rules
├── pyproject.toml              # Package setup and rodovid CLI
├── skills/
│   ├── registry/               # Evidence validation, chronology checks, scan hashing, catalog
│   ├── book_builder/           # Printable A4 PDF books, quick-book, diagrams, plates, audit
│   ├── family_tree/            # Auto-derived tree, kinship explorer, GEDCOM import/export
│   ├── web_atlas/              # Offline family website with local fonts, search, and scan crops
│   ├── dna/                    # Optional isolated tools for DNA clusters, segments, and briefs
│   └── research/               # Multi-agent workflow, regional archive routing, dates, scan triage
├── engine/                     # Shared CLI, locale loader, privacy checker, and bundled fonts
├── cases/
│   ├── _template/              # Empty English starter case
│   ├── _template_uk/           # Empty Ukrainian starter case
│   └── _template_pl/           # Empty Polish starter case
└── examples/
    └── sample-family/          # Fictional family powering the live demo
```

## Useful commands

```bash
rodovid init --dir ~/my-family --lang en --title "Family" # Create a standalone private workspace
rodovid quick-book path/to/tree.ged --lang en             # Build an A4 chronicle from a GEDCOM file
rodovid validate <case_dir> --hashes                      # Verify records, chronology, and scan hashes
rodovid patch <case_dir> delta.json --auto-ids            # Apply a validated atomic update
rodovid lock claim <case_dir> L0001 --owner agent-1       # Lock a branch while researching in parallel
rodovid gaps <case_dir>                                   # Rank weakest links and plan next searches
rodovid archives check https://pamyat-naroda.ru           # Check archive access mode and pacing
rodovid jurisdiction --region "Podolia" --year 1895       # Map a historical region to modern archives
rodovid name-variants "Ковальський" --given "Іван"        # Generate cross-script spelling variants
rodovid dates 1896-10-14 --from julian                    # Convert Julian and Gregorian dates
rodovid scan-triage scans/book.pdf --out /tmp/triage      # Slice unindexed scans into readable strips
rodovid hash-scan <case_dir> scans/record.png             # Register a scan with its SHA-256 hash
rodovid evidence-catalog <case_dir>                       # Export a complete fact and scan index
rodovid audit-pdf <case_dir>/exports/<book>.pdf           # Check PDF layout quality and page fill
rodovid build-site <case_dir> [--lang pl] [--hide-living] # Build the offline family web atlas
rodovid gedcom export <case_dir> exports/family.ged       # Export or import standard GEDCOM trees
rodovid kinship <case_dir> P0001 P0007                    # Find the relationship path and weakest link
rodovid check-privacy                                     # Check for accidental private-data leaks
rodovid self-test --strict-main                           # Run the full test suite
```

## Languages

- **English, Ukrainian, and Polish out of the box:** complete starter templates, printable quick-book editions, traditional kinship names, dual-calendar months, and web atlas interfaces are ready to use immediately.
- **Easy to translate further:** every language string lives in plain JSON files alongside its module rather than inside code, so adding a new language takes only translating those JSON files and running the privacy parity check.
- **Latin and Cyrillic built in:** the bundled IBM Plex Sans font supports Polish diacritics, Ukrainian Cyrillic, and standard Latin scripts with no extra setup.

## Privacy

Personal family folders, raw scans, DNA exports, generated PDFs, and built websites are ignored by default on the public branch. Installing the local pre-push hook prevents accidental pushes of personal family branches to public repositories while still letting you back up to your own private repository when you choose. Read more in [SECURITY.md](SECURITY.md).

## License

Code, starter templates, the fictional sample family, and documentation are released under the [MIT License](LICENSE), Copyright 2026 Max Mironenko. Any family data you add stays private and belongs solely to you. Bundled fonts are IBM Plex Sans under the SIL Open Font License 1.1.
