#!/usr/bin/env python3
"""
rodovid-studio — Offline interactive family web atlas generator.

Reads `data/*.json`, `history_blocks/*.json`, and `web_config.json` from a case
directory and writes a self-contained static site into `cases/<slug>/web/` (or `--out`).
Automatically derives the family tree from `data/people.json` + `data/links.json`
when `web_config.json` omits `tree`, and bundles the isolated Family Tree Explorer.
"""
import argparse
import html
import json
import re
import shutil
from pathlib import Path

from PIL import Image

from skills.family_tree.graph import derive_tree_from_registry

SKILL_DIR = Path(__file__).resolve().parent
REPO_ROOT = SKILL_DIR.parent.parent
TEMPLATES_DIR = SKILL_DIR / "templates"
I18N_DIR = SKILL_DIR / "i18n"
ENGINE_FONTS = REPO_ROOT / "engine" / "fonts"
TREE_EXPLORER_JS = REPO_ROOT / "skills" / "family_tree" / "explorer" / "tree_explorer.js"


def load_json(path: Path, default):
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_ui(lang: str) -> dict:
    """English is the base; the requested language overrides it key by key."""
    ui = load_json(I18N_DIR / "en.json", {})
    if lang != "en":
        ui.update(load_json(I18N_DIR / f"{lang}.json", {}))
    ui["lang"] = lang
    return ui


def save_web_jpg(src: Path, dst_path: Path, max_w: int = 1200, q: int = 86, crop_box=None) -> bool:
    if not src.is_file():
        return False
    im = Image.open(src)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        rgba = im.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[3])
        im = bg
    else:
        im = im.convert("RGB")
    if crop_box and len(crop_box) == 4:
        w, h = im.size
        im = im.crop((int(w * crop_box[0]), int(h * crop_box[1]), int(w * crop_box[2]), int(h * crop_box[3])))
    if im.width > max_w:
        im = im.resize((max_w, int(im.height * max_w / im.width)), Image.Resampling.LANCZOS)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst_path, "JPEG", quality=q, optimize=True)
    return True


def build_site(
    case_dir: Path,
    title: str | None = None,
    subtitle: str | None = None,
    include_pdfs: bool = True,
    lang: str | None = None,
    out_dir: Path | None = None,
) -> Path:
    case_dir = Path(case_dir).resolve()
    target_dir = Path(out_dir).resolve() if out_dir else (case_dir / "web")
    assets_out = target_dir / "assets"
    fonts_out = target_dir / "fonts"
    assets_out.mkdir(parents=True, exist_ok=True)
    fonts_out.mkdir(parents=True, exist_ok=True)

    if ENGINE_FONTS.exists():
        for f in ENGINE_FONTS.glob("*.ttf"):
            shutil.copy2(f, fonts_out / f.name)

    people = load_json(case_dir / "data" / "people.json", [])
    sources = load_json(case_dir / "data" / "sources.json", [])
    web_cfg = load_json(case_dir / "web_config.json", {})
    lang = lang or web_cfg.get("lang") or "en"
    ui = load_ui(lang)

    books_pdf = []
    if include_pdfs and (case_dir / "exports").exists():
        pdf_out = target_dir / "books"
        pdf_out.mkdir(parents=True, exist_ok=True)
        cfg_pdfs = web_cfg.get("books_pdf")
        if cfg_pdfs:
            for item in cfg_pdfs:
                src_pdf = case_dir / "exports" / item.get("file", "")
                if src_pdf.is_file():
                    shutil.copy2(src_pdf, pdf_out / src_pdf.name)
                    books_pdf.append({"label": item.get("label") or src_pdf.stem.replace("_", " "), "href": f"books/{src_pdf.name}"})
        else:
            for pdf in sorted((case_dir / "exports").glob("*.pdf")):
                shutil.copy2(pdf, pdf_out / pdf.name)
                books_pdf.append({"label": pdf.stem.replace("_", " "), "href": f"books/{pdf.name}"})

    history_blocks, history_sources = [], []
    blocks_dir = case_dir / "history_blocks"
    if blocks_dir.exists():
        for p in sorted(blocks_dir.glob("*.json")):
            b = load_json(p, {})
            if not b.get("approved_by_user"):
                continue
            img = b.get("image") or {}
            web_src = ""
            if img.get("path"):
                dst_name = f"hist_{b.get('id', p.stem)}.jpg"
                if save_web_jpg(case_dir / img["path"], assets_out / dst_name, max_w=1600, q=88):
                    web_src = f"assets/{dst_name}"
            t_str = b.get("title", "")
            history_blocks.append({
                "id": b.get("id", p.stem),
                "book": b.get("book", "default"),
                "kicker": b.get("kicker", ""),
                "title": t_str,
                "short_title": (t_str[:28] + "…") if len(t_str) > 30 else t_str,
                "subtitle": b.get("subtitle", ""),
                "layout": b.get("layout", "full"),
                "paragraphs": b.get("paragraphs", []),
                "myth_fact": b.get("myth_fact"),
                "meanwhile": b.get("meanwhile"),
                "image": {"src": web_src, "caption": img.get("caption", ""), "callouts": img.get("callouts", [])},
                "sources": b.get("sources", []),
            })
            for idx, s in enumerate(b.get("sources", []), 1):
                history_sources.append({
                    "id": f"H-{b.get('id', p.stem)[:5]}-{idx}",
                    "kind": "history_web",
                    "title": f"{s.get('publisher', '')}: {s.get('title', '')}".strip(": "),
                    "locator": t_str,
                    "url": s.get("url", ""),
                })

    gallery = []
    for g in web_cfg.get("gallery", []):
        gid = g.get("id", "item")
        dst_name = f"gal_{gid}.jpg"
        if g.get("path") and save_web_jpg(case_dir / g["path"], assets_out / dst_name, max_w=1200, q=85, crop_box=g.get("crop_box")):
            gallery.append({
                "id": gid,
                "book": g.get("book", "default"),
                "title": g.get("title", ""),
                "year": g.get("year", ""),
                "subtitle": g.get("subtitle", ""),
                "src": f"assets/{dst_name}",
                "hypothesis": bool(g.get("hypothesis", False)),
            })

    medals = []
    for m in web_cfg.get("medals", []):
        mid = m.get("id", "medal")
        dst_name = f"med_{mid}.jpg"
        if m.get("path") and save_web_jpg(case_dir / m["path"], assets_out / dst_name, max_w=420, q=90):
            medals.append({"id": mid, "name": m.get("name", ""), "recipients": m.get("recipients", ""), "src": f"assets/{dst_name}"})

    excl = [k.lower() for k in web_cfg.get("exclude_source_keywords", [])]
    clean_sources = []
    for s in sources:
        hay = (s.get("title", "") + " " + s.get("locator", "") + " " + s.get("provenance", "")).lower()
        if excl and any(tok in hay for tok in excl):
            continue
        clean_sources.append({
            "id": s.get("id", ""),
            "kind": s.get("kind", "original_record"),
            "title": s.get("title", ""),
            "locator": s.get("locator", ""),
            "url": s.get("url", ""),
        })
    clean_sources.extend(history_sources)

    # Single source of truth: auto-derive family tree from data/ when web_config omits `tree`
    tree_cfg = web_cfg.get("tree")
    if not tree_cfg:
        tree_cfg = derive_tree_from_registry(case_dir, branch_title=ui.get("tree_title", "Lineage"))

    payload = {
        "ui": ui,
        "book_labels": web_cfg.get("book_labels", {}),
        "people_count": len(people),
        "books_pdf": books_pdf,
        "history_blocks": history_blocks,
        "gallery": gallery,
        "medals": medals,
        "tree": tree_cfg,
        "sources": clean_sources,
    }

    site_title = title or web_cfg.get("title") or case_dir.name.replace("-", " ").title()
    site_sub = subtitle or web_cfg.get("subtitle") or ui.get("default_subtitle", "")

    tpl = (TEMPLATES_DIR / "layout.html").read_text(encoding="utf-8")
    tpl = re.sub(r"\{\{T:([a-z0-9_]+)\}\}", lambda m: html.escape(ui.get(m.group(1), m.group(1)), quote=True), tpl)
    rendered = (
        tpl.replace("{{LANG}}", html.escape(lang, quote=True))
        .replace("{{SITE_TITLE}}", html.escape(site_title))
        .replace("{{SITE_SUBTITLE}}", html.escape(site_sub))
        .replace("{{PAYLOAD_JSON}}", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
    )
    (target_dir / "index.html").write_text(rendered, encoding="utf-8")
    shutil.copy2(TEMPLATES_DIR / "style.css", target_dir / "style.css")
    shutil.copy2(TEMPLATES_DIR / "app.js", target_dir / "app.js")
    if TREE_EXPLORER_JS.is_file():
        shutil.copy2(TREE_EXPLORER_JS, target_dir / "tree_explorer.js")

    print(
        f"BUILT WEB ATLAS [{lang}]: {target_dir / 'index.html'} "
        f"({len(history_blocks)} prologues, {len(gallery)} gallery, {len(medals)} medals, "
        f"{len(clean_sources)} sources, {len(books_pdf)} PDFs)"
    )
    return target_dir


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("case_dir", help="Path to the case directory (e.g. cases/my-family)")
    p.add_argument("--lang", default=None, help="Interface language (file in skills/web_atlas/i18n/)")
    p.add_argument("--title", default=None)
    p.add_argument("--subtitle", default=None)
    p.add_argument("--out", default=None, help="Optional output directory (default: <case_dir>/web)")
    p.add_argument("--no-pdfs", action="store_true")
    a = p.parse_args(argv)
    build_site(
        Path(a.case_dir),
        title=a.title,
        subtitle=a.subtitle,
        include_pdfs=not a.no_pdfs,
        lang=a.lang,
        out_dir=Path(a.out) if a.out else None,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
