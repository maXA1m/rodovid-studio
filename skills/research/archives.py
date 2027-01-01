#!/usr/bin/env python3
"""
rodovid-studio — Archive access mode & rate-limit pacing checker.

Helps parallel AI agents determine whether an archival host supports direct API/open-web
lookup, requires a signed-in human browser session (e.g. FamilySearch), or is offline-only,
without hardcoding fragile rules inside prompts.
"""
import argparse
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "archives_catalog.json"


def load_catalog() -> list[dict[str, Any]]:
    if not CATALOG_PATH.is_file():
        return []
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8-sig"))


def _extract_host(raw: str) -> str:
    s = raw.strip().lower()
    if "://" in s:
        return (urlparse(s).hostname or "").lower()
    return s.split("/", 1)[0]


def check_archive(query: str) -> dict[str, Any]:
    q_host = _extract_host(query)
    q_raw = query.strip().lower()
    for entry in load_catalog():
        if entry.get("id", "").lower() == q_raw:
            return {"known": True, **entry}
        for host in entry.get("hosts", []):
            h = host.lower()
            if q_host == h or q_host.endswith("." + h):
                return {"known": True, **entry}
    return {
        "known": False,
        "id": None,
        "host": q_host or q_raw,
        "access_mode": "unknown_check_robots",
        "pacing_seconds": 2.5,
        "notes": "Not in local catalog. Check robots.txt / Terms of Service first; use a signed-in human browser tab if login or CAPTCHA appears.",
    }


def list_archives(region: str | None = None, access_mode: str | None = None) -> list[dict[str, Any]]:
    items = load_catalog()
    if region:
        r = region.strip().lower()
        items = [it for it in items if r in [x.lower() for x in it.get("regions", [])]]
    if access_mode:
        a = access_mode.strip().lower()
        items = [it for it in items if it.get("access_mode", "").lower() == a]
    return items


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("check", help="Check access mode & pacing etiquette for a URL, hostname, or archive ID")
    pc.add_argument("target", help="Hostname, URL, or archive ID (e.g. familysearch.org, cdiak.archives.gov.ua)")
    pc.add_argument("--json", action="store_true")

    pl = sub.add_parser("list", help="List known archives filtered by region or access mode")
    pl.add_argument("--region", default=None, help="Filter by region tag (e.g. ukraine, galicia, poland, diaspora)")
    pl.add_argument("--access", default=None, help="Filter by access_mode (api, open_web, browser_session, offline_archive)")
    pl.add_argument("--json", action="store_true")

    args = p.parse_args(argv)
    if args.cmd == "check":
        res = check_archive(args.target)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            tag = res.get("name") or res.get("host")
            print(f"{tag}: access_mode={res['access_mode']} pacing>={res['pacing_seconds']}s")
            print(f"  {res['notes']}")
        return 0
    items = list_archives(region=args.region, access_mode=args.access)
    if args.json:
        print(json.dumps(items, ensure_ascii=False, indent=2))
    else:
        for it in items:
            print(f"  {it['id']:22s} [{it['access_mode']:15s}] {it['name']} ({', '.join(it.get('regions', []))})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
