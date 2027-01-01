#!/usr/bin/env python3
"""
rodovid-studio — Automated privacy, branch-isolation, and template-parity checker.

Verifies:
1. No real family case files are tracked on `main` (only shipped `cases/_template*` templates).
2. No heavy/generated/secret artifacts (scans/, originals/, exports/, web/, *.pdf, .env, .venv/) are tracked.
3. .gitignore preserves all mandatory privacy and heavy-artifact rules.
4. engine/, skills/, and cases/_template* contain no local home paths, API secrets, personal emails,
   DNA kit IDs, raw DNA CSV headers, or optional --forbid terms.
5. All co-located i18n/*.json locale bundles match en.json keys, and all cases/_template* dirs have identical layouts.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

from engine.paths import REPO_ROOT

ALLOWED_TEMPLATE_DIRS = ("_template", "_template_uk", "_template_pl")
ALLOWED_TEMPLATE_PREFIXES = tuple(f"cases/{d}/" for d in ALLOWED_TEMPLATE_DIRS)

I18N_DIRS = (
    "engine/i18n",
    "skills/family_tree/i18n",
    "skills/family_tree/i18n/kinship",
    "skills/book_builder/i18n",
    "skills/web_atlas/i18n",
)

REQUIRED_GITIGNORE_LINES = {
    ".venv/",
    ".env",
    "*.pdf",
    "cases/*/scans/",
    "cases/*/originals/",
    "cases/*/exports/",
    "cases/*/web/",
    "cases/*/dna/raw/",
    "cases/*/dna/*raw*.txt",
    "cases/*/dna/*raw*.csv",
    "cases/*",
    "!cases/_template/",
    "!cases/_template_uk/",
    "!cases/_template_pl/",
}

FORBIDDEN_TRACKED_RE = re.compile(
    r"^(?:exports|dist|build|release|working)/"
    r"|^cases/[^/]+/(?:scans|originals|exports|web)/"
    r"|^cases/[^/]+/dna/(?:raw/|.*raw.*\.(?:txt|csv|zip|gz)$|.*\.(?:vcf|bam|cram)$)"
    r"|(?:^|/)\.venv/|\.pdf$|(?:^|/)\.env$",
    re.IGNORECASE,
)

HOME_PATH_RE = re.compile(r"(?:[A-Za-z]:\\Users\\|/Users/|/home/)[A-Za-z0-9._-]+")
SECRET_RE = re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z\-_]{30,}|sk-[A-Za-z0-9]{20,})\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@(?:gmail|yahoo|outlook|hotmail|icloud|protonmail|ukr)\.[A-Za-z]{2,}\b", re.IGNORECASE)
DNA_KIT_RE = re.compile(r"\b(?:MH-[0-9A-F]{6,}|(?:BH|A|M|T|H|F|Z)\d{6,8})\b")
DNA_RAW_HEADER_RE = re.compile(r"^#\s*rsid[\t,]chromosome[\t,]position", re.IGNORECASE | re.MULTILINE)
TEXT_EXTS = {".py", ".md", ".json", ".jsonl", ".html", ".css", ".js", ".txt", ".yml", ".yaml", ".toml"}


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(repo_root), capture_output=True, text=True, check=False)


def run_checks(
    repo_root: Path = REPO_ROOT,
    strict_main: bool = False,
    forbid_terms: list | None = None,
    extra_scan_paths: list | None = None,
    git_ref: str | None = None,
) -> dict:
    issues = []

    def add(code: str, location: str, message: str, fix_hint: str = ""):
        issues.append({"code": code, "location": location, "message": message, "fix_hint": fix_hint})

    br = _git(repo_root, "rev-parse", "--abbrev-ref", "HEAD")
    branch = git_ref or (br.stdout.strip() if br.returncode == 0 else "unknown")
    check_main_rules = strict_main or (branch == "main")

    ls = _git(repo_root, "ls-tree", "-r", "--name-only", git_ref) if git_ref else _git(repo_root, "ls-files")
    if ls.returncode == 0:
        tracked = [ln.strip() for ln in ls.stdout.splitlines() if ln.strip()]
        for rel in tracked:
            if FORBIDDEN_TRACKED_RE.search(rel):
                add(
                    "tracked_artifact",
                    rel,
                    "Heavy, generated, or secret artifact is tracked in git.",
                    fix_hint=f"Run `git rm --cached {rel}` and verify .gitignore.",
                )
            if check_main_rules and rel.startswith("cases/"):
                if not rel.startswith(ALLOWED_TEMPLATE_PREFIXES):
                    add(
                        "private_case_on_main",
                        rel,
                        "Non-template family case file tracked on public branch.",
                        fix_hint="Remove personal case files from main; keep family data strictly on local personal/* branches.",
                    )

    gi = repo_root / ".gitignore"
    if not gi.is_file():
        add("missing_gitignore", ".gitignore", "Missing root .gitignore.", fix_hint="Restore root .gitignore.")
    else:
        gi_lines = {ln.strip() for ln in gi.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.strip().startswith("#")}
        for req in sorted(REQUIRED_GITIGNORE_LINES):
            if req not in gi_lines:
                add(
                    "gitignore_rule_missing",
                    ".gitignore",
                    f"Required privacy/artifact pattern missing: {req}",
                    fix_hint=f"Add `{req}` back into .gitignore.",
                )

    forbid_res = [(t, re.compile(re.escape(t), re.IGNORECASE)) for t in (forbid_terms or []) if t.strip()]

    def _scan_text(rel: str, text: str):
        if HOME_PATH_RE.search(text):
            add("local_home_path", rel, "Hardcoded local user home path detected.", fix_hint="Replace with repo-relative or Path-based resolution.")
        if SECRET_RE.search(text):
            add("secret_token", rel, "Potential API key or token detected.", fix_hint="Remove the secret immediately and rotate it if exposed.")
        if EMAIL_RE.search(text):
            add("personal_email", rel, "Personal email address detected in shared engine/template.", fix_hint="Remove personal email addresses from public code.")
        if DNA_KIT_RE.search(text):
            add("dna_kit_id", rel, "Potential real DNA kit identifier detected.", fix_hint="Keep DNA kit IDs isolated inside private cases/<slug>/dna/.")
        if DNA_RAW_HEADER_RE.search(text):
            add("raw_dna_data", rel, "Raw DNA export header detected.", fix_hint="Never commit raw genetic data files.")
        for term, rx in forbid_res:
            if rx.search(text):
                add("forbidden_term", rel, f"Forbidden term matched: {term}", fix_hint=f"Remove '{term}' from {rel}.")

    self_rel = "engine/privacy.py"
    if git_ref and ls.returncode == 0:
        scan_prefixes = ("engine/", "skills/", *ALLOWED_TEMPLATE_PREFIXES)
        if check_main_rules:
            scan_prefixes = (*scan_prefixes, "examples/")
        for rel in tracked:
            if rel == self_rel or not rel.startswith(scan_prefixes):
                continue
            if Path(rel).suffix.lower() not in TEXT_EXTS:
                continue
            blob = _git(repo_root, "show", f"{git_ref}:{rel}")
            if blob.returncode == 0:
                _scan_text(rel, blob.stdout)
        scan_roots = [Path(extra) for extra in (extra_scan_paths or [])]
    else:
        scan_roots = [
            repo_root / "engine",
            repo_root / "skills",
            *(repo_root / "cases" / d for d in ALLOWED_TEMPLATE_DIRS),
        ]
        if check_main_rules:
            scan_roots.append(repo_root / "examples")
        for extra in (extra_scan_paths or []):
            scan_roots.append(Path(extra))

    self_file = Path(__file__).resolve()
    for root in scan_roots:
        if not root.exists():
            continue
        files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
        for fp in files:
            if fp.suffix.lower() not in TEXT_EXTS or fp.resolve() == self_file:
                continue
            try:
                text = fp.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                continue
            rel = fp.relative_to(repo_root).as_posix() if repo_root in fp.resolve().parents else str(fp)
            _scan_text(rel, text)

    # Co-located i18n JSON key parity across every locale bundle
    for rel_i18n in I18N_DIRS:
        i18n_dir = repo_root / rel_i18n
        en_path = i18n_dir / "en.json"
        if not en_path.is_file():
            continue
        en_keys = set(json.loads(en_path.read_text(encoding="utf-8-sig")).keys())
        for p in sorted(i18n_dir.glob("*.json")):
            if p == en_path:
                continue
            other_keys = set(json.loads(p.read_text(encoding="utf-8-sig")).keys())
            missing = sorted(en_keys - other_keys)
            extra = sorted(other_keys - en_keys)
            if missing or extra:
                add(
                    "i18n_parity",
                    p.relative_to(repo_root).as_posix(),
                    f"Key mismatch vs en.json (missing={missing}, extra={extra}).",
                    fix_hint=f"Sync keys with {rel_i18n}/en.json.",
                )

    # Template directory parity across all shipped templates
    t_en = repo_root / "cases" / "_template"
    if t_en.is_dir():
        skip_parts = ("exports", "web", "scans", "originals")
        en_files = {p.relative_to(t_en).as_posix() for p in t_en.rglob("*") if p.is_file() and not any(part in skip_parts for part in p.relative_to(t_en).parts)}
        for d_name in ALLOWED_TEMPLATE_DIRS:
            if d_name == "_template":
                continue
            t_other = repo_root / "cases" / d_name
            if not t_other.is_dir():
                add("template_missing", f"cases/{d_name}", f"Expected shipped template directory missing: cases/{d_name}")
                continue
            other_files = {p.relative_to(t_other).as_posix() for p in t_other.rglob("*") if p.is_file() and not any(part in skip_parts for part in p.relative_to(t_other).parts)}
            if en_files != other_files:
                add(
                    "template_parity",
                    f"cases/{d_name}",
                    f"Template mismatch vs _template (only_en={sorted(en_files - other_files)}, only_{d_name}={sorted(other_files - en_files)}).",
                    fix_hint=f"Ensure cases/_template/ and cases/{d_name}/ ship identical file layouts.",
                )

    return {
        "branch": branch,
        "strict_main": check_main_rules,
        "errors": len(issues),
        "issues": issues,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--strict-main", action="store_true", help="Enforce public-main zero-case-file checks regardless of current branch")
    p.add_argument("--ref", default=None, help="Git ref/SHA to inspect via ls-tree instead of the active index")
    p.add_argument("--forbid", action="append", default=[], help="Case-insensitive forbidden term to reject (repeatable)")
    p.add_argument("--scan-path", action="append", default=[], help="Additional file/dir path to scan")
    p.add_argument("--json", action="store_true", help="Emit JSON output")
    args = p.parse_args(argv)

    res = run_checks(
        strict_main=args.strict_main,
        forbid_terms=args.forbid,
        extra_scan_paths=args.scan_path,
        git_ref=args.ref,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        for it in res["issues"]:
            hint = f" [hint: {it['fix_hint']}]" if it.get("fix_hint") else ""
            print(f"ERROR [{it['code']}] {it['location']}: {it['message']}{hint}")
        print(f"Privacy check ({res['branch']}): {res['errors']} error(s).")
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
