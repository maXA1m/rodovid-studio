#!/usr/bin/env python3
"""
rodovid-studio — Shortest kinship path, weakest-link tracer & EN/UK kinship title resolver.

Computes exact English and traditional Ukrainian kinship titles (including maternal vs.
paternal distinctions like `вуйко`/`стрийко` and `вуєчний`/`стриєчний`) between any two
people in a case registry, and surfaces the weakest evidentiary link along the path.
"""
import argparse
import json
from collections import deque
from pathlib import Path
from typing import Any

STATUS_RANK = {
    "supported": 3,
    "accepted_working": 2,
    "candidate": 1,
    "unresolved": 0,
}


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _ordinal_en(n: int) -> str:
    if 10 <= (n % 100) <= 20:
        suf = "th"
    else:
        suf = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def _sex(person: dict[str, Any]) -> str:
    return str(person.get("sex", "")).upper()


def _label_direct_ancestor(up: int, sex: str) -> tuple[str, str]:
    if up == 1:
        if sex == "M":
            return ("Father", "Батько")
        if sex == "F":
            return ("Mother", "Мати")
        return ("Parent", "Один із батьків")
    if up == 2:
        if sex == "M":
            return ("Grandfather", "Дід")
        if sex == "F":
            return ("Grandmother", "Баба")
        return ("Grandparent", "Дід / Баба")
    greats = up - 2
    en_prefix = "Great-" if greats == 1 else f"{_ordinal_en(greats)} great-"
    uk_prefix = "пра" * greats
    if sex == "M":
        return (f"{en_prefix}grandfather", f"{uk_prefix.capitalize()}дід")
    if sex == "F":
        return (f"{en_prefix}grandmother", f"{uk_prefix.capitalize()}баба")
    return (f"{en_prefix}grandparent", f"{uk_prefix.capitalize()}дід / {uk_prefix}баба")


def _label_direct_descendant(down: int, sex: str) -> tuple[str, str]:
    if down == 1:
        if sex == "M":
            return ("Son", "Син")
        if sex == "F":
            return ("Daughter", "Донька")
        return ("Child", "Дитина")
    if down == 2:
        if sex == "M":
            return ("Grandson", "Онук")
        if sex == "F":
            return ("Granddaughter", "Онука")
        return ("Grandchild", "Онук / Онука")
    greats = down - 2
    en_prefix = "Great-" if greats == 1 else f"{_ordinal_en(greats)} great-"
    uk_prefix = "пра" * greats
    if sex == "M":
        return (f"{en_prefix}grandson", f"{uk_prefix.capitalize()}онук")
    if sex == "F":
        return (f"{en_prefix}granddaughter", f"{uk_prefix.capitalize()}онука")
    return (f"{en_prefix}grandchild", f"{uk_prefix.capitalize()}онук / {uk_prefix}онука")


def describe_relationship(
    steps: list[dict[str, Any]],
    people: dict[str, dict[str, Any]],
) -> dict[str, str]:
    """Translate a shortest graph step list into English and traditional Ukrainian kinship titles."""
    if not steps:
        return {"en": "Same person", "uk": "Та сама особа"}

    target = people.get(steps[-1]["to"], {})
    t_sex = _sex(target)
    dirs = [s["dir"] for s in steps]

    # Direct spousal link
    if dirs == ["spouse"]:
        if t_sex == "M":
            return {"en": "Husband", "uk": "Чоловік"}
        if t_sex == "F":
            return {"en": "Wife", "uk": "Дружина"}
        return {"en": "Spouse", "uk": "Подружжя"}

    # Explicit sibling edge
    if dirs == ["sibling"]:
        if t_sex == "M":
            return {"en": "Brother", "uk": "Брат"}
        if t_sex == "F":
            return {"en": "Sister", "uk": "Сестра"}
        return {"en": "Sibling", "uk": "Брат / Сестра"}

    # Pure bloodline (up* then down*, optionally via sibling)
    if all(d in ("up", "down", "sibling") for d in dirs):
        up = dirs.count("up")
        down = dirs.count("down")
        has_sib = "sibling" in dirs
        # Only exact up* [sibling] down* forms a clean consanguineal relation
        seen_down = False
        valid_blood = True
        for d in dirs:
            if d == "down":
                seen_down = True
            elif d == "up" and seen_down:
                valid_blood = False
                break
        if valid_blood:
            # Normalize explicit sibling hop as +1 up / +1 down through shared parents
            eff_up = up + (1 if has_sib else 0)
            eff_down = down + (1 if has_sib else 0)

            if eff_down == 0 and eff_up > 0:
                en, uk = _label_direct_ancestor(eff_up, t_sex)
                return {"en": en, "uk": uk}
            if eff_up == 0 and eff_down > 0:
                en, uk = _label_direct_descendant(eff_down, t_sex)
                return {"en": en, "uk": uk}
            if eff_up == 1 and eff_down == 1:
                if t_sex == "M":
                    return {"en": "Brother", "uk": "Брат"}
                if t_sex == "F":
                    return {"en": "Sister", "uk": "Сестра"}
                return {"en": "Sibling", "uk": "Брат / Сестра"}

            # Determine maternal vs paternal side from first upward step if known
            first_parent = people.get(steps[0]["to"], {}) if steps[0]["dir"] == "up" else {}
            side = _sex(first_parent)  # "M" = paternal (стрийко/стриєчний), "F" = maternal (вуйко/вуєчний)

            # Uncle / Aunt (up=2, down=1)
            if eff_up == 2 and eff_down == 1:
                if t_sex == "M":
                    if side == "F":
                        return {"en": "Maternal uncle", "uk": "Вуйко (дядько по матері)"}
                    if side == "M":
                        return {"en": "Paternal uncle", "uk": "Стрийко (дядько по батькові)"}
                    return {"en": "Uncle", "uk": "Дядько"}
                if t_sex == "F":
                    if side == "F":
                        return {"en": "Maternal aunt", "uk": "Тітка по матері"}
                    if side == "M":
                        return {"en": "Paternal aunt", "uk": "Тітка по батькові (стрийна)"}
                    return {"en": "Aunt", "uk": "Тітка"}
                return {"en": "Aunt / Uncle", "uk": "Дядько / Тітка"}

            # Great-uncle / Great-aunt (up>=3, down=1)
            if eff_up >= 3 and eff_down == 1:
                g_en = "Great-" if eff_up == 3 else f"{_ordinal_en(eff_up - 2)} great-"
                if t_sex == "M":
                    return {"en": f"{g_en}uncle", "uk": "Двоюрідний дід" if eff_up == 3 else f"Двоюрідний {'пра' * (eff_up - 3)}дід"}
                if t_sex == "F":
                    return {"en": f"{g_en}aunt", "uk": "Двоюрідна баба" if eff_up == 3 else f"Двоюрідна {'пра' * (eff_up - 3)}баба"}
                return {"en": f"{g_en}aunt/uncle", "uk": "Двоюрідний предок"}

            # Nephew / Niece (up=1, down>=2)
            if eff_up == 1 and eff_down == 2:
                if t_sex == "M":
                    return {"en": "Nephew", "uk": "Племінник (небіж)"}
                if t_sex == "F":
                    return {"en": "Niece", "uk": "Племінниця (небога)"}
                return {"en": "Nephew / Niece", "uk": "Племінник / Племінниця"}
            if eff_up == 1 and eff_down >= 3:
                g_en = "Grand" if eff_down == 3 else f"{_ordinal_en(eff_down - 3)} great-grand"
                if t_sex == "M":
                    return {"en": f"{g_en}nephew", "uk": "Внучатий племінник"}
                if t_sex == "F":
                    return {"en": f"{g_en}niece", "uk": "Внучата племінниця"}
                return {"en": f"{g_en}nephew/niece", "uk": "Внучатий племінник / племінниця"}

            # Cousins (eff_up >= 2 and eff_down >= 2)
            degree = min(eff_up, eff_down) - 1
            removed = abs(eff_up - eff_down)
            if degree == 1 and removed == 0:
                if t_sex == "M":
                    if side == "M":
                        return {"en": "Paternal first cousin", "uk": "Стриєчний брат (двоюрідний по батькові)"}
                    if side == "F":
                        return {"en": "Maternal first cousin", "uk": "Вуєчний брат (двоюрідний по матері)"}
                    return {"en": "First cousin", "uk": "Двоюрідний брат"}
                if t_sex == "F":
                    if side == "M":
                        return {"en": "Paternal first cousin", "uk": "Стриєчна сестра (двоюрідна по батькові)"}
                    if side == "F":
                        return {"en": "Maternal first cousin", "uk": "Вуєчна сестра (двоюрідна по матері)"}
                    return {"en": "First cousin", "uk": "Двоюрідна сестра"}
                return {"en": "First cousin", "uk": "Двоюрідний брат / сестра"}

            en_deg = f"{_ordinal_en(degree)} cousin"
            if removed > 0:
                en_deg += f" {removed}x removed"
            uk_deg_map = {1: "Двоюрідний", 2: "Троюрідний", 3: "Чотириюрідний"}
            uk_base = uk_deg_map.get(degree, f"{degree + 1}-юрідний")
            uk_lbl = f"{uk_base} родич" + (f" (різниця поколінь: {removed})" if removed else "")
            return {"en": en_deg, "uk": uk_lbl}

    # Common in-law patterns (exact 2-step or 3-step via spouse)
    if dirs == ["spouse", "up"]:
        sp_sex = _sex(people.get(steps[0]["to"], {}))
        if t_sex == "M":
            return {"en": "Father-in-law", "uk": "Свекор" if sp_sex == "M" else ("Тесть" if sp_sex == "F" else "Тесть / Свекор")}
        if t_sex == "F":
            return {"en": "Mother-in-law", "uk": "Свекруха" if sp_sex == "M" else ("Теща" if sp_sex == "F" else "Теща / Свекруха")}
        return {"en": "Parent-in-law", "uk": "Батьки подружжя"}
    if dirs == ["down", "spouse"]:
        if t_sex == "M":
            return {"en": "Son-in-law", "uk": "Зять"}
        if t_sex == "F":
            return {"en": "Daughter-in-law", "uk": "Невістка"}
        return {"en": "Child-in-law", "uk": "Зять / Невістка"}
    if dirs in (["spouse", "sibling"], ["sibling", "spouse"], ["spouse", "up", "down"], ["up", "down", "spouse"]):
        if t_sex == "M":
            return {"en": "Brother-in-law", "uk": "Швагро / Дівер / Шурин"}
        if t_sex == "F":
            return {"en": "Sister-in-law", "uk": "Братова / Зовиця / Своячка"}
        return {"en": "Sibling-in-law", "uk": "Свояк / Своячка"}

    return {
        "en": f"Related via {len(steps)} steps",
        "uk": f"Родинний зв’язок ({len(steps)} кроків)",
    }


def find_kinship_path(case_dir: Path, from_id: str, to_id: str) -> dict[str, Any]:
    root = Path(case_dir).resolve()
    people_list = _load_json(root / "data" / "people.json", [])
    links_list = _load_json(root / "data" / "links.json", [])
    people = {p["id"]: p for p in people_list if isinstance(p, dict) and p.get("id")}

    if from_id not in people or to_id not in people:
        return {"connected": False, "error": "Unknown person ID."}
    if from_id == to_id:
        return {
            "connected": True,
            "from_id": from_id,
            "to_id": to_id,
            "label": {"en": "Same person", "uk": "Та сама особа"},
            "steps": [],
            "weakest_link": None,
        }

    adj: dict[str, list[dict[str, Any]]] = {pid: [] for pid in people}
    for lnk in links_list:
        if not isinstance(lnk, dict) or lnk.get("status") == "rejected":
            continue
        kind = lnk.get("kind")
        status = lnk.get("status", "candidate")
        lid = lnk.get("id", "")
        roles = lnk.get("roles") or {}
        if kind == "parent_child":
            par, ch = roles.get("parent"), roles.get("child")
            if par in people and ch in people and par != ch:
                adj[ch].append({"to": par, "dir": "up", "link_id": lid, "status": status})
                adj[par].append({"to": ch, "dir": "down", "link_id": lid, "status": status})
        elif kind == "spouses":
            pids = [p for p in lnk.get("person_ids", []) if p in people]
            if len(pids) == 2 and pids[0] != pids[1]:
                adj[pids[0]].append({"to": pids[1], "dir": "spouse", "link_id": lid, "status": status})
                adj[pids[1]].append({"to": pids[0], "dir": "spouse", "link_id": lid, "status": status})
        elif kind == "siblings":
            pids = [p for p in lnk.get("person_ids", []) if p in people]
            for i in range(len(pids)):
                for j in range(i + 1, len(pids)):
                    adj[pids[i]].append({"to": pids[j], "dir": "sibling", "link_id": lid, "status": status})
                    adj[pids[j]].append({"to": pids[i], "dir": "sibling", "link_id": lid, "status": status})

    visited = {from_id}
    parent_step: dict[str, tuple[str, dict[str, Any]]] = {}
    q = deque([from_id])
    found = False
    while q:
        cur = q.popleft()
        if cur == to_id:
            found = True
            break
        # Prefer proven links first at equal BFS distance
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
    """Export lightweight person+edge payload for offline client-side kinship path calculation."""
    from engine.editions import mask_person

    root = Path(case_dir).resolve()
    people_list = _load_json(root / "data" / "people.json", [])
    links_list = _load_json(root / "data" / "links.json", [])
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
        if not isinstance(lnk, dict) or lnk.get("status") == "rejected":
            continue
        kind = lnk.get("kind")
        status = lnk.get("status", "candidate")
        lid = lnk.get("id", "")
        roles = lnk.get("roles") or {}
        if kind == "parent_child":
            par, ch = roles.get("parent"), roles.get("child")
            if par in nodes and ch in nodes and par != ch:
                edges.append({"a": ch, "b": par, "dir": "up", "id": lid, "status": status})
        elif kind == "spouses":
            pids = [p for p in lnk.get("person_ids", []) if p in nodes]
            if len(pids) == 2 and pids[0] != pids[1]:
                edges.append({"a": pids[0], "b": pids[1], "dir": "spouse", "id": lid, "status": status})
        elif kind == "siblings":
            pids = [p for p in lnk.get("person_ids", []) if p in nodes]
            for i in range(len(pids)):
                for j in range(i + 1, len(pids)):
                    edges.append({"a": pids[i], "b": pids[j], "dir": "sibling", "id": lid, "status": status})
    return {"nodes": nodes, "edges": edges}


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
    print(f"EN: {res['label']['en']}")
    print(f"UK: {res['label']['uk']}")
    if res.get("weakest_link"):
        wl = res["weakest_link"]
        print(f"Weakest link: {wl['link_id']} [{wl['status']}] ({wl['from_name']} <-> {wl['to_name']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
