#!/usr/bin/env python3
"""
rodovid-studio — Offline interactive family web atlas generator.

Reads `data/*.json`, `history_blocks/*.json`, and `web_config.json` from a case
directory and writes a self-contained static site into `cases/<slug>/web/` (or `--out`).
Automatically derives the family tree from `data/people.json` + `data/links.json`
when `web_config.json` omits `tree`, and bundles the isolated Family Tree Explorer.
"""
import argparse
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

from engine.constants import (
    CLAIMS_FILE,
    DATA_DIR_NAME,
    PEOPLE_FILE,
    SOURCE_HISTORY_WEB,
    SOURCE_ORIGINAL,
    SOURCES_FILE,
    load_json_file,
)
from engine.editions import default_exclude_keywords, save_clean_jpeg
from engine.i18n_loader import load_locale
from skills.family_tree.graph import derive_tree_from_registry
from skills.family_tree.kinship import export_kinship_graph
from skills.research.paleography import render_claim_snippet

SKILL_DIR = Path(__file__).resolve().parent
REPO_ROOT = SKILL_DIR.parent.parent
TEMPLATES_DIR = SKILL_DIR / "templates"
I18N_DIR = SKILL_DIR / "i18n"
ENGINE_FONTS = REPO_ROOT / "engine" / "fonts"
TREE_EXPLORER_JS = REPO_ROOT / "skills" / "family_tree" / "explorer" / "tree_explorer.js"
DEFAULT_REPO_URL = "https://github.com/maXA1m/rodovid-studio"
GITHUB_ICON_SVG = (
    '<svg viewBox="0 0 16 16" width="15" height="15" fill="currentColor" aria-hidden="true">'
    '<path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 '
    '0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 '
    '1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 '
    '0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27 '
    '.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 '
    '0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 '
    '8.013 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>'
)


DEFAULT_EXCLUDE_KEYWORDS = default_exclude_keywords()
SAFE_SLUG_RE = re.compile(r"[^A-Za-z0-9_-]+")


def load_ui(lang: str) -> dict:
    """English is the base; the requested language overrides it key by key."""
    return load_locale(I18N_DIR, lang)


def _safe_case_file(case_dir: Path, rel_path: str, forbid_dna: bool = True) -> Path | None:
    if not isinstance(rel_path, str) or not rel_path.strip():
        return None
    resolved = (case_dir / rel_path).resolve()
    if resolved != case_dir and case_dir not in resolved.parents:
        return None
    rel_parts = [p.lower() for p in resolved.relative_to(case_dir).parts]
    if forbid_dna and "dna" in rel_parts:
        return None
    return resolved if resolved.is_file() else None


def _safe_url(url: str | None) -> str:
    if not isinstance(url, str):
        return ""
    u = url.strip()
    if u.lower().startswith(("https://", "http://")):
        return u
    return ""


def _safe_id(raw: str, fallback: str, used: set[str]) -> str:
    base = SAFE_SLUG_RE.sub("_", str(raw or "")).strip("_") or fallback
    cand = base
    n = 2
    while cand in used:
        cand = f"{base}_{n}"
        n += 1
    used.add(cand)
    return cand


def save_web_jpg(src: Path | None, dst_path: Path, max_w: int = 1200, q: int = 86, crop_box=None) -> bool:
    if src is None or not src.is_file():
        return False
    return save_clean_jpeg(src, dst_path, max_w=max_w, quality=q, crop_box=crop_box)


def build_site(
    case_dir: Path,
    title: str | None = None,
    subtitle: str | None = None,
    include_pdfs: bool = True,
    lang: str | None = None,
    out_dir: Path | None = None,
    hide_living: bool = False,
) -> Path:
    case_dir = Path(case_dir).resolve()
    target_dir = Path(out_dir).resolve() if out_dir else (case_dir / "web")
    assets_out = target_dir / "assets"
    fonts_out = target_dir / "fonts"
    pdf_out = target_dir / "books"

    # Prune stale assets and PDFs on rebuild so removed/redacted items never linger in web/
    for stale_dir in (assets_out, pdf_out):
        if stale_dir.exists():
            shutil.rmtree(stale_dir)
    assets_out.mkdir(parents=True, exist_ok=True)
    fonts_out.mkdir(parents=True, exist_ok=True)

    if ENGINE_FONTS.exists():
        for f in ENGINE_FONTS.glob("*.ttf"):
            shutil.copy2(f, fonts_out / f.name)

    people = load_json_file(case_dir / DATA_DIR_NAME / PEOPLE_FILE, [])
    sources = load_json_file(case_dir / DATA_DIR_NAME / SOURCES_FILE, [])
    claims = load_json_file(case_dir / DATA_DIR_NAME / CLAIMS_FILE, [])
    web_cfg = load_json_file(case_dir / "web_config.json", {})
    lang = lang or web_cfg.get("lang") or "en"
    ui = load_ui(lang)

    raw_excl = web_cfg.get("exclude_source_keywords")
    if raw_excl is None:
        excl = list(DEFAULT_EXCLUDE_KEYWORDS)
    else:
        excl = [str(k).lower() for k in raw_excl if str(k).strip()]

    books_pdf = []
    if include_pdfs and (case_dir / "exports").exists():
        if "books_pdf" in web_cfg:
            # Explicit list: `[]` intentionally embeds zero PDFs
            cfg_pdfs = web_cfg.get("books_pdf") or []
            for item in cfg_pdfs:
                rel_pdf = item.get("file", "")
                if not rel_pdf:
                    continue
                src_pdf = _safe_case_file(case_dir, f"exports/{rel_pdf}", forbid_dna=True)
                if src_pdf is not None and (case_dir / "exports").resolve() in src_pdf.parents:
                    pdf_out.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_pdf, pdf_out / src_pdf.name)
                    books_pdf.append({"label": item.get("label") or src_pdf.stem.replace("_", " "), "href": f"books/{src_pdf.name}"})
        else:
            for pdf in sorted((case_dir / "exports").glob("*.pdf")):
                if excl and any(tok in pdf.name.lower() for tok in excl):
                    continue
                pdf_out.mkdir(parents=True, exist_ok=True)
                shutil.copy2(pdf, pdf_out / pdf.name)
                books_pdf.append({"label": pdf.stem.replace("_", " "), "href": f"books/{pdf.name}"})

    used_hist_ids: set[str] = set()
    history_blocks, history_sources = [], []
    blocks_dir = case_dir / "history_blocks"
    if blocks_dir.exists():
        for p in sorted(blocks_dir.glob("*.json")):
            b = load_json_file(p, {})
            if not b.get("approved_by_user"):
                continue
            hid = _safe_id(b.get("id", p.stem), p.stem, used_hist_ids)
            img = b.get("image") or {}
            web_src = ""
            if img.get("path"):
                dst_name = f"hist_{hid}.jpg"
                src_img = _safe_case_file(case_dir, img["path"], forbid_dna=True)
                if save_web_jpg(src_img, assets_out / dst_name, max_w=1600, q=88):
                    web_src = f"assets/{dst_name}"
            t_str = b.get("title", "")
            clean_block_sources = []
            for idx, s in enumerate(b.get("sources", []), 1):
                s_url = _safe_url(s.get("url"))
                clean_block_sources.append({**s, "url": s_url})
                history_sources.append({
                    "id": f"H-{hid[:5]}-{idx}",
                    "kind": SOURCE_HISTORY_WEB,
                    "title": f"{s.get('publisher', '')}: {s.get('title', '')}".strip(": "),
                    "locator": t_str,
                    "url": s_url,
                })
            history_blocks.append({
                "id": hid,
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
                "sources": clean_block_sources,
            })

    used_gal_ids: set[str] = set()
    gallery = []
    for g in web_cfg.get("gallery", []):
        gid = _safe_id(g.get("id", "item"), "item", used_gal_ids)
        dst_name = f"gal_{gid}.jpg"
        src_img = _safe_case_file(case_dir, g.get("path", ""), forbid_dna=True)
        if save_web_jpg(src_img, assets_out / dst_name, max_w=1200, q=85, crop_box=g.get("crop_box")):
            gallery.append({
                "id": gid,
                "book": g.get("book", "default"),
                "title": g.get("title", ""),
                "year": g.get("year", ""),
                "subtitle": g.get("subtitle", ""),
                "src": f"assets/{dst_name}",
                "hypothesis": bool(g.get("hypothesis", False)),
            })

    used_med_ids: set[str] = set()
    medals = []
    for m in web_cfg.get("medals", []):
        mid = _safe_id(m.get("id", "medal"), "medal", used_med_ids)
        dst_name = f"med_{mid}.jpg"
        src_img = _safe_case_file(case_dir, m.get("path", ""), forbid_dna=True)
        if save_web_jpg(src_img, assets_out / dst_name, max_w=420, q=90):
            medals.append({"id": mid, "name": m.get("name", ""), "recipients": m.get("recipients", ""), "src": f"assets/{dst_name}"})

    # Index optional locator_bbox handwriting crops per non-excluded source (forbid_dna=True)
    source_scan_by_id: dict[str, Path] = {}
    for s in sources:
        sid = s.get("id", "")
        hay = (s.get("title", "") + " " + s.get("locator", "") + " " + s.get("provenance", "")).lower()
        if not sid or (excl and any(tok in hay for tok in excl)):
            continue
        for fobj in s.get("files") or []:
            sf = _safe_case_file(case_dir, fobj.get("path", ""), forbid_dna=True)
            if sf is not None:
                source_scan_by_id[sid] = sf
                break

    crops_by_source: dict[str, list[dict]] = {}
    used_crop_ids: set[str] = set()
    for c in claims:
        if not isinstance(c, dict):
            continue
        sid = c.get("source_id", "")
        bbox = c.get("locator_bbox")
        scan_p = source_scan_by_id.get(sid)
        if not (scan_p and isinstance(bbox, list) and len(bbox) == 4):
            continue
        cid = _safe_id(c.get("id", "claim"), "claim", used_crop_ids)
        dst_name = f"claim_{cid}.jpg"
        if render_claim_snippet(scan_p, bbox, assets_out / dst_name):
            crops_by_source.setdefault(sid, []).append({
                "id": cid,
                "src": f"assets/{dst_name}",
                "locator": c.get("locator", ""),
                "text": c.get("text_as_written", ""),
            })

    clean_sources = []
    for s in sources:
        hay = (s.get("title", "") + " " + s.get("locator", "") + " " + s.get("provenance", "")).lower()
        if excl and any(tok in hay for tok in excl):
            continue
        sid = s.get("id", "")
        entry = {
            "id": sid,
            "kind": s.get("kind", SOURCE_ORIGINAL),
            "title": s.get("title", ""),
            "locator": s.get("locator", ""),
            "url": _safe_url(s.get("url")),
        }
        if crops_by_source.get(sid):
            entry["crops"] = crops_by_source[sid]
        clean_sources.append(entry)
    clean_sources.extend(history_sources)

    # Single source of truth: auto-derive family tree from data/ when web_config omits `tree`
    tree_cfg = web_cfg.get("tree")
    if not tree_cfg:
        tree_cfg = derive_tree_from_registry(
            case_dir,
            branch_title=ui.get("tree_title", "Lineage"),
            hide_living=hide_living,
            lang=lang,
        )

    kinship_graph = export_kinship_graph(case_dir, lang=lang, hide_living=hide_living)
    if len(kinship_graph.get("nodes", {})) < 2 or not kinship_graph.get("edges"):
        kinship_graph = {}

    payload = {
        "ui": ui,
        "book_labels": web_cfg.get("book_labels", {}),
        "people_count": len(people),
        "books_pdf": books_pdf,
        "history_blocks": history_blocks,
        "gallery": gallery,
        "medals": medals,
        "tree": tree_cfg,
        "kinship": kinship_graph,
        "sources": clean_sources,
    }

    site_title = title or web_cfg.get("title") or case_dir.name.replace("-", " ").title()
    site_sub = subtitle or web_cfg.get("subtitle") or ui.get("default_subtitle", "")

    repo_url = web_cfg.get("repo_url", DEFAULT_REPO_URL)
    if repo_url:
        safe_repo = html.escape(repo_url, quote=True)
        nav_repo_html = (
            f'        <a class="nav-repo-link" href="{safe_repo}" target="_blank" rel="noopener noreferrer" '
            f'aria-label="rodovid-studio on GitHub" title="rodovid-studio on GitHub">{GITHUB_ICON_SVG}</a>\n'
        )
        footer_brand_html = (
            f'<a class="footer-repo-link" href="{safe_repo}" target="_blank" rel="noopener noreferrer">'
            f'{GITHUB_ICON_SVG}<span>rodovid-studio</span></a>'
        )
    else:
        nav_repo_html = ""
        footer_brand_html = "rodovid-studio"

    extra_meta_lines = []
    site_url = web_cfg.get("site_url", "")
    if site_url:
        safe_url = html.escape(site_url, quote=True)
        extra_meta_lines.append(f'  <link rel="canonical" href="{safe_url}" />')
        extra_meta_lines.append(f'  <meta property="og:url" content="{safe_url}" />')
    og_image = web_cfg.get("og_image", "")
    if og_image:
        extra_meta_lines.append(f'  <meta property="og:image" content="{html.escape(og_image, quote=True)}" />')
    gsc_token = web_cfg.get("google_site_verification", "")
    if gsc_token:
        extra_meta_lines.append(f'  <meta name="google-site-verification" content="{html.escape(str(gsc_token), quote=True)}" />')
    extra_meta = ("\n".join(extra_meta_lines) + "\n") if extra_meta_lines else ""

    demo_banner = web_cfg.get("demo_banner")
    if isinstance(demo_banner, dict) and demo_banner.get("text"):
        b_text = html.escape(str(demo_banner["text"]))
        b_links = []
        if demo_banner.get("repo_url") or repo_url:
            ru = html.escape(str(demo_banner.get("repo_url") or repo_url), quote=True)
            rl = html.escape(str(demo_banner.get("repo_label", "View on GitHub")))
            b_links.append(f'<a class="demo-bar-link" href="{ru}" target="_blank" rel="noopener noreferrer">{GITHUB_ICON_SVG}<span>{rl}</span></a>')
        if demo_banner.get("template_url"):
            tu = html.escape(str(demo_banner["template_url"]), quote=True)
            tl = html.escape(str(demo_banner.get("template_label", "Use this template")))
            b_links.append(f'<a class="demo-bar-link solid" href="{tu}" target="_blank" rel="noopener noreferrer">{tl}</a>')
        demo_banner_html = (
            '  <div class="demo-bar">\n'
            '    <div class="demo-bar-inner">\n'
            f'      <span class="demo-bar-text">{b_text}</span>\n'
            f'      <div class="demo-bar-actions">{" ".join(b_links)}</div>\n'
            '    </div>\n'
            '  </div>\n'
        )
    else:
        demo_banner_html = ""

    def _short_hash(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:8] if path.is_file() else "0"

    style_hash = _short_hash(TEMPLATES_DIR / "style.css")
    app_hash = _short_hash(TEMPLATES_DIR / "app.js")
    tree_hash = _short_hash(TREE_EXPLORER_JS)

    tpl = (TEMPLATES_DIR / "layout.html").read_text(encoding="utf-8")
    tpl = re.sub(r"\{\{T:([a-z0-9_]+)\}\}", lambda m: html.escape(ui.get(m.group(1), m.group(1)), quote=True), tpl)
    rendered = (
        tpl.replace("{{LANG}}", html.escape(lang, quote=True))
        .replace("{{SITE_TITLE}}", html.escape(site_title))
        .replace("{{SITE_SUBTITLE}}", html.escape(site_sub))
        .replace("{{EXTRA_META}}", extra_meta)
        .replace("{{STYLE_HASH}}", style_hash)
        .replace("{{TREE_HASH}}", tree_hash)
        .replace("{{APP_HASH}}", app_hash)
        .replace("{{DEMO_BANNER_HTML}}", demo_banner_html)
        .replace("{{NAV_REPO_LINK}}", nav_repo_html)
        .replace("{{FOOTER_BRAND_HTML}}", footer_brand_html)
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
    p.add_argument("--hide-living", action="store_true", help="Mask living relatives for open public hosting (default: show full family names & dates)")
    a = p.parse_args(argv)
    build_site(
        Path(a.case_dir),
        title=a.title,
        subtitle=a.subtitle,
        include_pdfs=not a.no_pdfs,
        lang=a.lang,
        out_dir=Path(a.out) if a.out else None,
        hide_living=a.hide_living,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
