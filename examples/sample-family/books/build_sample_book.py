"""Build the 100% fictional Alder-Kowalski reference monograph PDF for rodovid-studio."""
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
    gallery_plate,
    load_approved_history_blocks,
    make_lifespan_chart,
    make_migration_map,
    make_page_decorator,
    make_rail_tree,
    make_styles,
    medals_showcase,
    minimal_table,
    quiet_note,
    render_history_prologue,
    set_case_dir,
)

parser = argparse.ArgumentParser(description="Build the fictional Alder-Kowalski demo PDF monograph")
parser.add_argument("--with-history", action="store_true", help="Include approved 1-page historical prologue")
ARGS = parser.parse_args()

set_case_dir(CASE_DIR)
HIST_BLOCKS = load_approved_history_blocks("sample_chronicle") if ARGS.with_history else {}
S = make_styles("#3E5566")
OUT_PDF = CASE_DIR / "exports" / (
    "Alder_Kowalski_Chronicle_and_Era_rev1.pdf" if ARGS.with_history else "Alder_Kowalski_Chronicle_rev1.pdf"
)
OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
CROP_DIR = Path(tempfile.gettempdir()) / "rodovid_crops_sample_family"

story = [
    Spacer(1, 16 * mm),
    Paragraph("FICTIONAL REFERENCE MONOGRAPH · RODOVID-STUDIO", S["cover_kicker"]),
    Spacer(1, 12 * mm),
    HRFlowable(width="16%", thickness=1.2, color=ACCENT, hAlign="LEFT", spaceAfter=12),
    Paragraph("The Alder–Kowalski Family", S["cover_title"]),
    Paragraph("Nowa Dolina, Krakow, Chicago & Toronto · 1848–2026", S["cover_sub"]),
    Spacer(1, 10 * mm),
    Paragraph(
        "This 100% synthetic four-generation chronicle demonstrates the editorial typography, vector diagrams, "
        "Glacial Ice Band archival highlights, and full-bleed historical prologues built into rodovid-studio. "
        "Every name, register entry, and coordinate in this sample is fictional.",
        S["body"],
    ),
    Spacer(1, 10 * mm),
    minimal_table(
        S,
        ["Section", "Contents"],
        [
            ["Generations & Geography", "Collision-free rail pedigree tree, honest lifespan timeline, and transatlantic migration map"],
            ["Historical Prologue", "Full-bleed 210 mm railway corridor banner with map pins, Myth & Fact, and Meanwhile cards"],
            ["Chapter One", "Primary birth register plate with Glacial Ice Band highlight, verbatim excerpt, and honors gallery"],
        ],
        [46, 108],
        keep_together=True,
    ),
]

# Page 2: Vector diagrams
story.append(PageBreak())
story.append(Paragraph("FAMILY OVERVIEW", S["chap_num"]))
story.append(Paragraph("Generations and Geography", S["h1"]))
story.append(
    make_rail_tree(
        [
            {"section": "Kowalski–Alder Line · Documented generations & working hypothesis"},
            {"gen": "I", "indent": 0, "name": "Nora Alder", "sub": "Toronto, Canada · Fictional demo owner", "years": "born 1991", "status": "ok"},
            {"gen": "II", "indent": 1, "name": "Daniel Alder", "sub": "Chicago, USA · Civil engineer", "years": "born 1962", "status": "ok"},
            {"gen": "III", "indent": 2, "name": "Irena Kowalska-Alder", "sub": "Krakow to Chicago (1957)", "years": "1931–2016", "status": "ok"},
            {"gen": "IV", "indent": 3, "name": "Helena Kowalska", "sub": "Nowa Dolina · Civil register Folio 42", "years": "1904–1983", "status": "ok"},
            {"gen": "V", "indent": 4, "name": "Marek Kowalski & Zofia", "sub": "Master railway watchmaker · Zofia alive after 1936", "years": "1876–1941", "status": "ok"},
            {"gen": "VI?", "indent": 5, "name": "Stanislaw Kowalski", "sub": "Stary Most 1880 cadastre · Awaiting parish link", "years": "c. 1848", "status": "hyp"},
        ],
        title="Generational rail pedigree",
        legend_ok="Documented",
        legend_hyp="Working hypothesis",
    )
)
story.append(Spacer(1, 3 * mm))
story.append(
    make_lifespan_chart(
        [
            {"name": "Stanislaw Kowalski", "start": 1848, "end": 1880, "label": "c. 1848 — after 1880", "status": "hyp", "open_end": True},
            {"name": "Marek Kowalski", "start": 1876, "end": 1941, "status": "ok"},
            {"name": "Zofia Kowalska", "start": 1880, "end": 1936, "label": "1880 — after 1936", "status": "ok", "open_end": True},
            {"name": "Helena Kowalska", "start": 1904, "end": 1983, "status": "ok"},
            {"name": "Irena Kowalska-Alder", "start": 1931, "end": 2016, "status": "ok"},
        ],
        eras=[1850, 1890, 1914, 1945, 1991, 2026],
        title="Documented lifespans and open-ended mentions",
        min_yr=1840,
        max_yr=2026,
    )
)
story.append(Spacer(1, 3 * mm))
story.append(
    make_migration_map(
        pins=[
            {"id": "krakow", "label": "Krakow", "years": "1876–1957", "lon": 19.94, "lat": 50.06, "dx": -8, "dy": 17},
            {"id": "chicago", "label": "Chicago", "years": "1957–1991", "lon": -87.63, "lat": 41.88, "dx": -4, "dy": -14},
            {"id": "toronto", "label": "Toronto", "years": "from 1991", "lon": -79.38, "lat": 43.65, "dx": 18, "dy": 17, "dest": True},
        ],
        routes=[
            {"from_id": "krakow", "to_id": "chicago", "curve_dy": 20},
            {"from_id": "chicago", "to_id": "toronto", "curve_dy": 10},
        ],
        title="Transatlantic family trajectory",
        subtitle="Auto-fitted global graticule projection (no external map tiles required)",
        map_caption="Synthetic demo",
        height=158.0,
    )
)

# Optional Page 3: Approved 1-page full-bleed historical prologue
if "chapter_1" in HIST_BLOCKS:
    story.append(PageBreak())
    story.extend(render_history_prologue(S, HIST_BLOCKS["chapter_1"], CROP_DIR))

# Final Page: Chapter One with Glacial Ice Band primary archival plate, honors, and hypothesis note
story.append(PageBreak())
story.append(Paragraph("CHAPTER ONE", S["chap_num"]))
story.append(Paragraph("The Watchmaker's Household in Nowa Dolina", S["h1"]))
story.append(Paragraph("Great-grandparents and earlier roots · 1876–1957", S["lead"]))
story.append(
    Paragraph(
        "The earliest primary civil entry preserved in this sample chronicle records the birth of "
        "<b>Helena Kowalska</b> on 3 March 1904 in the fictional rail town of Nowa Dolina. Her father, "
        "<b>Marek Kowalski</b>, is entered as a watchmaker, and her mother as <b>Zofia</b>, whose last "
        "confirmed appearance in the 1936 municipal directory is reported honestly as 'after 1936' rather "
        "than speculating on an undocumented death year.",
        S["body"],
    )
)
story.append(
    gallery_plate(
        S,
        CROP_DIR,
        title="Primary birth register · Entry 15 (1904)",
        caption_html="Synthetic civil birth folio demonstrating a quiet Glacial Ice Band row highlight without heavy boxes or inline archive codes.",
        archive_ref="Municipal Archive Demo, Folio 42, Entry 15",
        rel_path="scans/sample_birth_register_1904.png",
        crop_box=(0.02, 0.03, 0.98, 0.88),
        max_h_mm=60,
        tag="birth_1904",
        highlight_boxes=(0.04, 0.33, 0.96, 0.47),
        transcription="<i>Entry 15, 03 Mar 1904: Helena Kowalska, daughter of Marek Kowalski (watchmaker) and Zofia, Nowa Dolina.</i>",
    )
)
story.append(
    medals_showcase(
        S,
        CROP_DIR,
        "Civic Distinctions",
        "Confirmed honors preserved in guild yearbooks",
        [
            {
                "name": "Municipal Civic Merit",
                "recipients": "Marek Kowalski (1928)",
                "img": "history_assets/civic_merit_emblem.png",
                "tag": "civic_1928",
            }
        ],
        cols_per_row=1,
    )
)
story.append(
    quiet_note(
        S,
        "Working Hypothesis · Earlier Generation",
        "An 1880 tax cadastre in neighboring Stary Most lists clocksmith Stanislaw Kowalski with one young son. "
        "Until the 1875–1878 parish baptism register is inspected, this earlier link remains clearly separated as a candidate hypothesis.",
        hypothesis=True,
    )
)

doc = SimpleDocTemplate(
    str(OUT_PDF),
    pagesize=A4,
    leftMargin=MARGIN_X,
    rightMargin=MARGIN_X,
    topMargin=MARGIN_TOP,
    bottomMargin=MARGIN_BOTTOM,
    title="The Alder–Kowalski Family",
)
on_page = make_page_decorator("The Alder–Kowalski Family")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print(f"BUILT SAMPLE PDF: {OUT_PDF}")
