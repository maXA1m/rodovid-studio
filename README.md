# rodovid-studio

English | [Українська](README.uk.md)

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

An **AI-first, privacy-first genealogy studio** for researching family histories, typesetting minimalist monograph PDFs, and building self-contained offline web atlases.

- **Live fictional demo atlas:** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/) *(100% synthetic sample family — zero real personal data)*
- **Skills-first plugin architecture:** each domain (`registry`, `book_builder`, `family_tree`, `web_atlas`, `dna`, `research`) collocates its `SKILL.md` prompt, Python helpers, templates, and schemas in `skills/<feature>/`.
- **Editorial craft:** monochrome Arctic Slate (`#3E5566`) & Glacial Ice Blue (`#6B95B5`), `IBM Plex Sans`, wide 28 mm margins, full-bleed 210 mm historical prologues, collision-free vector trees, timelines, and global migration maps.
- **Evidence & privacy first:** strict `Source → Claim → Link` JSON registries, `SHA-256` scan verification, GEDCOM import/export, isolated DNA workflows, and automated pre-push privacy guards.

## Quick start (private by default)

> **Privacy tip:** Click **"Use this template" → Create a new repository → Private** instead of forking publicly (GitHub public forks cannot be made private).

Then paste this into your AI coding agent (Antigravity, Claude Code, Codex, Cursor):

```text
Clone my private rodovid-studio repository and read AGENTS.md.
Create a Python venv, run `pip install -e .`, and run `rodovid install-hooks`.
Run `rodovid init <slug> --lang en` (or `--lang uk`) to scaffold a local personal/<slug> case,
then start the family intake interview with me in my language.
```

## Architecture (Skills-First Registry)

```text
rodovid-studio/
├── AGENTS.md                        # Slim universal router & privacy guardrails
├── plugin.json                      # Native AI agent plugin manifest
├── pyproject.toml                   # Installs unified `rodovid` CLI
├── skills/                          # Vertical feature slices (SKILL.md + code + assets)
│   ├── registry/                    # Clean-room English validator, SHA-256 scan hasher, evidence catalog
│   ├── book_builder/                # Editorial PDF engine (plates, diagrams, prologues) & PDF auditor
│   ├── family_tree/                 # Auto-derived tree from data/, interactive explorer, GEDCOM bridge
│   ├── web_atlas/                   # Offline static site generator (local fonts, Ctrl+K search, i18n)
│   ├── dna/                         # Optional isolated DNA clustering, segments & cross-platform PDF brief
│   └── research/                    # Intake interview, archival methodology & parallel subagent guide
├── engine/                          # Shared core CLI, case scaffolder, privacy guards, IBM Plex fonts
├── cases/
│   ├── _template/                   # Empty English starter case
│   └── _template_uk/                # Empty Ukrainian starter case
└── examples/
    └── sample-family/               # 100% fictional 4-generation reference & GitHub Pages demo
```

## CLI commands

```bash
rodovid init <slug> --lang en --title "Family Name"      # Scaffold isolated personal/<slug> case
rodovid validate cases/<slug> --hashes                   # Validate registry & scan SHA-256 hashes
rodovid hash-scan cases/<slug> scans/record.png          # Generate 6-field sources.json files[] entry
rodovid evidence-catalog cases/<slug>                    # Export pure-fact JSON + Markdown catalog
rodovid audit-pdf cases/<slug>/exports/<book>.pdf        # Mandatory post-build PDF page-fill & QA audit
rodovid build-site cases/<slug>                          # Build offline web atlas into cases/<slug>/web/
rodovid gedcom export cases/<slug> exports/family.ged    # Export/import GEDCOM 5.5.1 / 7.0
rodovid check-privacy                                    # Run privacy, secret & parity checks
rodovid self-test --strict-main                          # Run full end-to-end test & guardrail eval suite
```

## Languages

- Code, skills, and documentation are in **English** (lower token usage, universal contributor base). Talk to your agent in any language.
- Starter templates: `cases/_template/` (English) and `cases/_template_uk/` (Ukrainian). Copy and translate for any other language.
- Web atlas UI: `skills/web_atlas/i18n/` (`en.json`, `uk.json`). Add a language by adding a JSON file with the same keys.
- Books render any Latin or Cyrillic script natively via `IBM Plex Sans` (add a matching TTF in `engine/fonts/` for CJK, Arabic, Hebrew, or Greek).

## Privacy: never publish family data

`.gitignore` on `main` ignores every `cases/*` folder except `_template/` and `_template_uk/`, plus heavy binaries (`scans/`, `originals/`, `exports/`, `web/`, `*.pdf`). Install the local pre-push guard with `rodovid install-hooks` and never push `personal/*` branches to a public remote. See [SECURITY.md](SECURITY.md).

## License

Code, templates, fictional demo, and documentation: [MIT](LICENSE), `Copyright (c) 2026 Max Mironenko`. Personal family data you create under `cases/` remains yours and private. Fonts are `IBM Plex Sans` under SIL OFL 1.1 (`engine/fonts/OFL.txt`).
