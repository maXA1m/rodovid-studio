#!/usr/bin/env python3
"""
rodovid-studio — Cross-platform isolated family case scaffolder.

Creates a local-only personal/<slug> branch, copies the chosen starter template
into cases/<slug>/, appends !cases/<slug>/ to .gitignore on that local branch,
creates gitignored heavy-file folders, replaces placeholders, and validates the case.
"""
import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from engine.paths import REPO_ROOT
from skills.registry.validator import validate_case

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
RESERVED_SLUGS = {"_template", "_template_uk", "template", "example", "main", "master"}


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )


def init_case(
    slug: str,
    lang: str = "en",
    title: str | None = None,
    no_git: bool = False,
    repo_root: Path = REPO_ROOT,
) -> Path:
    if not SLUG_RE.fullmatch(slug) or slug in RESERVED_SLUGS:
        raise ValueError(
            f"Invalid slug '{slug}'. Use lowercase letters, digits, and hyphens (2-63 chars, e.g. 'jane-doe')."
        )

    template_name = "_template_uk" if lang == "uk" else "_template"
    template_dir = repo_root / "cases" / template_name
    if not template_dir.is_dir():
        raise FileNotFoundError(f"Template directory not found: {template_dir}")

    case_dir = repo_root / "cases" / slug
    if case_dir.exists():
        raise FileExistsError(f"Case directory already exists: {case_dir}")

    branch_name = f"personal/{slug}"
    if not no_git:
        cur = _git(repo_root, "rev-parse", "--abbrev-ref", "HEAD")
        if cur.returncode != 0:
            raise RuntimeError(f"Not a git repository: {repo_root}")
        cur_branch = cur.stdout.strip()
        if cur_branch != branch_name:
            exists = _git(repo_root, "show-ref", "--verify", "--quiet", f"refs/heads/{branch_name}")
            if exists.returncode == 0:
                raise RuntimeError(
                    f"Branch '{branch_name}' already exists. Check it out first or choose a new slug."
                )
            status = _git(repo_root, "status", "--porcelain")
            if status.stdout.strip():
                raise RuntimeError("Working tree is not clean. Commit or stash changes before creating a new case branch.")
            mk = _git(repo_root, "checkout", "-b", branch_name)
            if mk.returncode != 0:
                raise RuntimeError(f"Failed to create branch '{branch_name}': {mk.stderr.strip()}")
            print(f"Created and checked out local branch: {branch_name}")

    shutil.copytree(template_dir, case_dir)

    for sub in ("scans", "originals/evidence", "exports", "history_assets", "transcripts"):
        (case_dir / sub).mkdir(parents=True, exist_ok=True)

    today = dt.date.today().isoformat()
    for rel in ("editorial_rules.md", "state/current.md", "state/sessions.md"):
        p = case_dir / rel
        if p.is_file():
            txt = p.read_text(encoding="utf-8")
            txt = txt.replace("<person-slug>", slug).replace("<slug>", slug).replace("YYYY-MM-DD", today)
            p.write_text(txt, encoding="utf-8")

    if title:
        wcfg_path = case_dir / "web_config.json"
        if wcfg_path.is_file():
            wcfg = json.loads(wcfg_path.read_text(encoding="utf-8"))
            wcfg["title"] = title
            wcfg_path.write_text(json.dumps(wcfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if not no_git:
        gi_path = repo_root / ".gitignore"
        allow_line = f"!cases/{slug}/"
        if gi_path.is_file():
            gi_txt = gi_path.read_text(encoding="utf-8")
            lines = [ln.strip() for ln in gi_txt.splitlines()]
            if allow_line not in lines:
                sep = "" if gi_txt.endswith("\n") else "\n"
                gi_path.write_text(gi_txt + sep + allow_line + "\n", encoding="utf-8")
                print(f"Added '{allow_line}' to .gitignore (local branch only)")

    res = validate_case(case_dir, verify_hashes=True)
    if res["exit_code"] != 0:
        raise RuntimeError(f"Validation failed on newly created case: {res['issues']}")

    print(f"READY: {case_dir}")
    print(f"Next: conduct the starter interview in cases/{slug}/INTAKE.md and fill cases/{slug}/editorial_rules.md.")
    return case_dir


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("slug", help="URL-safe family slug (lowercase letters, digits, hyphens, e.g. 'jane-doe')")
    p.add_argument("--lang", choices=("en", "uk"), default="en", help="Starter template language (default: en)")
    p.add_argument("--title", default=None, help="Optional display title for web_config.json")
    p.add_argument("--no-git", action="store_true", help="Skip git branch creation and .gitignore edit")
    args = p.parse_args(argv)
    try:
        init_case(args.slug, lang=args.lang, title=args.title, no_git=args.no_git)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
