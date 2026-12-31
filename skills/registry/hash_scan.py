#!/usr/bin/env python3
"""
rodovid-studio — Compute SHA-256 and file size for a local scan/original and emit
a validator-compliant sources.json `files[]` JSON object (all 6 required fields).

Usage:
    python -m skills.registry.hash_scan cases/<slug> scans/example.png --provenance "Archive ref" --role primary_scan
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from .validator import sha256_file


def build_file_entry(
    case_dir: Path,
    file_path: Path,
    provenance: str,
    role: str = "primary_scan",
    received_at: str | None = None,
) -> dict:
    case_root = Path(case_dir).resolve()
    fp = Path(file_path)
    target = fp if fp.is_absolute() else (case_root / fp)
    if not target.is_file() and fp.is_file():
        target = fp.resolve()
    else:
        target = target.resolve()

    if not target.is_file():
        raise FileNotFoundError(f"File not found: {target}")
    if case_root not in target.parents:
        raise ValueError(f"File must be located inside case directory {case_root}: {target}")

    rel = target.relative_to(case_root).as_posix()
    return {
        "path": rel,
        "provenance": provenance,
        "received_at": received_at or dt.date.today().isoformat(),
        "sha256": sha256_file(target),
        "bytes": target.stat().st_size,
        "role": role,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("case_dir", help="Path to case directory (e.g. cases/<slug>)")
    parser.add_argument("file_path", help="Path to scan/original (relative to case_dir or full path inside case_dir)")
    parser.add_argument("--provenance", default="TODO: source archive or family donor", help="Origin/archive citation")
    parser.add_argument("--role", default="primary_scan", help="File role (e.g. primary_scan, excerpt, transcript, photo)")
    parser.add_argument("--received-at", default=None, help="ISO date YYYY-MM-DD (default: today)")
    args = parser.parse_args(argv)
    try:
        entry = build_file_entry(
            Path(args.case_dir),
            Path(args.file_path),
            provenance=args.provenance,
            role=args.role,
            received_at=args.received_at,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(entry, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
