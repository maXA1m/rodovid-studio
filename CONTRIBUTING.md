# Contributing

Thanks for your interest in `rodovid-studio`! This public repository contains only the reusable engine, domain skills, starter templates, and a 100% fictional sample demo.

## Scope
- **In scope:** `skills/`, `engine/`, `cases/_template/`, `cases/_template_uk/`, `examples/sample-family/`, and documentation.
- **Out of scope:** real family data of any kind. Pull requests containing real personal names, scans, DNA kits, or personal case folders will be closed immediately.

## Before you open a pull request
1. Keep all code, skills (`SKILL.md`), and comments in **English** (Ukrainian is reserved for `README.uk.md`, `cases/_template_uk/`, and `skills/web_atlas/i18n/uk.json`).
2. Keep `skills/`, `engine/`, and templates completely free of personal names, emails, local paths, or real locations.
3. Run the full test and privacy suite:
   ```bash
   rodovid self-test --strict-main
   ```
4. For a new web atlas UI language, add `skills/web_atlas/i18n/<lang>.json` with exactly the keys of `en.json`.

## Issues
Describe the problem and the command you ran. **Never** paste real family records, scans, DNA kit IDs, or private notes into an issue.
