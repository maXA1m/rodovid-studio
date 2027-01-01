"""
Derive a structured generational family tree directly from a case's
`data/people.json` and `data/links.json` (single source of truth).
"""
from collections import deque
from pathlib import Path
from typing import Any

from engine.constants import (
    DATA_DIR_NAME,
    LINK_PARENT_CHILD,
    LINK_SIBLINGS,
    LINK_SPOUSES,
    LINKS_FILE,
    LIVING_STATUS_LIVING,
    PEOPLE_FILE,
    PROVEN_LINK_STATUSES,
    ROMAN_NUMERALS,
    STATUS_CANDIDATE,
    STATUS_REJECTED,
    load_json_file,
)
from engine.editions import mask_person, scrub_hidden_names
from engine.i18n_loader import load_locale

I18N_DIR = Path(__file__).resolve().parent / "i18n"


def _format_years(person: dict, lang: str = "en", loc: dict[str, Any] | None = None) -> str:
    if person.get("years"):
        return str(person["years"])
    b = person.get("birth_year")
    d = person.get("death_year")
    if b and d:
        return f"{b}–{d}"
    strings = loc if loc is not None else load_locale(I18N_DIR, lang)
    if b:
        return f"{strings.get('birth_prefix', 'b.')} {b}"
    if d:
        return f"{strings.get('death_prefix', 'd.')} {d}"
    return ""


def derive_tree_from_registry(
    case_dir: Path,
    branch_title: str = "Registry Lineage",
    hide_living: bool = False,
    lang: str = "en",
) -> dict[str, Any]:
    """
    Build a web-atlas compatible `tree` dict from `data/people.json` and `data/links.json`.
    Uses cycle-safe signed BFS over parent_child (+1/-1) and spouses/siblings (0) links
    so childless collateral relatives (e.g. aunts, great-uncles, childless spouses)
    stay in their true generation instead of collapsing into Generation I.
    Returns `{}` if `people.json` is empty.
    """
    root = Path(case_dir).resolve()
    people_list = load_json_file(root / DATA_DIR_NAME / PEOPLE_FILE, [])
    links_list = load_json_file(root / DATA_DIR_NAME / LINKS_FILE, [])
    if not people_list:
        return {}

    raw_people = {p["id"]: p for p in people_list if isinstance(p, dict) and p.get("id")}
    people = {pid: mask_person(p, lang=lang, hide_living=hide_living) for pid, p in raw_people.items()}
    hidden_names = [
        raw_people[pid].get("display_name", "")
        for pid, masked in people.items()
        if masked.get("_redacted")
    ]
    parents_of: dict[str, list[str]] = {pid: [] for pid in people}
    children_of: dict[str, list[str]] = {pid: [] for pid in people}
    spouses_of: dict[str, list[str]] = {pid: [] for pid in people}
    siblings_of: dict[str, list[str]] = {pid: [] for pid in people}
    # Track link statuses per person to determine whether a person is only a working hypothesis
    has_proven_link: set[str] = set()
    has_hyp_link: set[str] = set()

    for lnk in links_list:
        if not isinstance(lnk, dict):
            continue
        kind = lnk.get("kind")
        status = lnk.get("status", STATUS_CANDIDATE)
        if status == STATUS_REJECTED:
            continue
        is_proven = status in PROVEN_LINK_STATUSES
        roles = lnk.get("roles") or {}

        if kind == LINK_PARENT_CHILD:
            parent_id, child_id = roles.get("parent"), roles.get("child")
            if parent_id in people and child_id in people and parent_id != child_id:
                if parent_id not in parents_of[child_id]:
                    parents_of[child_id].append(parent_id)
                if child_id not in children_of[parent_id]:
                    children_of[parent_id].append(child_id)
                (has_proven_link if is_proven else has_hyp_link).update((parent_id, child_id))
        elif kind == LINK_SPOUSES:
            pids = [p for p in lnk.get("person_ids", []) if p in people]
            if len(pids) == 2 and pids[0] != pids[1]:
                a, b = pids
                if b not in spouses_of[a]:
                    spouses_of[a].append(b)
                if a not in spouses_of[b]:
                    spouses_of[b].append(a)
                (has_proven_link if is_proven else has_hyp_link).update((a, b))
        elif kind == LINK_SIBLINGS:
            pids = [p for p in lnk.get("person_ids", []) if p in people]
            for i in range(len(pids)):
                for j in range(i + 1, len(pids)):
                    a, b = pids[i], pids[j]
                    if b not in siblings_of[a]:
                        siblings_of[a].append(b)
                    if a not in siblings_of[b]:
                        siblings_of[b].append(a)
                    (has_proven_link if is_proven else has_hyp_link).update((a, b))

    # Build undirected weighted adjacency for signed generation assignment:
    # child -> parent (+1), parent -> child (-1), spouse/sibling (0).
    # Each node is visited at most once per component => guaranteed O(V+E), cycle-safe.
    adj: dict[str, list[tuple[str, int]]] = {pid: [] for pid in people}
    for ch, pars in parents_of.items():
        for par in pars:
            adj[ch].append((par, +1))
            adj[par].append((ch, -1))
    for pid, sps in spouses_of.items():
        for sp in sps:
            adj[pid].append((sp, 0))
    for pid, sibs in siblings_of.items():
        for sb in sibs:
            adj[pid].append((sb, 0))

    # Prefer starting each component from the youngest leaf (person with no children, highest birth_year)
    def _seed_key(pid: str) -> tuple[int, int, str]:
        has_ch = 1 if children_of[pid] else 0
        by = people[pid].get("birth_year")
        by_num = int(by) if isinstance(by, int) else -9999
        return (has_ch, -by_num, pid)

    gen_of: dict[str, int] = {}
    for seed in sorted(people.keys(), key=_seed_key):
        if seed in gen_of:
            continue
        comp: list[str] = []
        gen_of[seed] = 0
        q: deque[str] = deque([seed])
        while q:
            cur = q.popleft()
            comp.append(cur)
            cur_g = gen_of[cur]
            for nxt, delta in adj[cur]:
                if nxt not in gen_of:
                    gen_of[nxt] = cur_g + delta
                    q.append(nxt)
        # Shift component so youngest generation in this component starts at 0
        min_g = min(gen_of[p] for p in comp)
        if min_g != 0:
            for p in comp:
                gen_of[p] -= min_g

    loc = load_locale(I18N_DIR, lang)
    gen_tpl = str(loc.get("generation_label", "Generation {num}"))
    living_role = str(loc.get("living_role", "Living"))

    by_gen: dict[int, list[dict]] = {}
    for pid, person in people.items():
        g = gen_of.get(pid, 0)
        num = ROMAN_NUMERALS[g] if g < len(ROMAN_NUMERALS) else str(g + 1)
        is_hyp = (pid in has_hyp_link) and (pid not in has_proven_link)
        role = person.get("role") or (
            living_role if person.get("living_status") == LIVING_STATUS_LIVING else gen_tpl.format(num=num)
        )
        note_raw = person.get("notes") or ""
        note_clean = scrub_hidden_names(note_raw, hidden_names, lang=lang) if hidden_names else note_raw
        node = {
            "id": pid,
            "name": person.get("display_name", pid),
            "role": role,
            "years": _format_years(person, lang=lang, loc=loc),
            "place": person.get("birth_place") or person.get("place") or "",
            "note": note_clean,
            "hyp": is_hyp,
            "relations": {
                "parents": [{"id": p, "name": people[p].get("display_name", p)} for p in parents_of[pid]],
                "spouses": [{"id": p, "name": people[p].get("display_name", p)} for p in spouses_of[pid]],
                "children": [{"id": p, "name": people[p].get("display_name", p)} for p in children_of[pid]],
            },
        }
        by_gen.setdefault(g, []).append(node)

    generations = []
    for g in sorted(by_gen.keys()):
        num = ROMAN_NUMERALS[g] if g < len(ROMAN_NUMERALS) else str(g + 1)
        generations.append({"label": gen_tpl.format(num=num), "nodes": by_gen[g]})

    return {
        "registry": {
            "title": branch_title,
            "generations": generations,
        }
    }
