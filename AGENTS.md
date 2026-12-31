# `rodovid-studio` — Agent Instructions

AI-first, privacy-first genealogy studio for evidence-based family research, minimalist editorial PDF monographs (`IBM Plex Sans`, Arctic Slate `#3E5566` / Glacial Ice Blue `#6B95B5`), and offline interactive web atlases.

## 1. Skills Registry (Progressive Disclosure)

Read the relevant `SKILL.md` before working in a domain—each skill collocates its instructions, Python helpers, templates, and schemas:

| Skill | Path | Responsibility |
|---|---|---|
| **Research & Intake** | `skills/research/SKILL.md` | New family onboarding, intake interview, archival methodology, parallel subagents, QA |
| **Registry** | `skills/registry/SKILL.md` | Evidence-first `data/*.json` schema, 3 confidence axes, `SHA-256` scan hashing, evidence catalog |
| **Book Builder** | `skills/book_builder/SKILL.md` | Editorial PDF monographs, plates, vector diagrams, `--with-history` prologues, `audit-pdf` |
| **Family Tree** | `skills/family_tree/SKILL.md` | Auto-derived generational tree from `data/`, interactive Tree Explorer, GEDCOM import/export |
| **Web Atlas** | `skills/web_atlas/SKILL.md` | Offline static family website (`index.html`, local fonts, Ctrl+K search, Lightbox, i18n) |
| **DNA (Optional)** | `skills/dna/SKILL.md` | Isolated DNA match clustering, segment triangulation, private DNA briefs, NPE safety |

Shared infrastructure lives in `engine/` (`cli.py`, `init_case.py`, `privacy.py`, `hooks.py`, `self_test.py`, `fonts/`).

## 2. Environment Setup

```bash
# Windows PowerShell 5.1
python -m venv .venv; .\.venv\Scripts\python.exe -m pip install --upgrade pip; .\.venv\Scripts\pip.exe install -e .

# macOS / Linux
python3 -m venv .venv && .venv/bin/python -m pip install --upgrade pip && .venv/bin/pip install -e .
```

Windows PowerShell 5.1 rules: use `;` (no `&&` / `||`). Always write files as UTF-8 without BOM.

## 3. Unified CLI (`rodovid`)

Activate `.venv` (or run `.\.venv\Scripts\rodovid.exe` / `.venv/bin/rodovid` or `<py> engine/cli.py`):

```bash
rodovid install-hooks                                    # Install local pre-push privacy guard (once)
rodovid init <slug> --lang en --title "Family Name"      # Scaffold isolated personal/<slug> case
rodovid validate cases/<slug> --hashes                   # Validate JSON registry & scan SHA-256 hashes
rodovid hash-scan cases/<slug> scans/file.png            # Emit 6-field sources.json files[] object
rodovid audit-pdf cases/<slug>/exports/<book>.pdf        # Mandatory post-build PDF page-fill & QA audit
rodovid build-site cases/<slug>                          # Build offline web atlas into cases/<slug>/web/
rodovid gedcom export cases/<slug> exports/family.ged    # Export/import GEDCOM 5.5.1 / 7.0
rodovid check-privacy                                    # Verify zero PII leaks & template/i18n parity
rodovid self-test --strict-main                          # Run full engine test & eval suite
```

## 4. Hard Rules

- **Privacy & branch isolation:** only the clean `main` branch (`engine/`, `skills/`, `cases/_template*`, `examples/`, root docs) may be public. All `personal/*` branches stay **strictly local** and must **never** be pushed to a public remote. Never put real names, family details, emails, or DNA kit IDs into `engine/`, `skills/`, or `cases/_template*`.
- **Evidence first:** separate Source (`S`), Claim (`C`), and Link (`L`). Express confidence qualitatively (`high / medium / low / undetermined`) with a reason—never percentages. Never present a last-known mention as a death date.
- **Editorial rules:** respect every per-case restriction in `cases/<slug>/editorial_rules.md` (e.g. excluding DNA or unconfirmed rumors from family-facing books and web atlases).
- **Mandatory post-build PDF audit:** after building any PDF, run `rodovid audit-pdf`. Fix sparse (`<65%`) pages by preferring verified archival/historical content over cutting good prose, with zero AI filler.
- **Access controls:** users handle all logins and CAPTCHAs directly in a visible browser tab. Never bypass anti-bot protections.
- **Language:** code, prompts, and skills are in English (fewer tokens); talk to the user in their preferred language.
