---
name: registry
description: >-
  Manage, validate, hash, and index evidence-first genealogy JSON registries
  (people, sources, claims, links, searches, corrections). Use when recording
  new archival sources, claims, relationships, search logs, or scan SHA-256 hashes.
---

# Registry Skill

Every family case stores its verified data in `cases/<slug>/data/` as UTF-8 JSON/JSONL files (without BOM).
Schemas are intentionally **extensible** (`additionalProperties: true` in `schemas/registry.schema.json`): you may add extra fields or `extensions` for new archives or regional metadata without being blocked.

## 1. Core Files in `cases/<slug>/data/`

| File | ID Prefix | Required Fields |
|---|---|---|
| `format.json` | — | `{"schema_version": 1}` |
| `people.json` | `P` | `id`, `display_name`, `living_status` (`living` \| `deceased` \| `unknown`) |
| `sources.json` | `S` | `id`, `title`, `kind`, `provenance`, `locator` |
| `claims.json` | `C` | `id`, `source_id`, `subject_person_ids`, `text_as_written`, `statement_kind`, `normalized_statement`, `locator`, `reading_confidence` |
| `links.json` | `L` | `id`, `kind`, `person_ids`, `roles`, `status`, `claim_ids`, `identity_confidence`, `relationship_confidence`, `assessed_by`, `assessed_at` |
| `searches.jsonl` | `SEARCH` | `id`, `date`, `question_id`, `repository`, `query_or_route`, `method`, `coverage`, `gaps`, `result`, `next_step` |
| `corrections.jsonl` | `CHANGE` | `id`, `date`, `target_id`, `field`, `old_value`, `new_value`, `reason`, `evidence_refs`, `confidence`, `author`, `applied` (`bool`) |

## 2. Three Independent Data Layers & Confidence Axes

Never collapse these into one field:
- **Source (`S`)**: concrete document, scan, photo, or testimony.
- **Claim (`C`)**: literal statement extracted from a source (`source_statement` or `inference` with `derivation`).
- **Link (`L`)**: assessed identity or kinship connecting people (`P`) backed by claims (`C`).

Express confidence qualitatively as `{"level": "high" | "medium" | "low" | "undetermined", "reason": "..."}`—**never as percentages**—separately for:
1. `reading_confidence` (legibility of handwriting/columns)
2. `identity_confidence` (same person vs namesake)
3. `relationship_confidence` (whether the record proves the kinship)

## 3. Structural Rules Enforced by `validator.py`

1. **Accepted links (`status` = `supported` or `accepted_working`):** require non-empty `claim_ids`, `basis`, `revisit_if`, `assessed_by`, `assessed_at`, `conflicts` (may be `[]`), and at least one of `alternatives` or `alternative_search_scope`.
2. **Parent-child links (`kind` = `parent_child`):** `person_ids` must contain exactly 2 distinct people and `roles` must have exact keys `{"parent": "P...", "child": "P..."}` (create separate links for mother and father).
3. **Inferences (`statement_kind` = `inference`):** require non-empty `derivation`.
4. **Reviewed records (`review_status` = `reviewed`):** require `reviewed_scope`, `reviewer`, `reviewer_type` (`human` \| `model`), `reviewed_at`, and `illegible_parts` (list, may be `[]`), or a valid `review_ref` on `C` pointing to a reviewed `S` with matching scope.
5. **Search logs (`searches.jsonl`):** `question_id` must appear in `cases/<slug>/state/questions.md`. Record both hits and verified negatives.
6. **Graph & chronology safety:** no duplicate IDs, no dangling references, no self-links, no `merged_into` or biological parent-child cycles, no `death_year < birth_year`, no impossible biological parent age (`< 12` yrs or birth `> 1` yr after parent death).
7. **Copy-chain independence (`independence_group`):** optional string on `sources.json` grouping derivative copies/mirrors of one underlying archival record; `validator.py` warns if a `supported` link cites multiple sources that collapse to a single `independence_group` or exclusively `tree_assertion` sources.
8. **Claim bounding boxes (`locator_bbox`):** optional `[x0, y0, x1, y1]` normalized floats (`0.0..1.0`) on `claims.json` linking a verbatim transcription directly to its exact handwritten region for `plate_from_claim` and Web Atlas Lightbox crops.
9. **Local scans (`sources.json` -> `files[]`):** each entry requires `path`, `provenance`, `received_at`, `sha256` (64 hex chars), `bytes`, `role`.

## 4. Commands

```bash
# Validate registry and verify scan SHA-256 hashes (add --json for machine-readable output + fix_hint)
rodovid validate cases/<slug> --hashes

# Generate a validator-compliant sources.json files[] entry for a local scan
rodovid hash-scan cases/<slug> scans/example.png --provenance "Archive ref" --role primary_scan

# Export a pure-fact local evidence catalog (JSON + Markdown)
rodovid evidence-catalog cases/<slug>
```
