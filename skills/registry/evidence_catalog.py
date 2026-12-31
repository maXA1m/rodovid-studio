#!/usr/bin/env python3
"""
rodovid-studio — Pure-fact Evidence Catalog exporter.

Indexes `data/sources.json`, `data/claims.json`, `data/people.json`, and local scan
folders (`scans/`, `originals/evidence/`) into:
- `<out_dir>/EVIDENCE_DB.json` (machine-readable facts & scan inventory)
- `<out_dir>/EVIDENCE_CATALOG.md` (human-readable fact sheet with relative links)

Usage:
    python -m skills.registry.evidence_catalog cases/<slug> [--out exports/evidence_db]
"""
import argparse
import json
from pathlib import Path
from typing import Any

from .validator import sha256_file


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_evidence_catalog(case_dir: Path, out_dir: Path | None = None) -> dict[str, Any]:
    root = Path(case_dir).resolve()
    data_dir = root / "data"
    target_dir = Path(out_dir).resolve() if out_dir else (root / "exports" / "evidence_db")
    target_dir.mkdir(parents=True, exist_ok=True)

    sources = _load_json(data_dir / "sources.json", [])
    claims = _load_json(data_dir / "claims.json", [])
    people = {p["id"]: p.get("display_name", p["id"]) for p in _load_json(data_dir / "people.json", [])}

    claims_by_source: dict[str, list[dict]] = {}
    for c in claims:
        claims_by_source.setdefault(c.get("source_id", ""), []).append(c)

    registered_paths: set[Path] = set()
    db_sources = []
    missing_local_scans = []

    for s in sources:
        sid = s["id"]
        files_info = []
        for fobj in s.get("files") or []:
            rel = fobj["path"]
            abs_p = (root / rel).resolve()
            registered_paths.add(abs_p)
            if abs_p.is_file():
                digest = sha256_file(abs_p)
                size = abs_p.stat().st_size
                exists = True
            else:
                digest = fobj.get("sha256")
                size = fobj.get("bytes")
                exists = False
            files_info.append(
                {
                    "relative_path": rel,
                    "exists": exists,
                    "bytes": size,
                    "sha256": digest,
                    "provenance": fobj.get("provenance", ""),
                    "received_at": fobj.get("received_at", ""),
                    "role": fobj.get("role", ""),
                }
            )

        if s.get("kind") == "original_record" and not files_info:
            missing_local_scans.append(
                {
                    "source_id": sid,
                    "title": s.get("title", ""),
                    "locator": s.get("locator", ""),
                    "url": s.get("url", ""),
                }
            )

        facts = []
        for c in claims_by_source.get(sid, []):
            facts.append(
                {
                    "claim_id": c["id"],
                    "statement_kind": c.get("statement_kind"),
                    "locator": c.get("locator"),
                    "subjects": [f"{pid} ({people.get(pid, pid)})" for pid in c.get("subject_person_ids", [])],
                    "text_as_written": c.get("text_as_written"),
                    "normalized_statement": c.get("normalized_statement"),
                }
            )

        db_sources.append(
            {
                "source_id": sid,
                "kind": s.get("kind"),
                "title": s.get("title"),
                "provenance": s.get("provenance"),
                "locator": s.get("locator"),
                "url": s.get("url"),
                "review_status": s.get("review_status"),
                "local_files": files_info,
                "facts": facts,
            }
        )

    unregistered_scans = []
    for folder_rel in ("scans", "originals/evidence"):
        folder = root / folder_rel
        if not folder.is_dir():
            continue
        for p in sorted(folder.rglob("*")):
            if not p.is_file():
                continue
            res = p.resolve()
            if res not in registered_paths:
                unregistered_scans.append(
                    {
                        "relative_path": res.relative_to(root).as_posix(),
                        "bytes": res.stat().st_size,
                        "sha256": sha256_file(res),
                    }
                )

    catalog = {
        "case": root.name,
        "summary": {
            "people": len(people),
            "sources": len(db_sources),
            "claims": len(claims),
            "missing_local_scans": len(missing_local_scans),
            "unregistered_local_scans": len(unregistered_scans),
        },
        "sources": db_sources,
        "missing_local_scans": missing_local_scans,
        "unregistered_local_scans": unregistered_scans,
    }

    (target_dir / "EVIDENCE_DB.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        f"# Evidence Catalog — {root.name}",
        "",
        f"- People: **{len(people)}** | Sources: **{len(db_sources)}** | Claims: **{len(claims)}**",
        f"- Original records without local scan: **{len(missing_local_scans)}**",
        f"- Unregistered local scan files: **{len(unregistered_scans)}**",
        "",
        "## Sources & Literal Claims",
        "",
    ]
    for src in db_sources:
        md_lines.append(f"### {src['source_id']} — {src['title']}")
        md_lines.append(f"- **Kind:** `{src['kind']}` | **Locator:** {src['locator']}")
        if src.get("url"):
            md_lines.append(f"- **URL:** {src['url']}")
        for lf in src["local_files"]:
            status = "OK" if lf["exists"] else "MISSING"
            md_lines.append(f"- **Scan [{status}]:** `{lf['relative_path']}` (`{lf['bytes']}` bytes, `sha256:{(lf['sha256'] or '')[:12]}...`)")
        for f in src["facts"]:
            subj = ", ".join(f["subjects"]) if f["subjects"] else "—"
            md_lines.append(f"  - **{f['claim_id']}** ({subj}): {f['normalized_statement']}")
        md_lines.append("")

    if unregistered_scans:
        md_lines.extend(["## Unregistered Local Scans", ""])
        for u in unregistered_scans:
            md_lines.append(f"- `{u['relative_path']}` (`{u['bytes']}` bytes, `sha256:{u['sha256'][:12]}...`)")
        md_lines.append("")

    (target_dir / "EVIDENCE_CATALOG.md").write_text("\n".join(md_lines), encoding="utf-8")
    return catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("case_dir", help="Path to case directory (e.g. cases/<slug>)")
    parser.add_argument("--out", default=None, help="Output directory (default: <case_dir>/exports/evidence_db)")
    parser.add_argument("--json", action="store_true", help="Print JSON summary")
    args = parser.parse_args(argv)

    out_dir = Path(args.out) if args.out else None
    res = build_evidence_catalog(Path(args.case_dir), out_dir=out_dir)
    if args.json:
        print(json.dumps(res["summary"], ensure_ascii=False, indent=2))
    else:
        s = res["summary"]
        print(f"BUILT EVIDENCE CATALOG: {s['sources']} sources, {s['claims']} claims, {s['unregistered_local_scans']} unregistered scan(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
