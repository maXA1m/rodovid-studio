"""
rodovid-studio — Registry-driven helpers for `book_builder`.

Eliminates manual data duplication between `data/*.json` and custom A4 Python
book scripts (`cases/<slug>/books/*.py`):
- `rail_tree_from_registry(...)` -> auto-derived `make_rail_tree` Drawing
- `lifespan_chart_from_registry(...)` -> auto-derived `make_lifespan_chart` Drawing
- `plate_from_claim(...)` -> `gallery_plate` automatically cropped & highlighted from `claims.json` `locator_bbox`
"""
import datetime as dt
from pathlib import Path
from typing import Any

from engine.constants import (
    CLAIMS_FILE,
    DATA_DIR_NAME,
    LINKS_FILE,
    LIVING_STATUS_LIVING,
    PEOPLE_FILE,
    PROVEN_LINK_STATUSES,
    ROMAN_NUMERALS,
    SOURCES_FILE,
    STATUS_REJECTED,
    load_json_file,
)
from engine.editions import extract_year, mask_person
from engine.i18n_loader import load_locale
from skills.family_tree.graph import derive_tree_from_registry

from .diagrams import make_lifespan_chart, make_rail_tree
from .layout import gallery_plate
from .styles import set_case_dir

I18N_DIR = Path(__file__).resolve().parent / "i18n"


def rail_tree_from_registry(
    case_dir: Path,
    title: str | None = None,
    legend_ok: str | None = None,
    legend_hyp: str | None = None,
    section_title: str | None = None,
    hide_living: bool = False,
    lang: str = "en",
    max_rows: int = 22,
):
    """Build a collision-free `make_rail_tree` directly from `data/people.json` + `data/links.json`."""
    loc = load_locale(I18N_DIR, lang)
    tree = derive_tree_from_registry(case_dir, hide_living=hide_living, lang=lang)
    branch = (tree or {}).get("registry") or {}
    generations = branch.get("generations") or []

    rows: list[dict[str, Any]] = []
    if section_title:
        rows.append({"section": section_title})
    elif generations:
        rows.append({"section": str(loc["rail_section"])})

    count = 0
    for g_idx, gen in enumerate(generations):
        gen_num = ROMAN_NUMERALS[g_idx] if g_idx < len(ROMAN_NUMERALS) else str(g_idx + 1)
        for node in gen.get("nodes", []):
            if count >= max_rows:
                break
            is_hyp = bool(node.get("hyp"))
            sub = node.get("place") or node.get("role") or ""
            if len(sub) > 64:
                sub = sub[:61].rstrip() + "…"
            rows.append({
                "gen": f"{gen_num}?" if is_hyp else gen_num,
                "indent": min(5, g_idx),
                "name": node.get("name", ""),
                "sub": sub,
                "years": node.get("years", ""),
                "status": "hyp" if is_hyp else "ok",
            })
            count += 1
        if count >= max_rows:
            break

    return make_rail_tree(
        rows,
        title=title or str(loc["rail_title"]),
        legend_ok=legend_ok or str(loc["legend_ok"]),
        legend_hyp=legend_hyp or str(loc["legend_hyp"]),
    )


def lifespan_chart_from_registry(
    case_dir: Path,
    title: str | None = None,
    hide_living: bool = False,
    lang: str = "en",
    max_items: int = 14,
):
    """Build a `make_lifespan_chart` directly from `data/people.json`, preserving open-ended mentions."""
    loc = load_locale(I18N_DIR, lang)
    root = Path(case_dir).resolve()
    people = load_json_file(root / DATA_DIR_NAME / PEOPLE_FILE, [])
    links = load_json_file(root / DATA_DIR_NAME / LINKS_FILE, [])

    has_proven: set[str] = set()
    has_hyp: set[str] = set()
    for lnk in links:
        if not isinstance(lnk, dict) or lnk.get("status") == STATUS_REJECTED:
            continue
        is_ok = lnk.get("status") in PROVEN_LINK_STATUSES
        for pid in lnk.get("person_ids", []):
            (has_proven if is_ok else has_hyp).add(pid)

    cur_year = dt.date.today().year
    items: list[dict[str, Any]] = []
    for raw in people:
        if not isinstance(raw, dict) or not raw.get("id"):
            continue
        p = mask_person(raw, lang=lang, hide_living=hide_living)
        if p.get("_redacted"):
            continue
        by = extract_year(p.get("birth_year"))
        if by is None:
            continue
        dy = extract_year(p.get("death_year"))
        last_seen = extract_year(p.get("last_known_year"))
        pid = p["id"]
        is_hyp = (pid in has_hyp) and (pid not in has_proven)
        living = p.get("living_status") == LIVING_STATUS_LIVING

        if dy is not None and dy >= by:
            end_yr = dy
            open_end = False
            lbl = f"{by}–{dy}"
        elif living:
            end_yr = cur_year
            open_end = True
            lbl = str(loc["born_tpl"]).format(year=by)
        elif last_seen is not None and last_seen >= by:
            end_yr = last_seen
            open_end = True
            lbl = str(loc["after_tpl"]).format(start=by, last=last_seen)
        else:
            end_yr = min(cur_year, by + 35)
            open_end = True
            lbl = str(loc["circa_tpl"]).format(year=by)

        items.append({
            "name": p.get("display_name", ""),
            "start": by,
            "end": max(by + 1, end_yr),
            "label": lbl,
            "status": "hyp" if is_hyp else "ok",
            "open_end": open_end,
        })

    if not items:
        return None

    items.sort(key=lambda x: (x["start"], x["name"]))
    items = items[:max_items]
    min_yr = max(1600, (min(it["start"] for it in items) // 10) * 10 - 10)
    max_yr = max(cur_year, max(it["end"] for it in items))
    span = max(1, max_yr - min_yr)
    step = 20 if span <= 160 else (30 if span <= 260 else 50)
    eras = list(range(((min_yr // step) + 1) * step, max_yr, step))

    return make_lifespan_chart(
        items,
        eras=eras,
        title=title or str(loc["lifespan_title"]),
        min_yr=min_yr,
        max_yr=max_yr,
    )


def plate_from_claim(
    styles,
    crop_dir: Path,
    case_dir: Path,
    claim_id: str,
    title: str | None = None,
    caption_html: str = "",
    max_h_mm: float = 58.0,
    show_ref: bool = False,
    context_pad_y: float = 0.14,
    lang: str = "en",
):
    """Build a `gallery_plate` automatically from a claim's linked scan & `locator_bbox`."""
    loc = load_locale(I18N_DIR, lang)
    root = Path(case_dir).resolve()
    set_case_dir(root)
    claims = load_json_file(root / DATA_DIR_NAME / CLAIMS_FILE, [])
    sources = load_json_file(root / DATA_DIR_NAME / SOURCES_FILE, [])

    claim = next((c for c in claims if isinstance(c, dict) and c.get("id") == claim_id), None)
    if claim is None:
        raise KeyError(f"Claim not found: {claim_id}")
    source = next((s for s in sources if isinstance(s, dict) and s.get("id") == claim.get("source_id")), None)
    if source is None:
        raise KeyError(f"Source not found for claim {claim_id}: {claim.get('source_id')}")

    rel_scan = None
    for fobj in source.get("files") or []:
        rel = fobj.get("path", "")
        if rel and (root / rel).is_file():
            rel_scan = rel
            break
    if not rel_scan:
        raise FileNotFoundError(f"No existing local scan registered on source {source.get('id')} for claim {claim_id}")

    bbox = claim.get("locator_bbox")
    crop_box = None
    hl_box = None
    if isinstance(bbox, list) and len(bbox) == 4:
        bx0, by0, bx1, by1 = [float(v) for v in bbox]
        hl_box = (bx0, by0, bx1, by1)
        crop_box = (
            max(0.0, bx0 - 0.04),
            max(0.0, by0 - context_pad_y),
            min(1.0, bx1 + 0.04),
            min(1.0, by1 + context_pad_y),
        )

    plate_title = title or source.get("title") or str(loc["default_plate_title"])
    ref_text = f"{source.get('provenance', '')}, {claim.get('locator') or source.get('locator', '')}".strip(", ")
    verbatim = claim.get("text_as_written", "")
    trans_html = f"<i>{verbatim}</i>" if verbatim else None

    return gallery_plate(
        styles,
        crop_dir,
        title=plate_title,
        caption_html=caption_html or claim.get("normalized_statement", ""),
        archive_ref=ref_text,
        rel_path=rel_scan,
        crop_box=crop_box,
        max_h_mm=max_h_mm,
        tag=f"claim_{claim_id.lower()}",
        highlight_boxes=hl_box,
        transcription=trans_html,
        show_ref=show_ref,
    )
