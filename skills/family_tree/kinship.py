#!/usr/bin/env python3
"""
rodovid-studio — Shortest kinship path, weakest-link tracer & localized kinship resolver.

Computes exact localized kinship titles (loaded from `skills/family_tree/i18n/kinship/<lang>.json`,
including maternal vs. paternal distinctions like Ukrainian `вуйко`/`стрийко` and Polish `wuj`/`stryj`)
between any two people in a case registry, and surfaces the weakest evidentiary link along the path.
"""
import argparse
import json
from collections import deque
from pathlib import Path
from typing import Any

from engine.constants import (
    DATA_DIR_NAME,
    LINK_IDENTITY,
    LINK_PARENT_CHILD,
    LINK_SIBLINGS,
    LINK_SPOUSES,
    LINK_STATUS_RANK,
    LINKS_FILE,
    PEOPLE_FILE,
    STATUS_CANDIDATE,
    STATUS_REJECTED,
    load_json_file,
)
from engine.i18n_loader import available_locales, load_locale

KINSHIP_I18N_DIR = Path(__file__).resolve().parent / "i18n" / "kinship"
STATUS_RANK = LINK_STATUS_RANK


def _ordinal_en(n: int) -> str:
    if 10 <= (n % 100) <= 20:
        suf = "th"
    else:
        suf = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def _sex(person: dict[str, Any]) -> str:
    return str(person.get("sex", "")).upper()


def _great_prefixes(count: int, terms: dict[str, Any]) -> tuple[str, str]:
    """Build capitalized and lowercase great-prefix tokens from locale rules."""
    rep = str(terms.get("great_repeat_token") or "")
    if rep:
        raw = rep * max(1, count)
        return raw[:1].upper() + raw[1:], raw
    if count == 1:
        p = str(terms.get("great_one", "Great-"))
    else:
        p = str(terms.get("great_nth_tpl", "{ord} great-")).format(ord=_ordinal_en(count))
    return p, p.lower()


def _label_direct_ancestor(up: int, sex: str, terms: dict[str, Any]) -> str:
    if up == 1:
        return terms["father"] if sex == "M" else (terms["mother"] if sex == "F" else terms["parent"])
    if up == 2:
        return terms["grandfather"] if sex == "M" else (terms["grandmother"] if sex == "F" else terms["grandparent"])
    prefix, prefix_lower = _great_prefixes(up - 2, terms)
    tpl_key = "great_grandfather_tpl" if sex == "M" else ("great_grandmother_tpl" if sex == "F" else "great_grandparent_tpl")
    return str(terms[tpl_key]).format(prefix=prefix, prefix_lower=prefix_lower)


def _label_direct_descendant(down: int, sex: str, terms: dict[str, Any]) -> str:
    if down == 1:
        return terms["son"] if sex == "M" else (terms["daughter"] if sex == "F" else terms["child"])
    if down == 2:
        return terms["grandson"] if sex == "M" else (terms["granddaughter"] if sex == "F" else terms["grandchild"])
    prefix, prefix_lower = _great_prefixes(down - 2, terms)
    tpl_key = "great_grandson_tpl" if sex == "M" else ("great_granddaughter_tpl" if sex == "F" else "great_grandchild_tpl")
    return str(terms[tpl_key]).format(prefix=prefix, prefix_lower=prefix_lower)


def _describe_for_locale(
    steps: list[dict[str, Any]],
    people: dict[str, dict[str, Any]],
    terms: dict[str, Any],
) -> str:
    """Translate a shortest graph step list using a single locale's kinship JSON dictionary."""
    if not steps:
        return str(terms["same_person"])

    target = people.get(steps[-1]["to"], {})
    t_sex = _sex(target)
    # Strip zero-generation identity equivalence hops before classifying relationship direction
    eff_steps = [s for s in steps if s["dir"] != "identity"]
    if not eff_steps:
        return str(terms["same_person"])
    dirs = [s["dir"] for s in eff_steps]

    # Direct spousal link
    if dirs == ["spouse"]:
        return terms["husband"] if t_sex == "M" else (terms["wife"] if t_sex == "F" else terms["spouse"])

    # Explicit sibling edge
    if dirs == ["sibling"]:
        return terms["brother"] if t_sex == "M" else (terms["sister"] if t_sex == "F" else terms["sibling"])

    # Pure bloodline (up* then down*, optionally via sibling)
    if all(d in ("up", "down", "sibling") for d in dirs):
        up = dirs.count("up")
        down = dirs.count("down")
        has_sib = "sibling" in dirs
        seen_down = False
        valid_blood = True
        for d in dirs:
            if d == "down":
                seen_down = True
            elif d == "up" and seen_down:
                valid_blood = False
                break
        if valid_blood:
            eff_up = up + (1 if has_sib else 0)
            eff_down = down + (1 if has_sib else 0)

            if eff_down == 0 and eff_up > 0:
                return _label_direct_ancestor(eff_up, t_sex, terms)
            if eff_up == 0 and eff_down > 0:
                return _label_direct_descendant(eff_down, t_sex, terms)
            if eff_up == 1 and eff_down == 1:
                return terms["brother"] if t_sex == "M" else (terms["sister"] if t_sex == "F" else terms["sibling"])

            first_parent = people.get(eff_steps[0]["to"], {}) if eff_steps[0]["dir"] == "up" else {}
            side = _sex(first_parent)

            # Uncle / Aunt (up=2, down=1)
            if eff_up == 2 and eff_down == 1:
                if t_sex == "M":
                    if side == "F":
                        return terms["maternal_uncle"]
                    if side == "M":
                        return terms["paternal_uncle"]
                    return terms["uncle"]
                if t_sex == "F":
                    if side == "F":
                        return terms["maternal_aunt"]
                    if side == "M":
                        return terms["paternal_aunt"]
                    return terms["aunt"]
                return terms["aunt_uncle"]

            # Great-uncle / Great-aunt (up>=3, down=1)
            if eff_up >= 3 and eff_down == 1:
                if eff_up == 3:
                    if t_sex == "M":
                        return terms["great_uncle_1"]
                    if t_sex == "F":
                        return terms["great_aunt_1"]
                count = (eff_up - 3) if terms.get("great_repeat_token") else (eff_up - 2)
                prefix, prefix_lower = _great_prefixes(max(1, count), terms)
                tpl_key = "great_uncle_tpl" if t_sex == "M" else ("great_aunt_tpl" if t_sex == "F" else "great_aunt_uncle_tpl")
                return str(terms[tpl_key]).format(prefix=prefix, prefix_lower=prefix_lower)

            # Nephew / Niece (up=1, down>=2)
            if eff_up == 1 and eff_down == 2:
                return terms["nephew"] if t_sex == "M" else (terms["niece"] if t_sex == "F" else terms["nephew_niece"])
            if eff_up == 1 and eff_down >= 3:
                return terms["grand_nephew"] if t_sex == "M" else (terms["grand_niece"] if t_sex == "F" else terms["grand_nephew_niece"])

            # Cousins (eff_up >= 2 and eff_down >= 2)
            degree = min(eff_up, eff_down) - 1
            removed = abs(eff_up - eff_down)
            if degree == 1 and removed == 0:
                if t_sex == "M":
                    if side == "M":
                        return terms["paternal_cousin_m"]
                    if side == "F":
                        return terms["maternal_cousin_m"]
                    return terms["first_cousin_m"]
                if t_sex == "F":
                    if side == "M":
                        return terms["paternal_cousin_f"]
                    if side == "F":
                        return terms["maternal_cousin_f"]
                    return terms["first_cousin_f"]
                return terms["first_cousin"]

            base = str(terms["cousin_deg_tpl"]).format(ord=_ordinal_en(degree), deg=degree, deg_plus1=degree + 1)
            if removed > 0:
                return str(terms["cousin_removed_tpl"]).format(base=base, rem=removed)
            return base

    # Common in-law patterns
    if dirs == ["spouse", "up"]:
        sp_sex = _sex(people.get(eff_steps[0]["to"], {}))
        if t_sex == "M":
            return terms["father_in_law_h"] if sp_sex == "M" else (terms["father_in_law_w"] if sp_sex == "F" else terms["father_in_law"])
        if t_sex == "F":
            return terms["mother_in_law_h"] if sp_sex == "M" else (terms["mother_in_law_w"] if sp_sex == "F" else terms["mother_in_law"])
        return terms["parent_in_law"]
    if dirs == ["down", "spouse"]:
        return terms["son_in_law"] if t_sex == "M" else (terms["daughter_in_law"] if t_sex == "F" else terms["child_in_law"])
    if dirs in (["spouse", "sibling"], ["sibling", "spouse"], ["spouse", "up", "down"], ["up", "down", "spouse"]):
        return terms["brother_in_law"] if t_sex == "M" else (terms["sister_in_law"] if t_sex == "F" else terms["sibling_in_law"])

    return str(terms["related_steps_tpl"]).format(steps=len(steps))


def describe_relationship(
    steps: list[dict[str, Any]],
    people: dict[str, dict[str, Any]],
) -> dict[str, str]:
    """Translate a shortest graph step list into every installed kinship locale."""
    out: dict[str, str] = {}
    for code in available_locales(KINSHIP_I18N_DIR):
        terms = load_locale(KINSHIP_I18N_DIR, code)
        out[code] = _describe_for_locale(steps, people, terms)
    return out


def find_kinship_path(case_dir: Path, from_id: str, to_id: str) -> dict[str, Any]:
    root = Path(case_dir).resolve()
    people_list = load_json_file(root / DATA_DIR_NAME / PEOPLE_FILE, [])
    links_list = load_json_file(root / DATA_DIR_NAME / LINKS_FILE, [])
    people = {p["id"]: p for p in people_list if isinstance(p, dict) and p.get("id")}

    if from_id not in people or to_id not in people:
        return {"connected": False, "error": "Unknown person ID."}
    if from_id == to_id:
        return {
            "connected": True,
            "from_id": from_id,
            "to_id": to_id,
            "label": describe_relationship([], people),
            "steps": [],
            "weakest_link": None,
        }

    adj: dict[str, list[dict[str, Any]]] = {pid: [] for pid in people}
    for lnk in links_list:
        if not isinstance(lnk, dict) or lnk.get("status") == STATUS_REJECTED:
            continue
        kind = lnk.get("kind")
        status = lnk.get("status", STATUS_CANDIDATE)
        lid = lnk.get("id", "")
        roles = lnk.get("roles") or {}
        if kind == LINK_PARENT_CHILD:
            par, ch = roles.get("parent"), roles.get("child")
            if par in people and ch in people and par != ch:
                adj[ch].append({"to": par, "dir": "up", "link_id": lid, "status": status})
                adj[par].append({"to": ch, "dir": "down", "link_id": lid, "status": status})
        elif kind == LINK_SPOUSES:
            pids = [p for p in lnk.get("person_ids", []) if p in people]
            if len(pids) == 2 and pids[0] != pids[1]:
                adj[pids[0]].append({"to": pids[1], "dir": "spouse", "link_id": lid, "status": status})
                adj[pids[1]].append({"to": pids[0], "dir": "spouse", "link_id": lid, "status": status})
        elif kind == LINK_SIBLINGS:
            pids = [p for p in lnk.get("person_ids", []) if p in people]
            for i in range(len(pids)):
                for j in range(i + 1, len(pids)):
                    adj[pids[i]].append({"to": pids[j], "dir": "sibling", "link_id": lid, "status": status})
                    adj[pids[j]].append({"to": pids[i], "dir": "sibling", "link_id": lid, "status": status})
        elif kind == LINK_IDENTITY:
            pids = [p for p in lnk.get("person_ids", []) if p in people]
            if len(pids) == 2 and pids[0] != pids[1]:
                adj[pids[0]].append({"to": pids[1], "dir": "identity", "link_id": lid, "status": status})
                adj[pids[1]].append({"to": pids[0], "dir": "identity", "link_id": lid, "status": status})

    visited = {from_id}
    parent_step: dict[str, tuple[str, dict[str, Any]]] = {}
    q = deque([from_id])
    found = False
    while q:
        cur = q.popleft()
        if cur == to_id:
            found = True
            break
        edges = sorted(adj.get(cur, []), key=lambda e: STATUS_RANK.get(e["status"], 0), reverse=True)
        for edge in edges:
            nxt = edge["to"]
            if nxt not in visited:
                visited.add(nxt)
                parent_step[nxt] = (cur, edge)
                q.append(nxt)

    if not found:
        return {"connected": False, "from_id": from_id, "to_id": to_id, "steps": [], "weakest_link": None}

    steps: list[dict[str, Any]] = []
    cur = to_id
    while cur != from_id:
        prev, edge = parent_step[cur]
        steps.append({
            "from": prev,
            "from_name": people[prev].get("display_name", prev),
            "to": cur,
            "to_name": people[cur].get("display_name", cur),
            "dir": edge["dir"],
            "link_id": edge["link_id"],
            "status": edge["status"],
        })
        cur = prev
    steps.reverse()

    weakest = min(steps, key=lambda s: STATUS_RANK.get(s["status"], 0))
    label = describe_relationship(steps, people)
    return {
        "connected": True,
        "from_id": from_id,
        "to_id": to_id,
        "label": label,
        "steps": steps,
        "weakest_link": {
            "link_id": weakest["link_id"],
            "status": weakest["status"],
            "from_name": weakest["from_name"],
            "to_name": weakest["to_name"],
        },
    }


def export_kinship_graph(
    case_dir: Path,
    lang: str = "en",
    hide_living: bool = False,
) -> dict[str, Any]:
    """Export lightweight person+edge+localized-terms payload for offline client-side kinship calculation."""
    from engine.editions import mask_person

    root = Path(case_dir).resolve()
    people_list = load_json_file(root / DATA_DIR_NAME / PEOPLE_FILE, [])
    links_list = load_json_file(root / DATA_DIR_NAME / LINKS_FILE, [])
    nodes: dict[str, dict[str, str]] = {}
    for raw in people_list:
        if not isinstance(raw, dict) or not raw.get("id"):
            continue
        p = mask_person(raw, lang=lang, hide_living=hide_living)
        nodes[p["id"]] = {
            "id": p["id"],
            "name": p.get("display_name", p["id"]),
            "sex": str(p.get("sex", "")).upper(),
        }
    edges: list[dict[str, str]] = []
    for lnk in links_list:
        if not isinstance(lnk, dict) or lnk.get("status") == STATUS_REJECTED:
            continue
        kind = lnk.get("kind")
        status = lnk.get("status", STATUS_CANDIDATE)
        lid = lnk.get("id", "")
        roles = lnk.get("roles") or {}
        if kind == LINK_PARENT_CHILD:
            par, ch = roles.get("parent"), roles.get("child")
            if par in nodes and ch in nodes and par != ch:
                edges.append({"a": ch, "b": par, "dir": "up", "id": lid, "status": status})
        elif kind == LINK_SPOUSES:
            pids = [p for p in lnk.get("person_ids", []) if p in nodes]
            if len(pids) == 2 and pids[0] != pids[1]:
                edges.append({"a": pids[0], "b": pids[1], "dir": "spouse", "id": lid, "status": status})
        elif kind == LINK_SIBLINGS:
            pids = [p for p in lnk.get("person_ids", []) if p in nodes]
            for i in range(len(pids)):
                for j in range(i + 1, len(pids)):
                    edges.append({"a": pids[i], "b": pids[j], "dir": "sibling", "id": lid, "status": status})
        elif kind == LINK_IDENTITY:
            pids = [p for p in lnk.get("person_ids", []) if p in nodes]
            if len(pids) == 2 and pids[0] != pids[1]:
                edges.append({"a": pids[0], "b": pids[1], "dir": "identity", "id": lid, "status": status})
    return {
        "nodes": nodes,
        "edges": edges,
        "terms": load_locale(KINSHIP_I18N_DIR, lang),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("case_dir", help="Path to case directory")
    p.add_argument("from_id", help="Starting person ID (e.g. P0001)")
    p.add_argument("to_id", help="Target person ID (e.g. P0007)")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    res = find_kinship_path(Path(args.case_dir), args.from_id, args.to_id)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if not res.get("connected"):
        print(f"No kinship path found between {args.from_id} and {args.to_id}.")
        return 1
    for code, txt in res["label"].items():
        print(f"{code.upper()}: {txt}")
    if res.get("weakest_link"):
        wl = res["weakest_link"]
        print(f"Weakest link: {wl['link_id']} [{wl['status']}] ({wl['from_name']} <-> {wl['to_name']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
