#!/usr/bin/env python3
"""
rodovid-studio — File-locked atomic delta patcher for parallel AI subagents.

Allows concurrent subagents to submit compact JSON deltas (adding people, sources,
claims, links, searches, corrections, or updating fields) using symbolic temp IDs
(e.g. "$father", "$src1", "$claim1"). Acquires an exclusive case lock, allocates
collision-free sequential IDs (`P0008`, `S0006`, ...), validates the entire staged
registry in isolation via `RegistryValidator`, and commits atomically—rolling back
completely with structured `fix_hint`s if any error is detected.
"""
import argparse
import copy
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

from skills.registry.validator import DATA_FILES, RegistryValidator
from skills.research.locks import acquire_file_lock

ADD_SECTIONS = (
    ("add_people", "P", 4),
    ("add_sources", "S", 4),
    ("add_claims", "C", 4),
    ("add_links", "L", 4),
    ("add_searches", "SEARCH", 4),
    ("add_corrections", "CHANGE", 4),
)


def _next_numeric_id(records: list[dict[str, Any]], prefix: str) -> int:
    rx = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    best = 0
    for rec in records:
        if isinstance(rec, dict) and isinstance(rec.get("id"), str):
            m = rx.match(rec["id"])
            if m:
                best = max(best, int(m.group(1)))
    return best + 1


def _load_namespace(data_dir: Path, filename: str) -> list[dict[str, Any]]:
    path = data_dir / filename
    if not path.is_file():
        return []
    raw = path.read_text(encoding="utf-8-sig")
    if filename.endswith(".jsonl"):
        return [json.loads(ln) for ln in raw.splitlines() if ln.strip()]
    parsed = json.loads(raw)
    if not isinstance(parsed, list):
        raise ValueError(f"Expected JSON array in {path}")
    return parsed


def _write_namespace_atomic(data_dir: Path, filename: str, records: list[dict[str, Any]]) -> None:
    path = data_dir / filename
    tmp = path.with_name(f".{filename}.tmp")
    if filename.endswith(".jsonl"):
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    else:
        text = json.dumps(records, ensure_ascii=False, indent=2) + "\n"
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _resolve_temp_refs(obj: Any, id_map: dict[str, str]) -> Any:
    if isinstance(obj, str):
        return id_map.get(obj, obj)
    if isinstance(obj, list):
        return [_resolve_temp_refs(item, id_map) for item in obj]
    if isinstance(obj, dict):
        return {k: _resolve_temp_refs(v, id_map) for k, v in obj.items()}
    return obj


def _validate_staged(
    case_dir: Path,
    staged_data: dict[str, list[dict[str, Any]]],
    verify_hashes: bool = False,
) -> dict[str, Any]:
    """Validate staged registry in a temp folder without mutating the live case."""
    with tempfile.TemporaryDirectory(prefix="rodovid_patch_stage_") as td:
        stage_root = Path(td)
        stage_data = stage_root / "data"
        stage_data.mkdir(parents=True, exist_ok=True)
        fmt_src = case_dir / "data" / "format.json"
        if fmt_src.is_file():
            shutil.copy2(fmt_src, stage_data / "format.json")
        else:
            (stage_data / "format.json").write_text('{"schema_version": 1}\n', encoding="utf-8")

        for ns, filename in DATA_FILES.items():
            _write_namespace_atomic(stage_data, filename, staged_data[ns])

        # Copy state/questions.md so SEARCH question_id checks run faithfully
        q_src = case_dir / "state" / "questions.md"
        if q_src.is_file():
            (stage_root / "state").mkdir(parents=True, exist_ok=True)
            shutil.copy2(q_src, stage_root / "state" / "questions.md")

        # Validate local scan paths against live case_dir when files[] are referenced
        validator = RegistryValidator(stage_root, verify_hashes=verify_hashes)
        validator.load()
        validator.root = case_dir.resolve()
        validator.validate()

        errors = sum(1 for it in validator.issues if it["level"] == "error")
        warnings = sum(1 for it in validator.issues if it["level"] == "warning")
        exit_code = 2 if validator.format_error else (1 if errors else 0)
        return {
            "exit_code": exit_code,
            "errors": errors,
            "warnings": warnings,
            "issues": validator.issues,
        }


def apply_patch(
    case_dir: Path,
    delta: dict[str, Any],
    auto_ids: bool = True,
    dry_run: bool = False,
    verify_hashes: bool = False,
) -> dict[str, Any]:
    root = Path(case_dir).resolve()
    data_dir = root / "data"
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Case data directory not found: {data_dir}")
    if not isinstance(delta, dict):
        raise ValueError("Delta payload must be a JSON object.")

    with acquire_file_lock(data_dir / ".patch.lock"):
        current: dict[str, list[dict[str, Any]]] = {
            ns: _load_namespace(data_dir, fn) for ns, fn in DATA_FILES.items()
        }
        staged: dict[str, list[dict[str, Any]]] = copy.deepcopy(current)
        next_num = {ns: _next_numeric_id(staged[ns], ns) for ns in DATA_FILES}

        id_map: dict[str, str] = {}
        pending_adds: list[tuple[str, dict[str, Any]]] = []

        # Pass 1: allocate deterministic IDs for all new records and map temp_ids
        for key, ns, pad in ADD_SECTIONS:
            items = delta.get(key) or []
            if not isinstance(items, list):
                raise ValueError(f"Delta field '{key}' must be a JSON array.")
            for raw in items:
                if not isinstance(raw, dict):
                    raise ValueError(f"Items in '{key}' must be JSON objects.")
                rec = copy.deepcopy(raw)
                temp_id = rec.pop("temp_id", None)
                explicit_id = rec.get("id")
                if isinstance(explicit_id, str) and explicit_id.startswith("$"):
                    temp_id = temp_id or explicit_id
                    explicit_id = None
                if not explicit_id:
                    if not auto_ids:
                        raise ValueError(f"Missing 'id' in '{key}' record (pass --auto-ids to assign automatically).")
                    assigned = f"{ns}{next_num[ns]:0{pad}d}"
                    next_num[ns] += 1
                    rec["id"] = assigned
                else:
                    assigned = str(explicit_id)
                if isinstance(temp_id, str) and temp_id.strip():
                    if temp_id in id_map:
                        raise ValueError(f"Duplicate temp_id in delta: {temp_id}")
                    id_map[temp_id] = assigned
                pending_adds.append((ns, rec))

        # Pass 2: resolve all $temp_id references across newly added records
        added_counts = {ns: 0 for ns in DATA_FILES}
        for ns, rec in pending_adds:
            resolved_rec = _resolve_temp_refs(rec, id_map)
            staged[ns].append(resolved_rec)
            added_counts[ns] += 1

        # Pass 3: apply field updates to existing (or newly added) records
        updated_count = 0
        for upd in delta.get("update_records") or []:
            if not isinstance(upd, dict):
                raise ValueError("Items in 'update_records' must be JSON objects.")
            ns = upd.get("namespace")
            target_id = _resolve_temp_refs(upd.get("id"), id_map)
            patch_fields = _resolve_temp_refs(upd.get("set") or {}, id_map)
            if ns not in DATA_FILES or not isinstance(target_id, str) or not isinstance(patch_fields, dict):
                raise ValueError(f"Invalid update_records entry: {upd}")
            found = None
            for rec in staged[ns]:
                if rec.get("id") == target_id:
                    found = rec
                    break
            if found is None:
                raise ValueError(f"update_records target not found: {ns}/{target_id}")
            for fk, fv in patch_fields.items():
                if fk == "id":
                    raise ValueError("Cannot mutate record 'id' via update_records.")
                found[fk] = fv
            updated_count += 1

        # Pass 4: validate entire staged registry before touching disk
        val = _validate_staged(root, staged, verify_hashes=verify_hashes)
        if val["exit_code"] != 0:
            return {
                "ok": False,
                "applied": False,
                "dry_run": dry_run,
                "id_map": id_map,
                "added": added_counts,
                "updated": updated_count,
                "validation": val,
            }

        if not dry_run:
            for ns, filename in DATA_FILES.items():
                if staged[ns] != current[ns]:
                    _write_namespace_atomic(data_dir, filename, staged[ns])

        return {
            "ok": True,
            "applied": not dry_run,
            "dry_run": dry_run,
            "id_map": id_map,
            "added": added_counts,
            "updated": updated_count,
            "validation": val,
        }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("case_dir", help="Path to case directory")
    p.add_argument("delta_json", help="Path to delta JSON file (or '-' for stdin)")
    p.add_argument("--auto-ids", action="store_true", default=True, help="Auto-assign sequential IDs (default: enabled)")
    p.add_argument("--no-auto-ids", dest="auto_ids", action="store_false", help="Require explicit IDs in delta")
    p.add_argument("--dry-run", action="store_true", help="Validate and resolve IDs without writing files")
    p.add_argument("--hashes", action="store_true", help="Also verify SHA-256 hashes of referenced scan files")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON result")
    args = p.parse_args(argv)

    try:
        raw_text = sys.stdin.read() if args.delta_json == "-" else Path(args.delta_json).read_text(encoding="utf-8-sig")
        delta = json.loads(raw_text)
        res = apply_patch(
            Path(args.case_dir),
            delta,
            auto_ids=args.auto_ids,
            dry_run=args.dry_run,
            verify_hashes=args.hashes,
        )
    except Exception as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(f"PATCH ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        if not res["ok"]:
            print("PATCH REJECTED (rolled back; zero files modified):", file=sys.stderr)
            for it in res["validation"]["issues"]:
                hint = f" [hint: {it['fix_hint']}]" if it.get("fix_hint") else ""
                print(f"  {it['level'].upper()} [{it['code']}] {it['location']}: {it['message']}{hint}", file=sys.stderr)
        else:
            verb = "DRY-RUN OK" if res["dry_run"] else "PATCH APPLIED"
            counts = ", ".join(f"+{v} {k}" for k, v in res["added"].items() if v)
            print(f"{verb}: {counts or 'no additions'}, {res['updated']} updated, {res['validation']['warnings']} warning(s).")
            if res["id_map"]:
                print("  ID map:", ", ".join(f"{k} -> {v}" for k, v in res["id_map"].items()))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
