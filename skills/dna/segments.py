#!/usr/bin/env python3
"""
rodovid-studio — Chromosome segment parser & candidate overlap / triangulation finder.

Reads CSV exports with columns such as `match` (or `name`), `chromosome` (or `chr`),
`start`, `end`, `cm`, and identifies overlapping multi-match intervals on the same chromosome.

Note: Two matches overlapping on a single tester's chromosome are only *candidate overlaps*
(they may sit on opposite maternal/paternal copies) until verified that Match A and Match B
also share DNA with each other (`--shared-edges`).
"""
import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


def _normalize_chr(raw: str) -> str:
    s = re.sub(r"^chr(?:omosome)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    if s.isdigit():
        return str(int(s))
    return s.upper()


def _pick(row: dict[str, str], keys: tuple[str, ...], default: str = "") -> str:
    lower = {k.strip().lower(): v.strip() for k, v in row.items() if k}
    for k in keys:
        if k in lower and lower[k]:
            return lower[k]
    return default


def load_segments_csv(csv_path: Path) -> list[dict[str, Any]]:
    segments = []
    seen: set[tuple[str, str, int, int]] = set()
    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            match_name = _pick(row, ("match", "name", "match name", "person"))
            chrom_raw = _pick(row, ("chromosome", "chr"))
            start_s = _pick(row, ("start", "start location", "start_bp", "start position"))
            end_s = _pick(row, ("end", "end location", "end_bp", "end position"))
            cm_s = _pick(row, ("cm", "centimorgans", "length_cm", "segment_cm"))
            if not (match_name and chrom_raw and start_s and end_s):
                continue
            try:
                start = int(start_s.replace(",", ""))
                end = int(end_s.replace(",", ""))
                cm = float(cm_s.replace(",", ".")) if cm_s else 0.0
            except ValueError:
                continue
            if end <= start:
                continue
            chrom = _normalize_chr(chrom_raw)
            key = (match_name, chrom, start, end)
            if key in seen:
                continue
            seen.add(key)
            segments.append({"match": match_name, "chr": chrom, "start": start, "end": end, "cm": cm})
    return segments


def find_overlaps(
    segments: list[dict[str, Any]],
    min_cm: float = 7.0,
    min_overlap_bp: int = 1_000_000,
    shared_pairs: set[tuple[str, str]] | None = None,
) -> list[dict[str, Any]]:
    by_chr: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for seg in segments:
        if seg.get("cm", 0) >= min_cm:
            by_chr[_normalize_chr(str(seg["chr"]))].append(seg)

    def _chr_sort_key(c: str) -> tuple[int, int, str]:
        return (0, int(c), "") if c.isdigit() else (1, 0, c)

    overlaps = []
    for chrom in sorted(by_chr.keys(), key=_chr_sort_key):
        segs = by_chr[chrom]
        segs.sort(key=lambda s: (s["start"], s["end"]))
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                a, b = segs[i], segs[j]
                if a["match"] == b["match"]:
                    continue
                ov_start = max(a["start"], b["start"])
                ov_end = min(a["end"], b["end"])
                if ov_end - ov_start >= min_overlap_bp:
                    pair = (min(a["match"], b["match"]), max(a["match"], b["match"]))
                    if shared_pairs is not None and pair in shared_pairs:
                        tri_status = "verified_shared_match"
                    elif shared_pairs is not None:
                        tri_status = "unconfirmed_opposite_copy_possible"
                    else:
                        tri_status = "overlap_only_verify_shared_match"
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
                            "triangulation_status": tri_status,
                        }
                    )
    return overlaps


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Find overlapping chromosome segments across DNA matches.")
    parser.add_argument("csv_files", nargs="+", help="One or more chromosome segment CSV files")
    parser.add_argument("--min-cm", type=float, default=7.0, help="Minimum segment cM (default: 7.0)")
    parser.add_argument("--min-mb", type=float, default=1.0, help="Minimum overlap length in Mb (default: 1.0)")
    parser.add_argument("--shared-edges", default=None, help="Optional matches/edges JSON to verify 3-way shared matches")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    segs = []
    seen_all: set[tuple[str, str, int, int]] = set()
    for path_s in args.csv_files:
        for s in load_segments_csv(Path(path_s)):
            k = (s["match"], s["chr"], s["start"], s["end"])
            if k not in seen_all:
                seen_all.add(k)
                segs.append(s)

    shared_pairs = None
    if args.shared_edges:
        ed = json.loads(Path(args.shared_edges).read_text(encoding="utf-8-sig"))
        shared_pairs = set()
        for e in ed.get("edges", []):
            a, b = e.get("a"), e.get("b")
            if a and b and float(e.get("cm_between", 0) or 0) >= args.min_cm:
                shared_pairs.add((min(a, b), max(a, b)))

    overlaps = find_overlaps(segs, min_cm=args.min_cm, min_overlap_bp=int(args.min_mb * 1_000_000), shared_pairs=shared_pairs)
    if args.json:
        print(json.dumps({"segments": len(segs), "overlaps": overlaps}, ensure_ascii=False, indent=2))
    else:
        print(f"Loaded {len(segs)} segment(s); found {len(overlaps)} candidate overlap(s) >= {args.min_mb} Mb:")
        for ov in overlaps:
            tag = " [verified shared]" if ov["triangulation_status"] == "verified_shared_match" else " [overlap only]"
            print(f"  Chr {ov['chr']}: {ov['match_a']} <-> {ov['match_b']} ({ov['overlap_start']:,}-{ov['overlap_end']:,}, {ov['overlap_mb']} Mb){tag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
