#!/usr/bin/env python3
"""
rodovid-studio — One-command A4 monograph generator (`rodovid quick-book`).

Accepts either a standard GEDCOM (`.ged`) file or an existing case directory and
compiles a print-ready Palette 4 (`IBM Plex Sans`, Arctic Slate / Glacial Ice Blue)
A4 PDF chronicle featuring:
- Editorial cover & research overview table
- Live registry-derived generational rail pedigree & lifespan chart
- Any primary archival plates carrying `locator_bbox` scan highlights
- A warm, jargon-free Verification & Next Research Steps appendix derived from `gaps.py`
Automatically runs `audit-pdf` to verify layout quality (`>= 65%` vertical fill, zero raw IDs/AI symbols/green ink).
"""
import argparse
import html
import json
import re
import tempfile
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer

from engine.editions import extract_year, mask_person
from skills.family_tree.gedcom import import_gedcom
from skills.research.gaps import analyze_gaps

from .audit_pdf import audit_pdf
from .layout import minimal_table, quiet_note
from .registry_bridge import lifespan_chart_from_registry, plate_from_claim, rail_tree_from_registry
from .styles import ACCENT, MARGIN_BOTTOM, MARGIN_TOP, MARGIN_X, make_page_decorator, make_styles, set_case_dir

RAW_ID_CLEAN_RE = re.compile(r"\b(?:[PSCL]\d{4}|SEARCH\d{3,}|CHANGE\d{3,}|DGS\s*\d{6,})\b")
AI_SYM_CLEAN_RE = re.compile(r"[→×|]|\[HYPOTHESIS\]", re.IGNORECASE)


def _clean_prose(text: str) -> str:
    s = RAW_ID_CLEAN_RE.sub("", str(text or ""))
    s = AI_SYM_CLEAN_RE.sub(" ", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" ,.;:-")
    return html.escape(s)


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _prepare_case(input_path: Path, tmp_dir: Path) -> tuple[Path, str]:
    inp = Path(input_path).resolve()
    if inp.is_file() and inp.suffix.lower() == ".ged":
        case_dir = tmp_dir / "ged_case"
        (case_dir / "data").mkdir(parents=True, exist_ok=True)
        (case_dir / "state").mkdir(parents=True, exist_ok=True)
        (case_dir / "data" / "format.json").write_text('{"schema_version": 1}\n', encoding="utf-8")
        (case_dir / "data" / "people.json").write_text("[]\n", encoding="utf-8")
        (case_dir / "data" / "sources.json").write_text("[]\n", encoding="utf-8")
        (case_dir / "data" / "claims.json").write_text("[]\n", encoding="utf-8")
        (case_dir / "data" / "links.json").write_text("[]\n", encoding="utf-8")
        (case_dir / "data" / "searches.jsonl").write_text("", encoding="utf-8")
        (case_dir / "data" / "corrections.jsonl").write_text("", encoding="utf-8")
        (case_dir / "state" / "questions.md").write_text("# Open Questions\n", encoding="utf-8")
        import_gedcom(inp, case_dir, source_title=f"Imported family tree ({inp.stem})")
        return case_dir, inp.stem.replace("_", " ").replace("-", " ").title()
    if inp.is_dir() and (inp / "data" / "people.json").is_file():
        wcfg = _load_json(inp / "web_config.json", {})
        return inp, str(wcfg.get("title") or inp.name.replace("_", " ").replace("-", " ").title())
    raise FileNotFoundError(f"Expected a .ged file or a rodovid-studio case directory: {inp}")


def build_quick_book(
    input_path: Path,
    out_pdf: Path | None = None,
    lang: str = "en",
    title: str | None = None,
    hide_living: bool = False,
) -> dict[str, Any]:
    is_uk = lang == "uk"
    with tempfile.TemporaryDirectory(prefix="rodovid_quickbook_") as td:
        tmp = Path(td)
        case_dir, default_title = _prepare_case(input_path, tmp)
        book_title = title or default_title
        set_case_dir(case_dir)

        people_raw = _load_json(case_dir / "data" / "people.json", [])
        sources_raw = _load_json(case_dir / "data" / "sources.json", [])
        claims_raw = _load_json(case_dir / "data" / "claims.json", [])
        links_raw = _load_json(case_dir / "data" / "links.json", [])
        gaps = analyze_gaps(case_dir)

        people = [mask_person(p, lang=lang, hide_living=hide_living) for p in people_raw if isinstance(p, dict) and p.get("id")]
        people_by_id = {p["id"]: p for p in people}
        sources_clean = [
            s for s in sources_raw
            if isinstance(s, dict)
            and not any(tok in (str(s.get("title", "")) + " " + str(s.get("locator", ""))).lower() for tok in ("dna", "днк", "private"))
        ]

        years = [y for p in people for y in (extract_year(p.get("birth_year")), extract_year(p.get("death_year"))) if y is not None]
        span_text = f"{min(years)}–{max(years)}" if years else ("Родинне дослідження" if is_uk else "Family research edition")

        proven_links = sum(1 for ln in links_raw if isinstance(ln, dict) and ln.get("status") in ("supported", "accepted_working"))
        cand_links = sum(1 for ln in links_raw if isinstance(ln, dict) and ln.get("status") in ("candidate", "unresolved"))

        S = make_styles("#3E5566")
        story: list[Any] = [
            Spacer(1, 16 * mm),
            Paragraph("РОДИННА ХРОНІКА · RODOVID-STUDIO" if is_uk else "FAMILY CHRONICLE · RODOVID-STUDIO", S["cover_kicker"]),
            Spacer(1, 12 * mm),
            HRFlowable(width="16%", thickness=1.2, color=ACCENT, hAlign="LEFT", spaceAfter=12),
            Paragraph(_clean_prose(book_title), S["cover_title"]),
            Paragraph(span_text, S["cover_sub"]),
            Spacer(1, 10 * mm),
            Paragraph(
                (
                    "Це видання сформовано безпосередньо з локального доказового реєстру родини. "
                    "Документально підтверджені зв’язки позначено темним графітовим акцентом, а версії, "
                    "що очікують на первинні архівні метрики, виокремлено у ніжно-блакитному кольорі."
                ) if is_uk else (
                    "This edition was compiled directly from the local evidence registry. "
                    "Documented lineages appear in Arctic Slate, while working hypotheses awaiting "
                    "primary archival verification are clearly distinguished in Glacial Ice Blue."
                ),
                S["body"],
            ),
            Spacer(1, 10 * mm),
            minimal_table(
                S,
                ["Показник", "Стан реєстру"] if is_uk else ["Section", "Registry Snapshot"],
                [
                    ["Особи у реєстрі" if is_uk else "People in registry", str(len(people))],
                    ["Підтверджені зв’язки" if is_uk else "Documented links", str(proven_links)],
                    ["Робочі гіпотези" if is_uk else "Working hypotheses", str(cand_links)],
                    ["Зафіксовані джерела" if is_uk else "Recorded sources", str(len(sources_clean))],
                ],
                [56, 98],
                keep_together=True,
            ),
        ]

        # Page 2: Registry-derived generational tree, lifespan chart & person index
        story.append(PageBreak())
        story.append(Paragraph("ОГЛЯД РОДУ" if is_uk else "FAMILY OVERVIEW", S["chap_num"]))
        story.append(Paragraph("Покоління та хронологія" if is_uk else "Generations and Lifespans", S["h1"]))
        story.append(rail_tree_from_registry(case_dir, hide_living=hide_living, lang=lang, max_rows=14))
        story.append(Spacer(1, 4 * mm))

        life_chart = lifespan_chart_from_registry(case_dir, hide_living=hide_living, lang=lang, max_items=10)
        if life_chart is not None:
            story.append(life_chart)
            story.append(Spacer(1, 4 * mm))

        # Concise registry roster table ensures rich >=65% composition even for compact 3-4 generation trees
        roster_rows = []
        for p in people[:16]:
            by = p.get("birth_year")
            dy = p.get("death_year")
            yr_s = f"{by}–{dy}" if (by and dy) else (f"нар. {by}" if (by and is_uk) else (f"b. {by}" if by else "—"))
            place_s = _clean_prose(p.get("birth_place") or p.get("place") or "—")
            roster_rows.append([_clean_prose(p.get("display_name", "")), yr_s, place_s])
        if roster_rows:
            story.append(Paragraph("Реєстр поколінь" if is_uk else "Registry Directory", S["h2"]))
            story.append(
                minimal_table(
                    S,
                    ["Особа", "Роки", "Місце"] if is_uk else ["Person", "Years", "Place"],
                    roster_rows,
                    [62, 32, 60],
                )
            )
            if len(roster_rows) <= 5:
                story.append(Spacer(1, 5 * mm))
                story.append(
                    quiet_note(
                        S,
                        "Примітка щодо повноти реєстру" if is_uk else "Registry Coverage Note",
                        (
                            "Компактний стартовий реєстр відображає лише підтверджені або імпортовані записи без домислів. "
                            "У міру додавання первинних метричних книг, сповідних розписів та цивільних актів діаграми вище "
                            "автоматично розширюються без ручного редагування верстки."
                        ) if is_uk else (
                            "This compact starter registry displays only documented or imported entries without speculation. "
                            "As primary parish registers, civil certificates, and census records are added to the registry, "
                            "these diagrams expand automatically with zero manual layout rewriting."
                        ),
                        hypothesis=False,
                    )
                )

        # Page 3: Primary scan crops (if any locator_bbox claims exist) + Verification & Sources Roadmap
        crop_dir = tmp / "crops"
        bbox_claims = [
            c for c in claims_raw
            if isinstance(c, dict) and isinstance(c.get("locator_bbox"), list) and len(c["locator_bbox"]) == 4
        ]
        weak_items = gaps.get("weakest_links") or []
        brick_items = gaps.get("brick_walls") or []

        if bbox_claims or weak_items or sources_clean:
            if len(people) > 4 or bbox_claims:
                story.append(PageBreak())
                story.append(Paragraph("ДОКАЗИ ТА НАСТУПНІ КРОКИ" if is_uk else "EVIDENCE AND RESEARCH PLAN", S["chap_num"]))
                story.append(Paragraph("Архівна перевірка та першоджерела" if is_uk else "Verification Queue and Sources", S["h1"]))
            else:
                story.append(Spacer(1, 5 * mm))

            plates_added = 0
            for c in bbox_claims[:2]:
                try:
                    story.append(
                        plate_from_claim(
                            S,
                            crop_dir,
                            case_dir,
                            c["id"],
                            caption_html=_clean_prose(c.get("normalized_statement", "")),
                            max_h_mm=54.0,
                        )
                    )
                    plates_added += 1
                except (KeyError, FileNotFoundError):
                    continue

            if weak_items:
                priority_weak = [w for w in weak_items if w.get("severity", 0) >= 2] or weak_items[:3]
                story.append(Paragraph("Пріоритетні зв’язки для підтвердження" if is_uk else "Priority Links to Verify", S["h2"]))
                gap_rows = []
                for w in priority_weak[:6]:
                    par_disp = _clean_prose((people_by_id.get(w["parent_id"]) or {}).get("display_name", w["parent_name"]))
                    ch_disp = _clean_prose((people_by_id.get(w["child_id"]) or {}).get("display_name", w["child_name"]))
                    pair_txt = f"{par_disp} — {ch_disp}"
                    n_imp = int(w["blast_radius"])
                    if is_uk:
                        imp_unit = "особа" if (n_imp % 10 == 1 and n_imp % 100 != 11) else ("особи" if (2 <= n_imp % 10 <= 4 and not (12 <= n_imp % 100 <= 14)) else "осіб")
                    else:
                        imp_unit = "ancestor" if n_imp == 1 else "ancestors"
                    impact = f"{n_imp} {imp_unit}"
                    hint = _clean_prose(w.get("revisit_if") or ("Потрібен первинний запис у метричній книзі або РАЦС." if is_uk else "Locate primary civil or parish register entry."))
                    gap_rows.append([pair_txt, impact, hint])
                story.append(
                    minimal_table(
                        S,
                        ["Родинна ланка", "Вплив", "Що перевірити"] if is_uk else ["Lineage Step", "Impact", "Verification Target"],
                        gap_rows,
                        [56, 24, 74],
                    )
                )
                story.append(Spacer(1, 3.5 * mm))

            hist_bricks = [b for b in brick_items if b.get("living_status") != "living" and b.get("known_parents", 0) == 0] or [
                b for b in brick_items if b.get("living_status") != "living"
            ]
            if hist_bricks and plates_added == 0:
                story.append(Paragraph("Лінії для подальшого пошуку батьків" if is_uk else "Earliest Known Ancestors Missing Parents", S["h2"]))
                bw_rows = []
                for b in hist_bricks[:4]:
                    p_disp = _clean_prose((people_by_id.get(b["person_id"]) or {}).get("display_name", b["display_name"]))
                    by_s = str(b.get("birth_year") or "—")
                    bp_s = _clean_prose(b.get("birth_place") or "—")
                    bw_rows.append([p_disp, by_s, bp_s])
                story.append(
                    minimal_table(
                        S,
                        ["Предок", "Рік нар.", "Місце"] if is_uk else ["Ancestor", "Birth", "Location"],
                        bw_rows,
                        [64, 24, 66],
                    )
                )
                story.append(Spacer(1, 3.5 * mm))

            if sources_clean:
                story.append(Paragraph("Перелік джерел" if is_uk else "Recorded Sources", S["h2"]))
                src_rows = []
                for s in sources_clean[:10]:
                    src_rows.append([
                        _clean_prose(s.get("title", "")),
                        _clean_prose(s.get("provenance", "")),
                        _clean_prose(s.get("locator", "")),
                    ])
                story.append(
                    minimal_table(
                        S,
                        ["Назва джерела", "Архів / Походження", "Посилання"] if is_uk else ["Source", "Provenance", "Locator"],
                        src_rows,
                        [62, 48, 44],
                    )
                )
                story.append(Spacer(1, 4 * mm))

            story.append(
                quiet_note(
                    S,
                    "Методика продовження дослідження" if is_uk else "Continuing Research",
                    (
                        "Кожну непідтверджену версію варто перевіряти за первинними метричними книгами, "
                        "сповідними розписами або записами цивільного стану. Щойно архівний запис буде зафіксовано "
                        "у реєстрі, зв’язок автоматично перейде до документально підтвердженого статусу у наступній збірці."
                    ) if is_uk else (
                        "Verify each working hypothesis against primary civil registers, parish metric books, "
                        "or archival census lists before promoting it to documented status. Once logged in the local "
                        "registry, rebuilding this monograph automatically reflects every newly verified generation."
                    ),
                    hypothesis=True,
                )
            )

        target_pdf = Path(out_pdf).resolve() if out_pdf else (
            (Path(input_path).resolve().parent / f"{Path(input_path).stem}_chronicle.pdf")
            if Path(input_path).is_file()
            else (Path(input_path).resolve() / "exports" / f"{Path(input_path).name}_quick_chronicle.pdf")
        )
        target_pdf.parent.mkdir(parents=True, exist_ok=True)

        doc = SimpleDocTemplate(
            str(target_pdf),
            pagesize=A4,
            leftMargin=MARGIN_X,
            rightMargin=MARGIN_X,
            topMargin=MARGIN_TOP,
            bottomMargin=MARGIN_BOTTOM,
            title=book_title,
        )
        on_page = make_page_decorator(book_title)
        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)

        aud = audit_pdf(target_pdf, min_fill=0.65, skip_pages={1}, skip_last=True)
        return {
            "pdf": str(target_pdf),
            "title": book_title,
            "lang": lang,
            "hide_living": hide_living,
            "pages": aud["pages"],
            "flagged_count": aud["flagged_count"],
            "audit": aud,
        }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input_path", help="Path to a .ged file or a rodovid-studio case directory")
    p.add_argument("--out", default=None, help="Output PDF path")
    p.add_argument("--lang", choices=("en", "uk"), default="en", help="Book language (default: en)")
    p.add_argument("--title", default=None, help="Custom book title")
    p.add_argument("--hide-living", action="store_true", help="Mask living relatives for open public sharing (default: show full family names & dates)")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    res = build_quick_book(
        Path(args.input_path),
        out_pdf=Path(args.out) if args.out else None,
        lang=args.lang,
        title=args.title,
        hide_living=args.hide_living,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"BUILT QUICK BOOK: {res['pdf']} ({res['pages']} pages, audit flagged={res['flagged_count']})")
    return 0 if res["flagged_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
