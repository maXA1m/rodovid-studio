#!/usr/bin/env python3
"""
rodovid-studio — Historical jurisdiction-to-archive custodian router (Flagship Ukraine / CEE & Diaspora Pack).

Resolves a historical place, region, or migration era + year into period polity,
calendar system, record languages, primary record series, and modern digital archival
custodians enriched with live access/pacing metadata from `archives.py`.
"""
import argparse
import json
from pathlib import Path
from typing import Any

from skills.research.archives import check_archive

DATA_PATH = Path(__file__).resolve().parent / "data" / "cee_jurisdictions.json"


def load_jurisdictions() -> list[dict[str, Any]]:
    if not DATA_PATH.is_file():
        return []
    return json.loads(DATA_PATH.read_text(encoding="utf-8-sig"))


def resolve_jurisdiction(
    region_query: str,
    year: int | None = None,
    confession: str | None = None,
) -> dict[str, Any]:
    q = (region_query or "").strip().lower()
    tokens = [tok for tok in q.replace(",", " ").replace("-", " ").split() if len(tok) >= 2]
    all_entries = load_jurisdictions()
    scored: list[tuple[int, dict[str, Any]]] = []

    for entry in all_entries:
        score = 0
        aliases = [a.lower() for a in entry.get("aliases", [])]
        reg_text = (entry.get("region", "") + " " + entry.get("polity", "")).lower()
        if q and (q == entry.get("id", "").lower() or q in aliases):
            score += 10
        for a in aliases:
            if q and (q in a or a in q):
                score += 6
        for tok in tokens:
            if any(tok == a or tok in a for a in aliases):
                score += 4
            elif tok in reg_text:
                score += 2
        if year is not None:
            yrs = entry.get("years") or [0, 9999]
            if yrs[0] <= year <= yrs[1]:
                score += 2 if score > 0 else 0
            elif score > 0:
                score = max(1, score - 2)
        if score > 0:
            scored.append((score, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    matches = []
    for _, entry in scored[:4]:
        enriched_custodians = []
        for c in entry.get("custodians", []):
            arch = check_archive(c.get("archive_id", ""))
            enriched_custodians.append({
                "name": c["name"],
                "archive_id": c.get("archive_id"),
                "access_mode": arch.get("access_mode", "unknown_check_robots"),
                "pacing_seconds": arch.get("pacing_seconds", 2.5),
                "hosts": arch.get("hosts", []),
            })
        item = {
            "id": entry["id"],
            "region": entry["region"],
            "polity": entry["polity"],
            "years": entry["years"],
            "calendar": entry["calendar"],
            "record_languages": entry["record_languages"],
            "record_types": entry["record_types"],
            "custodians": enriched_custodians,
        }
        if confession:
            item["confession_note"] = (
                f"Filter parish/metrical books specifically for '{confession}' congregations "
                f"within {entry['region']}."
            )
        matches.append(item)

    return {
        "query": region_query,
        "year": year,
        "confession": confession,
        "matches": matches,
        "fallback_note": (
            ""
            if matches
            else "No CEE/Ukraine/Diaspora preset matched. Use `rodovid archives list` for general portals or inspect local county/parish catalogs."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--region", required=True, help="Historical or modern place/region (e.g. Podolia, Lviv, Poltava, Winnipeg, Galicia)")
    p.add_argument("--year", type=int, default=None, help="Event year (e.g. 1895, 1924, 1943)")
    p.add_argument("--confession", default=None, help="Optional confession (Orthodox, Greek-Catholic, Roman-Catholic, Jewish, Lutheran)")
    p.add_argument("--json", action="store_true", help="Emit structured JSON")
    args = p.parse_args(argv)

    res = resolve_jurisdiction(args.region, year=args.year, confession=args.confession)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if not res["matches"]:
        print(res["fallback_note"])
        return 0

    for m in res["matches"]:
        print(f"=== {m['region']} ({m['years'][0]}–{m['years'][1]}) ===")
        print(f"  Polity:    {m['polity']}")
        print(f"  Calendar:  {m['calendar']}")
        print(f"  Languages: {', '.join(m['record_languages'])}")
        print(f"  Records:   {'; '.join(m['record_types'])}")
        print("  Custodians:")
        for c in m["custodians"]:
            print(f"    - [{c['access_mode']}, >={c['pacing_seconds']}s] {c['name']}")
        if m.get("confession_note"):
            print(f"  Note:      {m['confession_note']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
