"""
rodovid-studio — Family-first privacy & display helpers.

Default behavior (`hide_living=False`) keeps 100% of living relatives' names,
dates, places, and stories visible so 3-4 generation family books and offline
family atlases remain warm, personal, and complete.

Pass `hide_living=True` (CLI `--hide-living`) strictly when publishing an open
public demo to replace living/recent individuals (unless `"public_consent": true`)
with structural placeholders while preserving family tree topology.
"""
import datetime as dt
import re
from pathlib import Path
from typing import Any

from PIL import Image

from engine.constants import LIVING_STATUS_DECEASED, LIVING_STATUS_LIVING, LIVING_STATUS_UNKNOWN
from engine.i18n_loader import collect_locale_keywords, load_locale

YEAR_RE = re.compile(r"\b(1[0-9]{3}|20\d{2})\b")
I18N_DIR = Path(__file__).resolve().parent / "i18n"
MAX_PLAUSIBLE_LIFESPAN_YEARS = 110
REDACTED_PERSON_FIELDS: tuple[str, ...] = (
    "birth_year",
    "death_year",
    "birth_place",
    "place",
    "years",
    "notes",
    "name_variants",
)


def default_exclude_keywords() -> tuple[str, ...]:
    """Return lowercase source/PDF exclusion keywords aggregated across all `engine/i18n/*.json` locales."""
    return collect_locale_keywords(I18N_DIR, "exclude_keywords")


def extract_year(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str):
        m = YEAR_RE.search(value)
        if m:
            return int(m.group(1))
    return None


def is_person_hidden(person: dict[str, Any], hide_living: bool = False, ref_year: int | None = None) -> bool:
    """Return True only when `hide_living=True` and the person is living or plausibly still alive."""
    if not hide_living or not isinstance(person, dict):
        return False
    if person.get("public_consent") is True:
        return False
    status = person.get("living_status", LIVING_STATUS_UNKNOWN)
    if status == LIVING_STATUS_LIVING:
        return True
    if status == LIVING_STATUS_DECEASED:
        return False
    # `unknown`: conservatively hide unless death_year is present or birth_year > 110 years ago
    if extract_year(person.get("death_year")) is not None:
        return False
    by = extract_year(person.get("birth_year"))
    now_yr = ref_year or dt.date.today().year
    if by is not None and (now_yr - by) > MAX_PLAUSIBLE_LIFESPAN_YEARS:
        return False
    return True


def placeholder_name(lang: str = "en") -> str:
    return str(load_locale(I18N_DIR, lang).get("living_relative", "Living Relative"))


def mask_person(person: dict[str, Any], lang: str = "en", hide_living: bool = False) -> dict[str, Any]:
    """Return a copy of `person`, masked only if `hide_living=True` and person is living/unconfirmed."""
    out = dict(person)
    if not is_person_hidden(person, hide_living=hide_living):
        return out
    ph = placeholder_name(lang)
    out["display_name"] = ph
    out["role"] = ph
    out["_redacted"] = True
    for field in REDACTED_PERSON_FIELDS:
        out.pop(field, None)
    return out


def scrub_hidden_names(text: str, hidden_names: list[str], lang: str = "en") -> str:
    """Replace full names of hidden living people inside free-text notes when `--hide-living` is active."""
    if not text or not hidden_names:
        return text
    ph = placeholder_name(lang)
    cleaned = text
    for name in sorted({n.strip() for n in hidden_names if isinstance(n, str) and len(n.strip()) >= 4}, key=len, reverse=True):
        cleaned = re.sub(re.escape(name), ph, cleaned, flags=re.IGNORECASE)
    return cleaned


def save_clean_jpeg(
    src: Path,
    dst: Path,
    max_w: int = 1200,
    quality: int = 86,
    crop_box: tuple[float, float, float, float] | None = None,
) -> bool:
    """Save an optimized RGB JPEG guaranteed free of EXIF / GPS / XMP metadata."""
    if src is None or not Path(src).is_file():
        return False
    with Image.open(src) as opened:
        if opened.mode in ("RGBA", "LA") or (opened.mode == "P" and "transparency" in opened.info):
            bg = Image.new("RGB", opened.size, (255, 255, 255))
            rgba = opened.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[3])
            im = bg
        else:
            # Copy raw pixel data into a clean RGB buffer so zero EXIF/XMP/IPTC metadata survives
            rgb = opened.convert("RGB")
            im = Image.new("RGB", rgb.size)
            im.paste(rgb)
        if crop_box and len(crop_box) == 4:
            w, h = im.size
            im = im.crop((int(w * crop_box[0]), int(h * crop_box[1]), int(w * crop_box[2]), int(h * crop_box[3])))
        if im.width > max_w:
            im = im.resize((max_w, int(im.height * max_w / im.width)), Image.Resampling.LANCZOS)
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst, "JPEG", quality=quality, optimize=True)
    return True
