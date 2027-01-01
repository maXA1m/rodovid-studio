# rodovid-studio

English | [Українська](README.uk.md)

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

Free, open-source genealogy software for researching your family history with a coding assistant, turning archival records and GEDCOM trees into printable PDF family history books, and creating an offline family tree website you can share with relatives.

- **Live demo atlas:** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/)
- **Printable A4 family history books:** quiet monochrome typography (`IBM Plex Sans`), wide book margins, full-page historical chapter prologues, registry-driven pedigree trees, lifespan timelines, migration maps with geographic uncertainty halos, and 1-command `rodovid quick-book` monographs from any `.ged` file or case.
- **Parallel AI research harness + Flagship Ukraine/CEE & Diaspora pack:** file-locked atomic `rodovid patch --auto-ids`, branch task locks, weakest-link `rodovid gaps` wave planning, archive pacing rules, unindexed metric-book `scan-triage` strip slicing, historical jurisdiction routing (`e-Arkhiv`, `TsDIAK`, `TsDIAL`, `AGAD`, `FamilySearch`, `Geneteka`, `Arolsen`, Americas diaspora), cross-script surname matrices, and Julian/Gregorian dual-date math.
- **Works with your existing trees:** import and export standard **GEDCOM (`.ged`)** files from MyHeritage, Ancestry, FamilySearch, or Gramps—no subscription or cloud lock-in.
- **Grounded in archival records:** people, sources (`independence_group` copy-chain tracking), verbatim transcriptions (`locator_bbox` handwriting crops into PDF & Web Atlas), and relationships are tracked separately with `SHA-256` scan verification and an optional isolated folder for DNA notes.
- **Private by default, complete for family:** keep personal research in a standalone folder (`--dir ~/my-family`) or local `personal/*` branch; living relatives stay fully visible in family books and offline atlases (with EXIF/GPS stripped automatically and an opt-in `--hide-living` flag for public demos).

## Visual preview

![Printable PDF family chronicle pages preview](docs/assets/pdf-monograph-preview.jpg)

## Quick start

> **Keep family data private:** Click **"Use this template" → Create a new repository → Private** instead of forking publicly (public forks on GitHub cannot be changed to private).

Clone your private repository, open it in your assistant (Antigravity, Claude Code, Codex, or Cursor), and paste:

```text
Read AGENTS.md.
Create a Python virtual environment, upgrade pip, install the project with `pip install -e .`, and run `rodovid install-hooks`.
Run `rodovid init <slug> --lang en` (or `--lang uk`) to create a local personal/<slug> workspace,
then start the family intake interview with me in my language.
```

## What's inside

Each area of the studio lives in its own folder under `skills/` together with its guide (`SKILL.md`), scripts, and templates:

```text
rodovid-studio/
├── AGENTS.md                   # Entry guide and privacy rules
├── pyproject.toml              # Package setup and `rodovid` command-line tool
├── skills/
│   ├── registry/               # Record validation, scan SHA-256 hashing, evidence catalog
│   ├── book_builder/           # Printable PDF book layout, archival plates, maps, trees, and page audit
│   ├── family_tree/            # Family tree builder, interactive tree viewer, GEDCOM import/export
│   ├── web_atlas/              # Offline family history website generator (local fonts, search, i18n)
│   ├── dna/                    # Optional isolated tools for DNA match clusters, segments, and briefs
│   └── research/               # Intake interview, archival research workflow, and source notes
├── engine/                     # Shared CLI, case setup, privacy checker, and IBM Plex Sans fonts
├── cases/
│   ├── _template/              # Empty English starter case
│   └── _template_uk/           # Empty Ukrainian starter case
└── examples/
    └── sample-family/          # Example family used for the live demo
```

## Useful commands

```bash
rodovid init --dir ~/my-family --lang en --title "Family" # Start a standalone private family workspace (or `init <slug>`)
rodovid quick-book path/to/tree.ged --lang en            # 1-command A4 monograph + weakest-link verification plan
rodovid validate <case_dir> --hashes                     # Check records, chronology, independence_group & SHA-256
rodovid patch <case_dir> delta.json --auto-ids           # Parallel-agent safe atomic delta patch with rollback
rodovid gaps <case_dir>                                  # Rank weakest links by blast radius & plan next search wave
rodovid jurisdiction --region "Podolia" --year 1895      # Historical jurisdiction -> modern archive custodian router
rodovid name-variants "Ковальський" --given "Іван"       # Cross-script surname, given-name & patronymic matrix
rodovid dates 1896-10-14 --from julian                   # Exact Julian <-> Gregorian dual-calendar conversion
rodovid scan-triage scans/book.pdf --out /tmp/triage     # Slice unindexed scans into ruler-marked column strips
rodovid hash-scan <case_dir> scans/record.png            # Prepare a scan entry for sources.json
rodovid evidence-catalog <case_dir>                      # Export a fact and scan index
rodovid audit-pdf <case_dir>/exports/<book>.pdf          # Check PDF page fill and formatting
rodovid build-site <case_dir> [--hide-living]            # Build the offline web atlas in web/
rodovid gedcom export <case_dir> exports/family.ged      # Export or import GEDCOM (.ged) trees
rodovid kinship <case_dir> P0001 P0007                   # Resolve EN/UK kinship title & weakest link along path
rodovid check-privacy                                    # Check for accidental private-data leaks
rodovid self-test --strict-main                          # Run the test suite
```

## Languages

- Code and documentation are written in English; you can talk to your assistant and write your books in any language.
- Starter templates are included for English (`cases/_template/`) and Ukrainian (`cases/_template_uk/`), and can be copied and translated for any other language.
- Web atlas labels live in `skills/web_atlas/i18n/` (`en.json`, `uk.json`). Add another language by adding a JSON file with the same keys.
- `IBM Plex Sans` covers Latin and Cyrillic scripts out of the box (add a matching TTF font in `engine/fonts/` for Greek, Hebrew, Arabic, or CJK books).

## Privacy

`.gitignore` on `main` excludes all personal folders under `cases/*` (except the two empty templates) along with scans, raw DNA exports, PDFs, and built websites. Run `rodovid install-hooks` to block accidental pushes of `personal/*` branches to public remotes (if you created a private template repo and want to back up `personal/*` there, opt it in explicitly with `git config rodovid.privateRemote origin`). See [SECURITY.md](SECURITY.md).

## License

Code, templates, example case, and documentation are released under the [MIT License](LICENSE), `Copyright (c) 2026 Max Mironenko`. Any family data you add under `cases/` stays private and belongs to you. Fonts are `IBM Plex Sans` under SIL OFL 1.1 (`engine/fonts/OFL.txt`).
