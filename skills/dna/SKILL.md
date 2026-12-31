---
name: dna
description: >-
  Isolated DNA genealogy workflow for match clustering, chromosome segment
  triangulation, and private DNA briefs. Use when analyzing autosomal, Y-DNA,
  or mtDNA exports (MyHeritage, AncestryDNA, 23andMe, FTDNA, GEDmatch) while
  strictly isolating DNA findings from family-facing books and web atlases.
---

# DNA Research Skill (Optional & Isolated)

Safely incorporates genetic genealogy as a research lead without compromising family privacy or documentary rigor.

## 1. Strict Isolation by Default
- Keep **all** DNA exports, match lists, chromosome segments, clusters, and private analyses inside `cases/<slug>/dna/`.
- **Default privacy rule:** never mention DNA tests, centimorgan (`cM`) counts, match names, or ethnicity estimates in family-facing PDF books or `web_config.json` unless explicitly enabled in `cases/<slug>/editorial_rules.md`.
- Keep `"dna"` (and relevant platform names) in `exclude_source_keywords` in `cases/<slug>/web_config.json` so DNA sources never leak into the web atlas source browser.

## 2. DNA as Lead vs Documentary Proof
- DNA matches and shared segments generate **working hypotheses** (regions, rare surnames, candidate branches)—not standalone proof for a family monograph.
- Express confidence qualitatively (`high / medium / low`) separately for clustering, identity, and relationship (never as percentages).
- Always seek an independent primary documentary record (civil register, church metric, census, military record) before promoting a DNA lead into a proven line in `data/links.json`.

## 3. Sensitive Findings (Unexpected Parentage / NPE)
- If DNA suggests unexpected biological parentage or contradicts oral history, document it privately in `cases/<slug>/dna/` (marked private/sensitive), inform only the case owner calmly, and **never** insert it into family books, web atlases, or shared summaries without explicit owner consent.

## 4. Helpers in This Skill
- `cluster.py` — builds deterministic shared-match clusters from a generic JSON match list (`matches` + `edges` + optional `negative_constraints`), filtering close-relative bridges (`--max-edge-cm`) and flagging negative-constraint conflicts.
- `segments.py` — parses standard chromosome segment CSVs and finds overlapping candidate intervals (`>= min_cm`); pass `--shared-edges` to verify 3-way shared matches (true triangulation vs opposite-parent overlap).
- `report.py` — renders a clean, cross-platform private DNA brief PDF from Markdown using bundled `IBM Plex Sans` (`engine/fonts/`).

```bash
# Cluster shared DNA matches
rodovid dna-cluster cases/<slug>/dna/matches.json --out cases/<slug>/dna/clusters.json

# Find overlapping chromosome segments across CSV exports
rodovid dna-segments cases/<slug>/dna/segments.csv --min-cm 7.0 --shared-edges cases/<slug>/dna/matches.json --json

# Render a private Markdown DNA brief to PDF (IBM Plex Sans, cross-platform)
rodovid dna-report cases/<slug>/dna/DNA_BRIEF.md --title "Private DNA Brief"
```
