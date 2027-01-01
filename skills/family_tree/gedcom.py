#!/usr/bin/env python3
"""
rodovid-studio — Pure-Python GEDCOM 5.5.1 / 7.0 import & export bridge.

- `export_gedcom(case_dir, out_path, proven_only=False)`: exports `data/people.json`
  and non-rejected `parent_child` / `spouses` links to a standard UTF-8 `.ged` file.
- `import_gedcom(ged_path, case_dir)`: ingests `INDI` and `FAM` records into `data/`,
  tagging imported tree facts as `tree_assertion` claims and `candidate` links so
  unverified assertions never masquerade as primary archival proof.
"""
import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

from engine.constants import (
    ACTIVE_LINK_STATUSES,
    CLAIMS_FILE,
    DATA_DIR_NAME,
    LINK_PARENT_CHILD,
    LINK_SPOUSES,
    LINKS_FILE,
    LIVING_STATUS_DECEASED,
    LIVING_STATUS_UNKNOWN,
    PEOPLE_FILE,
    PROVEN_LINK_STATUSES,
    SOURCE_TREE_ASSERTION,
    SOURCES_FILE,
    STATUS_CANDIDATE,
    load_json_file,
)
from engine.editions import MAX_PLAUSIBLE_LIFESPAN_YEARS, mask_person, scrub_hidden_names
from engine.i18n_loader import available_locales

YEAR_RE = re.compile(r"\b(1[0-9]{3}|20\d{2})\b")


def _next_numeric_id(records: list[dict[str, Any]], prefix: str) -> int:
    """Return max existing numeric suffix + 1 for IDs like P0001, preventing duplicate collisions on gaps."""
    rx = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    best = 0
    for rec in records:
        if isinstance(rec, dict) and isinstance(rec.get("id"), str):
            m = rx.match(rec["id"])
            if m:
                best = max(best, int(m.group(1)))
    return best + 1


def _ged_clean(val: Any) -> str:
    return re.sub(r"[\r\n]+", " ", str(val or "")).strip()


def _ged_name(display_name: str) -> str:
    cleaned = _ged_clean(display_name).replace("/", "")
    parts = cleaned.split()
    if len(parts) >= 2:
        return f"{' '.join(parts[:-1])} /{parts[-1]}/"
    return cleaned


def export_gedcom(
    case_dir: Path,
    out_path: Path,
    proven_only: bool = False,
    hide_living: bool = False,
    lang: str = "en",
) -> dict[str, int]:
    root = Path(case_dir).resolve()
    people_raw = load_json_file(root / DATA_DIR_NAME / PEOPLE_FILE, [])
    links = load_json_file(root / DATA_DIR_NAME / LINKS_FILE, [])
    people = [mask_person(p, lang=lang, hide_living=hide_living) for p in people_raw if isinstance(p, dict) and p.get("id")]
    hidden_names = [
        raw.get("display_name", "")
        for raw, masked in zip([p for p in people_raw if isinstance(p, dict) and p.get("id")], people)
        if masked.get("_redacted")
    ]
    people_by_id = {p["id"]: p for p in people}

    allowed_statuses = PROVEN_LINK_STATUSES if proven_only else ACTIVE_LINK_STATUSES
    active_links = [lnk for lnk in links if isinstance(lnk, dict) and lnk.get("status") in allowed_statuses]

    # Build family units from spouses and parent_child links
    families: list[dict[str, Any]] = []
    pair_to_fam: dict[tuple[str, ...], dict[str, Any]] = {}
    child_parents: dict[str, list[str]] = {}

    for lnk in active_links:
        kind = lnk.get("kind")
        roles = lnk.get("roles") or {}
        if kind == LINK_SPOUSES:
            pids = sorted({p for p in lnk.get("person_ids", []) if isinstance(p, str)})
            if len(pids) == 2 and tuple(pids) not in pair_to_fam:
                fam = {"id": f"F{len(families) + 1:04d}", "parents": pids, "children": []}
                families.append(fam)
                pair_to_fam[tuple(pids)] = fam
        elif kind == LINK_PARENT_CHILD:
            par, ch = roles.get("parent"), roles.get("child")
            if isinstance(par, str) and isinstance(ch, str) and par != ch:
                child_parents.setdefault(ch, [])
                if par not in child_parents[ch]:
                    child_parents[ch].append(par)

    for ch, pars in child_parents.items():
        key = tuple(sorted(pars[:2]))
        fam = pair_to_fam.get(key)
        if fam is None:
            fam = {"id": f"F{len(families) + 1:04d}", "parents": list(key), "children": []}
            families.append(fam)
            pair_to_fam[key] = fam
        if ch not in fam["children"]:
            fam["children"].append(ch)

    fams_by_parent: dict[str, list[str]] = {}
    famc_by_child: dict[str, list[str]] = {}
    for fam in families:
        for par in fam["parents"]:
            fams_by_parent.setdefault(par, []).append(fam["id"])
        for ch in fam["children"]:
            famc_by_child.setdefault(ch, []).append(fam["id"])

    lines = [
        "0 HEAD",
        "1 SOUR RODOVID_STUDIO",
        "2 NAME rodovid-studio",
        "1 GEDC",
        "2 VERS 5.5.1",
        "2 FORM LINEAGE-LINKED",
        "1 CHAR UTF-8",
        f"1 DATE {dt.date.today().strftime('%d %b %Y').upper()}",
    ]

    for p in people:
        pid = p["id"]
        lines.append(f"0 @{pid}@ INDI")
        lines.append(f"1 NAME {_ged_name(p.get('display_name', pid))}")
        sex = str(p.get("sex", "")).upper()
        if sex in ("M", "F", "X", "U"):
            lines.append(f"1 SEX {sex}")
        if p.get("birth_year") or p.get("birth_place"):
            lines.append("1 BIRT")
            if p.get("birth_year"):
                lines.append(f"2 DATE {_ged_clean(p['birth_year'])}")
            if p.get("birth_place"):
                lines.append(f"2 PLAC {_ged_clean(p['birth_place'])}")
        if p.get("death_year") or p.get("living_status") == "deceased":
            lines.append("1 DEAT" + (" Y" if not p.get("death_year") else ""))
            if p.get("death_year"):
                lines.append(f"2 DATE {_ged_clean(p['death_year'])}")
        if p.get("notes"):
            note_txt = scrub_hidden_names(str(p["notes"]), hidden_names, lang=lang) if hidden_names else str(p["notes"])
            lines.append(f"1 NOTE {_ged_clean(note_txt)}")
        for fid in famc_by_child.get(pid, []):
            lines.append(f"1 FAMC @{fid}@")
        for fid in fams_by_parent.get(pid, []):
            lines.append(f"1 FAMS @{fid}@")

    for fam in families:
        lines.append(f"0 @{fam['id']}@ FAM")
        pars = list(fam["parents"])
        if len(pars) == 2:
            s0 = str(people_by_id.get(pars[0], {}).get("sex", "")).upper()
            s1 = str(people_by_id.get(pars[1], {}).get("sex", "")).upper()
            if s0 == "F" and s1 != "F":
                pars = [pars[1], pars[0]]
            elif s1 == "M" and s0 != "M":
                pars = [pars[1], pars[0]]
        if len(pars) >= 1:
            s0 = str(people_by_id.get(pars[0], {}).get("sex", "")).upper()
            tag0 = "WIFE" if (len(pars) == 1 and s0 == "F") else "HUSB"
            lines.append(f"1 {tag0} @{pars[0]}@")
        if len(pars) >= 2:
            lines.append(f"1 WIFE @{pars[1]}@")
        for ch in fam["children"]:
            lines.append(f"1 CHIL @{ch}@")

    lines.append("0 TRLR")
    out = Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"individuals": len(people), "families": len(families)}


def import_gedcom(ged_path: Path, case_dir: Path, source_title: str | None = None) -> dict[str, int]:
    """Parse a GEDCOM file and append people, tree_assertion claims, and candidate links to a case."""
    ged = Path(ged_path).resolve()
    root = Path(case_dir).resolve()
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    people = load_json_file(data_dir / PEOPLE_FILE, [])
    sources = load_json_file(data_dir / SOURCES_FILE, [])
    claims = load_json_file(data_dir / CLAIMS_FILE, [])
    links = load_json_file(data_dir / LINKS_FILE, [])

    raw_lines = ged.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    indis: dict[str, dict[str, Any]] = {}
    fams: dict[str, dict[str, Any]] = {}
    cur_type = None
    cur_id = None
    cur_subtag = None

    for line in raw_lines:
        parts = re.split(r"\s+", line.strip(), maxsplit=2)
        if len(parts) < 2:
            continue
        level = parts[0]
        if level == "0":
            cur_subtag = None
            if len(parts) >= 3 and parts[1].startswith("@") and parts[1].endswith("@"):
                xref = parts[1].strip("@")
                tag = parts[2].strip().split()[0]
                if tag == "INDI":
                    cur_type, cur_id = "INDI", xref
                    indis[xref] = {
                        "name": xref, "sex": None, "birth_year": None, "birth_place": "",
                        "death_year": None, "deceased": False, "notes": "",
                    }
                elif tag == "FAM":
                    cur_type, cur_id = "FAM", xref
                    fams[xref] = {"parents": [], "children": [], "marr_date": "", "marr_place": ""}
                else:
                    cur_type, cur_id = None, None
            else:
                cur_type, cur_id = None, None
            continue

        tag = parts[1]
        val = parts[2].strip() if len(parts) > 2 else ""

        if cur_type == "INDI" and cur_id:
            rec = indis[cur_id]
            if level == "1":
                cur_subtag = tag
                if tag == "NAME":
                    if rec["name"] == cur_id:
                        rec["name"] = val.replace("/", "").strip() or cur_id
                elif tag == "SEX" and val.upper() in ("M", "F", "X", "U"):
                    rec["sex"] = val.upper()
                elif tag == "DEAT":
                    # `1 DEAT N` explicitly means NOT deceased; `1 DEAT` or `1 DEAT Y` means deceased
                    if val.upper() != "N":
                        rec["deceased"] = True
                elif tag == "NOTE" and val:
                    rec["notes"] = (rec["notes"] + " " + val).strip()
            elif level == "2":
                if cur_subtag == "BIRT" and tag == "DATE":
                    m = YEAR_RE.search(val)
                    if m:
                        rec["birth_year"] = int(m.group(1))
                elif cur_subtag == "BIRT" and tag == "PLAC":
                    rec["birth_place"] = val
                elif cur_subtag == "DEAT" and tag == "DATE":
                    rec["deceased"] = True
                    m = YEAR_RE.search(val)
                    if m:
                        rec["death_year"] = int(m.group(1))
                elif cur_subtag == "NOTE" and tag in ("CONT", "CONC") and val:
                    sep = " " if tag == "CONT" else ""
                    rec["notes"] = (rec["notes"] + sep + val).strip()
        elif cur_type == "FAM" and cur_id:
            fam = fams[cur_id]
            if level == "1":
                cur_subtag = tag
                ref = val.strip("@")
                if tag in ("HUSB", "WIFE") and ref and ref not in fam["parents"]:
                    fam["parents"].append(ref)
                elif tag == "CHIL" and ref and ref not in fam["children"]:
                    fam["children"].append(ref)
            elif level == "2" and cur_subtag == "MARR":
                if tag == "DATE" and val:
                    fam["marr_date"] = val
                elif tag == "PLAC" and val:
                    fam["marr_place"] = val

    today = dt.date.today().isoformat()
    next_p = _next_numeric_id(people, "P")
    next_s = _next_numeric_id(sources, "S")
    next_c = _next_numeric_id(claims, "C")
    next_l = _next_numeric_id(links, "L")

    src_id = f"S{next_s:04d}"
    sources.append(
        {
            "id": src_id,
            "title": source_title or f"Imported GEDCOM tree ({ged.name})",
            "kind": SOURCE_TREE_ASSERTION,
            "provenance": f"GEDCOM import from {ged.name}",
            "locator": ged.name,
            "received_at": today,
        }
    )

    xref_to_pid: dict[str, str] = {}
    pid_to_name: dict[str, str] = {}
    cur_year = dt.date.today().year
    for xref, rec in indis.items():
        pid = f"P{next_p:04d}"
        next_p += 1
        xref_to_pid[xref] = pid
        pid_to_name[pid] = rec["name"]
        if rec["deceased"] or (rec["birth_year"] and cur_year - rec["birth_year"] > MAX_PLAUSIBLE_LIFESPAN_YEARS):
            living_status = LIVING_STATUS_DECEASED
        else:
            living_status = LIVING_STATUS_UNKNOWN
        entry: dict[str, Any] = {
            "id": pid,
            "display_name": rec["name"],
            "living_status": living_status,
            "extensions": {"gedcom_xref": xref},
        }
        if rec["sex"]:
            entry["sex"] = rec["sex"]
        if rec["birth_year"]:
            entry["birth_year"] = rec["birth_year"]
        if rec["death_year"]:
            entry["death_year"] = rec["death_year"]
        if rec["birth_place"]:
            entry["birth_place"] = rec["birth_place"]
        if rec["notes"]:
            entry["notes"] = rec["notes"]
        people.append(entry)

    added_claims = 0
    added_links = 0
    seen_pc: set[tuple[str, str]] = set()
    seen_sp: set[tuple[str, str]] = set()

    for fxref, fam in fams.items():
        parents = [xref_to_pid[x] for x in fam["parents"] if x in xref_to_pid]
        children = [xref_to_pid[x] for x in fam["children"] if x in xref_to_pid]

        # Import spouse relationship when two distinct parents are listed in FAM
        if len(parents) >= 2 and parents[0] != parents[1]:
            sp_key = tuple(sorted((parents[0], parents[1])))
            if sp_key not in seen_sp:
                seen_sp.add(sp_key)
                cid = f"C{next_c:04d}"
                next_c += 1
                lid = f"L{next_l:04d}"
                next_l += 1
                n1, n2 = pid_to_name[sp_key[0]], pid_to_name[sp_key[1]]
                marr_bits = ", ".join(b for b in (fam.get("marr_date"), fam.get("marr_place")) if b)
                marr_suffix = f" (MARR: {marr_bits})" if marr_bits else ""
                claims.append(
                    {
                        "id": cid,
                        "source_id": src_id,
                        "subject_person_ids": [sp_key[0], sp_key[1]],
                        "text_as_written": f"GEDCOM FAM @{fxref}@ lists {n1} and {n2} as spouses{marr_suffix}.",
                        "statement_kind": "source_statement",
                        "normalized_statement": f"Imported GEDCOM tree asserts {n1} and {n2} were spouses{marr_suffix}.",
                        "locator": f"FAM @{fxref}@",
                        "reading_confidence": {"level": "high", "reason": "Structured GEDCOM tag parsed cleanly."},
                    }
                )
                links.append(
                    {
                        "id": lid,
                        "kind": LINK_SPOUSES,
                        "person_ids": [sp_key[0], sp_key[1]],
                        "roles": {"spouse_1": sp_key[0], "spouse_2": sp_key[1]},
                        "status": STATUS_CANDIDATE,
                        "claim_ids": [cid],
                        "identity_confidence": {"level": "low", "reason": "Unverified GEDCOM tree assertion."},
                        "relationship_confidence": {"level": "low", "reason": "Awaiting primary documentary record."},
                        "assessed_by": "gedcom-import",
                        "assessed_at": today,
                    }
                )
                added_claims += 1
                added_links += 1

        for par in parents:
            for ch in children:
                if par == ch or (par, ch) in seen_pc:
                    continue
                seen_pc.add((par, ch))
                cid = f"C{next_c:04d}"
                next_c += 1
                lid = f"L{next_l:04d}"
                next_l += 1
                pn, cn = pid_to_name[par], pid_to_name[ch]
                claims.append(
                    {
                        "id": cid,
                        "source_id": src_id,
                        "subject_person_ids": [par, ch],
                        "text_as_written": f"GEDCOM FAM @{fxref}@ lists {pn} as parent of {cn}.",
                        "statement_kind": "source_statement",
                        "normalized_statement": f"Imported GEDCOM tree asserts {pn} is parent of {cn}.",
                        "locator": f"FAM @{fxref}@",
                        "reading_confidence": {"level": "high", "reason": "Structured GEDCOM tag parsed cleanly."},
                    }
                )
                links.append(
                    {
                        "id": lid,
                        "kind": LINK_PARENT_CHILD,
                        "person_ids": [par, ch],
                        "roles": {"parent": par, "child": ch},
                        "status": STATUS_CANDIDATE,
                        "claim_ids": [cid],
                        "identity_confidence": {"level": "low", "reason": "Unverified GEDCOM tree assertion."},
                        "relationship_confidence": {"level": "low", "reason": "Awaiting primary documentary record."},
                        "assessed_by": "gedcom-import",
                        "assessed_at": today,
                    }
                )
                added_claims += 1
                added_links += 1

    (data_dir / "people.json").write_text(json.dumps(people, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (data_dir / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (data_dir / "claims.json").write_text(json.dumps(claims, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (data_dir / "links.json").write_text(json.dumps(links, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"people_added": len(indis), "claims_added": added_claims, "links_added": added_links}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GEDCOM 5.5.1 / 7.0 import & export for rodovid-studio.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_exp = sub.add_parser("export", help="Export case registry to a .ged file")
    p_exp.add_argument("case_dir", help="Case directory (e.g. cases/<slug>)")
    p_exp.add_argument("out_ged", help="Output .ged file path")
    p_exp.add_argument("--proven-only", action="store_true", help="Only export supported/accepted_working links")
    p_exp.add_argument("--hide-living", action="store_true", help="Mask living relatives for public export (default: keep full family details)")
    p_exp.add_argument("--lang", choices=available_locales(Path(__file__).resolve().parent.parent.parent / "engine" / "i18n"), default="en", help="Placeholder language when --hide-living is set")

    p_imp = sub.add_parser("import", help="Import a .ged file into a case as candidate tree assertions")
    p_imp.add_argument("ged_file", help="Input .ged file")
    p_imp.add_argument("case_dir", help="Target case directory (e.g. cases/<slug>)")
    p_imp.add_argument("--title", default=None, help="Custom source title")

    args = parser.parse_args(argv)
    if args.cmd == "export":
        res = export_gedcom(
            Path(args.case_dir),
            Path(args.out_ged),
            proven_only=args.proven_only,
            hide_living=args.hide_living,
            lang=args.lang,
        )
        print(f"EXPORTED GEDCOM: {args.out_ged} ({res['individuals']} individuals, {res['families']} families)")
    else:
        res = import_gedcom(Path(args.ged_file), Path(args.case_dir), source_title=args.title)
        print(f"IMPORTED GEDCOM: +{res['people_added']} people, +{res['claims_added']} claims, +{res['links_added']} candidate links")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
