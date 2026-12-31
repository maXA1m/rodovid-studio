---
name: research
description: >-
  Start a new isolated family case, run the family intake interview, conduct
  evidence-first archival research, coordinate parallel subagents, and complete
  pre-commit QA checks. Use when starting a new family project, planning search
  waves, or verifying research integrity.
---

# Research & Intake Skill

Core methodology for conducting rigorous, privacy-safe family history research in `rodovid-studio`.

## 1. Starting a New Family Case
1. Install the local `pre-push` privacy guard once per clone:
   ```bash
   rodovid install-hooks
   ```
2. Scaffold a local-only `personal/<slug>` branch and case folder (`--lang en` or `--lang uk`):
   ```bash
   rodovid init <slug> --lang en --title "Family Name"
   ```
3. Run the intake interview in `cases/<slug>/INTAKE.md` in the owner's preferred language and immediately lock privacy, language, and excluded-topic rules into `cases/<slug>/editorial_rules.md`.
4. Back up heavy scans (`scans/`, `originals/`) and exported PDFs (`exports/`) to private cloud storage; verify integrity via `SHA-256` in `data/sources.json`.

## 2. Evidence-First Methodology
- **Closest proven generations first:** work backward step by step from living/recent generations. Never bridge archival gaps with guesses; mark unproven clusters as `candidate` hypotheses.
- **Last-known mentions are never death dates:** present an ancestor's final recorded appearance as "after YYYY".
- **Log every check (positive and negative):** record date, `question_id`, repository, query/route, coverage, gaps, result, and next step in `cases/<slug>/data/searches.jsonl`.
- **Sensitive topics:** living-person details, rumors, and unconfirmed biological hypotheses stay out of family-facing books and atlases unless explicitly approved in `cases/<slug>/editorial_rules.md`.

## 3. Parallel Subagents & Archive Etiquette
- Delegate independent branches/regions/catalogs to parallel subagents; delegate live browser inspection to a browser subagent.
- **Logins & CAPTCHAs:** always completed by the user in a visible browser tab—never bypass access controls or anti-bot gates.
- **Rate limits:** pause calmly between Wikimedia Commons requests (`1.5–2.5s` with a descriptive `User-Agent`), retry slow endpoints (e.g. Arolsen Archives) patiently, and batch cloud API calls.
- **Proactive continuation:** after each wave, list both (1) remaining accessible online checks (execute high-value ones immediately if no login/CAPTCHA blocks them) and (2) true offline steps (undigitized registers, civil offices, cemeteries, interviews).

## 4. Pre-Commit QA Checklist
1. `rodovid validate cases/<slug> --hashes` -> `0` errors, `0` warnings.
2. `rodovid check-privacy` -> `0` errors (`personal/*` stays strictly local).
3. After any PDF build: `rodovid audit-pdf cases/<slug>/exports/<book>.pdf` -> `0` flagged pages.
4. After any web atlas update: `rodovid build-site cases/<slug>` -> local fonts, images, and filters verified.
