#!/usr/bin/env python3
"""
rodovid-studio — Chromosome segment parser & triangulation overlap finder.

Reads CSV exports with columns such as `match` (or `name`), `chromosome` (or `chr`),
`start`, `end`, `cm`, and identifies overlapping multi-match intervals on the same chromosome.
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def _pick(row: dict[str, str], keys: tuple[str, ...], default: str = "") -> str:
    lower = {k.strip().lower(): v.strip() for k, v in row.items() if k}
    for k in keys:
        if k in lower and lower[k]:
            return lower[k]
    return default


def load_segments_csv(csv_path: Path) -> list[dict[str, Any]]:
    segments = []
    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            match_name = _pick(row, ("match", "name", "match name", "person"))
            chrom = _pick(row, ("chromosome", "chr"))
            start_s = _pick(row, ("start", "start location", "start_bp", "start position"))
            end_s = _pick(row, ("end", "end location", "end_bp", "end position"))
            cm_s = _pick(row, ("cm", "centimorgans", "length_cm", "segment_cm"))
            if not (match_name and chrom and start_s and end_s):
                continue
            try:
                start = int(start_s.replace(",", ""))
                end = int(end_s.replace(",", ""))
                cm = float(cm_s.replace(",", ".")) if cm_s else 0.0
            except ValueError:
                continue
            if end <= start:
                continue
            segments.append({"match": match_name, "chr": chrom, "start": start, "end": end, "cm": cm})
    return segments


def find_overlaps(segments: list[dict[str, Any]], min_cm: float = 7.0, min_overlap_bp: int = 1_000_000) -> list[dict[str, Any]]:
    by_chr: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for seg in segments:
        if seg.get("cm", 0) >= min_cm:
            by_chr[str(seg["chr"])].append(seg)

    overlaps = []
    for chrom, segs in sorted(by_chr.items()):
        segs.sort(key=lambda s: (s["start"], s["end"]))
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                a, b = segs[i], segs[j]
                if a["match"] == b["match"]:
                    continue
                ov_start = max(a["start"], b["start"])
                ov_end = min(a["end"], b["end"])
                if ov_end - ov_start >= min_overlap_bp:
                    overlaps.append(
                        {
                            "chr": chrom,
                            "match_a": a["match"],
                            "match_b": b["match"],
                            "overlap_start": ov_start,
                            "overlap_end": ov_end,
                            "overlap_mb": round((ov_end - ov_start) / 1_000_000, 2),
                            "cm_a": a["cm"],
                            "cm_b": b["cm"],
                        }
                    )
    return overlaps


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Find overlapping chromosome segments across DNA matches.")
    parser.add_argument("csv_files", nargs="+", help="One or more chromosome segment CSV files")
    parser.add_argument("--min-cm", type=float, default=7.0, help="Minimum segment cM (default: 7.0)")
    parser.add_argument("--min-mb", type=float, default=1.0, help="Minimum overlap length in Mb (default: 1.0)")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    segs = []
    for path_s in args.csv_files:
        segs.extend(load_segments_csv(Path(path_s)))
    overlaps = find_overlaps(segs, min_cm=args.min_cm, min_overlap_bp=int(args.min_mb * 1_000_000))
    if args.json:
        print(json.dumps({"segments": len(segs), "overlaps": overlaps}, ensure_ascii=False, indent=2))
    else:
        print(f"Loaded {len(segs)} segment(s); found {len(overlaps)} overlap(s) >= {args.min_mb} Mb:")
        for ov in overlaps:
            print(f"  Chr {ov['chr']}: {ov['match_a']} <-> {ov['match_b']} ({ov['overlap_start']:,}-{ov['overlap_end']:,}, {ov['overlap_mb']} Mb)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
