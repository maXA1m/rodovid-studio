# Editorial Rules for Case `<person-slug>`

> Fill this in for the specific family. Shared layout, typography, and QA rules live in `skills/book_builder/SKILL.md` and `skills/research/SKILL.md`.

## 1. Books and Languages
- **Main book:** `exports/Family_Chronicle_rev1.pdf` (language: `en` / `uk` / other)

## 2. Privacy and Content Limits
- Topics, rumors, or living-person details that must **not** appear in family or web editions:
- Whether DNA research may appear in books or `web_config.json` (default: **no**, isolated in `dna/`):
- Agreed family forms of names or place names that differ from archival spellings:

## 3. Build & Verification Commands (from Repository Root)

```bash
rodovid validate cases/<person-slug> --hashes
python cases/<person-slug>/books/build_book_template.py --with-history
rodovid audit-pdf cases/<person-slug>/exports/Family_Chronicle_and_Era_rev1.pdf
rodovid build-site cases/<person-slug>
rodovid check-privacy
```
