#!/usr/bin/env python3
"""
rodovid-studio — Cross-platform isolated family case scaffolder.

Supports two storage modes:
1. In-repo personal branch (default): creates local-only `personal/<slug>` branch,
   copies the starter template into `cases/<slug>/`, and adds `!cases/<slug>/` to `.gitignore`.
2. External private directory (`--dir <path>`): scaffolds a standalone private family
   workspace completely outside the `rodovid-studio` engine checkout, with its own
   `.gitignore` and `AGENTS.md` pointer so engine updates never conflict with personal data.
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
RESERVED_SLUGS = {"_template", "_template_uk", "_template_pl", "template", "example", "main", "master"}


def available_template_langs(repo_root: Path = REPO_ROOT) -> list[str]:
    cases_dir = Path(repo_root) / "cases"
    langs: list[str] = []
    if (cases_dir / "_template").is_dir():
        langs.append("en")
    if cases_dir.is_dir():
        for p in sorted(cases_dir.iterdir()):
            if p.is_dir() and p.name.startswith("_template_") and len(p.name) > len("_template_"):
                code = p.name[len("_template_"):].lower()
                if code not in langs:
                    langs.append(code)
    return langs or ["en"]

EXTERNAL_GITIGNORE = """# rodovid-studio external private family workspace
scans/
originals/
exports/
web/
dna/raw/
dna/*raw*.txt
dna/*raw*.csv
state/locks.json
state/locks.lock
data/.patch.lock
*.pdf
.env
.DS_Store
Thumbs.db
"""


def _external_agents_md(slug: str, title: str, engine_root: Path) -> str:
    return f"""# {title} — Private Family Workspace (`rodovid-studio`)

This is a standalone private genealogy workspace for `{slug}`, kept completely outside
the open-source `rodovid-studio` engine repository.

## Engine & Skills

Read the installed `rodovid-studio` documentation and skills before working:
- Engine path on this machine: `{engine_root.as_posix()}`
- Core rules: `AGENTS.md` and `skills/*/SKILL.md` in `rodovid-studio`

## Common Commands (run from any directory)

```bash
rodovid validate "{slug}" --hashes
rodovid gaps .
rodovid patch . delta.json --auto-ids --dry-run
rodovid quick-book . --out exports/{slug}_quick.pdf
rodovid build-site .
```

Keep raw scans (`scans/`, `originals/`), generated books (`exports/`), built sites (`web/`),
and raw DNA exports (`dna/raw/`) backed up privately; they are gitignored by default.
"""


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )


def _populate_case_files(case_dir: Path, slug: str, title: str | None) -> None:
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


def init_case(
    slug: str | None = None,
    lang: str = "en",
    title: str | None = None,
    no_git: bool = False,
    repo_root: Path = REPO_ROOT,
    external_dir: Path | None = None,
) -> Path:
    code = (lang or "en").strip().lower()
    template_name = "_template" if code == "en" else f"_template_{code}"
    template_dir = repo_root / "cases" / template_name
    if not template_dir.is_dir():
        raise FileNotFoundError(f"Template directory not found: {template_dir}")

    if external_dir is not None:
        target_dir = Path(external_dir).expanduser().resolve()
        derived_slug = slug or re.sub(r"[^a-z0-9-]+", "-", target_dir.name.lower()).strip("-") or "family-case"
        if target_dir.exists() and any(target_dir.iterdir()):
            raise FileExistsError(f"External case directory already exists and is not empty: {target_dir}")
        repo_resolved = Path(repo_root).resolve()
        if target_dir == repo_resolved or repo_resolved in target_dir.parents:
            raise ValueError(
                f"External --dir must be outside the rodovid-studio repo ({repo_resolved}). "
                f"Use `rodovid init <slug>` without --dir for in-repo cases/<slug>."
            )
        target_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(template_dir, target_dir, dirs_exist_ok=True)
        _populate_case_files(target_dir, derived_slug, title)
        (target_dir / ".gitignore").write_text(EXTERNAL_GITIGNORE, encoding="utf-8")
        (target_dir / "AGENTS.md").write_text(
            _external_agents_md(derived_slug, title or derived_slug.replace("-", " ").title(), repo_resolved),
            encoding="utf-8",
        )
        if not no_git and not (target_dir / ".git").exists():
            _git(target_dir, "init")
        res = validate_case(target_dir, verify_hashes=True)
        if res["exit_code"] != 0:
            raise RuntimeError(f"Validation failed on newly created external case: {res['issues']}")
        print(f"READY (external): {target_dir}")
        print(f"Next: conduct the starter interview in {target_dir / 'INTAKE.md'} and fill editorial_rules.md.")
        return target_dir

    if not slug or not SLUG_RE.fullmatch(slug) or slug in RESERVED_SLUGS:
        raise ValueError(
            f"Invalid slug '{slug}'. Use lowercase letters, digits, and hyphens (2-63 chars, e.g. 'jane-doe')."
        )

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
    _populate_case_files(case_dir, slug, title)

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
    p.add_argument("slug", nargs="?", default=None, help="URL-safe family slug (e.g. 'jane-doe'); optional when --dir is given")
    p.add_argument("--dir", dest="external_dir", default=None, help="Scaffold a standalone private case folder outside the rodovid-studio repo")
    p.add_argument("--lang", choices=available_template_langs(), default="en", help="Starter template language (default: en)")
    p.add_argument("--title", default=None, help="Optional display title for web_config.json")
    p.add_argument("--no-git", action="store_true", help="Skip git branch/repo initialization and .gitignore edit")
    args = p.parse_args(argv)
    if not args.slug and not args.external_dir:
        p.error("Provide a <slug> for in-repo cases/<slug>, or --dir <path> for an external private workspace.")
    try:
        init_case(
            args.slug,
            lang=args.lang,
            title=args.title,
            no_git=args.no_git,
            external_dir=Path(args.external_dir) if args.external_dir else None,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
