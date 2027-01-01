#!/usr/bin/env python3
"""
rodovid-studio — Lightweight branch/task lock manager for parallel AI subagents.

Stores active locks in `<case_dir>/state/locks.json` (with cross-platform file locking
and TTL auto-expiry) so multiple subagents researching maternal/paternal branches in
parallel never duplicate the same archival question or overwrite each other's queue.
"""
import argparse
import contextlib
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path
from typing import Any


@contextlib.contextmanager
def acquire_file_lock(lock_path: Path, timeout_s: float = 10.0):
    """Cross-platform exclusive file lock using msvcrt (Windows) or fcntl (POSIX)."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = lock_path.open("a+b")
    deadline = time.monotonic() + timeout_s
    acquired = False
    try:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt

                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Timed out waiting for lock: {lock_path}")
                time.sleep(0.05)
        yield
    finally:
        if acquired:
            try:
                if os.name == "nt":
                    import msvcrt

                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        fh.close()


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _locks_file(case_dir: Path) -> Path:
    return Path(case_dir).resolve() / "state" / "locks.json"


def _load_active_locks(path: Path) -> dict[str, dict[str, Any]]:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    now_iso = _utc_now().isoformat()
    active = {}
    for target, info in raw.items():
        if not isinstance(info, dict):
            continue
        exp = str(info.get("expires_at", ""))
        if not exp or exp > now_iso:
            active[target] = info
    return active


def _save_locks(path: Path, locks: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(locks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def list_locks(case_dir: Path) -> dict[str, dict[str, Any]]:
    return _load_active_locks(_locks_file(case_dir))


def claim_lock(
    case_dir: Path,
    target: str,
    owner: str,
    ttl_minutes: int = 60,
    note: str = "",
    force: bool = False,
) -> dict[str, Any]:
    lfile = _locks_file(case_dir)
    with acquire_file_lock(lfile.with_suffix(".lock")):
        active = _load_active_locks(lfile)
        existing = active.get(target)
        if existing and existing.get("owner") != owner and not force:
            return {
                "ok": False,
                "target": target,
                "held_by": existing.get("owner"),
                "expires_at": existing.get("expires_at"),
                "note": existing.get("note", ""),
            }
        now = _utc_now()
        exp = now + dt.timedelta(minutes=max(1, int(ttl_minutes)))
        entry = {
            "target": target,
            "owner": owner,
            "claimed_at": now.isoformat(),
            "expires_at": exp.isoformat(),
            "note": note,
        }
        active[target] = entry
        _save_locks(lfile, active)
        return {"ok": True, **entry}


def release_lock(
    case_dir: Path,
    target: str,
    owner: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    lfile = _locks_file(case_dir)
    with acquire_file_lock(lfile.with_suffix(".lock")):
        active = _load_active_locks(lfile)
        existing = active.get(target)
        if not existing:
            return {"ok": True, "target": target, "status": "not_held"}
        if owner and existing.get("owner") != owner and not force:
            return {"ok": False, "target": target, "held_by": existing.get("owner")}
        active.pop(target, None)
        _save_locks(lfile, active)
        return {"ok": True, "target": target, "status": "released"}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("claim", help="Claim an exclusive task/branch lock")
    pc.add_argument("case_dir", help="Path to case directory")
    pc.add_argument("target", help="Question ID, link ID, or branch slug (e.g. Q1, L0006, paternal-galicia)")
    pc.add_argument("--owner", required=True, help="Agent or researcher identifier")
    pc.add_argument("--ttl-minutes", type=int, default=60, help="Lock TTL in minutes (default: 60)")
    pc.add_argument("--note", default="", help="Optional brief task note")
    pc.add_argument("--force", action="store_true", help="Override an existing lock")
    pc.add_argument("--json", action="store_true")

    pr = sub.add_parser("release", help="Release a held task/branch lock")
    pr.add_argument("case_dir", help="Path to case directory")
    pr.add_argument("target", help="Locked target identifier")
    pr.add_argument("--owner", default=None, help="Verify owner before releasing")
    pr.add_argument("--force", action="store_true")
    pr.add_argument("--json", action="store_true")

    pl = sub.add_parser("list", help="List active (non-expired) locks")
    pl.add_argument("case_dir", help="Path to case directory")
    pl.add_argument("--json", action="store_true")

    args = p.parse_args(argv)
    cdir = Path(args.case_dir)
    if args.cmd == "claim":
        res = claim_lock(cdir, args.target, args.owner, ttl_minutes=args.ttl_minutes, note=args.note, force=args.force)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res["ok"]:
            print(f"LOCK CLAIMED: {args.target} by {args.owner} (expires {res['expires_at']})")
        else:
            print(f"LOCK BUSY: {args.target} is held by {res['held_by']} until {res['expires_at']}", file=sys.stderr)
        return 0 if res["ok"] else 1
    elif args.cmd == "release":
        res = release_lock(cdir, args.target, owner=args.owner, force=args.force)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res["ok"]:
            print(f"LOCK {res['status'].upper()}: {args.target}")
        else:
            print(f"LOCK DENIED: {args.target} is held by {res['held_by']}", file=sys.stderr)
        return 0 if res["ok"] else 1
    else:
        locks = list_locks(cdir)
        if args.json:
            print(json.dumps(locks, ensure_ascii=False, indent=2))
        elif not locks:
            print("No active locks.")
        else:
            for k, v in sorted(locks.items()):
                print(f"  {k:20s} owner={v.get('owner')} expires={v.get('expires_at')} {v.get('note', '')}".rstrip())
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
