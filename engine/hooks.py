#!/usr/bin/env python3
"""
rodovid-studio — Install local git pre-push privacy hook.

Blocks any attempt to push `personal/*` branches (or any branch tracking non-template
files under `cases/`) to any remote, and runs `rodovid check-privacy --strict-main`
before pushing `main`.
"""
import argparse
import stat
import subprocess
import sys
from pathlib import Path

from engine.paths import REPO_ROOT

MARKER = "# rodovid-studio-privacy-hook"

HOOK_BODY = f"""#!/bin/sh
{MARKER}
# Blocks pushing private family branches (personal/*) or non-template cases/* files
# to public or unconfigured remotes. To intentionally back up personal/* to your own
# private template repository, opt that remote in once:
#   git config rodovid.privateRemote origin

REMOTE_NAME="$1"
REMOTE_URL="$2"
PRIVATE_REMOTE=$(git config --get rodovid.privateRemote 2>/dev/null || true)
ALLOW_PRIVATE=0

case "$REMOTE_URL" in
  *maXA1m/rodovid-studio*|*maxa1m/rodovid-studio*)
    ALLOW_PRIVATE=0
    ;;
  *)
    if [ -n "$PRIVATE_REMOTE" ] && [ "$REMOTE_NAME" = "$PRIVATE_REMOTE" ]; then
      ALLOW_PRIVATE=1
    fi
    ;;
esac

PY=""
GIT_COMMON=$(git rev-parse --git-common-dir 2>/dev/null || true)
for cand in \
  ".venv/Scripts/python.exe" \
  ".venv/bin/python" \
  "${{GIT_COMMON:+$GIT_COMMON/../.venv/Scripts/python.exe}}" \
  "${{GIT_COMMON:+$GIT_COMMON/../.venv/bin/python}}" \
  "python3" \
  "python"
do
  [ -n "$cand" ] || continue
  if "$cand" -c "import sys" >/dev/null 2>&1; then
    PY="$cand"
    break
  fi
done

while read local_ref local_sha remote_ref remote_sha; do
  branch="${{local_ref#refs/heads/}}"
  if [ "$ALLOW_PRIVATE" -ne 1 ]; then
    case "$branch" in
      personal/*)
        echo "BLOCKED: Refusing to push private family branch '$branch' to '$REMOTE_NAME'." >&2
        echo "If '$REMOTE_NAME' is YOUR private GitHub repo (created via 'Use this template -> Private')," >&2
        echo "enable private backup once with: git config rodovid.privateRemote $REMOTE_NAME" >&2
        exit 1
        ;;
    esac
  fi
  if [ "$local_sha" != "0000000000000000000000000000000000000000" ]; then
    if [ "$ALLOW_PRIVATE" -ne 1 ]; then
      leaked=$(git ls-tree -r --name-only "$local_sha" -- cases/ | grep -Ev '^cases/(_template|_template_uk|_template_pl)/' || true)
      if [ -n "$leaked" ]; then
        echo "BLOCKED: Ref '$local_ref' contains private family files under cases/:" >&2
        echo "$leaked" | head -n 10 >&2
        exit 1
      fi
      if [ -n "$PY" ] && [ -f "engine/cli.py" ]; then
        "$PY" engine/cli.py check-privacy --strict-main --ref "$local_sha" || exit 1
      fi
    else
      if [ -n "$PY" ] && [ -f "engine/cli.py" ]; then
        "$PY" engine/cli.py check-privacy --ref "$local_sha" || exit 1
      fi
    fi
  fi
done
exit 0
"""


def install_hook(repo_root: Path = REPO_ROOT, force: bool = False) -> Path:
    hooks_dir = repo_root / ".git" / "hooks"
    if not hooks_dir.is_dir():
        proc = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            common_dir = Path(proc.stdout.strip())
            if not common_dir.is_absolute():
                common_dir = (repo_root / common_dir).resolve()
            hooks_dir = common_dir / "hooks"
    if not hooks_dir.is_dir():
        raise RuntimeError(f"Git hooks directory not found: {hooks_dir}")
    hook_path = hooks_dir / "pre-push"
    if hook_path.exists() and not force:
        existing = hook_path.read_text(encoding="utf-8", errors="ignore")
        if MARKER not in existing:
            raise FileExistsError(f"Custom pre-push hook already exists at {hook_path}. Re-run with --force to replace.")
    hook_path.write_text(HOOK_BODY, encoding="utf-8", newline="\n")
    mode = hook_path.stat().st_mode
    hook_path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return hook_path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--force", action="store_true", help="Overwrite an existing non-rodovid pre-push hook")
    args = p.parse_args(argv)
    try:
        hp = install_hook(force=args.force)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Installed pre-push privacy hook: {hp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
