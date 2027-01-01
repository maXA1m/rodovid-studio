# Contributing

Thanks for your interest in `rodovid-studio`! This public repository contains only the reusable engine, domain skills, starter templates, and a 100% fictional sample demo.

## Scope
- **In scope:** `skills/`, `engine/`, `cases/_template/`, `cases/_template_uk/`, `cases/_template_pl/`, `examples/sample-family/`, and documentation.
- **Out of scope:** real family data of any kind. Pull requests containing real personal names, scans, DNA kits, or personal case folders will be closed immediately.

## Before you open a pull request
1. Keep all Python/JS code, skills (`SKILL.md`), and comments in **English**. Keep localized text strictly inside co-located `i18n/<lang>.json` files, `README.<lang>.md`, and `cases/_template_<lang>/`.
2. Keep `skills/`, `engine/`, and templates completely free of personal names, emails, local paths, or real locations.
3. Run the full test and privacy suite:
   ```bash
   rodovid self-test --strict-main
   ```
4. To add a new language across the studio (without touching Python or JS), add `<lang>.json` with matching keys to:
   - `engine/i18n/`
   - `skills/book_builder/i18n/`
   - `skills/family_tree/i18n/` and `skills/family_tree/i18n/kinship/`
   - `skills/web_atlas/i18n/`
   - `skills/research/data/date_locales.json`
   `rodovid check-privacy` automatically verifies JSON key parity across every locale directory.

## Issues
Describe the problem and the command you ran. **Never** paste real family records, scans, DNA kit IDs, or private notes into an issue.
