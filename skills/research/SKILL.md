---
name: research
description: >-
  Start an isolated family case (in-repo or external --dir), run parallel multi-agent
  archival research waves with atomic delta patching, task locks, weakest-link planning,
  archive access/pacing checks, scan-triage strip slicing, and the Flagship Ukraine/CEE
  & Diaspora jurisdiction, cross-script name-variant, and Julian/Gregorian date helpers.
---

# Research, Multi-Agent Harness & CEE/Ukraine Pack

Core methodology and executable tools for conducting rigorous, parallel, privacy-safe family history research in `rodovid-studio`.

## 1. Starting a New Family Case
Two isolated storage modes are supported:
- **External private workspace (recommended for standalone installs):**
  ```bash
  rodovid init --dir ~/my-family-archive --lang en --title "Family Name"
  ```
- **In-repo local-only `personal/<slug>` branch:**
  ```bash
  rodovid install-hooks
  rodovid init <slug> --lang en --title "Family Name"
  ```
Run the intake interview in `INTAKE.md` in the owner's preferred language and record any excluded topics into `editorial_rules.md`.

## 2. Parallel Multi-Agent Research Loop
Never let multiple subagents hand-edit monolithic `data/*.json` files simultaneously. Use the built-in coordination harness:
1. **Plan the next wave:** `rodovid gaps <case_dir>` ranks unproven links by **upstream ancestor blast radius**, skips repositories already logged in `searches.jsonl`, and respects active subagent locks.
2. **Claim a branch/target lock:** `rodovid lock claim <case_dir> <target> --owner <agent_id>` (release when done with `rodovid lock release`).
3. **Respect portal access rules:** `rodovid archives check <host_or_id>` classifies portals as `api`, `open_web`, `browser_session`, or `offline_archive` with pacing guidance. Logins and CAPTCHAs are always completed by the user in a visible browser tab.
4. **Triage dense unindexed scans:** `rodovid scan-triage <scan_or_pdf> --out <dir> --crop-cols 0.05,0.48` produces numbered column strips with normalized `0.0..1.0` rulers so agents locate surnames rapidly and capture `locator_bbox: [x0, y0, x1, y1]` on claims.
5. **Commit findings atomically:** `rodovid patch <case_dir> delta.json --auto-ids` allocates collision-free `P/S/C/L/SEARCH` IDs, resolves `$temp_id` references, validates the entire staged registry via `validator.py`, and rolls back completely if any error occurs.

## 3. Flagship Ukraine / Poland / Post-USSR & Diaspora Pack
Core `rodovid-studio` works globally for any family; for Ukrainian, Galician, Polish, Imperial, Austro-Hungarian, WWII/Post-USSR (`Pamyat Naroda`, `DuckArchive Inspector`, `PRA.in.ua`, `Ridni.org`, `Open List`, `Yandex Archives`, `Familio`, `VGD`), or Americas diaspora research, use these deterministic helpers:
- **Historical jurisdiction -> modern digital custodian:**
  ```bash
  rodovid jurisdiction --region "Podolia" --year 1895 --confession Orthodox
  rodovid jurisdiction --region "Eastern Galicia" --year 1902 --confession Greek-Catholic
  rodovid jurisdiction --region "Kraków" --year 1895
  rodovid jurisdiction --region "WW2" --year 1943
  rodovid jurisdiction --region "Winnipeg" --year 1912
  ```
- **Archive access & pacing checks** (includes `pamyat-naroda.ru`, `inspector.duckarchive.com`, `szukajwarchiwach.gov.pl`, `geneteka.genealodzy.pl`, `e-resource.tsdavo.gov.ua`, `familysearch.org`, `arolsen-archives.org`, etc.):
  ```bash
  rodovid archives check https://pamyat-naroda.ru
  rodovid archives check https://inspector.duckarchive.com/en
  rodovid archives list --region post_ussr
  ```
- **Cross-script surname, given-name & patronymic matrix** (modern Ukrainian, pre-1918 Cyrillic, KMU Romanization, Polish, German/Austrian, Latin church registers, diaspora phonetic spellings):
  ```bash
  rodovid name-variants "Ковальський" --given "Іван" --patronymic "Петро"
  ```
- **Exact Julian <-> Gregorian dual-calendar conversion:**
  ```bash
  rodovid dates 1896-10-14 --from julian
  ```

## 4. Evidence-First & Pre-Commit QA Checklist
- **Closest proven generations first:** separate copies/mirrors of the same underlying record via `independence_group` on `sources.json`; never present a last-known mention as a death date.
- **Full family details stay visible by default** in books and offline family atlases (`--hide-living` is strictly opt-in for open public demos); keep `dna/` strictly isolated.
- Run:
  1. `rodovid validate <case_dir> --hashes` -> `0` errors.
  2. `rodovid check-privacy` (for in-repo work) -> `0` errors.
  3. After any PDF build: `rodovid audit-pdf <pdf>` -> `0` flagged pages.
  4. After any web atlas update: `rodovid build-site <case_dir>`.
