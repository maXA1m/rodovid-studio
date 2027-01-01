#!/usr/bin/env python3
"""
rodovid-studio — Weakest-link blast-radius analyzer & parallel agent wave planner.

Traverses `data/people.json`, `data/links.json`, `data/claims.json`, `data/sources.json`,
`data/searches.jsonl`, and active `state/locks.json` to:
1. Rank unproven / weak parent-child links by upstream ancestor blast radius
   (how many documented or candidate ancestors collapse if this link is wrong).
2. Identify brick-wall ancestors missing one or both parents.
3. Deduplicate against already-logged searches in `searches.jsonl` and active subagent locks,
   emitting a prioritized parallel-subagent research wave.
"""
import argparse
import json
from collections import deque
from pathlib import Path
from typing import Any

from engine.constants import (
    CLAIMS_FILE,
    DATA_DIR_NAME,
    LINK_PARENT_CHILD,
    LINKS_FILE,
    LIVING_STATUS_DECEASED,
    LIVING_STATUS_UNKNOWN,
    PEOPLE_FILE,
    SEARCHES_FILE,
    SOURCE_TREE_ASSERTION,
    SOURCES_FILE,
    STATUS_ACCEPTED_WORKING,
    STATUS_CANDIDATE,
    STATUS_REJECTED,
    UNPROVEN_LINK_STATUSES,
    load_json_file,
    load_jsonl_file,
)
from skills.research.locks import list_locks


def _count_upstream_ancestors(start_pid: str, parents_of: dict[str, list[str]]) -> int:
    """Count `start_pid` plus all distinct ancestors reachable above `start_pid`."""
    visited = {start_pid}
    q = deque([start_pid])
    while q:
        cur = q.popleft()
        for par in parents_of.get(cur, []):
            if par not in visited:
                visited.add(par)
                q.append(par)
    return len(visited)


def _link_strength_rank(lnk: dict[str, Any], sources_by_id: dict[str, dict], claims_by_id: dict[str, dict]) -> tuple[int, str, int]:
    """Return (weakness_severity, reason, independent_group_count). Higher severity = weaker link."""
    status = lnk.get("status", STATUS_CANDIDATE)
    cids = lnk.get("claim_ids") or []
    groups = set()
    all_tree = bool(cids)
    for cid in cids:
        c = claims_by_id.get(cid)
        if not c:
            continue
        s = sources_by_id.get(c.get("source_id", ""))
        if not s:
            continue
        groups.add(s.get("independence_group") or s["id"])
        if s.get("kind") != SOURCE_TREE_ASSERTION:
            all_tree = False

    if status in UNPROVEN_LINK_STATUSES:
        return (3, f"Unproven {status} link", len(groups))
    if status == STATUS_ACCEPTED_WORKING:
        return (2, "Accepted working link awaiting primary proof", len(groups))
    rel_lvl = (lnk.get("relationship_confidence") or {}).get("level", "")
    id_lvl = (lnk.get("identity_confidence") or {}).get("level", "")
    if all_tree and cids:
        return (2, "Backed only by tree_assertion sources", len(groups))
    if rel_lvl in ("low", "undetermined") or id_lvl in ("low", "undetermined"):
        return (2, f"Low confidence (id={id_lvl}, rel={rel_lvl})", len(groups))
    if len(groups) <= 1:
        return (1, "Single independent source group", len(groups))
    return (0, "Corroborated across independent sources", len(groups))


def analyze_gaps(case_dir: Path) -> dict[str, Any]:
    root = Path(case_dir).resolve()
    data_dir = root / DATA_DIR_NAME
    people_list = load_json_file(data_dir / PEOPLE_FILE, [])
    links_list = load_json_file(data_dir / LINKS_FILE, [])
    claims_list = load_json_file(data_dir / CLAIMS_FILE, [])
    sources_list = load_json_file(data_dir / SOURCES_FILE, [])
    searches = load_jsonl_file(data_dir / SEARCHES_FILE)
    active_locks = list_locks(root)

    people = {p["id"]: p for p in people_list if isinstance(p, dict) and p.get("id")}
    claims_by_id = {c["id"]: c for c in claims_list if isinstance(c, dict) and c.get("id")}
    sources_by_id = {s["id"]: s for s in sources_list if isinstance(s, dict) and s.get("id")}

    parents_of: dict[str, list[str]] = {pid: [] for pid in people}
    pc_links: list[dict[str, Any]] = []
    for lnk in links_list:
        if not isinstance(lnk, dict) or lnk.get("status") == STATUS_REJECTED:
            continue
        if lnk.get("kind") == LINK_PARENT_CHILD:
            roles = lnk.get("roles") or {}
            par, ch = roles.get("parent"), roles.get("child")
            if par in people and ch in people and par != ch:
                if par not in parents_of[ch]:
                    parents_of[ch].append(par)
                pc_links.append(lnk)

    # Index already-searched repositories so agents avoid repeating dead-end checks
    searched_repos: list[dict[str, str]] = []
    for sr in searches:
        if isinstance(sr, dict):
            searched_repos.append({
                "id": sr.get("id", ""),
                "question_id": sr.get("question_id", ""),
                "repository": sr.get("repository", ""),
                "query_or_route": sr.get("query_or_route", ""),
                "result": sr.get("result", ""),
            })

    weakest_links = []
    for lnk in pc_links:
        roles = lnk.get("roles") or {}
        par_id, ch_id = roles["parent"], roles["child"]
        severity, weakness_reason, ind_groups = _link_strength_rank(lnk, sources_by_id, claims_by_id)
        if severity == 0:
            continue
        blast = _count_upstream_ancestors(par_id, parents_of)
        par_name = people[par_id].get("display_name", par_id)
        ch_name = people[ch_id].get("display_name", ch_id)
        lock_info = active_locks.get(lnk["id"]) or active_locks.get(par_id)
        # Find logged searches whose query mentions either person's surname
        tokens = {tok.lower() for nm in (par_name, ch_name) for tok in nm.split() if len(tok) >= 4}
        related_searches = [
            sr["repository"]
            for sr in searched_repos
            if tokens and any(t in (sr["query_or_route"] + " " + sr["repository"]).lower() for t in tokens)
        ]
        weakest_links.append({
            "link_id": lnk["id"],
            "status": lnk.get("status", "candidate"),
            "severity": severity,
            "weakness": weakness_reason,
            "independent_source_groups": ind_groups,
            "blast_radius": blast,
            "parent_id": par_id,
            "parent_name": par_name,
            "child_id": ch_id,
            "child_name": ch_name,
            "revisit_if": lnk.get("revisit_if", ""),
            "already_searched_repos": sorted(set(related_searches)),
            "locked_by": lock_info.get("owner") if lock_info else None,
        })

    weakest_links.sort(key=lambda x: (x["severity"], x["blast_radius"]), reverse=True)

    brick_walls = []
    for pid, p in people.items():
        known_parents = len(parents_of.get(pid, []))
        if known_parents < 2:
            lock_info = active_locks.get(pid)
            brick_walls.append({
                "person_id": pid,
                "display_name": p.get("display_name", pid),
                "living_status": p.get("living_status", LIVING_STATUS_UNKNOWN),
                "birth_year": p.get("birth_year"),
                "birth_place": p.get("birth_place", ""),
                "known_parents": known_parents,
                "missing_parents": 2 - known_parents,
                "locked_by": lock_info.get("owner") if lock_info else None,
            })

    brick_walls.sort(
        key=lambda x: (
            0 if x["living_status"] == LIVING_STATUS_DECEASED else 1,
            x["birth_year"] if isinstance(x["birth_year"], int) else 9999,
            x["person_id"],
        )
    )

    recommended_wave = []
    for wl in weakest_links:
        if wl["severity"] >= 2 and not wl["locked_by"]:
            recommended_wave.append({
                "kind": "verify_weak_link",
                "target_id": wl["link_id"],
                "priority_score": wl["severity"] * 10 + wl["blast_radius"],
                "summary": f"Verify {wl['parent_name']} -> {wl['child_name']} ({wl['status']}, blast_radius={wl['blast_radius']})",
                "next_hint": wl["revisit_if"] or "Locate primary vital or parish record proving parentage.",
                "skip_already_searched": wl["already_searched_repos"],
            })
    for bw in brick_walls:
        if bw["living_status"] == LIVING_STATUS_DECEASED and not bw["locked_by"]:
            recommended_wave.append({
                "kind": "extend_brick_wall",
                "target_id": bw["person_id"],
                "priority_score": 15 if bw["known_parents"] == 0 else 10,
                "summary": f"Find {bw['missing_parents']} missing parent(s) of {bw['display_name']} (b. {bw['birth_year'] or '?'}, {bw['birth_place'] or 'unknown place'})",
                "next_hint": "Check historical jurisdiction and search birth/baptism or marriage register.",
            })
    recommended_wave.sort(key=lambda x: x["priority_score"], reverse=True)

    return {
        "case_dir": str(root),
        "summary": {
            "people": len(people),
            "parent_child_links": len(pc_links),
            "weak_links": len(weakest_links),
            "unproven_links": sum(1 for w in weakest_links if w["severity"] >= 2),
            "brick_walls": len(brick_walls),
            "logged_searches": len(searches),
            "active_locks": len(active_locks),
        },
        "weakest_links": weakest_links,
        "brick_walls": brick_walls,
        "recommended_wave": recommended_wave[:10],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("case_dir", help="Path to case directory")
    p.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = p.parse_args(argv)

    res = analyze_gaps(Path(args.case_dir))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    s = res["summary"]
    print(
        f"RESEARCH GAPS ({Path(res['case_dir']).name}): "
        f"{s['people']} people, {s['unproven_links']} unproven link(s), "
        f"{s['brick_walls']} brick-wall node(s), {s['logged_searches']} logged search(es), "
        f"{s['active_locks']} active lock(s)."
    )
    if res["weakest_links"]:
        print("\nWeakest Links (by severity & upstream blast radius):")
        for w in res["weakest_links"][:10]:
            lock_tag = f" [LOCKED by {w['locked_by']}]" if w["locked_by"] else ""
            print(
                f"  {w['link_id']} [{w['status']}] blast={w['blast_radius']} "
                f"({w['parent_name']} -> {w['child_name']}): {w['weakness']}{lock_tag}"
            )
            if w["revisit_if"]:
                print(f"    revisit_if: {w['revisit_if']}")
    if res["recommended_wave"]:
        print("\nRecommended Parallel Agent Wave (unlocked):")
        for idx, task in enumerate(res["recommended_wave"][:6], 1):
            print(f"  {idx}. [{task['target_id']}] {task['summary']}")
            print(f"     -> {task['next_hint']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
