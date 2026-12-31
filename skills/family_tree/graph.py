"""
Derive a structured generational family tree directly from a case's
`data/people.json` and `data/links.json` (single source of truth).
"""
import json
from collections import deque
from pathlib import Path
from typing import Any

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _format_years(person: dict) -> str:
    if person.get("years"):
        return str(person["years"])
    b = person.get("birth_year")
    d = person.get("death_year")
    if b and d:
        return f"{b}–{d}"
    if b and person.get("living_status") == "living":
        return f"b. {b}"
    if b:
        return f"b. {b}"
    if d:
        return f"d. {d}"
    return ""


def derive_tree_from_registry(case_dir: Path, branch_title: str = "Registry Lineage") -> dict[str, Any]:
    """
    Build a web-atlas compatible `tree` dict from `data/people.json` and `data/links.json`.
    Assigns generations upward from focal descendants (people with no recorded children).
    Returns `{}` if `people.json` is empty.
    """
    root = Path(case_dir).resolve()
    people_list = _load_json(root / "data" / "people.json", [])
    links_list = _load_json(root / "data" / "links.json", [])
    if not people_list:
        return {}

    people = {p["id"]: p for p in people_list if isinstance(p, dict) and p.get("id")}
    parents_of: dict[str, list[tuple[str, bool]]] = {pid: [] for pid in people}
    children_of: dict[str, list[str]] = {pid: [] for pid in people}
    person_is_hyp: dict[str, bool] = {}

    for lnk in links_list:
        if not isinstance(lnk, dict) or lnk.get("kind") != "parent_child":
            continue
        status = lnk.get("status", "candidate")
        if status == "rejected":
            continue
        roles = lnk.get("roles") or {}
        parent_id, child_id = roles.get("parent"), roles.get("child")
        if parent_id in people and child_id in people:
            is_hyp = status not in ("supported", "accepted_working")
            parents_of[child_id].append((parent_id, is_hyp))
            children_of[parent_id].append(child_id)
            if parent_id not in person_is_hyp:
                person_is_hyp[parent_id] = is_hyp
            else:
                person_is_hyp[parent_id] = person_is_hyp[parent_id] and is_hyp

    # Focal roots: people with no recorded children
    leaves = [pid for pid in people if not children_of[pid]] or list(people.keys())[:1]
    gen_of: dict[str, int] = {}
    q: deque[str] = deque()
    for pid in leaves:
        gen_of[pid] = 0
        q.append(pid)

    while q:
        cur = q.popleft()
        cur_g = gen_of[cur]
        for par, _ in parents_of.get(cur, []):
            nxt_g = cur_g + 1
            if par not in gen_of or nxt_g > gen_of[par]:
                gen_of[par] = nxt_g
                q.append(par)

    for pid in people:
        gen_of.setdefault(pid, 0)

    by_gen: dict[int, list[dict]] = {}
    for pid, person in people.items():
        g = gen_of[pid]
        role = person.get("role") or (
            "Living" if person.get("living_status") == "living" else f"Generation {ROMAN[g] if g < len(ROMAN) else g + 1}"
        )
        node = {
            "id": pid,
            "name": person.get("display_name", pid),
            "role": role,
            "years": _format_years(person),
            "place": person.get("birth_place") or person.get("place") or "",
            "note": person.get("notes") or "",
            "hyp": bool(person_is_hyp.get(pid, False)),
        }
        by_gen.setdefault(g, []).append(node)

    generations = []
    for g in sorted(by_gen.keys()):
        num = ROMAN[g] if g < len(ROMAN) else str(g + 1)
        generations.append({"label": f"Generation {num}", "nodes": by_gen[g]})

    return {
        "registry": {
            "title": branch_title,
            "generations": generations,
        }
    }
