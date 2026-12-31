"""Starter PDF book builder using the shared minimalist editorial book_builder skill.

See skills/book_builder/SKILL.md for all supported components:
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

parser = argparse.ArgumentParser(description="Build the family monograph PDF")
parser.add_argument("--with-history", action="store_true", help="Include user-approved historical prologues")
ARGS = parser.parse_args()

set_case_dir(CASE_DIR)
HIST_BLOCKS = load_approved_history_blocks("main_book") if ARGS.with_history else {}
S = make_styles("#3E5566")
OUT_PDF = CASE_DIR / "exports" / (
    "Family_Chronicle_rev1.pdf" if not ARGS.with_history else "Family_Chronicle_and_Era_rev1.pdf"
)
OUT_PDF.parent.mkdir(parents=True, exist_ok=True)

story = [
    Spacer(1, 14 * mm),
    Paragraph("FAMILY CHRONICLE & ERA" if ARGS.with_history else "FAMILY CHRONICLE", S["cover_kicker"]),
    Spacer(1, 14 * mm),
    HRFlowable(width="14%", thickness=1.2, color=ACCENT, hAlign="LEFT", spaceAfter=12),
    Paragraph("Family Name", S["cover_title"]),
    Paragraph("Regions and years of research", S["cover_sub"]),
    Spacer(1, 10 * mm),
    Paragraph(
        "Replace this placeholder introduction with a clear, warm summary of the documented generations, "
        "primary sources, and clearly separated working hypotheses.",
        S["body"],
    ),
    Spacer(1, 10 * mm),
    minimal_table(
        S,
        ["Chapter", "Overview"],
        [
            ["Diagrams", "Generational tree, lifespan timeline, and family migration geography"],
            ["Chapter One", "Closest documented generations (replace with your family branches)"],
        ],
        [38, 116],
        keep_together=True,
    ),
]

# Page 2: Example vector tree + lifespan + global auto-projected migration map
story.append(PageBreak())
story.append(Paragraph("FAMILY OVERVIEW", S["chap_num"]))
story.append(Paragraph("Generations and Geography", S["h1"]))
story.append(
    make_rail_tree(
        [
            {"section": "Example branch · replace with verified ancestors"},
            {"gen": "I", "indent": 0, "name": "Focal Person", "sub": "Case owner", "years": "", "status": "ok"},
            {"gen": "II", "indent": 1, "name": "Parent Name", "sub": "Documented generation", "years": "born 1955", "status": "ok"},
            {"gen": "III", "indent": 2, "name": "Grandparent Name", "sub": "Village A, Region", "years": "1925–1998", "status": "ok"},
            {"gen": "IV?", "indent": 3, "name": "Candidate Great-Grandparent", "sub": "Awaiting parish confirmation", "years": "c. 1895", "status": "hyp"},
        ],
        title="Starter generational rail diagram",
        legend_ok="Documented",
        legend_hyp="Working hypothesis",
    )
)
story.append(Spacer(1, 4 * mm))
story.append(
    make_lifespan_chart(
        [
            {"name": "Grandparent Name", "start": 1925, "end": 1998, "status": "ok"},
            {"name": "Candidate Ancestor", "start": 1895, "end": 1945, "label": "c. 1895 — after 1945", "status": "hyp", "open_end": True},
        ],
        eras=[1890, 1914, 1945, 1991, 2026],
        title="Starter lifespan timeline",
        min_yr=1885,
        max_yr=2026,
    )
)
story.append(Spacer(1, 4 * mm))
story.append(
    make_migration_map(
        pins=[
            {"id": "origin", "label": "Origin Town", "years": "c. 1895–1930", "lon": 19.94, "lat": 50.06, "dx": 0, "dy": 10},
            {"id": "dest", "label": "Destination City", "years": "from 1930", "lon": 13.40, "lat": 52.52, "dx": 0, "dy": 10, "dest": True},
        ],
        routes=[{"from_id": "origin", "to_id": "dest", "curve_dy": 18}],
        title="Starter migration map",
        subtitle="Automatically fits Ukraine or a global graticule for any country/diaspora.",
        map_caption="Replace with verified coordinates",
        height=175.0,
    )
)
story.append(Spacer(1, 3 * mm))
story.append(
    quiet_note(
        S,
        "How to expand this template",
        "Add chapters with PageBreak(), embed primary scans with gallery_plate() or gallery_plate_side(), "
        "and run rodovid audit-pdf after every build to verify page fill and editorial quality.",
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
        title="Family Chronicle",
    )
    on_page = make_page_decorator("Family Chronicle")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print(f"BUILT: {OUT_PDF}")
