---
name: family-tree
description: >-
  Derive generational family trees from the JSON registry, run the standalone
  interactive Family Tree Explorer, and import/export GEDCOM (.ged) files.
  Use when visualizing lineages, generating web tree data from data/people.json
  and data/links.json, or bridging with MyHeritage, Ancestry, FamilySearch, or Gramps.
---

# Family Tree Skill

Provides a single source of truth between the evidence registry (`data/people.json` + `data/links.json`), the interactive Family Tree Explorer widget (`explorer/`), and standard GEDCOM files.

## 1. Auto-Derived Tree vs Curated Overrides
- `graph.py` derives a generational tree directly from `data/people.json` and `parent_child` links in `data/links.json`:
  - `supported` / `accepted_working` links render as solid **Documented** cards.
  - `candidate` / `unresolved` links render as dashed ice-blue **Working hypothesis** cards.
  - `rejected` links are excluded automatically.
- `web_atlas` automatically uses `derive_tree_from_registry(case_dir)` whenever `web_config.json` omits `"tree"` (or sets `"tree": {}`), so you never have to hand-duplicate your family tree unless you want custom editorial grouping.

## 2. GEDCOM Import & Export Rules
- **Import (`rodovid gedcom import`):** ingests individuals (`INDI`) and families (`FAM`) from a `.ged` file into `data/people.json`, `data/sources.json`, `data/claims.json`, and `data/links.json`.
  - Every imported relationship is flagged as `kind: "tree_assertion"` + link `status: "candidate"` with `low` confidence until corroborated by a primary documentary record.
  - Living people are never inferred as deceased without a `DEAT` tag or birth year > 110 years ago.
- **Export (`rodovid gedcom export`):** writes a clean UTF-8 GEDCOM 5.5.1/7.0-compatible `.ged` file from `data/people.json` and non-rejected `parent_child` / `spouses` links (use `--proven-only` to export only `supported` and `accepted_working` links).

## 3. Commands

```bash
# Export registry to GEDCOM (full living names/dates by default; pass --hide-living only for public demos)
rodovid gedcom export cases/<slug> cases/<slug>/exports/family.ged [--proven-only] [--hide-living]

# Import an existing GEDCOM tree into a case (as candidate assertions)
rodovid gedcom import path/to/tree.ged cases/<slug>

# Compute EN & traditional Ukrainian kinship title + weakest evidentiary link between two people
rodovid kinship cases/<slug> P0001 P0007
```
