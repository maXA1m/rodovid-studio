"""
rodovid-studio — Shared JSON locale loader & plural formatter.

Every domain keeps its language strings in a co-located `i18n/<lang>.json` folder
(with `en.json` as the canonical base). Adding a new language requires only adding
`<lang>.json` files with matching keys—zero Python or JS edits required.
"""
from pathlib import Path
from typing import Any

from engine.constants import load_json_file

SLAVIC_PLURAL_LANGS: frozenset[str] = frozenset({"uk", "pl", "be", "ru", "sr", "hr", "bs"})


def load_locale(i18n_dir: Path, lang: str = "en") -> dict[str, Any]:
    """Load `en.json` base from `i18n_dir` and overlay `<lang>.json` if present."""
    base_path = Path(i18n_dir) / "en.json"
    data: dict[str, Any] = dict(load_json_file(base_path, {}) or {})
    code = (lang or "en").strip().lower()
    if code != "en":
        lang_path = Path(i18n_dir) / f"{code}.json"
        if lang_path.is_file():
            data.update(load_json_file(lang_path, {}) or {})
    data["lang"] = code
    return data


def available_locales(i18n_dir: Path) -> list[str]:
    """Return sorted locale codes available as `<lang>.json` inside `i18n_dir`."""
    directory = Path(i18n_dir)
    if not directory.is_dir():
        return ["en"]
    return sorted(p.stem for p in directory.glob("*.json") if p.is_file())


def collect_locale_keywords(i18n_dir: Path, key: str) -> tuple[str, ...]:
    """Collect deduplicated lowercase string list values for `key` across all locales in `i18n_dir`."""
    seen: list[str] = []
    for code in available_locales(i18n_dir):
        loc = load_locale(i18n_dir, code)
        vals = loc.get(key)
        if isinstance(vals, list):
            for item in vals:
                tok = str(item).strip().lower()
                if tok and tok not in seen:
                    seen.append(tok)
    return tuple(seen)


def format_plural(n: int, lang: str, one: str, few: str, many: str) -> str:
    """Return the localized plural noun for `n` supporting English and Slavic one/few/many rules."""
    abs_n = abs(int(n))
    code = (lang or "en").strip().lower()
    if code in SLAVIC_PLURAL_LANGS:
        mod10 = abs_n % 10
        mod100 = abs_n % 100
        if mod10 == 1 and mod100 != 11:
            return one
        if 2 <= mod10 <= 4 and not (12 <= mod100 <= 14):
            return few
        return many
    return one if abs_n == 1 else many
