#!/usr/bin/env python3
"""
rodovid-studio — Cross-platform private DNA Markdown-to-PDF brief builder.

Uses the studio's bundled `IBM Plex Sans` fonts and Palette 4 (Arctic Slate &
Glacial Ice Blue) so private DNA briefs work identically on Windows, macOS, and Linux.
"""
import argparse
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from skills.book_builder.styles import ACCENT, BODY_INK, HAIRLINE, INK, LIGHT_GRAY, MUTED


def _md_inline(text: str) -> str:
    s = escape(text)
    codes: list[str] = []

    def _stash_code(m: re.Match) -> str:
        idx = len(codes)
        codes.append(f"<font color='#3E5566'>{m.group(1)}</font>")
        return f"\x00CODE{idx}\x00"

    s = re.sub(r"`([^`]+)`", _stash_code, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    for idx, html_code in enumerate(codes):
        s = s.replace(f"\x00CODE{idx}\x00", html_code)
    return s


def render_markdown_pdf(md_path: Path, out_pdf: Path | None = None, title: str = "Private DNA Research Brief") -> Path:
    src = Path(md_path).resolve()
    dst = Path(out_pdf).resolve() if out_pdf else src.with_suffix(".pdf")
    dst.parent.mkdir(parents=True, exist_ok=True)

    styles = {
        "h1": ParagraphStyle("dna_h1", fontName="PlexL", fontSize=18, leading=23, textColor=INK, spaceBefore=4, spaceAfter=8),
        "h2": ParagraphStyle("dna_h2", fontName="PlexM", fontSize=12.2, leading=16.5, textColor=ACCENT, spaceBefore=12, spaceAfter=5),
        "h3": ParagraphStyle("dna_h3", fontName="PlexM", fontSize=10.4, leading=14.2, textColor=INK, spaceBefore=8, spaceAfter=3),
        "body": ParagraphStyle("dna_body", fontName="PlexR", fontSize=9.6, leading=14.2, textColor=BODY_INK, spaceAfter=4.5),
        "quote": ParagraphStyle("dna_q", fontName="PlexI", fontSize=9.1, leading=13.5, leftIndent=10, rightIndent=8, textColor=MUTED, spaceBefore=3, spaceAfter=4),
        "li1": ParagraphStyle("dna_li1", fontName="PlexR", fontSize=9.4, leading=13.8, leftIndent=14, firstLineIndent=-8, textColor=BODY_INK, spaceAfter=3),
        "li2": ParagraphStyle("dna_li2", fontName="PlexR", fontSize=9.0, leading=13.0, leftIndent=26, firstLineIndent=-8, textColor=MUTED, spaceAfter=2.5),
    }

    story = []
    for raw in src.read_text(encoding="utf-8-sig").splitlines():
        line = raw.rstrip()
        if not line.strip():
            story.append(Spacer(1, 2.5))
            continue
        if line.strip() == "---":
            story.append(HRFlowable(width="100%", thickness=0.6, color=HAIRLINE, spaceBefore=5, spaceAfter=5))
            continue
        if line.startswith("# "):
            story.append(Paragraph(_md_inline(line[2:].strip()), styles["h1"]))
        elif line.startswith("## "):
            story.append(Paragraph(_md_inline(line[3:].strip()), styles["h2"]))
        elif line.startswith("### "):
            story.append(Paragraph(_md_inline(line[4:].strip()), styles["h3"]))
        elif line.startswith("> "):
            story.append(Paragraph(_md_inline(line[2:].strip()), styles["quote"]))
        elif re.match(r"^  +[-*]\s+", line):
            txt = re.sub(r"^  +[-*]\s+", "", line)
            story.append(Paragraph("◦ " + _md_inline(txt), styles["li2"]))
        elif re.match(r"^[-*]\s+", line):
            story.append(Paragraph("• " + _md_inline(line[2:].strip()), styles["li1"]))
        elif re.match(r"^\d+\.\s+", line):
            m = re.match(r"^(\d+\.)\s+(.*)$", line)
            story.append(Paragraph(f"<b>{m.group(1)}</b> " + _md_inline(m.group(2)), styles["li1"]))
        else:
            story.append(Paragraph(_md_inline(line), styles["body"]))

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont("PlexR", 7.8)
        canvas.setFillColor(LIGHT_GRAY)
        canvas.drawString(18 * mm, 10 * mm, f"{title} · Private / Isolated")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(dst),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=title,
    )
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return dst


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render a private DNA Markdown report to PDF (IBM Plex Sans).")
    parser.add_argument("md_file", help="Path to Markdown file inside cases/<slug>/dna/")
    parser.add_argument("--out", default=None, help="Output PDF path (default: same name with .pdf)")
    parser.add_argument("--title", default="Private DNA Research Brief", help="Running footer/document title")
    args = parser.parse_args(argv)

    out = render_markdown_pdf(Path(args.md_file), Path(args.out) if args.out else None, title=args.title)
    print(f"BUILT DNA PDF: {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
