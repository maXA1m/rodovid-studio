"""Shared domain constants and JSON helpers for rodovid-studio."""
import json
from pathlib import Path
from typing import Any

UTF8 = "utf-8"
UTF8_SIG = "utf-8-sig"

# Link status taxonomy
STATUS_SUPPORTED = "supported"
STATUS_ACCEPTED_WORKING = "accepted_working"
STATUS_CANDIDATE = "candidate"
STATUS_UNRESOLVED = "unresolved"
STATUS_REJECTED = "rejected"

PROVEN_LINK_STATUSES: frozenset[str] = frozenset({STATUS_SUPPORTED, STATUS_ACCEPTED_WORKING})
UNPROVEN_LINK_STATUSES: frozenset[str] = frozenset({STATUS_CANDIDATE, STATUS_UNRESOLVED})
ACTIVE_LINK_STATUSES: frozenset[str] = PROVEN_LINK_STATUSES | UNPROVEN_LINK_STATUSES

LINK_STATUS_RANK: dict[str, int] = {
    STATUS_SUPPORTED: 3,
    STATUS_ACCEPTED_WORKING: 2,
    STATUS_CANDIDATE: 1,
    STATUS_UNRESOLVED: 0,
}

# Link kinds
LINK_PARENT_CHILD = "parent_child"
LINK_SPOUSES = "spouses"
LINK_SIBLINGS = "siblings"
LINK_IDENTITY = "identity"

# Living status taxonomy
LIVING_STATUS_LIVING = "living"
LIVING_STATUS_DECEASED = "deceased"
LIVING_STATUS_UNKNOWN = "unknown"

# Source kinds
SOURCE_ORIGINAL = "original_record"
SOURCE_TREE_ASSERTION = "tree_assertion"
SOURCE_HISTORY_WEB = "history_web"

# Generational Roman numerals
ROMAN_NUMERALS: tuple[str, ...] = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")

# Default Palette 4 Arctic Slate accent hex
DEFAULT_ACCENT_HEX = "#3E5566"

# Case data layout filenames
DATA_DIR_NAME = "data"
PEOPLE_FILE = "people.json"
SOURCES_FILE = "sources.json"
CLAIMS_FILE = "claims.json"
LINKS_FILE = "links.json"
SEARCHES_FILE = "searches.jsonl"
CORRECTIONS_FILE = "corrections.jsonl"


def load_json_file(path: Path, default: Any = None) -> Any:
    """Read a UTF-8 (optional BOM) JSON file, returning `default` if absent."""
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding=UTF8_SIG))


def load_jsonl_file(path: Path) -> list[dict[str, Any]]:
    """Read a UTF-8 JSONL file, skipping blank lines, returning `[]` if absent."""
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding=UTF8_SIG).splitlines() if line.strip()]
