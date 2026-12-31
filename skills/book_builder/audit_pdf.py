#!/usr/bin/env python3
"""
rodovid-studio — Post-build PDF monograph QA & page-fill auditor.

Checks every page of generated PDFs for:
1. Vertical page fill (flags sparse/half-empty pages below --min-fill, default 0.65).
2. Raw internal IDs (P0001, S0011, C0001, L0001, SEARCH0001, DGS ...).
3. Forbidden AI symbols in narrative prose (→, ×, |, [HYPOTHESIS]).
4. Optional case-specific forbidden terms (--forbid) from editorial_rules.md.
5. Green vector/text ink violations (Palette 4 is strictly zero-green).

Emits actionable fix_hints in JSON output so AI agents can resolve issues deterministically.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import pymupdf

MM_TO_PT = 72.0 / 25.4
HEADER_CUTOFF_PT = 17.5 * MM_TO_PT
FOOTER_CUTOFF_PT = 17.5 * MM_TO_PT
BODY_TOP_PT = 21.5 * MM_TO_PT
BODY_BOTTOM_PT = 20.5 * MM_TO_PT

RAW_ID_RE = re.compile(r"\b(?:[PSCL]\d{4}|SEARCH\d{3,}|CHANGE\d{3,}|DGS\s*\d{6,})\b")
AI_SYMBOL_RE = re.compile(r"→|×|\||\[HYPOTHESIS\]", re.IGNORECASE)


def _is_green_rgb(rgb) -> bool:
    if not rgb or len(rgb) < 3:
        return False
    r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
    if max(r, g, b) > 1.0:
        r, g, b = r / 255.0, g / 255.0, b / 255.0
    return (g - r) > 0.12 and (g - b) > 0.12 and g > 0.25


def _int_color_to_rgb(c: int):
    return ((c >> 16) & 255) / 255.0, ((c >> 8) & 255) / 255.0, (c & 255) / 255.0


def audit_pdf(
    pdf_path: Path,
    min_fill: float = 0.65,
    skip_pages: set = None,
    skip_last: bool = False,
    forbid_terms: list = None,
    render_dir: Path = None,
) -> dict:
    skip_pages = set(skip_pages or ())
    forbid_res = [
        (term, re.compile(re.escape(term), re.IGNORECASE))
        for term in (forbid_terms or [])
        if term.strip()
    ]

    doc = pymupdf.open(str(pdf_path))
    total_pages = len(doc)
    if skip_last and total_pages > 1:
        skip_pages.add(total_pages)

    pages_report = []
    flagged_pages = []

    for idx in range(total_pages):
        pno = idx + 1
        page = doc[idx]
        rect = page.rect
        body_top = BODY_TOP_PT
        body_bottom = rect.height - BODY_BOTTOM_PT
        usable_h = max(1.0, body_bottom - body_top)

        max_y = body_top
        has_body_content = False

        text_dict = page.get_text("dict")
        full_text_parts = []
        green_hits = 0
        for blk in text_dict.get("blocks", []):
            bx0, by0, bx1, by1 = blk.get("bbox", (0, 0, 0, 0))
            in_header = by1 <= HEADER_CUTOFF_PT
            in_footer = by0 >= (rect.height - FOOTER_CUTOFF_PT)
            if blk.get("type") == 0:
                if not (in_header or in_footer):
                    has_body_content = True
                    max_y = max(max_y, min(body_bottom, by1))
                for ln in blk.get("lines", []):
                    for sp in ln.get("spans", []):
                        txt = sp.get("text", "")
                        if not (in_header or in_footer):
                            full_text_parts.append(txt)
                        if _is_green_rgb(_int_color_to_rgb(int(sp.get("color", 0)))):
                            green_hits += 1
            elif blk.get("type") == 1:
                if not (in_header or in_footer):
                    has_body_content = True
                    max_y = max(max_y, min(body_bottom, by1))

        for drw in page.get_drawings():
            drect = drw.get("rect")
            if drect:
                in_header = drect.y1 <= HEADER_CUTOFF_PT
                in_footer = drect.y0 >= (rect.height - FOOTER_CUTOFF_PT)
                if not (in_header or in_footer) and drect.height > 0.5:
                    has_body_content = True
                    max_y = max(max_y, min(body_bottom, drect.y1))
            if _is_green_rgb(drw.get("fill")) or _is_green_rgb(drw.get("color")):
                green_hits += 1

        fill_ratio = round((max_y - body_top) / usable_h, 3) if has_body_content else 0.0
        body_text = "\n".join(full_text_parts)

        issues = []
        hints = []
        if pno not in skip_pages and fill_ratio < min_fill:
            issues.append(f"low_fill:{fill_ratio:.0%}<{min_fill:.0%}")
            hints.append("Add verified primary archival plates, verbatim excerpts, or biographical details rather than trimming prose.")

        raw_ids = sorted(set(RAW_ID_RE.findall(body_text)))
        if raw_ids:
            issues.append(f"raw_ids:{','.join(raw_ids[:6])}")
            hints.append("Remove internal IDs from narrative prose; place exact archive shelfmarks in the Sources appendix.")

        ai_syms = sorted(set(AI_SYMBOL_RE.findall(body_text)))
        if ai_syms:
            issues.append(f"ai_symbols:{','.join(ai_syms)}")
            hints.append("Replace AI notation symbols (→, ×, |, [HYPOTHESIS]) with natural editorial prose.")

        for term, rx in forbid_res:
            if rx.search(body_text):
                issues.append(f"forbidden_term:{term}")
                hints.append(f"Remove restricted term '{term}' per cases/<slug>/editorial_rules.md.")

        if green_hits > 0:
            issues.append(f"green_ink:{green_hits}")
            hints.append("Use Palette 4 (Arctic Slate #3E5566 and Glacial Ice Blue #6B95B5) only; remove green tones.")

        entry = {
            "page": pno,
            "fill": fill_ratio,
            "skipped_fill": pno in skip_pages,
            "issues": issues,
            "fix_hints": hints,
        }
        pages_report.append(entry)
        if issues:
            flagged_pages.append(entry)
            if render_dir is not None:
                render_dir.mkdir(parents=True, exist_ok=True)
                pix = page.get_pixmap(dpi=150)
                out_png = render_dir / f"{pdf_path.stem}_p{pno:03d}.png"
                pix.save(str(out_png))
                entry["rendered_png"] = str(out_png)

    doc.close()
    return {
        "pdf": str(pdf_path),
        "pages": total_pages,
        "min_fill_threshold": min_fill,
        "flagged_count": len(flagged_pages),
        "flagged": flagged_pages,
        "all_pages": pages_report,
    }


def _parse_skip_pages(spec: str) -> set:
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pdfs", nargs="+", help="Path(s) to PDF file(s) to audit")
    p.add_argument("--min-fill", type=float, default=0.65, help="Minimum vertical fill ratio (default: 0.65)")
    p.add_argument("--skip-pages", default="1", help="Comma-separated page numbers/ranges to exempt from fill check (default: 1)")
    p.add_argument("--skip-last", action="store_true", help="Exempt the final page from fill check")
    p.add_argument("--forbid", action="append", default=[], help="Case-insensitive forbidden term (repeatable)")
    p.add_argument("--render-flagged", default=None, help="Directory to save 150-DPI PNGs of flagged pages")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = p.parse_args(argv)

    skip_pages = _parse_skip_pages(args.skip_pages) if args.skip_pages else set()
    render_dir = Path(args.render_flagged) if args.render_flagged else None

    results = []
    any_flagged = False
    for raw in args.pdfs:
        pdf_path = Path(raw)
        if not pdf_path.is_file():
            print(f"ERROR: PDF not found: {pdf_path}", file=sys.stderr)
            return 2
        res = audit_pdf(
            pdf_path,
            min_fill=args.min_fill,
            skip_pages=skip_pages,
            skip_last=args.skip_last,
            forbid_terms=args.forbid,
            render_dir=render_dir,
        )
        results.append(res)
        if res["flagged_count"] > 0:
            any_flagged = True

    if args.json:
        print(json.dumps(results if len(results) > 1 else results[0], ensure_ascii=False, indent=2))
    else:
        for res in results:
            print(f"AUDIT: {res['pdf']} ({res['pages']} pages, threshold {res['min_fill_threshold']:.0%})")
            for pg in res["all_pages"]:
                status = "FLAG" if pg["issues"] else ("SKIP" if pg["skipped_fill"] else "OK  ")
                detail = " | ".join(pg["issues"]) if pg["issues"] else ""
                print(f"  p.{pg['page']:02d}  fill={pg['fill']:5.1%}  [{status}]  {detail}")
            print(f"  => {res['flagged_count']} flagged page(s).")
    return 1 if any_flagged else 0


if __name__ == "__main__":
    raise SystemExit(main())
