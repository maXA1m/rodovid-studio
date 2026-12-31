"""Shared path constants for rodovid-studio."""
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = ENGINE_DIR.parent
FONTS_DIR = ENGINE_DIR / "fonts"
CASES_DIR = REPO_ROOT / "cases"
SKILLS_DIR = REPO_ROOT / "skills"
EXAMPLES_DIR = REPO_ROOT / "examples"
