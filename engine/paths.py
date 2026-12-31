"""Shared path constants for rodovid-studio.

Distinguishes package assets (bundled fonts/templates inside the installed package)
from the active repository/workspace root (which may differ under non-editable wheel installs).
"""
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = ENGINE_DIR.parent
FONTS_DIR = ENGINE_DIR / "fonts"
SKILLS_DIR = PACKAGE_ROOT / "skills"


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the rodovid-studio repository root from package location or current working directory."""
    if (PACKAGE_ROOT / "cases" / "_template").is_dir() or (PACKAGE_ROOT / ".git").exists():
        return PACKAGE_ROOT
    cur = (start or Path.cwd()).resolve()
    for cand in (cur, *cur.parents):
        if (cand / "cases" / "_template").is_dir() or (cand / ".git").exists():
            return cand
    return PACKAGE_ROOT


REPO_ROOT = find_repo_root()
CASES_DIR = REPO_ROOT / "cases"
EXAMPLES_DIR = REPO_ROOT / "examples"
