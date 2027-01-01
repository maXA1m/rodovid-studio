"""Szablon budowania książki PDF oparty na wspólnym minimalistycznym silniku book_builder.

Zobacz skills/book_builder/SKILL.md, aby poznać wszystkie komponenty:
- minimal_table, quiet_note
- make_rail_tree, make_lifespan_chart, make_migration_map, make_convergence_graph
- gallery_plate, gallery_plate_side, gallery_plate_pair, medals_showcase
- load_approved_history_blocks, render_history_prologue
"""
import argparse
import sys
import tempfile
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = CASE_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer

from skills.book_builder import (
    ACCENT,
    MARGIN_BOTTOM,
    MARGIN_TOP,
    MARGIN_X,
    gallery_plate,  # noqa: F401
    gallery_plate_pair,  # noqa: F401
    gallery_plate_side,  # noqa: F401
    load_approved_history_blocks,
    make_convergence_graph,  # noqa: F401
    make_lifespan_chart,
    make_migration_map,
    make_page_decorator,
    make_rail_tree,
    make_styles,
    medals_showcase,  # noqa: F401
    minimal_table,
    quiet_note,
    render_history_prologue,
    set_case_dir,
)

parser = argparse.ArgumentParser(description="Zbuduj rodzinną monografię PDF")
parser.add_argument("--with-history", action="store_true", help="Dołącz zatwierdzone prologi historyczne")
ARGS = parser.parse_args()

set_case_dir(CASE_DIR)
HIST_BLOCKS = load_approved_history_blocks("main_book") if ARGS.with_history else {}
S = make_styles("#3E5566")
OUT_PDF = CASE_DIR / "exports" / (
    "Kronika_Rodzinna_rev1.pdf" if not ARGS.with_history else "Kronika_Rodzinna_i_Epoka_rev1.pdf"
)
OUT_PDF.parent.mkdir(parents=True, exist_ok=True)

story = [
    Spacer(1, 14 * mm),
    Paragraph("KRONIKA RODZINNA I EPOKA" if ARGS.with_history else "KRONIKA RODZINNA", S["cover_kicker"]),
    Spacer(1, 14 * mm),
    HRFlowable(width="14%", thickness=1.2, color=ACCENT, hAlign="LEFT", spaceAfter=12),
    Paragraph("Nazwisko Rodziny", S["cover_title"]),
    Paragraph("Regiony i lata badań", S["cover_sub"]),
    Spacer(1, 10 * mm),
    Paragraph(
        "Zastąp ten akapit wstępny przejrzystym, ciepłym podsumowaniem udokumentowanych pokoleń, "
        "źródeł pierwotnych oraz wyraźnie oddzielonych hipotez roboczych.",
        S["body"],
    ),
    Spacer(1, 10 * mm),
    minimal_table(
        S,
        ["Rozdział", "Zakres"],
        [
            ["Schematy", "Drzewo pokoleń, oś czasu życia oraz geografia migracji rodziny"],
            ["Rozdział I", "Najbliższe udokumentowane pokolenia (zastąp gałęziami swojej rodziny)"],
        ],
        [38, 116],
        keep_together=True,
    ),
]

# Strona 2: Przykładowe drzewo wektorowe + oś czasu + mapa migracji
story.append(PageBreak())
story.append(Paragraph("PRZEGLĄD RODU", S["chap_num"]))
story.append(Paragraph("Pokolenia i geografia", S["h1"]))
story.append(
    make_rail_tree(
        [
            {"section": "Przykładowa linia · zastąp potwierdzonymi przodkami"},
            {"gen": "I", "indent": 0, "name": "Osoba główna", "sub": "Właściciel badania", "years": "", "status": "ok"},
            {"gen": "II", "indent": 1, "name": "Imię Rodzica", "sub": "Udokumentowane pokolenie", "years": "ur. 1955", "status": "ok"},
            {"gen": "III", "indent": 2, "name": "Imię Dziadka", "sub": "Wieś A, Region", "years": "1925–1998", "status": "ok"},
            {"gen": "IV?", "indent": 3, "name": "Kandydat na pradziadka", "sub": "Oczekuje na metrykę parafialną", "years": "ok. 1895", "status": "hyp"},
        ],
        title="Startowy schemat pokoleń",
        legend_ok="Udokumentowane",
        legend_hyp="Hipoteza robocza",
    )
)
story.append(Spacer(1, 4 * mm))
story.append(
    make_lifespan_chart(
        [
            {"name": "Imię Dziadka", "start": 1925, "end": 1998, "status": "ok"},
            {"name": "Kandydat na przodka", "start": 1895, "end": 1945, "label": "ok. 1895 — po 1945", "status": "hyp", "open_end": True},
        ],
        eras=[1890, 1914, 1945, 1991, 2026],
        title="Startowa oś czasu życia",
        min_yr=1885,
        max_yr=2026,
    )
)
story.append(Spacer(1, 4 * mm))
story.append(
    make_migration_map(
        pins=[
            {"id": "origin", "label": "Miejscowość pochodzenia", "years": "ok. 1895–1930", "lon": 19.94, "lat": 50.06, "dx": 0, "dy": 10},
            {"id": "dest", "label": "Miasto docelowe", "years": "od 1930", "lon": 21.01, "lat": 52.23, "dx": 0, "dy": 10, "dest": True},
        ],
        routes=[{"from_id": "origin", "to_id": "dest", "curve_dy": 18}],
        title="Startowa mapa migracji",
        subtitle="Automatycznie dopasowuje skalę dla dowolnego regionu lub diaspory.",
        map_caption="Zastąp zweryfikowanymi współrzędnymi",
        height=175.0,
    )
)
story.append(Spacer(1, 3 * mm))
story.append(
    quiet_note(
        S,
        "Jak rozbudować ten szablon",
        "Dodawaj rozdziały przez PageBreak(), osadzaj pierwotne skany przez gallery_plate() lub gallery_plate_side(), "
        "a po każdym budowaniu uruchamiaj rodovid audit-pdf, aby sprawdzić wypełnienie stron i jakość wydania.",
        hypothesis=False,
    )
)

with tempfile.TemporaryDirectory(prefix=f"rodovid_crops_{CASE_DIR.name}_") as _tmp_crops:
    CROP_DIR = Path(_tmp_crops)
    for _, blk in HIST_BLOCKS.items():
        story.append(PageBreak())
        story.extend(render_history_prologue(S, blk, CROP_DIR))

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title="Kronika Rodzinna",
    )
    on_page = make_page_decorator("Kronika Rodzinna")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print(f"BUILT: {OUT_PDF}")
