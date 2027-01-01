#!/usr/bin/env python3
"""
rodovid-studio — Unindexed metric-book scan triage & claim bounding-box cropper.

Two focused tools powered strictly by Pillow + PyMuPDF:
1. `build_triage_strips(...)`: slices dense unindexed register images or PDF pages into
   numbered, contrast-enhanced column strips with normalized 0.0..1.0 coordinate ruler ticks
   so AI vision subagents scan long parish books faster and capture exact `locator_bbox` coords.
2. `render_claim_snippet(...)`: exports a clean, EXIF-free cropped handwriting snippet with
   Palette 4 Glacial Ice Band highlighting (Arctic Slate #3E5566 / Ice Blue #6B95B5) for
   reuse across both PDF monographs and the offline Web Atlas Lightbox.
"""
import argparse
import json
from pathlib import Path
from typing import Any

import pymupdf
from PIL import Image, ImageDraw, ImageOps

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".bmp"}


def _to_clean_rgb(opened: Image.Image) -> Image.Image:
    if opened.mode in ("RGBA", "LA") or (opened.mode == "P" and "transparency" in opened.info):
        rgba = opened.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    rgb = opened.convert("RGB")
    clean = Image.new("RGB", rgb.size)
    clean.paste(rgb)
    return clean


def _load_source_pages(src: Path, dpi: int = 150, max_pages: int = 40) -> list[tuple[str, Image.Image]]:
    pages: list[tuple[str, Image.Image]] = []
    if src.is_dir():
        files = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
        for fp in files[:max_pages]:
            with Image.open(fp) as im:
                pages.append((fp.name, _to_clean_rgb(im)))
        return pages

    if src.suffix.lower() == ".pdf":
        doc = pymupdf.open(str(src))
        try:
            for idx in range(min(len(doc), max_pages)):
                pix = doc[idx].get_pixmap(dpi=dpi)
                im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                pages.append((f"{src.stem}_p{idx + 1:03d}", im))
        finally:
            doc.close()
        return pages

    if src.is_file() and src.suffix.lower() in IMAGE_EXTS:
        with Image.open(src) as im:
            pages.append((src.name, _to_clean_rgb(im)))
        return pages

    raise FileNotFoundError(f"Unsupported or missing scan input: {src}")


def build_triage_strips(
    src_path: Path,
    out_dir: Path,
    crop_cols: tuple[float, float] = (0.0, 1.0),
    rows_per_sheet: int = 4,
    strip_width: int = 1200,
    enhance_contrast: bool = True,
    max_pages: int = 40,
) -> dict[str, Any]:
    """Slice unindexed register pages into contact-sheet strips with normalized y-coordinate rulers."""
    x0, x1 = float(crop_cols[0]), float(crop_cols[1])
    if not (0.0 <= x0 < x1 <= 1.0):
        raise ValueError("crop_cols must satisfy 0.0 <= x0 < x1 <= 1.0")

    pages = _load_source_pages(Path(src_path).resolve(), max_pages=max_pages)
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    sheets_written: list[str] = []
    ruler_w = 46
    hdr_h = 26
    pad = 12

    for batch_idx in range(0, len(pages), max(1, rows_per_sheet)):
        chunk = pages[batch_idx : batch_idx + max(1, rows_per_sheet)]
        prepared: list[tuple[str, Image.Image]] = []
        total_h = pad
        for label, im in chunk:
            w, h = im.size
            cropped = im.crop((int(w * x0), 0, int(w * x1), h))
            if enhance_contrast:
                cropped = ImageOps.autocontrast(cropped, cutoff=1)
            scale = strip_width / max(1, cropped.width)
            target_h = max(80, min(900, int(cropped.height * scale)))
            resized = cropped.resize((strip_width, target_h), Image.Resampling.LANCZOS)
            prepared.append((label, resized))
            total_h += hdr_h + target_h + pad

        sheet = Image.new("RGB", (strip_width + ruler_w + pad * 2, total_h), (250, 251, 253))
        draw = ImageDraw.Draw(sheet)
        y_cur = pad

        for label, tile in prepared:
            draw.rectangle([pad, y_cur, pad + ruler_w + strip_width, y_cur + hdr_h - 2], fill=(62, 85, 102))
            draw.text((pad + 8, y_cur + 6), f"{label}  [x: {x0:.2f}..{x1:.2f}]", fill=(255, 255, 255))
            y_img = y_cur + hdr_h
            sheet.paste(tile, (pad + ruler_w, y_img))
            # Draw 0.0..1.0 normalized vertical coordinate ruler ticks for exact locator_bbox reading
            th = tile.height
            for step in range(0, 11, 2):
                frac = step / 10.0
                ty = y_img + int(frac * (th - 1))
                draw.line([(pad + ruler_w - 6, ty), (pad + ruler_w, ty)], fill=(107, 149, 181), width=1)
                draw.text((pad + 4, max(y_img, ty - 6)), f"{frac:.1f}", fill=(62, 85, 102))
            draw.rectangle([pad + ruler_w, y_img, pad + ruler_w + strip_width, y_img + th], outline=(205, 212, 219), width=1)
            y_cur = y_img + th + pad

        sheet_path = out / f"triage_sheet_{(batch_idx // max(1, rows_per_sheet)) + 1:02d}.jpg"
        sheet.save(sheet_path, "JPEG", quality=88, optimize=True)
        sheets_written.append(str(sheet_path))

    return {
        "source": str(Path(src_path).resolve()),
        "pages_processed": len(pages),
        "crop_cols": [x0, x1],
        "sheets": sheets_written,
    }


def render_claim_snippet(
    src_image: Path,
    bbox: tuple[float, float, float, float] | list[float],
    dst_path: Path,
    context_pad_y: float = 0.14,
    context_pad_x: float = 0.04,
    max_w: int = 1200,
    quality: int = 88,
) -> bool:
    """Render an EXIF-free cropped scan snippet with a Glacial Ice Band highlight around `bbox`."""
    if not src_image.is_file() or not bbox or len(bbox) != 4:
        return False
    bx0, by0, bx1, by1 = [float(v) for v in bbox]
    if not (0.0 <= bx0 < bx1 <= 1.0 and 0.0 <= by0 < by1 <= 1.0):
        return False

    with Image.open(src_image) as opened:
        im = _to_clean_rgb(opened)
        w, h = im.size
        # Paint Palette 4 Glacial Ice Band highlight onto full image before cropping context window
        rgba = im.convert("RGBA")
        ov = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        px0, py0, px1, py1 = int(w * bx0), int(h * by0), int(w * bx1), int(h * by1)
        bar_w = max(3, min(8, (px1 - px0) // 110))
        dr.rectangle([px0, py0, px1, py1], fill=(107, 149, 181, 46))
        dr.line([(px0, py0), (px1, py0)], fill=(62, 85, 102, 125), width=max(1, bar_w // 3))
        dr.line([(px0, py1), (px1, py1)], fill=(62, 85, 102, 125), width=max(1, bar_w // 3))
        dr.rectangle([px0, py0, min(px1, px0 + bar_w), py1], fill=(62, 85, 102, 235))
        comp = Image.alpha_composite(rgba, ov).convert("RGB")

        cx0 = max(0.0, bx0 - context_pad_x)
        cx1 = min(1.0, bx1 + context_pad_x)
        cy0 = max(0.0, by0 - context_pad_y)
        cy1 = min(1.0, by1 + context_pad_y)
        crop = comp.crop((int(w * cx0), int(h * cy0), int(w * cx1), int(h * cy1)))
        if crop.width > max_w:
            crop = crop.resize((max_w, int(crop.height * max_w / crop.width)), Image.Resampling.LANCZOS)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        crop.save(dst_path, "JPEG", quality=quality, optimize=True)
    return True


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input_path", help="Image file, folder of scans, or multi-page PDF")
    p.add_argument("--out", required=True, help="Output directory for triage contact sheets")
    p.add_argument("--crop-cols", default="0.0,1.0", help="Normalized horizontal band x0,x1 (e.g. 0.05,0.48)")
    p.add_argument("--rows-per-sheet", type=int, default=4, help="Pages stacked per sheet (default: 4)")
    p.add_argument("--max-pages", type=int, default=40, help="Maximum pages to process (default: 40)")
    p.add_argument("--no-contrast", action="store_true", help="Disable autocontrast enhancement")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    parts = [float(x.strip()) for x in args.crop_cols.split(",")]
    if len(parts) != 2:
        raise SystemExit("ERROR: --crop-cols expects two comma-separated floats like 0.05,0.48")
    res = build_triage_strips(
        Path(args.input_path),
        Path(args.out),
        crop_cols=(parts[0], parts[1]),
        rows_per_sheet=args.rows_per_sheet,
        enhance_contrast=not args.no_contrast,
        max_pages=args.max_pages,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"SCAN TRIAGE: processed {res['pages_processed']} page(s) -> {len(res['sheets'])} sheet(s) in {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
