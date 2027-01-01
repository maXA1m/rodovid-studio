# `rodovid-studio` — Agent Instructions

AI-first, privacy-first genealogy studio for evidence-based family research, minimalist editorial PDF monographs (`IBM Plex Sans`, Arctic Slate `#3E5566` / Glacial Ice Blue `#6B95B5`), and offline interactive web atlases.

## 1. Skills Registry (Progressive Disclosure)

Read the relevant `SKILL.md` before working in a domain—each skill collocates its instructions, Python helpers, templates, and schemas:

| Skill | Path | Responsibility |
|---|---|---|
| **Research & Intake** | `skills/research/SKILL.md` | Parallel multi-agent harness (`patch`, `lock`, `gaps`, `archives`, `scan-triage`) & Flagship Ukraine/CEE/Diaspora pack (`jurisdiction`, `name-variants`, `dates`) |
| **Registry** | `skills/registry/SKILL.md` | Evidence-first `data/*.json` schema, 3 confidence axes, `independence_group`, `locator_bbox`, chronology checks, `SHA-256` scan hashing |
| **Book Builder** | `skills/book_builder/SKILL.md` | Editorial A4 PDF monographs, registry-driven helpers, `quick-book`, plates, vector diagrams + map uncertainty halos, `--with-history` prologues, `audit-pdf` |
| **Family Tree** | `skills/family_tree/SKILL.md` | Auto-derived generational tree, EN/UK/PL kinship & weakest-link path, interactive Tree Explorer, GEDCOM import/export |
| **Web Atlas** | `skills/web_atlas/SKILL.md` | Offline static family website (`index.html`, local fonts, Ctrl+K search, handwriting BBox Lightbox, EN/UK/PL kinship compare, JSON i18n) |
| **DNA (Optional)** | `skills/dna/SKILL.md` | Isolated DNA match clustering, segment triangulation, private DNA briefs, NPE safety |

Shared infrastructure lives in `engine/` (`cli.py`, `constants.py`, `i18n_loader.py`, `editions.py`, `init_case.py`, `privacy.py`, `hooks.py`, `self_test.py`, `fonts/`). All localized UI/book/kinship strings live in co-located `i18n/<lang>.json` bundles (`en`, `uk`, `pl`).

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
rodovid init <slug> --lang en --title "Family Name"      # Scaffold isolated personal/<slug> case (en|uk|pl, or --dir <external_path>)
rodovid validate <case_dir> --hashes                     # Validate JSON registry, chronology, independence_group & SHA-256
rodovid patch <case_dir> delta.json --auto-ids           # File-locked atomic delta write with validator rollback
rodovid lock claim <case_dir> <target> --owner <agent>   # Claim/release/list parallel subagent branch locks
rodovid gaps <case_dir>                                  # Rank weakest links by blast radius & plan next agent wave
rodovid archives check https://pamyat-naroda.ru          # Check archive access mode (api / open_web / browser_session)
rodovid jurisdiction --region "Podolia" --year 1895      # Flagship Ukraine/Poland/Post-USSR & Diaspora jurisdiction router
rodovid name-variants "Ковальський" --given "Іван"       # Cross-script surname, given-name & patronymic search matrix
rodovid dates 1896-10-14 --from julian                   # Exact Julian <-> Gregorian dual-calendar conversion (EN/UK/PL)
rodovid scan-triage scans/book.pdf --out /tmp/triage     # Slice unindexed register scans into ruler-marked column strips
rodovid hash-scan <case_dir> scans/file.png              # Emit 6-field sources.json files[] object
rodovid quick-book <tree.ged|case_dir> --lang en         # 1-command A4 monograph + verification queue (en|uk|pl, audit-pdf checked)
rodovid audit-pdf <case_dir>/exports/<book>.pdf          # Mandatory post-build PDF page-fill & QA audit
rodovid build-site <case_dir> [--hide-living]            # Build offline web atlas (full living details by default)
rodovid gedcom export <case_dir> exports/family.ged      # Export/import GEDCOM 5.5.1 / 7.0 (optional --hide-living)
rodovid kinship <case_dir> P0001 P0007                   # Resolve EN/UK/PL kinship title & weakest link along path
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
