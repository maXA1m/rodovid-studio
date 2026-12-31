"""
Editorial layout primitives: hairline tables, quiet notes, cropped archival plates
with Glacial Ice Band highlights, paired spreads, side-by-side portrait plates,
and museum-style award galleries.
"""
import hashlib
from pathlib import Path
from PIL import Image as PILImage, ImageDraw as PILImageDraw
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, Paragraph, Spacer, Table, TableStyle

from .styles import (
    BODY_INK,
    CONTENT_W,
    HAIRLINE,
    HYP_ACCENT,
    HYP_BG,
    INK,
    LIGHT_GRAY,
    MUTED,
    RULE_STRONG,
    SURFACE_MAP,
    get_case_dir,
)


def minimal_table(styles, headers, rows, col_widths_mm, pad_v=4.6, accent_line=None, keep_together: bool = False):
    """Quiet editorial hairline table (zero vertical borders, no heavy black bar)."""
    widths = [w * mm for w in col_widths_mm]
    line_col = accent_line or styles["accent"]
    data = [[Paragraph(h.upper(), styles["tbl_hdr"]) for h in headers]]
    for row in rows:
        cells = []
        for idx, c in enumerate(row):
            st = styles["tbl_cell_m"] if idx == 0 else styles["tbl_cell"]
            cells.append(Paragraph(str(c), st))
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, 0), 0.65, line_col),
        ("LINEBELOW", (0, 1), (-1, -1), 0.35, HAIRLINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, 0), 4),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 5.5),
        ("TOPPADDING", (0, 1), (-1, -1), pad_v),
        ("BOTTOMPADDING", (0, 1), (-1, -1), pad_v),
    ]))
    return KeepTogether([t]) if keep_together else t


def quiet_note(styles, title: str, body_html: str, hypothesis: bool = True):
    """Whisper-quiet editorial note block (soft Ice Blue tint + thin 1.4pt left hairline)."""
    bar_col = HYP_ACCENT if hypothesis else styles["accent"]
    bg_col = HYP_BG if hypothesis else SURFACE_MAP
    t_style = ParagraphStyle(
        "qn_t", fontName="PlexM", fontSize=7.6, leading=11,
        textColor=bar_col, spaceAfter=4
    )
    b_style = ParagraphStyle(
        "qn_b", fontName="PlexR", fontSize=9.2, leading=14.8,
        textColor=BODY_INK, spaceAfter=0
    )
    inner = [Paragraph(title.upper(), t_style), Paragraph(body_html, b_style)]
    t = Table([[inner]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg_col),
        ("LINEBEFORE", (0, 0), (0, -1), 1.4, bar_col),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    return t


def prep_cropped_image(
    rel_path: str,
    crop_dir: Path,
    crop_box=None,
    max_w_mm=154,
    max_h_mm=118,
    tag="",
    highlight_boxes=None,
    pad_bottom_px: int = 0,
):
    src = Path(rel_path) if Path(rel_path).is_absolute() else (get_case_dir() / rel_path)
    crop_dir.mkdir(parents=True, exist_ok=True)
    with PILImage.open(src) as im:
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            rgba = im.convert("RGBA")
            bg = PILImage.new("RGB", rgba.size, (255, 255, 255))
            bg.paste(rgba, mask=rgba.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        if highlight_boxes:
            boxes = (
                [highlight_boxes]
                if (isinstance(highlight_boxes, (tuple, list)) and len(highlight_boxes) == 4 and isinstance(highlight_boxes[0], (int, float)))
                else list(highlight_boxes)
            )
            w0, h0 = im.size
            rgba = im.convert("RGBA")
            ov = PILImage.new("RGBA", rgba.size, (0, 0, 0, 0))
            dr = PILImageDraw.Draw(ov)
            cx0 = int(w0 * crop_box[0]) if crop_box else 0
            cx1 = int(w0 * crop_box[2]) if crop_box else w0
            cw_px = max(1, cx1 - cx0)
            bar_w = max(3, min(8, cw_px // 125))
            hl_w = max(1, bar_w // 3)
            for hb in boxes:
                px0, py0, px1, py1 = int(w0 * hb[0]), int(h0 * hb[1]), int(w0 * hb[2]), int(h0 * hb[3])
                if (px1 - px0) >= 0.65 * cw_px:
                    bx0, bx1 = cx0, cx1
                else:
                    bx0, bx1 = max(cx0, px0), min(cx1, px1)
                dr.rectangle([bx0, py0, bx1, py1], fill=(107, 149, 181, 46))
                dr.line([(bx0, py0), (bx1, py0)], fill=(62, 85, 102, 115), width=hl_w)
                dr.line([(bx0, py1), (bx1, py1)], fill=(62, 85, 102, 115), width=hl_w)
                dr.rectangle([bx0, py0, min(bx1, bx0 + bar_w), py1], fill=(62, 85, 102, 235))
            im = PILImage.alpha_composite(rgba, ov).convert("RGB")
        if crop_box:
            w, h = im.size
            box = (
                int(w * crop_box[0]),
                int(h * crop_box[1]),
                int(w * crop_box[2]),
                int(h * crop_box[3]),
            )
            im = im.crop(box)
        if pad_bottom_px > 0:
            padded = PILImage.new("RGB", (im.size[0], im.size[1] + pad_bottom_px), (245, 243, 238))
            padded.paste(im, (0, 0))
            im = padded
        if max(im.size) > 2200:
            im.thumbnail((2200, 2200), PILImage.LANCZOS)
        suffix = f"_{tag}" if tag else ("_crop" if crop_box else "")
        cache_key = f"{str(rel_path).replace(chr(92), '/')}|{crop_box}|{highlight_boxes}|{pad_bottom_px}|{max_w_mm}|{max_h_mm}"
        path_hash = hashlib.sha256(cache_key.encode("utf-8")).hexdigest()[:8]
        out_p = crop_dir / f"{src.stem}_{path_hash}{suffix}.jpg"
        im.save(out_p, "JPEG", quality=91)
        iw, ih = im.size
    max_w = max_w_mm * mm
    max_h = max_h_mm * mm
    scale = min(max_w / iw, max_h / ih)
    return Image(str(out_p), width=iw * scale, height=ih * scale)


def _transcription_callout(styles, text_html: str, width_pt: float, hypothesis: bool = False):
    """Borderless minimalist editorial verbatim excerpt (thin left hairline on clean white paper)."""
    bar_col = HYP_ACCENT if hypothesis else RULE_STRONG
    p_st = ParagraphStyle(
        "plate_trans_clean", fontName="PlexI", fontSize=8.2, leading=12.2,
        textColor=BODY_INK, spaceBefore=0, spaceAfter=0,
    )
    t = Table([[Paragraph(text_html, p_st)]], colWidths=[width_pt])
    t.setStyle(TableStyle([
        ("LINEBEFORE", (0, 0), (0, -1), 1.2, bar_col),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    return t


def gallery_plate_pair(
    styles,
    crop_dir: Path,
    left_args: tuple,
    right_args: tuple,
    gap_mm: float = 6.5,
    shared_transcription: str = None,
    shared_hypothesis: bool = False,
    kicker: str = None,
    shared_caption: str = None,
    show_refs: bool = False,
):
    """Minimalist 2-column archival plate spread (154mm total width)."""
    col_w_mm = (154.0 - gap_mm) / 2.0
    col_w = col_w_mm * mm
    k_st = ParagraphStyle("pair_k", fontName="PlexM", fontSize=7.4, leading=10.4, textColor=styles["accent"], spaceAfter=4)
    c_st = ParagraphStyle("pair_c", fontName="PlexR", fontSize=8.5, leading=12.8, textColor=MUTED, spaceBefore=5, spaceAfter=2)
    sub_st = ParagraphStyle("pair_sub", fontName="PlexI", fontSize=7.7, leading=10.8, textColor=LIGHT_GRAY, spaceBefore=3.5, spaceAfter=1)
    r_st = ParagraphStyle("pair_r", fontName="PlexI", fontSize=7.3, leading=10.2, textColor=LIGHT_GRAY, spaceBefore=0, spaceAfter=2)

    cols = []
    for raw in (left_args, right_args):
        title, caption_html, archive_ref, rel_path, crop_box, max_h_mm, hypothesis, tag = raw[:8]
        hl = raw[8] if len(raw) > 8 else None
        tr = raw[9] if len(raw) > 9 else None
        img = prep_cropped_image(rel_path, crop_dir, crop_box=crop_box, max_w_mm=col_w_mm, max_h_mm=max_h_mm, tag=tag, highlight_boxes=hl)
        img_wrap = Table([[img]], colWidths=[col_w])
        img_wrap.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        cell_els = []
        if not kicker and title:
            kst = ParagraphStyle("pair_k_h", parent=k_st, textColor=HYP_ACCENT) if hypothesis else k_st
            cell_els.append(Paragraph(title.upper(), kst))
        cell_els.append(img_wrap)
        if kicker:
            if title:
                cell_els.append(Paragraph(title, sub_st))
        else:
            if caption_html:
                cell_els.append(Paragraph(caption_html, c_st))
            if show_refs and archive_ref:
                cell_els.append(Paragraph(archive_ref, r_st))
        if tr:
            cell_els.append(Spacer(1, 1.5 * mm))
            cell_els.append(_transcription_callout(styles, tr, col_w, hypothesis=hypothesis))
        cols.append(cell_els)

    tbl = Table([[cols[0], "", cols[1]]], colWidths=[col_w, gap_mm * mm, col_w])
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    out = []
    if kicker:
        kst_top = ParagraphStyle("pair_kt_h", parent=k_st, textColor=HYP_ACCENT) if shared_hypothesis else k_st
        out.append(Paragraph(kicker.upper(), kst_top))
    out.append(tbl)
    if shared_caption:
        out.append(Paragraph(shared_caption, c_st))
    if shared_transcription:
        out.append(Spacer(1, 2.0 * mm))
        out.append(_transcription_callout(styles, shared_transcription, CONTENT_W, hypothesis=shared_hypothesis))
    out.append(Spacer(1, 5.5 * mm))
    return KeepTogether(out)


def gallery_plate_side(
    styles,
    crop_dir: Path,
    kicker: str,
    caption_html: str,
    rel_path: str,
    crop_box=None,
    img_w_mm: float = 68.0,
    max_h_mm: float = 96.0,
    hypothesis: bool = False,
    tag: str = "",
    highlight_boxes=None,
    transcription: str = None,
    archive_ref: str = None,
    show_ref: bool = False,
    gap_mm: float = 8.0,
):
    """Minimalist 2-column layout for portrait archival scans: scan left, editorial text right."""
    img = prep_cropped_image(
        rel_path, crop_dir, crop_box=crop_box, max_w_mm=img_w_mm, max_h_mm=max_h_mm,
        tag=tag, highlight_boxes=highlight_boxes,
    )
    actual_img_w = img.drawWidth
    col_l = max(actual_img_w, img_w_mm * mm)
    col_r = CONTENT_W - col_l - gap_mm * mm

    k_col = HYP_ACCENT if hypothesis else styles["accent"]
    k_st = ParagraphStyle("side_k", fontName="PlexM", fontSize=7.4, leading=10.5, textColor=k_col, spaceAfter=5)
    c_st = ParagraphStyle("side_c", fontName="PlexR", fontSize=8.9, leading=13.8, textColor=BODY_INK, spaceAfter=4)
    r_st = ParagraphStyle("side_r", fontName="PlexI", fontSize=7.5, leading=10.8, textColor=LIGHT_GRAY, spaceAfter=3)

    right_els = [Paragraph(kicker.upper(), k_st), Paragraph(caption_html, c_st)]
    if show_ref and archive_ref:
        right_els.append(Paragraph(archive_ref, r_st))
    if transcription:
        right_els.append(Spacer(1, 2.0 * mm))
        right_els.append(_transcription_callout(styles, transcription, col_r, hypothesis=hypothesis))

    tbl = Table([[[img], "", right_els]], colWidths=[col_l, gap_mm * mm, col_r])
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return KeepTogether([tbl, Spacer(1, 5.5 * mm)])


def medals_showcase(styles, crop_dir: Path, title: str, subtitle: str, items: list, cols_per_row: int = 3):
    """Quiet museum-style awards & honors gallery on clean white paper."""
    n_cols = min(cols_per_row, max(1, len(items)))
    gap_mm = 5.0
    col_w_mm = (154.0 - gap_mm * (n_cols - 1)) / n_cols
    col_w = col_w_mm * mm

    name_st = ParagraphStyle("med_n", fontName="PlexM", fontSize=8.6, leading=11.8, textColor=INK, spaceBefore=5, spaceAfter=2, alignment=1)
    rec_st = ParagraphStyle("med_r", fontName="PlexR", fontSize=7.8, leading=11.0, textColor=MUTED, spaceAfter=0, alignment=1)

    rows = []
    for r_start in range(0, len(items), n_cols):
        chunk = items[r_start:r_start + n_cols]
        row_cells = []
        for idx, it in enumerate(chunk):
            img = prep_cropped_image(it["img"], crop_dir, max_w_mm=min(34, col_w_mm - 8), max_h_mm=34, tag=f"med_{it['tag']}")
            iw = Table([[img]], colWidths=[col_w])
            iw.setStyle(TableStyle([
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]))
            row_cells.append([iw, Paragraph(it["name"], name_st), Paragraph(it["recipients"], rec_st)])
            if idx < n_cols - 1:
                row_cells.append("")
        while len(row_cells) < (2 * n_cols - 1):
            row_cells.append("")
        rows.append(row_cells)

    col_widths = []
    for c in range(n_cols):
        col_widths.append(col_w)
        if c < n_cols - 1:
            col_widths.append(gap_mm * mm)

    grid = Table(rows, colWidths=col_widths)
    grid.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LINEBELOW", (0, 0), (-1, -2), 0.35, HAIRLINE),
    ]))
    return KeepTogether([
        Paragraph(title, styles["h2"]),
        Paragraph(subtitle, styles["submeta"]),
        grid,
        Spacer(1, 2 * mm),
    ])


def gallery_plate(
    styles,
    crop_dir: Path,
    title: str,
    caption_html: str,
    archive_ref: str,
    rel_path: str,
    crop_box=None,
    max_w_mm=154,
    max_h_mm=112,
    hypothesis=False,
    tag="",
    highlight_boxes=None,
    transcription: str = None,
    pad_bottom_px: int = 0,
    show_ref: bool = False,
):
    """Exhibition-style archival plate: quiet uppercase kicker, crisp image, concise caption."""
    img = prep_cropped_image(
        rel_path, crop_dir, crop_box=crop_box, max_w_mm=max_w_mm, max_h_mm=max_h_mm,
        tag=tag, highlight_boxes=highlight_boxes, pad_bottom_px=pad_bottom_px,
    )
    img_wrap = Table([[img]], colWidths=[CONTENT_W])
    img_wrap.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    k_col = HYP_ACCENT if hypothesis else styles["accent"]
    k_st = ParagraphStyle("pt_kicker", fontName="PlexM", fontSize=7.4, leading=10.5, textColor=k_col, spaceBefore=2, spaceAfter=4, keepWithNext=True)
    c_st = ParagraphStyle("pt_cap", fontName="PlexR", fontSize=8.6, leading=13.2, textColor=MUTED, spaceBefore=5, spaceAfter=2)
    els = []
    if title:
        els.append(Paragraph(title.upper(), k_st))
    els.append(img_wrap)
    if caption_html:
        els.append(Paragraph(caption_html, c_st))
    if show_ref and archive_ref:
        els.append(Paragraph(archive_ref, styles["plate_ref"]))
    if transcription:
        els.append(Spacer(1, 2.0 * mm))
        els.append(_transcription_callout(styles, transcription, CONTENT_W, hypothesis=hypothesis))
    els.append(Spacer(1, 5.5 * mm))
    return KeepTogether(els)
