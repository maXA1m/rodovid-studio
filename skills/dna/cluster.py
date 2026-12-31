#!/usr/bin/env python3
"""
rodovid-studio — Generic shared-match DNA clustering tool.

Reads a JSON file containing:
{
  "matches": [{"name": "Match A", "total_cm": 48.2, "surnames": [...], "locations": [...]}],
  "edges": [{"a": "Match A", "b": "Match B", "cm_between": 34.0}],
  "negative_constraints": [{"a": "Match A", "b": "Match C", "shared_cm": 0}]
}
and outputs deterministic connected-component clusters sorted by total cM.
"""
import argparse
import json
from collections import defaultdict, deque
from pathlib import Path
from typing import Any


def build_clusters(
    matches: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    min_edge_cm: float = 12.0,
    max_edge_cm: float = 2000.0,
    negative_constraints: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    by_name = {m["name"]: dict(m) for m in matches if isinstance(m, dict) and m.get("name")}
    adj: dict[str, set[str]] = defaultdict(set)
    kept_edges = []
    weak_edges = []

    for e in edges:
        a, b = e.get("a"), e.get("b")
        cm = float(e.get("cm_between", 0) or 0)
        if not a or not b or a == b:
            continue
        if cm > max_edge_cm and (a not in by_name or b not in by_name):
            continue
        if cm >= min_edge_cm:
            adj[a].add(b)
            adj[b].add(a)
            kept_edges.append({**e, "strength": "strong_shared"})
        else:
            weak_edges.append({**e, "strength": "weak_background"})

    all_nodes = set(by_name.keys()) | set(adj.keys())
    visited: set[str] = set()
    clusters = []

    for node in sorted(all_nodes):
        if node in visited:
            continue
        comp = []
        q = deque([node])
        visited.add(node)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for nxt in sorted(adj.get(cur, ())):
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        members = [by_name.get(n, {"name": n, "total_cm": 0}) for n in comp]
        members.sort(key=lambda m: float(m.get("total_cm", 0) or 0), reverse=True)
        top_cm = max((float(m.get("total_cm", 0) or 0) for m in members), default=0.0)
        clusters.append(
            {
                "size": len(members),
                "max_match_cm": top_cm,
                "members": members,
            }
        )

    clusters.sort(key=lambda c: (c["size"], c["max_match_cm"]), reverse=True)
    for idx, cl in enumerate(clusters, 1):
        cl["cluster_id"] = f"CL{idx:02d}"

    return {
        "summary": {
            "total_matches": len(by_name),
            "clusters": len(clusters),
            "strong_edges": len(kept_edges),
            "weak_edges": len(weak_edges),
        },
        "clusters": clusters,
        "edges": kept_edges + weak_edges,
        "negative_constraints": negative_constraints or [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build deterministic DNA match clusters from JSON.")
    parser.add_argument("input_json", help="Input matches/edges JSON path")
    parser.add_argument("--out", default=None, help="Optional output JSON path")
    parser.add_argument("--min-edge-cm", type=float, default=12.0, help="Minimum shared cM between matches (default: 12.0)")
    args = parser.parse_args(argv)

    data = json.loads(Path(args.input_json).read_text(encoding="utf-8-sig"))
    res = build_clusters(
        data.get("matches", []),
        data.get("edges", []),
        min_edge_cm=args.min_edge_cm,
        negative_constraints=data.get("negative_constraints", []),
    )
    rendered = json.dumps(res, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(rendered, encoding="utf-8")
        print(f"WROTE CLUSTERS: {args.out} ({res['summary']['clusters']} cluster(s))")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
