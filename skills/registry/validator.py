#!/usr/bin/env python3
"""
rodovid-studio — Clean-room English evidence registry validator.

Read-only structural, cross-reference, graph-cycle, and SHA-256 integrity checker
for `cases/<slug>/data/`. Emits structured issues with actionable `fix_hint` strings
so AI agents and contributors can fix problems deterministically.

Usage:
    python -m skills.registry.validator cases/<slug> [--hashes] [--json]
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

DATA_FILES = {
    "P": "people.json",
    "S": "sources.json",
    "C": "claims.json",
    "L": "links.json",
    "SEARCH": "searches.jsonl",
    "CHANGE": "corrections.jsonl",
}

REQUIRED_FIELDS = {
    "P": ("id", "display_name", "living_status"),
    "S": ("id", "title", "kind", "provenance", "locator"),
    "C": (
        "id",
        "source_id",
        "subject_person_ids",
        "text_as_written",
        "statement_kind",
        "normalized_statement",
        "locator",
        "reading_confidence",
    ),
    "L": (
        "id",
        "kind",
        "person_ids",
        "roles",
        "status",
        "claim_ids",
        "identity_confidence",
        "relationship_confidence",
        "assessed_by",
        "assessed_at",
    ),
    "SEARCH": (
        "id",
        "date",
        "question_id",
        "repository",
        "query_or_route",
        "method",
        "coverage",
        "gaps",
        "result",
        "next_step",
    ),
    "CHANGE": (
        "id",
        "date",
        "target_id",
        "field",
        "old_value",
        "new_value",
        "reason",
        "evidence_refs",
        "confidence",
        "author",
        "applied",
    ),
}

CONFIDENCE_LEVELS = {"high", "medium", "low", "undetermined"}
LIVING_STATUSES = {"living", "deceased", "unknown"}
LINK_KINDS = {"identity", "parent_child", "spouses", "siblings", "family_circle"}
LINK_STATUSES = {"candidate", "accepted_working", "supported", "unresolved", "rejected"}
RELATIONSHIP_NATURES = {"unspecified", "biological", "adoptive", "step", "household", "other"}
STATEMENT_KINDS = {"source_statement", "inference"}
REVIEW_STATUSES = {"unread", "machine_ocr_unverified", "partial_review", "reviewed"}
REVIEWER_TYPES = {"human", "model"}
ACCESS_STATUSES = {
    "not_checked",
    "catalog_only",
    "images_available",
    "access_blocked",
    "searched_no_match",
}
CORE_SOURCE_KINDS = {
    "family_testimony",
    "original_record",
    "historical_copy",
    "derivative_index",
    "tree_assertion",
    "research_report",
    "catalog",
    "reference_work",
}
REVIEW_FIELDS = ("reviewed_scope", "reviewer", "reviewer_type", "reviewed_at", "illegible_parts")
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
PERCENT_RE = re.compile(r"\b\d{1,3}\s*%")
YEAR_RE = re.compile(r"\b(1[0-9]{3}|20\d{2})\b")


def _extract_year(val: Any) -> int | None:
    if isinstance(val, int) and not isinstance(val, bool):
        return val
    if isinstance(val, str):
        m = YEAR_RE.search(val)
        if m:
            return int(m.group(1))
    return None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class RegistryValidator:
    """Read-only structural validator for a rodovid-studio case registry."""

    def __init__(self, case_dir: Path, verify_hashes: bool = False, strict_kinds: bool = False):
        self.root = Path(case_dir).resolve()
        self.verify_hashes = verify_hashes
        self.strict_kinds = strict_kinds
        self.rows: dict[str, list[tuple[dict[str, Any], str]]] = {k: [] for k in DATA_FILES}
        self.index: dict[str, dict[str, dict[str, Any]]] = {k: {} for k in DATA_FILES}
        self.issues: list[dict[str, str]] = []
        self.format_error = False

    def add_issue(
        self,
        code: str,
        location: str,
        message: str,
        fix_hint: str = "",
        warning: bool = False,
    ) -> None:
        self.issues.append(
            {
                "level": "warning" if warning else "error",
                "code": code,
                "location": location,
                "message": message,
                "fix_hint": fix_hint,
            }
        )

    def _require_fields(self, record: dict, fields: tuple[str, ...] | set[str], loc: str) -> None:
        for field in fields:
            if field not in record:
                self.add_issue(
                    "missing_field",
                    f"{loc}.{field}",
                    f"Required field '{field}' is missing.",
                    fix_hint=f"Add '{field}' to the record at {loc}.",
                )

    def _check_enum(self, value: Any, allowed: set[str], loc: str, warning: bool = False) -> None:
        if not isinstance(value, str) or value not in allowed:
            opts = ", ".join(sorted(allowed))
            self.add_issue(
                "invalid_enum",
                loc,
                f"Invalid value {value!r}; expected one of: {opts}.",
                fix_hint=f"Set {loc} to one of: {opts}.",
                warning=warning,
            )

    def _check_ref(self, ref: Any, expected_type: str | None, loc: str, owner: tuple[str, str] | None = None) -> None:
        target_type = expected_type
        target_id = ref
        if isinstance(ref, dict):
            if expected_type is not None and ref.get("type") != expected_type:
                self.add_issue(
                    "reference_type",
                    loc,
                    f"Reference type {ref.get('type')!r} does not match expected '{expected_type}'.",
                    fix_hint=f"Use a '{expected_type}' reference or ID string.",
                )
                return
            target_type = ref.get("type")
            target_id = ref.get("id")
        if target_type not in self.index or not isinstance(target_id, str) or target_id not in self.index[target_type]:
            self.add_issue(
                "dangling_reference",
                loc,
                f"Referenced record {target_id!r} was not found in namespace '{target_type}'.",
                fix_hint=f"Ensure {target_id!r} exists in data/{DATA_FILES.get(target_type or '', '?')} or fix the ID.",
            )
            return
        if owner is not None and owner == (target_type, target_id):
            self.add_issue(
                "self_reference",
                loc,
                f"Record cannot reference itself ({target_id}).",
                fix_hint="Remove the self-reference.",
            )

    def _check_ref_list(
        self,
        value: Any,
        expected_type: str | None,
        loc: str,
        owner: tuple[str, str] | None = None,
    ) -> None:
        if not isinstance(value, list):
            self.add_issue(
                "invalid_type",
                loc,
                "Expected a list of record references.",
                fix_hint=f"Change {loc} to a JSON array (e.g. []).",
            )
            return
        for idx, item in enumerate(value):
            if expected_type is not None and not isinstance(item, str):
                self.add_issue(
                    "invalid_reference_shape",
                    f"{loc}[{idx}]",
                    f"Expected a string ID in namespace '{expected_type}'.",
                    fix_hint="Use string IDs like 'P0001' or 'C0001'.",
                )
            self._check_ref(item, expected_type, f"{loc}[{idx}]", owner)

    def _check_confidence(self, value: Any, loc: str) -> None:
        if isinstance(value, (int, float)) or (isinstance(value, str) and PERCENT_RE.search(value)):
            self.add_issue(
                "numeric_confidence",
                loc,
                "Numeric or percentage confidence is not allowed.",
                fix_hint='Use {"level": "high|medium|low|undetermined", "reason": "..."}.',
            )
            return
        if not isinstance(value, dict):
            self.add_issue(
                "invalid_confidence",
                loc,
                'Confidence must be an object with "level" and "reason".',
                fix_hint='Replace with {"level": "high|medium|low|undetermined", "reason": "..."}.',
            )
            return
        self._check_enum(value.get("level"), CONFIDENCE_LEVELS, f"{loc}.level")
        reason = value.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            self.add_issue(
                "empty_confidence_reason",
                f"{loc}.reason",
                "Confidence object requires a non-empty qualitative reason.",
                fix_hint="Explain briefly why this confidence level was assigned.",
            )
        elif PERCENT_RE.search(reason):
            self.add_issue(
                "percentage_in_confidence",
                f"{loc}.reason",
                "Avoid percentages in confidence assessments; use qualitative evidence criteria.",
                fix_hint="Rewrite the reason without percentage estimates.",
                warning=True,
            )

    def _check_review_metadata(self, record: dict, loc: str) -> None:
        if "review_status" not in record:
            return
        self._check_enum(record["review_status"], REVIEW_STATUSES, f"{loc}.review_status")
        if record["review_status"] != "reviewed":
            return
        meta = record
        if "review_ref" in record:
            ref = record["review_ref"]
            self._check_ref(ref, "S", f"{loc}.review_ref")
            if not isinstance(ref, dict) or ref.get("type") != "S":
                self.add_issue(
                    "invalid_review_ref",
                    f"{loc}.review_ref",
                    'review_ref must be {"type": "S", "id": "S...", "scope": "..."}.',
                    fix_hint="Point review_ref to the reviewed source S record with matching scope.",
                )
                return
            meta = self.index["S"].get(ref.get("id"), {})
            if meta.get("review_ref") is not None or self.index["S"].get(record.get("id")) is record:
                self.add_issue(
                    "review_ref_chain",
                    f"{loc}.review_ref",
                    "Chained review_ref is disallowed; only claims (C) may reference a directly reviewed source (S).",
                    fix_hint="Put direct review metadata on the source S record.",
                )
                return
            if (
                not ref.get("scope")
                or ref.get("scope") != meta.get("reviewed_scope")
                or ref.get("scope") != record.get("reviewed_scope")
                or meta.get("review_status") != "reviewed"
            ):
                self.add_issue(
                    "review_scope_mismatch",
                    f"{loc}.review_ref",
                    "review_ref scope does not match the referenced reviewed source.",
                    fix_hint="Ensure reviewed_scope matches across the source, claim, and review_ref.scope.",
                )
                return
        self._require_fields(meta, REVIEW_FIELDS, loc)
        if "reviewer_type" in meta:
            self._check_enum(meta["reviewer_type"], REVIEWER_TYPES, f"{loc}.reviewer_type")
        for field in ("reviewed_scope", "reviewer", "reviewer_type", "reviewed_at"):
            if field in meta and (not isinstance(meta[field], str) or not meta[field].strip()):
                self.add_issue(
                    "empty_review_metadata",
                    f"{loc}.{field}",
                    f"Review metadata field '{field}' cannot be empty.",
                    fix_hint=f"Populate '{field}' when review_status is 'reviewed'.",
                )
        if "illegible_parts" in meta and not isinstance(meta["illegible_parts"], list):
            self.add_issue(
                "invalid_type",
                f"{loc}.illegible_parts",
                "illegible_parts must be a JSON array (may be []).",
                fix_hint="Set illegible_parts to [] or a list of strings.",
            )

    def _check_local_file(self, fobj: Any, loc: str) -> None:
        if not isinstance(fobj, dict):
            self.add_issue(
                "invalid_type",
                loc,
                "Each entry in files[] must be a JSON object.",
                fix_hint="Run `rodovid hash-scan <case_dir> <scan_path>` to generate a valid entry.",
            )
            return
        self._require_fields(fobj, ("path", "provenance", "received_at", "sha256", "bytes", "role"), loc)
        for field in ("provenance", "received_at", "sha256", "bytes", "role"):
            if field in fobj and (fobj[field] is None or (isinstance(fobj[field], str) and not fobj[field].strip())):
                self.add_issue(
                    "empty_file_metadata",
                    f"{loc}.{field}",
                    f"File metadata field '{field}' cannot be empty.",
                    fix_hint="Run `rodovid hash-scan <case_dir> <scan_path>` to populate all 6 file fields.",
                )
        rel_path = fobj.get("path")
        if not isinstance(rel_path, str) or not rel_path.strip():
            self.add_issue("invalid_file_path", f"{loc}.path", "Missing relative file path.", fix_hint="Provide path relative to the case directory.")
            return
        resolved = (self.root / rel_path).resolve()
        if resolved != self.root and self.root not in resolved.parents:
            self.add_issue(
                "path_traversal",
                f"{loc}.path",
                "File path escapes the case directory.",
                fix_hint="Store scans inside the case folder (e.g. scans/ or originals/).",
            )
            return
        if not resolved.is_file():
            self.add_issue(
                "file_missing",
                f"{loc}.path",
                f"Local scan file does not exist: {rel_path}",
                fix_hint="Restore the scan from backup or fix the relative path.",
            )
            return
        expected_bytes = fobj.get("bytes")
        actual_bytes = resolved.stat().st_size
        if expected_bytes is not None and (type(expected_bytes) is not int or expected_bytes < 0 or expected_bytes != actual_bytes):
            self.add_issue(
                "byte_size_mismatch",
                f"{loc}.bytes",
                f"Recorded bytes ({expected_bytes}) do not match disk size ({actual_bytes}).",
                fix_hint=f"Run `rodovid hash-scan {self.root.name} {rel_path}` to refresh size and SHA-256.",
            )
        digest = fobj.get("sha256")
        if digest is not None:
            if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
                self.add_issue(
                    "invalid_sha256",
                    f"{loc}.sha256",
                    "sha256 must be a 64-character hexadecimal string.",
                    fix_hint=f"Run `rodovid hash-scan {self.root.name} {rel_path}`.",
                )
            elif self.verify_hashes:
                actual_sha = sha256_file(resolved)
                if actual_sha != digest.lower():
                    self.add_issue(
                        "sha256_mismatch",
                        f"{loc}.sha256",
                        f"SHA-256 mismatch for {rel_path} (expected {digest.lower()[:12]}..., got {actual_sha[:12]}...).",
                        fix_hint="Verify the file was not corrupted or modified, then update the hash if intentional.",
                    )

    def _check_cycles(self, graph: dict[str, list[str]], loc: str, warning: bool = False) -> None:
        done: set[str] = set()
        active: set[str] = set()
        for start in graph:
            if start in done:
                continue
            stack: list[tuple[str, bool]] = [(start, False)]
            while stack:
                node, exiting = stack.pop()
                if exiting:
                    active.discard(node)
                    done.add(node)
                elif node in active:
                    self.add_issue(
                        "cycle_detected",
                        loc,
                        f"Graph cycle detected through '{node}'.",
                        fix_hint=f"Inspect and break the cyclic link involving '{node}'.",
                        warning=warning,
                    )
                elif node not in done:
                    active.add(node)
                    stack.append((node, True))
                    for nxt in graph.get(node, []):
                        stack.append((nxt, False))

    def load(self) -> None:
        marker = self.root / "data" / "format.json"
        if not marker.is_file():
            self.format_error = True
            self.add_issue(
                "missing_format",
                "data/format.json",
                "Missing data/format.json schema marker.",
                fix_hint='Create data/format.json with {"schema_version": 1}.',
            )
        else:
            try:
                fmt = json.loads(marker.read_text(encoding="utf-8-sig"))
                if not isinstance(fmt, dict) or type(fmt.get("schema_version")) is not int or fmt["schema_version"] != 1:
                    raise ValueError("Unsupported schema_version (expected integer 1).")
            except (OSError, ValueError) as exc:
                self.format_error = True
                self.add_issue("invalid_format", "data/format.json", str(exc), fix_hint='Set {"schema_version": 1}.')

        for ns, filename in DATA_FILES.items():
            path = self.root / "data" / filename
            try:
                raw = path.read_text(encoding="utf-8-sig")
                if filename.endswith(".jsonl"):
                    records = [json.loads(line) for line in raw.splitlines() if line.strip()]
                else:
                    records = json.loads(raw)
                if not isinstance(records, list):
                    raise ValueError("Top-level JSON value must be an array.")
            except (OSError, ValueError, RecursionError) as exc:
                self.format_error = True
                self.add_issue(
                    "file_parse_error",
                    f"data/{filename}",
                    str(exc),
                    fix_hint=f"Fix JSON syntax or create an empty array in data/{filename}.",
                )
                continue

            for idx, rec in enumerate(records, 1):
                loc = f"data/{filename}:{idx}"
                if not isinstance(rec, dict):
                    self.add_issue("invalid_record", loc, "Record must be a JSON object.", fix_hint="Wrap record fields in {}.")
                    continue
                self.rows[ns].append((rec, loc))
                ident = rec.get("id")
                if not isinstance(ident, str) or not ident.strip():
                    self.add_issue("missing_id", loc, "Record requires a non-empty string 'id'.", fix_hint=f"Assign a unique '{ns}...' ID.")
                    continue
                if ident in self.index[ns]:
                    self.add_issue(
                        "duplicate_id",
                        loc,
                        f"Duplicate ID '{ident}' in namespace '{ns}'.",
                        fix_hint=f"Rename one of the duplicate '{ident}' records.",
                    )
                else:
                    self.index[ns][ident] = rec

    def validate(self) -> None:
        merges: dict[str, list[str]] = {}
        accepted_parents: dict[str, list[str]] = {}
        candidate_graph: dict[str, list[str]] = {}
        candidate_parents_by_child: dict[str, set[str]] = {}

        questions_path = self.root / "state" / "questions.md"
        questions_text = questions_path.read_text(encoding="utf-8-sig") if questions_path.is_file() else ""

        for ns, entries in self.rows.items():
            req = REQUIRED_FIELDS[ns]
            for rec, loc in entries:
                owner = (ns, rec.get("id", ""))
                self._require_fields(rec, req, loc)

                nullable = {"old_value", "new_value"}
                for field in req:
                    if field in nullable or field not in rec:
                        continue
                    val = rec[field]
                    if val is None or (isinstance(val, str) and not val.strip()):
                        self.add_issue(
                            "empty_required_field",
                            f"{loc}.{field}",
                            f"Required field '{field}' cannot be empty.",
                            fix_hint=f"Provide a non-empty value for '{field}'.",
                        )

                for str_field in (
                    "id", "source_id", "display_name", "title", "text_as_written",
                    "normalized_statement", "assessed_by", "assessed_at", "date",
                    "question_id", "query_or_route", "method", "result",
                    "next_step", "field", "reason", "author",
                ):
                    if str_field in rec and not isinstance(rec[str_field], str):
                        self.add_issue(
                            "invalid_type",
                            f"{loc}.{str_field}",
                            f"Expected string for '{str_field}'.",
                            fix_hint=f"Convert '{str_field}' to a string.",
                        )

                for conf_field in ("reading_confidence", "identity_confidence", "relationship_confidence", "confidence"):
                    if conf_field in rec:
                        self._check_confidence(rec[conf_field], f"{loc}.{conf_field}")

                if "depends_on" in rec:
                    self._check_ref_list(rec["depends_on"], None, f"{loc}.depends_on", owner)

                for ref_field, target_ns in (
                    ("claim_ids", "C"),
                    ("link_ids", "L"),
                    ("derived_from_source_ids", "S"),
                    ("source_ids", "S"),
                    ("subject_person_ids", "P"),
                    ("person_ids", "P"),
                ):
                    if ref_field in rec:
                        self._check_ref_list(rec[ref_field], target_ns, f"{loc}.{ref_field}", owner)

                if ns == "P":
                    self._check_enum(rec.get("living_status"), LIVING_STATUSES, f"{loc}.living_status")
                    if rec.get("merged_into") is not None:
                        mref = rec["merged_into"]
                        self._check_ref(mref, "P", f"{loc}.merged_into", owner)
                        target = mref.get("id") if isinstance(mref, dict) and mref.get("type") == "P" else mref
                        if isinstance(target, str) and isinstance(rec.get("id"), str):
                            merges.setdefault(rec["id"], []).append(target)
                    for nv in rec.get("name_variants", []) if isinstance(rec.get("name_variants"), list) else []:
                        if isinstance(nv, dict) and nv.get("source_id"):
                            self._check_ref(nv["source_id"], "S", f"{loc}.name_variants")
                    by = _extract_year(rec.get("birth_year"))
                    dy = _extract_year(rec.get("death_year"))
                    if by is not None and dy is not None:
                        if dy < by:
                            self.add_issue(
                                "impossible_lifespan",
                                loc,
                                f"death_year ({dy}) precedes birth_year ({by}).",
                                fix_hint="Verify and correct birth_year or death_year against primary sources.",
                            )
                        elif (dy - by) > 125:
                            self.add_issue(
                                "implausible_lifespan",
                                loc,
                                f"Lifespan span ({by}–{dy}, {dy - by} yrs) exceeds 125 years.",
                                fix_hint="Check whether two namesakes of different generations were merged into one record.",
                                warning=True,
                            )

                elif ns == "S":
                    kind_val = rec.get("kind")
                    if not isinstance(kind_val, str) or not kind_val.strip():
                        self.add_issue("invalid_kind", f"{loc}.kind", "Source 'kind' must be a non-empty string.", fix_hint="e.g. 'original_record'.")
                    elif self.strict_kinds and kind_val not in CORE_SOURCE_KINDS:
                        self._check_enum(kind_val, CORE_SOURCE_KINDS, f"{loc}.kind", warning=True)
                    if "independence_group" in rec and rec["independence_group"] is not None:
                        ig = rec["independence_group"]
                        if not isinstance(ig, str) or not ig.strip():
                            self.add_issue(
                                "invalid_independence_group",
                                f"{loc}.independence_group",
                                "independence_group must be a non-empty string identifier.",
                                fix_hint='Set independence_group to a shared record group ID (e.g. "IG_1895_baptism_42") or remove it.',
                            )
                    self._check_review_metadata(rec, loc)
                    if "locator_variants" in rec:
                        if not isinstance(rec["locator_variants"], list):
                            self.add_issue("invalid_type", f"{loc}.locator_variants", "locator_variants must be a list.")
                        else:
                            for v_idx, v in enumerate(rec["locator_variants"]):
                                if not isinstance(v, dict):
                                    self.add_issue("invalid_type", f"{loc}.locator_variants[{v_idx}]", "Each locator variant must be an object.")
                                    continue
                                self._require_fields(v, ("system", "value", "provenance", "source_ref", "relation"), f"{loc}.locator_variants[{v_idx}]")
                                if v.get("source_ref"):
                                    self._check_ref(v["source_ref"], None, f"{loc}.locator_variants[{v_idx}].source_ref")
                    if "files" in rec:
                        if not isinstance(rec["files"], list):
                            self.add_issue("invalid_type", f"{loc}.files", "files must be a list.")
                        else:
                            for f_idx, fobj in enumerate(rec["files"]):
                                self._check_local_file(fobj, f"{loc}.files[{f_idx}]")
                    if "transcript_path" in rec and rec["transcript_path"] is not None:
                        tp = rec["transcript_path"]
                        if not isinstance(tp, str) or not tp.strip():
                            self.add_issue("invalid_type", f"{loc}.transcript_path", "transcript_path must be a non-empty relative path string.")
                        else:
                            resolved_tp = (self.root / tp).resolve()
                            if resolved_tp != self.root and self.root not in resolved_tp.parents:
                                self.add_issue("path_traversal", f"{loc}.transcript_path", "Transcript path escapes the case directory.")
                            elif not resolved_tp.is_file():
                                self.add_issue(
                                    "file_missing",
                                    f"{loc}.transcript_path",
                                    f"Transcript file not found: {tp}",
                                    fix_hint="Check the relative path under the case directory.",
                                )

                elif ns == "C":
                    self._check_ref(rec.get("source_id"), "S", f"{loc}.source_id")
                    self._check_review_metadata(rec, loc)
                    self._check_enum(rec.get("statement_kind"), STATEMENT_KINDS, f"{loc}.statement_kind")
                    if rec.get("statement_kind") == "inference" and not rec.get("derivation"):
                        self.add_issue(
                            "missing_derivation",
                            f"{loc}.derivation",
                            "Claims with statement_kind='inference' must include a non-empty 'derivation'.",
                            fix_hint="Explain the documentary logic behind this inference.",
                        )
                    if "locator_bbox" in rec and rec["locator_bbox"] is not None:
                        bb = rec["locator_bbox"]
                        ok_bb = (
                            isinstance(bb, list)
                            and len(bb) == 4
                            and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in bb)
                            and 0.0 <= float(bb[0]) < float(bb[2]) <= 1.0
                            and 0.0 <= float(bb[1]) < float(bb[3]) <= 1.0
                        )
                        if not ok_bb:
                            self.add_issue(
                                "invalid_locator_bbox",
                                f"{loc}.locator_bbox",
                                "locator_bbox must be [x0, y0, x1, y1] normalized floats with 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1.",
                                fix_hint="Provide normalized crop coordinates like [0.05, 0.30, 0.95, 0.45].",
                            )
                    claim_yr = _extract_year(rec.get("event_year") or rec.get("date"))
                    if claim_yr is not None:
                        for subj_id in rec.get("subject_person_ids", []) if isinstance(rec.get("subject_person_ids"), list) else []:
                            subj = self.index["P"].get(subj_id)
                            if subj:
                                sdy = _extract_year(subj.get("death_year"))
                                if sdy is not None and claim_yr > sdy + 1 and str(rec.get("event_kind", "")).lower() not in ("probate", "burial", "estate", "memorial", "rehabilitation"):
                                    self.add_issue(
                                        "event_after_death",
                                        loc,
                                        f"Claim dated {claim_yr} occurs after {subj_id}'s recorded death_year ({sdy}).",
                                        fix_hint="Confirm whether this is a posthumous mention (set event_kind) or a different namesake.",
                                        warning=True,
                                    )

                elif ns == "L":
                    self._check_enum(rec.get("kind"), LINK_KINDS, f"{loc}.kind")
                    self._check_enum(rec.get("status"), LINK_STATUSES, f"{loc}.status")
                    if "relationship_nature" in rec:
                        self._check_enum(rec["relationship_nature"], RELATIONSHIP_NATURES, f"{loc}.relationship_nature")
                    roles = rec.get("roles")
                    people = rec.get("person_ids", [])
                    if not isinstance(roles, dict) or not isinstance(people, list):
                        self.add_issue(
                            "invalid_roles",
                            loc,
                            "'roles' must be an object and 'person_ids' must be a list.",
                            fix_hint='Example: "person_ids": ["P0001", "P0002"], "roles": {"parent": "P0001", "child": "P0002"}.',
                        )
                        continue
                    for role_name, pid in roles.items():
                        self._check_ref(pid, "P", f"{loc}.roles.{role_name}")
                        if pid not in people:
                            self.add_issue(
                                "role_not_in_person_ids",
                                f"{loc}.roles.{role_name}",
                                f"Role member '{pid}' is not listed in person_ids.",
                                fix_hint=f"Add '{pid}' to person_ids or fix roles.{role_name}.",
                            )
                    str_people = [p for p in people if isinstance(p, str)]
                    if len(str_people) != len(set(str_people)):
                        self.add_issue("duplicate_person_in_link", f"{loc}.person_ids", "Duplicate person ID in link.")

                    if rec.get("kind") == "parent_child":
                        if set(roles.keys()) != {"parent", "child"} or len(people) != 2:
                            self.add_issue(
                                "invalid_parent_child_roles",
                                f"{loc}.roles",
                                "parent_child links must connect exactly 2 people with roles {'parent', 'child'}.",
                                fix_hint="Create separate parent_child links for mother and father.",
                            )
                        parent_id, child_id = roles.get("parent"), roles.get("child")
                        if isinstance(parent_id, str) and isinstance(child_id, str):
                            if parent_id == child_id:
                                self.add_issue("self_parent", loc, "A person cannot be their own parent.")
                            if rec.get("status") != "rejected":
                                candidate_graph.setdefault(parent_id, []).append(child_id)
                                if rec.get("relationship_nature") == "biological":
                                    candidate_parents_by_child.setdefault(child_id, set()).add(parent_id)
                                if rec.get("status") in ("supported", "accepted_working"):
                                    accepted_parents.setdefault(parent_id, []).append(child_id)
                                # Biological chronology check on parent_child links
                                if rec.get("relationship_nature") in (None, "biological", "unspecified"):
                                    p_rec = self.index["P"].get(parent_id) or {}
                                    c_rec = self.index["P"].get(child_id) or {}
                                    p_by = _extract_year(p_rec.get("birth_year"))
                                    p_dy = _extract_year(p_rec.get("death_year"))
                                    c_by = _extract_year(c_rec.get("birth_year"))
                                    if p_by is not None and c_by is not None:
                                        age_at_birth = c_by - p_by
                                        if age_at_birth < 12:
                                            self.add_issue(
                                                "impossible_parent_age",
                                                loc,
                                                f"Parent {parent_id} (b. {p_by}) would be {age_at_birth} yrs old when child {child_id} was born ({c_by}).",
                                                fix_hint="Verify parent/child roles, birth years, or mark link 'rejected'.",
                                            )
                                        elif age_at_birth > 85:
                                            self.add_issue(
                                                "implausible_parent_age",
                                                loc,
                                                f"Parent {parent_id} (b. {p_by}) would be {age_at_birth} yrs old at {child_id}'s birth ({c_by}).",
                                                fix_hint="Check for a skipped generation or namesake parent.",
                                                warning=True,
                                            )
                                    if p_dy is not None and c_by is not None and c_by > p_dy + 1:
                                        self.add_issue(
                                            "child_born_after_parent_death",
                                            loc,
                                            f"Child {child_id} (b. {c_by}) was born more than 1 year after parent {parent_id} died ({p_dy}).",
                                            fix_hint="Verify dates or check whether an identically named relative is the true parent.",
                                        )

                    if rec.get("status") in ("supported", "accepted_working"):
                        if not rec.get("claim_ids"):
                            self.add_issue(
                                "missing_link_evidence",
                                f"{loc}.claim_ids",
                                "Accepted/supported links must cite at least one claim ID (C...).",
                                fix_hint="Link the supporting claim(s) in claim_ids or downgrade status to 'candidate'.",
                            )
                        elif rec.get("status") == "supported":
                            backing_sources = []
                            for cid in rec.get("claim_ids", []):
                                c_obj = self.index["C"].get(cid)
                                if c_obj:
                                    s_obj = self.index["S"].get(c_obj.get("source_id", ""))
                                    if s_obj:
                                        backing_sources.append(s_obj)
                            if backing_sources:
                                distinct_sids = {s["id"] for s in backing_sources if s.get("id")}
                                distinct_groups = {
                                    (s.get("independence_group") or s["id"]) for s in backing_sources if s.get("id")
                                }
                                if len(distinct_sids) >= 2 and len(distinct_groups) == 1:
                                    self.add_issue(
                                        "single_independence_group",
                                        loc,
                                        f"Link cites {len(distinct_sids)} sources, but all share independence_group '{next(iter(distinct_groups))}' (copies/mirrors of one record).",
                                        fix_hint="Corroborate with an independent record or note single-source basis in revisit_if.",
                                        warning=True,
                                    )
                                if all(s.get("kind") == "tree_assertion" for s in backing_sources):
                                    self.add_issue(
                                        "tree_assertion_only_supported",
                                        loc,
                                        "Supported link relies exclusively on unverified tree_assertion sources.",
                                        fix_hint="Downgrade status to 'candidate' until corroborated by a primary or independent record.",
                                        warning=True,
                                    )
                        for req_key in ("basis", "revisit_if", "assessed_by", "assessed_at"):
                            val = rec.get(req_key)
                            if not val or (isinstance(val, str) and not val.strip()):
                                self.add_issue(
                                    "missing_decision_basis",
                                    f"{loc}.{req_key}",
                                    f"Accepted/supported links require '{req_key}'.",
                                    fix_hint=f"Populate '{req_key}' explaining the decision.",
                                )
                        if "conflicts" not in rec:
                            self.add_issue(
                                "missing_conflicts",
                                f"{loc}.conflicts",
                                "Accepted/supported links must include 'conflicts' (may be []).",
                                fix_hint='Add "conflicts": [] if there are no conflicting records.',
                            )
                        if not rec.get("alternatives") and not rec.get("alternative_search_scope"):
                            self.add_issue(
                                "missing_alternatives",
                                loc,
                                "Accepted/supported links require 'alternatives' or 'alternative_search_scope'.",
                                fix_hint="Document considered alternative candidates or the scope searched.",
                            )

                elif ns == "SEARCH":
                    qid = rec.get("question_id")
                    if isinstance(qid, str) and (
                        not questions_text or not re.search(r"(?<![\w-])" + re.escape(qid) + r"(?![\w-])", questions_text)
                    ):
                        self.add_issue(
                            "missing_question_id",
                            f"{loc}.question_id",
                            f"Question ID '{qid}' was not found in state/questions.md.",
                            fix_hint=f"Add '{qid}' to cases/{self.root.name}/state/questions.md.",
                        )
                    if "access_status" in rec:
                        self._check_enum(rec["access_status"], ACCESS_STATUSES, f"{loc}.access_status")
                    if rec.get("repeat_of"):
                        self._check_ref(rec["repeat_of"], "SEARCH", f"{loc}.repeat_of", owner)
                        if not rec.get("repeat_reason"):
                            self.add_issue(
                                "missing_repeat_reason",
                                f"{loc}.repeat_reason",
                                "Repeated searches must include a 'repeat_reason'.",
                                fix_hint="Explain what changed (e.g. new index, wider year range).",
                            )
                    if "coverage_parts" in rec:
                        if not isinstance(rec["coverage_parts"], list):
                            self.add_issue("invalid_type", f"{loc}.coverage_parts", "coverage_parts must be a list.")
                        else:
                            for p_idx, part in enumerate(rec["coverage_parts"]):
                                if not isinstance(part, dict):
                                    self.add_issue("invalid_type", f"{loc}.coverage_parts[{p_idx}]", "Each coverage part must be an object.")
                                    continue
                                self._require_fields(part, ("unit", "from", "to", "fields", "method"), f"{loc}.coverage_parts[{p_idx}]")
                                a, b = part.get("from"), part.get("to")
                                if type(a) is int and type(b) is int and (a < 1 or b < a):
                                    self.add_issue(
                                        "invalid_coverage_range",
                                        f"{loc}.coverage_parts[{p_idx}]",
                                        f"Invalid range from={a}, to={b}.",
                                        fix_hint="Ensure 1 <= from <= to.",
                                    )
                    if rec.get("access_status") in ("access_blocked", "not_checked") and rec.get("coverage_parts"):
                        self.add_issue(
                            "blocked_access_coverage",
                            f"{loc}.coverage_parts",
                            "Cannot record inspected coverage_parts when access_status is blocked or not_checked.",
                            fix_hint="Remove coverage_parts or update access_status.",
                        )

                elif ns == "CHANGE":
                    target = rec.get("target_id")
                    ttype = rec.get("target_type")
                    if isinstance(target, dict):
                        self._check_ref(target, None, f"{loc}.target_id")
                    else:
                        matches = [k for k in self.index if isinstance(target, str) and target in self.index[k]]
                        inferred = ttype or (matches[0] if len(matches) == 1 else None)
                        self._check_ref(target, inferred, f"{loc}.target_id")
                    if "evidence_refs" in rec:
                        self._check_ref_list(rec["evidence_refs"], None, f"{loc}.evidence_refs")
                    if type(rec.get("applied")) is not bool:
                        self.add_issue(
                            "invalid_type",
                            f"{loc}.applied",
                            "Field 'applied' must be a JSON boolean (true/false).",
                            fix_hint="Set applied to true or false.",
                        )

        for child_id, parents in candidate_parents_by_child.items():
            if len(parents) > 2:
                self.add_issue(
                    "competing_biological_parents",
                    f"L:{child_id}",
                    f"Person '{child_id}' has {len(parents)} non-rejected biological parent candidates.",
                    fix_hint="Compare competing candidates and mark ruled-out links as 'rejected'.",
                    warning=True,
                )

        self._check_cycles(merges, "P.merged_into")
        self._check_cycles(accepted_parents, "L.biological")
        self._check_cycles(candidate_graph, "L.candidate_graph", warning=True)

    def run(self) -> dict[str, Any]:
        try:
            self.load()
            self.validate()
        except (TypeError, ValueError, OSError, KeyError, RecursionError) as exc:
            self.format_error = True
            self.add_issue("unexpected_structure", "registry", f"Unsupported nested structure: {type(exc).__name__}: {exc}")

        errors = sum(1 for it in self.issues if it["level"] == "error")
        warnings = sum(1 for it in self.issues if it["level"] == "warning")
        exit_code = 2 if self.format_error else (1 if errors else 0)
        return {
            "case_dir": str(self.root),
            "exit_code": exit_code,
            "errors": errors,
            "warnings": warnings,
            "counts": {k: len(v) for k, v in self.rows.items()},
            "issues": self.issues,
        }


def validate_case(case_dir: Path, verify_hashes: bool = False, strict_kinds: bool = False) -> dict[str, Any]:
    return RegistryValidator(case_dir, verify_hashes=verify_hashes, strict_kinds=strict_kinds).run()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a rodovid-studio case registry.")
    parser.add_argument("case_dir", nargs="?", default=".", help="Path to case directory (e.g. cases/<slug>)")
    parser.add_argument("--hashes", action="store_true", help="Verify SHA-256 hashes of local scan files")
    parser.add_argument("--strict-kinds", action="store_true", help="Warn on non-standard source kinds")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = parser.parse_args(argv)

    result = validate_case(Path(args.case_dir), verify_hashes=args.hashes, strict_kinds=args.strict_kinds)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for it in result["issues"]:
            hint = f" [hint: {it['fix_hint']}]" if it.get("fix_hint") else ""
            print(f"{it['level'].upper()} [{it['code']}] {it['location']}: {it['message']}{hint}")
        print(f"Registry validation: {result['errors']} error(s), {result['warnings']} warning(s).")
    return int(result["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
