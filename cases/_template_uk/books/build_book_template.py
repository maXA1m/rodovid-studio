"""Стартовий скрипт PDF-книги на модулі skills.book_builder.

Див. skills/book_builder/SKILL.md для всіх підтримуваних компонентів:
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

parser = argparse.ArgumentParser(description="Збірка сімейної PDF-монографії")
parser.add_argument("--with-history", action="store_true", help="Додати погоджені історичні прологи")
ARGS = parser.parse_args()

set_case_dir(CASE_DIR)
HIST_BLOCKS = load_approved_history_blocks("main_book") if ARGS.with_history else {}
S = make_styles("#3E5566")
OUT_PDF = CASE_DIR / "exports" / (
    "Родинна_хроніка_rev1.pdf" if not ARGS.with_history else "Родинна_хроніка_та_епоха_rev1.pdf"
)
OUT_PDF.parent.mkdir(parents=True, exist_ok=True)

story = [
    Spacer(1, 14 * mm),
    Paragraph("СІМЕЙНА ХРОНІКА ТА ЕПОХА" if ARGS.with_history else "СІМЕЙНА ХРОНІКА", S["cover_kicker"]),
    Spacer(1, 14 * mm),
    HRFlowable(width="14%", thickness=1.2, color=ACCENT, hAlign="LEFT", spaceAfter=12),
    Paragraph("Назва родини", S["cover_title"]),
    Paragraph("Регіони та роки дослідження", S["cover_sub"]),
    Spacer(1, 10 * mm),
    Paragraph(
        "Замініть цей вступний абзац теплим і чітким оглядом документально підтверджених поколінь, "
        "першоджерел та окремо винесених робочих версій.",
        S["body"],
    ),
    Spacer(1, 10 * mm),
    minimal_table(
        S,
        ["Розділ", "Зміст"],
        [
            ["Схеми роду", "Поколінне дерево, шкала життя предків і географія родинних доріг"],
            ["Розділ перший", "Найближчі документально підтверджені покоління (замініть під вашу родину)"],
        ],
        [38, 116],
        keep_together=True,
    ),
]

# Сторінка 2: приклад векторного дерева, шкали життя та карти міграцій
story.append(PageBreak())
story.append(Paragraph("СХЕМА РОДУ", S["chap_num"]))
story.append(Paragraph("Покоління та географія", S["h1"]))
story.append(
    make_rail_tree(
        [
            {"section": "Приклад гілки · замініть на перевірених предків"},
            {"gen": "I", "indent": 0, "name": "Центральна особа", "sub": "Власник дослідження", "years": "", "status": "ok"},
            {"gen": "II", "indent": 1, "name": "Ім’я батька чи матері", "sub": "Підтверджене покоління", "years": "нар. 1955", "status": "ok"},
            {"gen": "III", "indent": 2, "name": "Ім’я дідуся чи бабусі", "sub": "Село А, Регіон", "years": "1925–1998", "status": "ok"},
            {"gen": "IV?", "indent": 3, "name": "Кандидат у прадіди", "sub": "Потребує підтвердження метрикою", "years": "бл. 1895", "status": "hyp"},
        ],
        title="Стартове родовідне дерево",
        legend_ok="Документально доведено",
        legend_hyp="Робоча версія",
    )
)
story.append(Spacer(1, 4 * mm))
story.append(
    make_lifespan_chart(
        [
            {"name": "Дідусь / бабуся", "start": 1925, "end": 1998, "status": "ok"},
            {"name": "Кандидат у прадіди", "start": 1895, "end": 1945, "label": "бл. 1895 — після 1945", "status": "hyp", "open_end": True},
        ],
        eras=[1890, 1914, 1945, 1991, 2026],
        title="Стартова шкала поколінь",
        min_yr=1885,
        max_yr=2026,
    )
)
story.append(Spacer(1, 4 * mm))
story.append(
    make_migration_map(
        pins=[
            {"id": "origin", "label": "Село походження", "years": "бл. 1895–1930", "lon": 24.71, "lat": 48.92, "dx": 0, "dy": 10},
            {"id": "dest", "label": "Місто переїзду", "years": "з 1930", "lon": 30.52, "lat": 50.45, "dx": 0, "dy": 10, "dest": True},
        ],
        routes=[{"from_id": "origin", "to_id": "dest", "curve_dy": 18}],
        title="Стартова карта міграцій",
        subtitle="Автоматично підбирає контур України або глобальну координатну сітку за координатами.",
        map_caption="Замініть на перевірені координати",
        height=175.0,
    )
)
story.append(Spacer(1, 3 * mm))
story.append(
    quiet_note(
        S,
        "Як розвивати цей шаблон",
        "Додавайте розділи через PageBreak(), вставляйте архівні скани через gallery_plate() або gallery_plate_side() "
        "і після кожної збірки запускайте rodovid audit-pdf для перевірки заповнення сторінок.",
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
        title="Родинна хроніка",
    )
    on_page = make_page_decorator("Родинна хроніка")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print(f"BUILT: {OUT_PDF}")
