"""
Shared typography, Palette 4 color tokens, page geometry, and font registration
for the rodovid-studio minimalist editorial PDF monograph engine.
"""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FONTS_DIR = REPO_ROOT / "engine" / "fonts"
_CASE_DIR = REPO_ROOT


def set_case_dir(case_dir: Path) -> None:
    """Point the book builder at an isolated case directory (e.g. cases/<slug>)."""
    global _CASE_DIR
    _CASE_DIR = Path(case_dir).resolve()


def get_case_dir() -> Path:
    """Return the currently active case directory."""
    return _CASE_DIR


def _register_fonts() -> None:
    if "PlexR" in pdfmetrics.getRegisteredFontNames():
        return
    pdfmetrics.registerFont(TTFont("PlexL", str(FONTS_DIR / "IBMPlexSans-Light.ttf")))
    pdfmetrics.registerFont(TTFont("PlexR", str(FONTS_DIR / "IBMPlexSans-Regular.ttf")))
    pdfmetrics.registerFont(TTFont("PlexM", str(FONTS_DIR / "IBMPlexSans-Medium.ttf")))
    pdfmetrics.registerFont(TTFont("PlexS", str(FONTS_DIR / "IBMPlexSans-SemiBold.ttf")))
    pdfmetrics.registerFont(TTFont("PlexI", str(FONTS_DIR / "IBMPlexSans-RegularItalic.ttf")))
    pdfmetrics.registerFontFamily(
        "PlexR",
        normal="PlexR",
        bold="PlexM",
        italic="PlexI",
        boldItalic="PlexS",
    )


_register_fonts()

# Palette 4 — Arctic Slate & Glacial Ice Blue (strictly zero green)
INK = colors.HexColor("#1D1D1F")
BODY_INK = colors.HexColor("#2F3236")
MUTED = colors.HexColor("#767B82")
LIGHT_GRAY = colors.HexColor("#9A9FA6")
ACCENT = colors.HexColor("#3E5566")       # Arctic Slate
HAIRLINE = colors.HexColor("#E3E7EB")     # Cool Whisper Hairline
RULE_STRONG = colors.HexColor("#CDD4DB")  # Soft Slate Connector
SURFACE_MAP = colors.HexColor("#F7F9FB")  # Whisper Pale Map Surface
HYP_ACCENT = colors.HexColor("#6B95B5")   # Glacial Ice Blue
HYP_BG = colors.HexColor("#F2F7FB")       # Soft Ice Blue Tint
HYP_BAR = colors.HexColor("#DCEAF5")      # Soft Ice Blue Timeline Bar

MARGIN_X = 28 * mm
MARGIN_TOP = 21.5 * mm
MARGIN_BOTTOM = 20.5 * mm
CONTENT_W = A4[0] - 2 * MARGIN_X  # 154mm = 436.53pt (ideal ~65-72 char book measure)


def make_styles(accent_hex: str = "#3E5566") -> dict:
    """Create the unified IBM Plex Sans paragraph style dictionary."""
    accent = colors.HexColor(accent_hex)
    return {
        "accent": accent,
        "cover_kicker": ParagraphStyle(
            "cover_kicker", fontName="PlexM", fontSize=8.0, leading=12,
            textColor=MUTED, spaceAfter=6
        ),
        "cover_title": ParagraphStyle(
            "cover_title", fontName="PlexL", fontSize=30, leading=37,
            textColor=INK, spaceAfter=10
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub", fontName="PlexL", fontSize=11.5, leading=17.5,
            textColor=MUTED, spaceAfter=14
        ),
        "cover_meta": ParagraphStyle(
            "cover_meta", fontName="PlexR", fontSize=8.5, leading=13,
            textColor=LIGHT_GRAY, spaceAfter=4
        ),
        "chap_num": ParagraphStyle(
            "chap_num", fontName="PlexM", fontSize=7.8, leading=11,
            textColor=accent, spaceBefore=2, spaceAfter=5, keepWithNext=True
        ),
        "chap_num_hyp": ParagraphStyle(
            "chap_num_hyp", fontName="PlexM", fontSize=7.8, leading=11,
            textColor=HYP_ACCENT, spaceBefore=2, spaceAfter=5, keepWithNext=True
        ),
        "h1": ParagraphStyle(
            "h1", fontName="PlexL", fontSize=21, leading=27,
            textColor=INK, spaceBefore=0, spaceAfter=8, keepWithNext=True
        ),
        "lead": ParagraphStyle(
            "lead", fontName="PlexL", fontSize=10.6, leading=16.0,
            textColor=MUTED, spaceBefore=0, spaceAfter=14
        ),
        "h2": ParagraphStyle(
            "h2", fontName="PlexM", fontSize=11.4, leading=16,
            textColor=accent, spaceBefore=13, spaceAfter=2, keepWithNext=True
        ),
        "h2_hyp": ParagraphStyle(
            "h2_hyp", fontName="PlexM", fontSize=11.4, leading=16,
            textColor=HYP_ACCENT, spaceBefore=13, spaceAfter=2, keepWithNext=True
        ),
        "submeta": ParagraphStyle(
            "submeta", fontName="PlexI", fontSize=8.8, leading=12.5,
            textColor=MUTED, spaceBefore=0, spaceAfter=7, keepWithNext=True
        ),
        "body": ParagraphStyle(
            "body", fontName="PlexR", fontSize=9.9, leading=16.0,
            textColor=BODY_INK, alignment=TA_LEFT, spaceAfter=7.5
        ),
        "bullet": ParagraphStyle(
            "bullet", fontName="PlexR", fontSize=9.7, leading=15.4,
            textColor=BODY_INK, leftIndent=12, firstLineIndent=-8, spaceAfter=5.5
        ),
        "quote": ParagraphStyle(
            "quote", fontName="PlexI", fontSize=9.8, leading=15.4,
            textColor=INK, leftIndent=14, rightIndent=10, spaceBefore=3, spaceAfter=3
        ),
        "quote_attr": ParagraphStyle(
            "quote_attr", fontName="PlexR", fontSize=8.0, leading=12,
            textColor=MUTED, leftIndent=14, spaceAfter=10
        ),
        "muted": ParagraphStyle(
            "muted", fontName="PlexR", fontSize=8.5, leading=13.2,
            textColor=MUTED, spaceAfter=6
        ),
        "tbl_hdr": ParagraphStyle(
            "tbl_hdr", fontName="PlexM", fontSize=7.6, leading=11,
            textColor=MUTED
        ),
        "tbl_cell": ParagraphStyle(
            "tbl_cell", fontName="PlexR", fontSize=8.8, leading=13.4,
            textColor=BODY_INK
        ),
        "tbl_cell_m": ParagraphStyle(
            "tbl_cell_m", fontName="PlexM", fontSize=8.8, leading=13.4,
            textColor=INK
        ),
        "plate_title": ParagraphStyle(
            "plate_title", fontName="PlexM", fontSize=10.2, leading=14.2,
            textColor=INK, spaceBefore=4, spaceAfter=3, keepWithNext=True
        ),
        "plate_caption": ParagraphStyle(
            "plate_caption", fontName="PlexR", fontSize=8.9, leading=13.8,
            textColor=BODY_INK, spaceBefore=7, spaceAfter=2.5
        ),
        "plate_ref": ParagraphStyle(
            "plate_ref", fontName="PlexI", fontSize=7.8, leading=11.5,
            textColor=LIGHT_GRAY, spaceBefore=0, spaceAfter=6
        ),
        "plate_trans": ParagraphStyle(
            "plate_trans", fontName="PlexR", fontSize=8.0, leading=11.8,
            textColor=BODY_INK, spaceBefore=0, spaceAfter=0
        ),
        "src_item": ParagraphStyle(
            "src_item", fontName="PlexR", fontSize=8.4, leading=12.8,
            textColor=MUTED, leftIndent=10, firstLineIndent=-10, spaceAfter=3.5
        ),
    }


def make_page_decorator(running_title: str):
    """Whisper-quiet book folio: no top/bottom rules, just running title and page number."""
    def on_page(canvas, doc):
        if doc.page == 1:
            return
        canvas.saveState()
        canvas.setFont("PlexR", 7.6)
        canvas.setFillColor(LIGHT_GRAY)
        canvas.drawString(MARGIN_X, A4[1] - 14.5 * mm, running_title)
        canvas.drawRightString(A4[0] - MARGIN_X, 12.5 * mm, str(doc.page))
        canvas.restoreState()
    return on_page
