"""
Historical context prologue loader and 1-page full-bleed / side-by-side renderer.
"""
import json
from pathlib import Path
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import Flowable, Paragraph, Spacer, Table, TableStyle

from .layout import prep_cropped_image
from .styles import (
    ACCENT,
    BODY_INK,
    CONTENT_W,
    HAIRLINE,
    HYP_ACCENT,
    HYP_BG,
    INK,
    LIGHT_GRAY,
    MARGIN_X,
    MUTED,
    SURFACE_MAP,
    get_case_dir,
)


def load_approved_history_blocks(book_id: str) -> dict:
    """Load only user-approved historical prologue JSON modules for a given book ID."""
    blocks_dir = get_case_dir() / "history_blocks"
    out = {}
    if not blocks_dir.exists():
        return out
    for p in sorted(blocks_dir.glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("book") == book_id and data.get("approved_by_user") is True:
            out[data["target_chapter"]] = data
    return out


class FullBleedImage(Flowable):
    """Edge-to-edge (210mm A4 paper width) editorial banner with optional vector map callouts."""

    def __init__(
        self,
        img_path: str,
        crop_dir: Path,
        banner_h_mm: float = 62.0,
        crop_y: float = 0.50,
        callouts: list = None,
        tag: str = "fb",
    ):
        super().__init__()
        self.height = banner_h_mm * mm
        self.width = CONTENT_W
        self.callouts = callouts or []

        self._x_offset = -(MARGIN_X + 8.0)
        self._draw_w = A4[0] + 16.0
        self._draw_h = self.height

        src = Path(img_path) if Path(img_path).is_absolute() else (get_case_dir() / img_path)
        with PILImage.open(src) as opened:
            if opened.mode in ("RGBA", "LA") or (opened.mode == "P" and "transparency" in opened.info):
                bg = PILImage.new("RGB", opened.size, (255, 255, 255))
                rgba = opened.convert("RGBA")
                bg.paste(rgba, mask=rgba.split()[3])
                im = bg
            else:
                im = opened.convert("RGB")

            sw, sh = im.size
            target_ratio = self._draw_w / self._draw_h
            cur_ratio = sw / sh

            self._x0_f, self._x1_f = 0.0, 1.0
            self._y0_f, self._y1_f = 0.0, 1.0
            if cur_ratio < target_ratio:
                keep_h = sw / target_ratio
                keep_f = min(1.0, keep_h / sh)
                cy = max(keep_f / 2.0, min(1.0 - keep_f / 2.0, crop_y))
                self._y0_f = cy - keep_f / 2.0
                self._y1_f = cy + keep_f / 2.0
            elif cur_ratio > target_ratio * 1.02:
                keep_w = sh * target_ratio
                keep_f = min(1.0, keep_w / sw)
                self._x0_f = 0.5 - keep_f / 2.0
                self._x1_f = 0.5 + keep_f / 2.0

            box = (
                int(round(sw * self._x0_f)),
                int(round(sh * self._y0_f)),
                int(round(sw * self._x1_f)),
                int(round(sh * self._y1_f)),
            )
            cropped = im.crop(box)
            crop_dir.mkdir(parents=True, exist_ok=True)
            out_path = crop_dir / f"{tag}_fullbleed.jpg"
            cropped.save(out_path, "JPEG", quality=93, optimize=True)
        self._img_file = str(out_path)

    def draw(self):
        c = self.canv
        c.saveState()
        c.drawImage(
            self._img_file,
            self._x_offset,
            0,
            width=self._draw_w,
            height=self._draw_h,
            preserveAspectRatio=False,
        )
        c.setStrokeColor(HAIRLINE)
        c.setLineWidth(0.45)
        c.line(self._x_offset, 0, self._x_offset + self._draw_w, 0)
        c.line(self._x_offset, self._draw_h, self._x_offset + self._draw_w, self._draw_h)

        for co in self.callouts:
            rx, ry = float(co["rx"]), float(co["ry"])
            u = (rx - self._x0_f) / max(1e-6, (self._x1_f - self._x0_f))
            v = (ry - self._y0_f) / max(1e-6, (self._y1_f - self._y0_f))
            if not (0.01 <= u <= 0.99 and 0.01 <= v <= 0.99):
                continue

            px = self._x_offset + u * self._draw_w
            py = (1.0 - v) * self._draw_h

            primary = bool(co.get("primary", True))
            dx_pt = float(co.get("dx", 12.0)) * mm
            dy_pt = float(co.get("dy", 8.0)) * mm
            label = str(co.get("label", ""))

            font_name = "PlexM" if primary else "PlexR"
            font_size = 7.6 if primary else 7.2
            tw = pdfmetrics.stringWidth(label, font_name, font_size)
            pad_x = 4.6
            pill_w = tw + 2 * pad_x
            pill_h = 12.4 if primary else 11.4

            min_cx = self._x_offset + 12 * mm + pill_w / 2.0
            max_cx = self._x_offset + self._draw_w - 12 * mm - pill_w / 2.0
            min_cy = 4.5 * mm + pill_h / 2.0
            max_cy = self._draw_h - 4.5 * mm - pill_h / 2.0
            cx = max(min_cx, min(max_cx, px + dx_pt))
            cy = max(min_cy, min(max_cy, py + dy_pt))

            c.setLineCap(1)
            c.setStrokeColor(colors.white)
            c.setLineWidth(2.1)
            c.line(px, py, cx, cy)
            c.setStrokeColor(ACCENT if primary else HYP_ACCENT)
            c.setLineWidth(0.85)
            c.line(px, py, cx, cy)

            c.setFillColor(colors.white)
            c.setStrokeColor(ACCENT if primary else HYP_ACCENT)
            c.setLineWidth(0.7)
            c.circle(px, py, 4.0 if primary else 3.3, stroke=1, fill=1)
            c.setFillColor(ACCENT if primary else HYP_ACCENT)
            c.circle(px, py, 2.3 if primary else 1.8, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.circle(px, py, 0.75, stroke=0, fill=1)

            pill_x = cx - pill_w / 2.0
            pill_y = cy - pill_h / 2.0
            c.setFillColor(colors.HexColor("#FFFFFF"))
            c.setStrokeColor(ACCENT if primary else HYP_ACCENT)
            c.setLineWidth(0.8 if primary else 0.65)
            c.roundRect(pill_x, pill_y, pill_w, pill_h, 2.6, stroke=1, fill=1)
            c.setFillColor(INK if primary else BODY_INK)
            c.setFont(font_name, font_size)
            c.drawString(pill_x + pad_x, pill_y + (pill_h - font_size) / 2.0 + 1.0, label)

        c.restoreState()


def render_history_prologue(styles, block: dict, crop_dir: Path) -> list:
    """Render an approved 1-page historical prologue opening page."""
    paras = block.get("paragraphs", [])
    title_fs = 18.8 if len(block["title"]) > 40 else 20.2
    title_ld = 22.4 if len(block["title"]) > 40 else 24.4

    els = [
        Paragraph(block["kicker"], styles["chap_num"]),
        Paragraph(block["title"], ParagraphStyle("hist_h1", parent=styles["h1"], fontSize=title_fs, leading=title_ld, spaceAfter=2.5)),
        Paragraph(
            block["subtitle"],
            ParagraphStyle("hist_lead", parent=styles["lead"], fontSize=9.8, leading=13.4, spaceAfter=4.5),
        ),
    ]

    img_cfg = block.get("image")
    body_st = ParagraphStyle("hist_body", parent=styles["body"], fontSize=9.9, leading=13.25, spaceAfter=3.6)
    cap_st = ParagraphStyle("hist_cap", fontName="PlexI", fontSize=7.6, leading=10.2, textColor=MUTED, spaceBefore=3.0, spaceAfter=4.2)

    if block.get("layout") == "side_by_side" and img_cfg and img_cfg.get("path"):
        img = prep_cropped_image(
            img_cfg["path"],
            crop_dir,
            crop_box=tuple(img_cfg["crop_box"]) if img_cfg.get("crop_box") else None,
            max_w_mm=img_cfg.get("max_w_mm", 54),
            max_h_mm=img_cfg.get("max_h_mm", 88),
            tag=f"hist_{block['id']}",
        )
        left_col = [img, Paragraph(img_cfg.get("caption", ""), cap_st)]
        right_col = [Paragraph(p, body_st) for p in paras[:2]]
        side_tbl = Table([[left_col, right_col]], colWidths=[58 * mm, CONTENT_W - 58 * mm])
        side_tbl.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (0, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, -1), 10),
            ("LEFTPADDING", (1, 0), (1, -1), 4),
            ("RIGHTPADDING", (1, 0), (1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ]))
        els.append(side_tbl)
        for para in paras[2:]:
            els.append(Paragraph(para, body_st))
    else:
        if img_cfg and img_cfg.get("path"):
            els.append(FullBleedImage(
                img_cfg["path"],
                crop_dir,
                banner_h_mm=float(img_cfg.get("banner_h_mm", 56)),
                crop_y=float(img_cfg.get("crop_y", 0.50)),
                callouts=img_cfg.get("callouts"),
                tag=f"hist_{block['id']}",
            ))
            els.append(Paragraph(img_cfg.get("caption", ""), cap_st))

        for para in paras:
            els.append(Paragraph(para, body_st))

    mf = block.get("myth_fact")
    mw = block.get("meanwhile")
    if mf and mw:
        els.append(Spacer(1, 1.5 * mm))
        card_kicker_l = ParagraphStyle("hcard_kl", fontName="PlexM", fontSize=7.3, leading=9.6, textColor=HYP_ACCENT, spaceAfter=2.2)
        card_kicker_r = ParagraphStyle("hcard_kr", fontName="PlexM", fontSize=7.3, leading=9.6, textColor=ACCENT, spaceAfter=2.2)
        card_body = ParagraphStyle("hcard_b", fontName="PlexR", fontSize=8.55, leading=11.8, textColor=BODY_INK, spaceAfter=0)

        gap_w = 4.0 * mm
        left_w = (CONTENT_W - gap_w) * 0.60
        right_w = CONTENT_W - gap_w - left_w

        left_cell = [Paragraph(mf["title"].upper(), card_kicker_l), Paragraph(mf["text"], card_body)]
        right_cell = [Paragraph(mw["title"].upper(), card_kicker_r), Paragraph(mw["text"], card_body)]

        pair_tbl = Table([[left_cell, "", right_cell]], colWidths=[left_w, gap_w, right_w])
        pair_tbl.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (0, 0), HYP_BG),
            ("LINEBEFORE", (0, 0), (0, 0), 1.5, HYP_ACCENT),
            ("LEFTPADDING", (0, 0), (0, 0), 8.5),
            ("RIGHTPADDING", (0, 0), (0, 0), 8.5),
            ("TOPPADDING", (0, 0), (0, 0), 5.2),
            ("BOTTOMPADDING", (0, 0), (0, 0), 5.2),
            ("LEFTPADDING", (1, 0), (1, 0), 0),
            ("RIGHTPADDING", (1, 0), (1, 0), 0),
            ("TOPPADDING", (1, 0), (1, 0), 0),
            ("BOTTOMPADDING", (1, 0), (1, 0), 0),
            ("BACKGROUND", (2, 0), (2, 0), SURFACE_MAP),
            ("LINEBEFORE", (2, 0), (2, 0), 1.5, ACCENT),
            ("LEFTPADDING", (2, 0), (2, 0), 8.5),
            ("RIGHTPADDING", (2, 0), (2, 0), 8.5),
            ("TOPPADDING", (2, 0), (2, 0), 5.2),
            ("BOTTOMPADDING", (2, 0), (2, 0), 5.2),
        ]))
        els.append(pair_tbl)
    elif mf:
        els.append(Spacer(1, 1.5 * mm))
        mf_t = ParagraphStyle("hmf_t", fontName="PlexM", fontSize=7.3, leading=9.6, textColor=HYP_ACCENT, spaceAfter=2.2)
        mf_b = ParagraphStyle("hmf_b", fontName="PlexR", fontSize=8.6, leading=11.9, textColor=BODY_INK, spaceAfter=0)
        mf_tbl = Table([[[Paragraph(mf["title"].upper(), mf_t), Paragraph(mf["text"], mf_b)]]], colWidths=[CONTENT_W])
        mf_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), HYP_BG),
            ("LINEBEFORE", (0, 0), (0, -1), 1.5, HYP_ACCENT),
            ("LEFTPADDING", (0, 0), (-1, -1), 8.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8.5),
            ("TOPPADDING", (0, 0), (-1, -1), 5.2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5.2),
        ]))
        els.append(mf_tbl)

    if block.get("sources_footer"):
        src_st = ParagraphStyle("hist_src", fontName="PlexI", fontSize=7.1, leading=9.4, textColor=LIGHT_GRAY, spaceBefore=2.8, spaceAfter=0)
        els.append(Paragraph(block["sources_footer"], src_st))

    return els
