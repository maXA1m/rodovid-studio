# rodovid-studio

English | [Українська](README.uk.md) | [Polski](README.pl.md)

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/maXA1m/rodovid-studio?color=3E5566)](https://github.com/maXA1m/rodovid-studio/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

Free, open-source genealogy studio for researching your family history with an AI assistant, turning archival records and GEDCOM trees into printable A4 family history books, and creating an offline family atlas you can share with relatives.

Most genealogy platforms lock your tree behind a subscription, export dated tables, and offer little help with Central and Eastern European archives. Rodovid Studio keeps your entire archive locally on your computer, pairs AI assistants with real archival research tools, and produces clean, book-quality chronicles and offline family websites.

- **Live demo atlas:** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/)
- **Printable heirloom books:** quiet monochrome typography, wide book margins, full-page historical chapter prologues, generational trees, lifespan timelines, migration maps, and instant A4 monographs from any GEDCOM file.
- **AI-assisted archival research:** coordinate research across branches without losing track of sources, slice dense unindexed parish books for easier reading, and prioritize the weakest links in your tree first.
- **Built for Ukraine, Poland, Post-USSR, and Diaspora archives:** routes historical regions to modern custodians across Ukrainian state archives, Polish state archives and Geneteka, Pamyat Naroda, DuckArchive Inspector, PRA, Ridni, Open List, Yandex Archives, Familio, VGD, FamilySearch, Arolsen, and Americas immigration portals, alongside cross-script surname matrices and exact Julian-to-Gregorian date conversion.
- **Grounded in primary evidence:** separates people, archival sources, verbatim transcriptions, and family relationships, verifies every scan against corruption, and embeds cropped handwriting highlights right into your book and web atlas.
- **Private by default, warm and complete for family:** keep personal research locally on your machine; living relatives stay fully visible in your family books and offline atlas while GPS photo metadata is stripped automatically and an optional privacy mode masks living people for public demos.

## Visual preview

![Printable PDF family chronicle pages preview](docs/assets/pdf-monograph-preview.jpg)

## Quick start

Open your AI assistant, such as Antigravity, Claude Code, Codex, or Cursor, and choose one of the two prompts below.

### Option A — Turn an existing GEDCOM tree into a printable book

```text
Clone https://github.com/maXA1m/rodovid-studio, set it up, and build a printable A4 family chronicle in English from my GEDCOM file at <path-to-your-tree.ged>.
```

### Option B — Start researching your family from scratch

```text
Clone https://github.com/maXA1m/rodovid-studio, read AGENTS.md, set everything up, and start a private local family archive for me with the intake interview in English.
```

Want a private GitHub backup as well? Click **Use this template → Create a new repository → Private** first, then give your assistant your private repository link instead.

## What's inside

```text
rodovid-studio/
├── AGENTS.md                   # Assistant entry guide, CLI reference, and privacy rules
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

## Languages

- **English, Ukrainian, and Polish out of the box:** complete starter templates, printable quick-book editions, traditional kinship names, dual-calendar months, and web atlas interfaces are ready to use immediately.
- **Easy to translate further:** every language string lives in plain JSON files alongside its module rather than inside code, so adding a new language takes only translating those files.
- **Latin and Cyrillic built in:** the bundled IBM Plex Sans font supports Polish diacritics, Ukrainian Cyrillic, and standard Latin scripts with no extra setup.

## License

Code, starter templates, the fictional sample family, and documentation are released under the [MIT License](LICENSE), Copyright 2026 Max Mironenko. Any family data you add stays private and belongs solely to you. Bundled fonts are IBM Plex Sans under the SIL Open Font License 1.1. Security guidance is in [SECURITY.md](SECURITY.md).
