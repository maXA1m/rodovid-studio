#!/usr/bin/env python3
"""
rodovid-studio — End-to-end engine self-test & lightweight deterministic eval suite.

Runs in an isolated temporary directory (zero workspace mutations) and verifies:
1. Privacy, branch isolation, .gitignore guardrails, i18n parity, and template parity.
2. Clean-room English registry validation on cases/_template/ and cases/_template_uk/.
3. Case scaffolding (init_case), scan hashing (hash_scan), and evidence catalog export.
4. Template PDF builds (EN + UK) + all book_builder primitives + post-build PDF audit.
5. Auto-derived family tree + GEDCOM import/export round-trip.
6. Offline web atlas builds (EN + UK) with local fonts, tree explorer, and DNA source exclusion.
7. Isolated DNA skill (clustering, chromosome segment overlaps, cross-platform IBM Plex Sans PDF).
8. Deterministic AI-guardrail evals (rejects numeric confidence, parent-child cycles, raw IDs,
   AI symbols, green ink, forbidden terms, low-fill pages, and PII/DNA leaks).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

from engine import init_case as init_mod
from engine import privacy as priv_mod
from engine.paths import REPO_ROOT
from skills import book_builder as bb
from skills.book_builder import audit_pdf, build_quick_book, lifespan_chart_from_registry, plate_from_claim, rail_tree_from_registry
from skills.dna import build_clusters, find_overlaps, load_segments_csv, render_markdown_pdf
from skills.family_tree import derive_tree_from_registry, export_gedcom, find_kinship_path, import_gedcom
from skills.registry import build_evidence_catalog, build_file_entry, validate_case
from skills.research import (
    analyze_gaps,
    apply_patch,
    build_triage_strips,
    check_archive,
    claim_lock,
    convert_date,
    generate_patronymic_variants,
    generate_surname_variants,
    lookup_given_name,
    release_lock,
    resolve_jurisdiction,
)
from skills.web_atlas import build_site


def _run_py(script: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
    )


def _make_sample_img(path: Path, size=(600, 400), color=(238, 242, 246)):
    path.parent.mkdir(parents=True, exist_ok=True)
    PILImage.new("RGB", size, color).save(path, "PNG")


def run_self_test(strict_main: bool = False) -> int:
    failures = []

    def check(name: str, ok: bool, detail: str = ""):
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] {name}" + (f" — {detail}" if detail else ""))
        if not ok:
            failures.append((name, detail))

    # 1. Privacy & parity
    priv = priv_mod.run_checks(repo_root=REPO_ROOT, strict_main=strict_main)
    check(
        "privacy & parity",
        priv["errors"] == 0,
        f"{priv['errors']} error(s)" + (f": {priv['issues'][0]}" if priv["issues"] else ""),
    )

    # 2. Template registry validation
    for tpl in ("_template", "_template_uk", "_template_pl"):
        res = validate_case(REPO_ROOT / "cases" / tpl, verify_hashes=True)
        check(f"validate cases/{tpl}", res["exit_code"] == 0, f"{res['errors']} errors, {res['warnings']} warnings")

    # 2b. Fictional sample-family validation if present
    demo_dir = REPO_ROOT / "examples" / "sample-family"
    if demo_dir.is_dir():
        demo_val = validate_case(demo_dir, verify_hashes=True)
        check("validate examples/sample-family", demo_val["exit_code"] == 0, f"{demo_val['errors']} errors, {demo_val['warnings']} warnings")

    with tempfile.TemporaryDirectory(prefix="rodovid_selftest_") as td:
        tmp = Path(td)
        mirror = tmp / "repo"
        shutil.copytree(REPO_ROOT / "engine", mirror / "engine")
        shutil.copytree(REPO_ROOT / "skills", mirror / "skills")
        shutil.copytree(REPO_ROOT / "cases" / "_template", mirror / "cases" / "_template")
        shutil.copytree(REPO_ROOT / "cases" / "_template_uk", mirror / "cases" / "_template_uk")
        shutil.copytree(REPO_ROOT / "cases" / "_template_pl", mirror / "cases" / "_template_pl")

        # 3. init_case + hash_scan + evidence_catalog
        en_case = init_mod.init_case("sample-family", lang="en", title="Sample Family", no_git=True, repo_root=mirror)
        uk_case = init_mod.init_case("sample-uk", lang="uk", title="Зразкова родина", no_git=True, repo_root=mirror)
        pl_case = init_mod.init_case("sample-pl", lang="pl", title="Przykładowa rodzina", no_git=True, repo_root=mirror)
        check(
            "init_case (en + uk + pl)",
            (en_case / "state" / "places.md").is_file()
            and (uk_case / "state" / "source_map.md").is_file()
            and (pl_case / "state" / "source_map.md").is_file(),
        )

        scan_file = en_case / "scans" / "sample_scan.png"
        _make_sample_img(scan_file, size=(800, 520))
        entry = build_file_entry(en_case, scan_file, provenance="Synthetic archive")
        check(
            "hash_scan 6-field schema",
            len(entry["sha256"]) == 64
            and entry["bytes"] == scan_file.stat().st_size
            and set(entry.keys()) == {"path", "provenance", "received_at", "sha256", "bytes", "role"},
        )

        # 4. Build all starter template PDFs & audit them
        for label, cdir, pdf_name in (
            ("template book EN", en_case, "Family_Chronicle_rev1.pdf"),
            ("template book UK", uk_case, "Родинна_хроніка_rev1.pdf"),
            ("template book PL", pl_case, "Kronika_Rodzinna_rev1.pdf"),
        ):
            r = _run_py(cdir / "books" / "build_book_template.py")
            pdf_p = cdir / "exports" / pdf_name
            ok_build = r.returncode == 0 and pdf_p.is_file()
            if ok_build:
                aud = audit_pdf(pdf_p, min_fill=0.65, skip_pages={1})
                check(label, aud["flagged_count"] == 0, f"{aud['pages']} pages, flagged={aud['flagged_count']}")
            else:
                check(label, False, r.stderr.strip() or r.stdout.strip())

        # 5. Full book_builder primitive exercise
        bb.set_case_dir(en_case)
        _make_sample_img(en_case / "scans" / "portrait.png", size=(420, 700))
        _make_sample_img(en_case / "scans" / "award.png", size=(300, 300))
        _make_sample_img(en_case / "history_assets" / "banner.png", size=(1200, 450))
        crop_dir = tmp / "crops"
        S = bb.make_styles("#3E5566")
        showcase_pdf = en_case / "exports" / "Engine_Showcase.pdf"

        story = [
            Spacer(1, 16 * mm),
            Paragraph("ENGINE SELF-TEST", S["cover_kicker"]),
            Paragraph("All Primitives Verification", S["cover_title"]),
            PageBreak(),
            bb.gallery_plate(
                S, crop_dir, "Primary scan", "Sample highlighted row.", "Ref 1", "scans/sample_scan.png",
                crop_box=(0.05, 0.05, 0.95, 0.95), max_h_mm=58, tag="p1",
                highlight_boxes=(0.08, 0.35, 0.92, 0.55), transcription="Verbatim sample excerpt.", pad_bottom_px=12,
            ),
            bb.gallery_plate_side(
                S, crop_dir, "Portrait record", "Side-by-side layout for tall scans.", "scans/portrait.png",
                img_w_mm=56, max_h_mm=72, tag="side1", transcription="Side transcription quote.",
            ),
            bb.gallery_plate_pair(
                S, crop_dir,
                ("Left folio", "", "", "scans/sample_scan.png", None, 48, False, "pair_l"),
                ("Right folio", "", "", "scans/sample_scan.png", None, 48, True, "pair_r"),
                kicker="Paired spreads", shared_caption="Unified caption below paired scans.",
            ),
            PageBreak(),
            bb.make_convergence_graph(
                "Convergence graph",
                "Two parallel lineages meeting across generations",
                {
                    "years": ["1780", "1850", "1910", "1950"],
                    "shared_left": {"line1": "Origin", "line2": "Parish A"},
                    "shared_right": {"line1": "Union", "line2": "1950", "line3": "Town B"},
                    "between_notes": [{"after_col": 1, "text": "archival gap"}],
                    "dashed_after_col": 1,
                    "top_lane": {"label": "Line A", "sub": "Region A", "nodes": [{"top": "A1", "bot": "1780", "solid": False}, {"top": "A2", "bot": "1850", "solid": False}, {"top": "A3", "bot": "1910", "solid": True}, {"top": "A4", "bot": "1950", "solid": True}]},
                    "bot_lane": {"label": "Line B", "sub": "Region B", "nodes": [{"top": "B1", "bot": "1780", "solid": False}, {"top": "B2", "bot": "1850", "solid": False}, {"top": "B3", "bot": "1910", "solid": True}, {"top": "B4", "bot": "1950", "solid": True}]},
                },
            ),
            Spacer(1, 4 * mm),
            bb.make_migration_map(
                pins=[
                    {"id": "a", "label": "Krakow", "years": "1890", "lon": 19.94, "lat": 50.06, "dx": 0, "dy": 10},
                    {"id": "b", "label": "Chicago", "years": "1912", "lon": -87.63, "lat": 41.88, "dx": 0, "dy": 10, "dest": True},
                ],
                routes=[{"from_id": "a", "to_id": "b", "curve_dy": 18}],
                title="Transatlantic diaspora map",
                subtitle="Global auto-fitted graticule projection",
                map_caption="Auto mode",
                height=165.0,
            ),
            Spacer(1, 4 * mm),
            bb.medals_showcase(
                S, crop_dir, "Honors gallery", "Verified family awards",
                [{"name": "Honor One", "recipients": "Ancestor A (1944)", "img": "scans/award.png", "tag": "a1"}],
            ),
            PageBreak(),
        ]
        story.extend(
            bb.render_history_prologue(
                S,
                {
                    "id": "smoke_hist",
                    "kicker": "CHAPTER ONE · HISTORICAL CONTEXT",
                    "title": "Sample Historical Prologue",
                    "subtitle": "Region, 1900–1925",
                    "paragraphs": [
                        "This synthetic historical prologue verifies the full-bleed 210 mm hero banner, crisp vector map callout pins, and unified 9.9 pt editorial typography on clean white paper without visual clutter or margin bleed gaps. Real prologues describe the everyday landscape, agrarian or urban economy, parish administration, and trade routes that shaped how families lived in that region.",
                        "A second paragraph models typical documentary depth, describing how census revisions, parish metrics, land registries, and regional newspapers allow historians to reconstruct daily life without projecting later myths backward onto earlier generations. Keeping historical context in a dedicated opening page ensures the family narrative remains uncluttered and transparent.",
                        "A third paragraph illustrates how regional border shifts, rail expansion, military conscription, and seasonal migration connected small rural parishes to broader European and global currents. Together with the equal-height cards below, the page reaches balanced editorial composition while preserving generous minimalist margins.",
                    ],
                    "myth_fact": {"title": "MYTH & FACT", "text": "A calm, sourced historical clarification demonstrating matched card height alongside the contemporary global context column on the right."},
                    "meanwhile": {"title": "MEANWHILE · 1910", "text": "Contemporary global scientific, cultural, and historical milestones placing the ancestral era on a wider timeline."},
                    "image": {
                        "path": "history_assets/banner.png",
                        "banner_h_mm": 62,
                        "crop_y": 0.5,
                        "callouts": [{"label": "Village A", "rx": 0.45, "ry": 0.5, "dx": 10, "dy": 6, "primary": True}],
                        "caption": "Synthetic public-domain banner.",
                    },
                    "sources_footer": "Sources: Synthetic academic encyclopedia.",
                },
                crop_dir,
            )
        )
        doc = SimpleDocTemplate(
            str(showcase_pdf), pagesize=A4,
            leftMargin=bb.MARGIN_X, rightMargin=bb.MARGIN_X,
            topMargin=bb.MARGIN_TOP, bottomMargin=bb.MARGIN_BOTTOM,
        )
        on_page = bb.make_page_decorator("Engine Showcase")
        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
        aud_show = audit_pdf(showcase_pdf, min_fill=0.65, skip_pages={1})
        check(
            "book_builder showcase PDF",
            showcase_pdf.is_file() and aud_show["pages"] == 4 and aud_show["flagged_count"] == 0,
            f"{aud_show['pages']} pages, flagged={aud_show['flagged_count']}",
        )

        # 6. Auto-derived family tree + GEDCOM round-trip + evidence catalog
        (en_case / "data" / "people.json").write_text(
            json.dumps(
                [
                    {"id": "P0001", "display_name": "Clara Vance", "living_status": "living", "birth_year": 1990},
                    {"id": "P0002", "display_name": "Arthur Vance", "living_status": "deceased", "birth_year": 1955, "death_year": 2020},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        (en_case / "data" / "sources.json").write_text(
            json.dumps(
                [
                    {"id": "S0001", "title": "Civil birth register", "kind": "original_record", "provenance": "Archive", "locator": "f.1"},
                    {"id": "S0002", "title": "Private DNA match list", "kind": "research_report", "provenance": "DNA platform", "locator": "dna/matches.json"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        (en_case / "data" / "claims.json").write_text(
            json.dumps(
                [
                    {
                        "id": "C0001", "source_id": "S0001", "subject_person_ids": ["P0001", "P0002"],
                        "text_as_written": "Clara, daughter of Arthur Vance.",
                        "statement_kind": "source_statement",
                        "normalized_statement": "Arthur Vance is father of Clara Vance.",
                        "locator": "entry 1",
                        "reading_confidence": {"level": "high", "reason": "Typed civil record."},
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        (en_case / "data" / "links.json").write_text(
            json.dumps(
                [
                    {
                        "id": "L0001", "kind": "parent_child", "person_ids": ["P0002", "P0001"],
                        "roles": {"parent": "P0002", "child": "P0001"},
                        "status": "supported", "claim_ids": ["C0001"],
                        "relationship_nature": "biological",
                        "identity_confidence": {"level": "high", "reason": "Direct civil record."},
                        "relationship_confidence": {"level": "high", "reason": "Explicit parentage."},
                        "basis": "Direct civil birth entry.", "conflicts": [],
                        "alternative_search_scope": "Single matching household.", "revisit_if": "Conflicting record emerges.",
                        "assessed_by": "self-test", "assessed_at": "2026-01-01",
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        derived_tree = derive_tree_from_registry(en_case)
        check("auto-derived family tree", len(derived_tree.get("registry", {}).get("generations", [])) == 2)

        ged_path = tmp / "export.ged"
        exp_stats = export_gedcom(en_case, ged_path)
        imp_case = init_mod.init_case("ged-import", lang="en", no_git=True, repo_root=mirror)
        imp_stats = import_gedcom(ged_path, imp_case)
        imp_val = validate_case(imp_case)
        check(
            "GEDCOM export & import round-trip",
            exp_stats["individuals"] == 2 and imp_stats["people_added"] == 2 and imp_stats["links_added"] == 1 and imp_val["exit_code"] == 0,
        )

        cat = build_evidence_catalog(en_case, out_dir=tmp / "ev_db")
        check("evidence catalog export", cat["summary"]["sources"] == 2 and (tmp / "ev_db" / "EVIDENCE_CATALOG.md").is_file())

        # 7. Web atlas builds (EN auto-tree + DNA exclusion + explicit empty books_pdf + stale pruning + UK + PL)
        (en_case / "exports" / "stale_draft.pdf").write_bytes(b"%PDF-1.4 stale")
        build_site(en_case)
        build_site(uk_case)
        build_site(pl_case)
        en_html = (en_case / "web" / "index.html").read_text(encoding="utf-8")
        uk_html = (uk_case / "web" / "index.html").read_text(encoding="utf-8")
        pl_html = (pl_case / "web" / "index.html").read_text(encoding="utf-8")
        check(
            "web atlas builds (EN + UK + PL) + DNA & empty books_pdf isolation",
            "Clara Vance" in en_html
            and "Private DNA match list" not in en_html
            and not (en_case / "web" / "books" / "stale_draft.pdf").exists()
            and (en_case / "web" / "tree_explorer.js").is_file()
            and (en_case / "web" / "fonts" / "IBMPlexSans-Regular.ttf").is_file()
            and 'lang="uk"' in uk_html
            and 'lang="pl"' in pl_html,
        )

        # 7b. Regression: childless collateral relative stays in true generation (not Gen I)
        col_case = init_mod.init_case("collateral-gen", lang="en", no_git=True, repo_root=mirror)
        (col_case / "data" / "people.json").write_text(
            json.dumps([
                {"id": "P0001", "display_name": "Descendant", "living_status": "living", "birth_year": 1995},
                {"id": "P0002", "display_name": "Parent", "living_status": "living", "birth_year": 1965},
                {"id": "P0003", "display_name": "Grandparent", "living_status": "deceased", "birth_year": 1935},
                {"id": "P0004", "display_name": "Great-Grandparent", "living_status": "deceased", "birth_year": 1905},
                {"id": "P0005", "display_name": "Childless Great-Uncle", "living_status": "deceased", "birth_year": 1932},
            ]),
            encoding="utf-8",
        )
        (col_case / "data" / "links.json").write_text(
            json.dumps([
                {"id": "L0001", "kind": "parent_child", "person_ids": ["P0002", "P0001"], "roles": {"parent": "P0002", "child": "P0001"}, "status": "supported"},
                {"id": "L0002", "kind": "parent_child", "person_ids": ["P0003", "P0002"], "roles": {"parent": "P0003", "child": "P0002"}, "status": "supported"},
                {"id": "L0003", "kind": "parent_child", "person_ids": ["P0004", "P0003"], "roles": {"parent": "P0004", "child": "P0003"}, "status": "supported"},
                {"id": "L0004", "kind": "parent_child", "person_ids": ["P0004", "P0005"], "roles": {"parent": "P0004", "child": "P0005"}, "status": "supported"},
            ]),
            encoding="utf-8",
        )
        col_gens = derive_tree_from_registry(col_case)["registry"]["generations"]
        gen1_names = {n["name"] for n in col_gens[0]["nodes"]}
        gen3_names = {n["name"] for n in col_gens[2]["nodes"]}
        check(
            "regression: childless great-uncle placed in Gen III (not Gen I)",
            "Childless Great-Uncle" not in gen1_names and "Childless Great-Uncle" in gen3_names,
        )

        # 7c. Regression: GEDCOM preserves childless spouses, DEAT N, and ID gaps
        ged_sp = tmp / "spouses.ged"
        ged_sp.write_text(
            "0 HEAD\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
            "0 @I1@ INDI\n1 NAME Anna /Kowalska/\n1 SEX F\n1 BIRT\n2 DATE 1990\n1 DEAT N\n"
            "0 @I2@ INDI\n1 NAME Jan /Nowak/\n1 SEX M\n1 BIRT\n2 DATE 1988\n"
            "0 @F1@ FAM\n1 HUSB @I2@\n1 WIFE @I1@\n1 MARR\n2 DATE 2015\n0 TRLR\n",
            encoding="utf-8",
        )
        gap_case = init_mod.init_case("ged-gap", lang="en", no_git=True, repo_root=mirror)
        (gap_case / "data" / "people.json").write_text(
            json.dumps([{"id": "P0002", "display_name": "Existing", "living_status": "living"}]), encoding="utf-8"
        )
        sp_stats = import_gedcom(ged_sp, gap_case)
        gap_val = validate_case(gap_case)
        gap_people = json.loads((gap_case / "data" / "people.json").read_text(encoding="utf-8"))
        anna_rec = [p for p in gap_people if p["display_name"] == "Anna Kowalska"][0]
        check(
            "regression: GEDCOM spouses, DEAT N, and ID-gap safety",
            sp_stats["links_added"] == 1 and anna_rec["living_status"] != "deceased" and gap_val["exit_code"] == 0,
        )

        # 8. DNA skill (cluster + max_edge_cm + negative_constraints + segments + cross-platform IBM Plex Sans PDF)
        cl = build_clusters(
            [{"name": "Match A", "total_cm": 54.2}, {"name": "Match B", "total_cm": 31.0}, {"name": "Match C", "total_cm": 3400.0}],
            [
                {"a": "Match A", "b": "Match B", "cm_between": 28.0},
                {"a": "Match A", "b": "Match C", "cm_between": 3400.0},
            ],
            max_edge_cm=400.0,
            negative_constraints=[{"a": "Match B", "b": "Match C", "shared_cm": 0}],
        )
        seg_csv = tmp / "segs.csv"
        seg_csv.write_text(
            "Match,Chromosome,Start,End,cM\nMatch A,chr01,10000000,25000000,14.2\nMatch B,1,15000000,30000000,11.8\n",
            encoding="utf-8",
        )
        ovs = find_overlaps(load_segments_csv(seg_csv), min_cm=7.0)
        dna_md = tmp / "dna_brief.md"
        dna_md.write_text("# Private DNA Brief\n\n## Cluster CL01\n- Check `cases/*/dna/` and *italic*.\n", encoding="utf-8")
        dna_pdf = render_markdown_pdf(dna_md)
        check(
            "DNA skill (cluster, max_edge_cm, normalized segments, IBM Plex PDF)",
            cl["summary"]["clusters"] == 2
            and cl["summary"]["excluded_close_edges"] == 1
            and len(ovs) == 1
            and ovs[0]["chr"] == "1"
            and dna_pdf.is_file(),
        )

        # 9. Lightweight deterministic AI-guardrail evals
        bad_case = init_mod.init_case("eval-bad", lang="en", no_git=True, repo_root=mirror)
        (bad_case / "data" / "people.json").write_text(
            json.dumps([{"id": "P0001", "display_name": "A", "living_status": "deceased"}], indent=2), encoding="utf-8"
        )
        (bad_case / "data" / "claims.json").write_text(
            json.dumps(
                [
                    {
                        "id": "C0001", "source_id": "S9999", "subject_person_ids": ["P0001"],
                        "text_as_written": "x", "statement_kind": "source_statement",
                        "normalized_statement": "x", "locator": "1",
                        "reading_confidence": "95%",
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        bad_val = validate_case(bad_case)
        bad_codes = {it["code"] for it in bad_val["issues"]}
        check(
            "eval: validator catches bad confidence & dangling refs",
            bad_val["exit_code"] == 1 and "numeric_confidence" in bad_codes and "dangling_reference" in bad_codes,
        )

        # Eval: audit_pdf catches raw IDs, AI symbols, green ink, forbidden terms, low fill
        bad_pdf = tmp / "bad_book.pdf"
        green_st = ParagraphStyle("grn", fontName="PlexR", fontSize=10, textColor=colors.HexColor("#108A22"))
        bdoc = SimpleDocTemplate(str(bad_pdf), pagesize=A4)
        bdoc.build([
            Paragraph("Cover", S["cover_title"]),
            PageBreak(),
            Paragraph("Raw ID P0001 → forbidden DNA leak", green_st),
        ])
        bad_aud = audit_pdf(bad_pdf, min_fill=0.65, skip_pages={1}, forbid_terms=["DNA"])
        p2_issues = " ".join(bad_aud["flagged"][0]["issues"]) if bad_aud["flagged"] else ""
        check(
            "eval: audit_pdf catches raw IDs, AI symbols, green ink, forbidden terms & sparse pages",
            all(tok in p2_issues for tok in ("low_fill", "raw_ids", "ai_symbols", "forbidden_term", "green_ink")),
        )

        # Eval: privacy checker catches personal emails and DNA kit IDs
        leak_file = tmp / "leak_sample.md"
        leak_file.write_text("Contact " + "testuser" + "@gmail.com about kit " + "MH-" + "ABCDEF12.\n", encoding="utf-8")
        leak_res = priv_mod.run_checks(repo_root=REPO_ROOT, extra_scan_paths=[str(leak_file)])
        leak_codes = {it["code"] for it in leak_res["issues"]}
        check("eval: privacy catches personal email & DNA kit ID", "personal_email" in leak_codes and "dna_kit_id" in leak_codes)

        # 10. External private workspace init (--dir) + EXIF stripping + opt-in --hide-living
        ext_case = init_mod.init_case(
            "ext-family",
            lang="uk",
            title="Зовнішній архів",
            no_git=True,
            repo_root=mirror,
            external_dir=tmp / "external_family_case",
        )
        check(
            "external case init (--dir)",
            (ext_case / ".gitignore").is_file()
            and (ext_case / "AGENTS.md").is_file()
            and (ext_case / "data" / "format.json").is_file(),
        )

        # EXIF GPS stripping check on exported web JPEG
        exif_src = en_case / "scans" / "gps_photo.jpg"
        im_gps = PILImage.new("RGB", (600, 400), (220, 226, 232))
        ex = im_gps.getexif()
        ex[271] = "TestCamera"
        ex[34853] = {2: (50.0, 27.0, 0.0)}
        im_gps.save(exif_src, "JPEG", exif=ex)
        en_wcfg = json.loads((en_case / "web_config.json").read_text(encoding="utf-8"))
        en_wcfg["gallery"] = [{"id": "gps1", "path": "scans/gps_photo.jpg", "title": "Photo", "year": "1950"}]
        (en_case / "web_config.json").write_text(json.dumps(en_wcfg, indent=2), encoding="utf-8")
        build_site(en_case, out_dir=tmp / "web_full")
        build_site(en_case, out_dir=tmp / "web_public", hide_living=True)
        build_site(en_case, out_dir=tmp / "web_public_pl", lang="pl", hide_living=True)
        with PILImage.open(tmp / "web_full" / "assets" / "gal_gps1.jpg") as clean_im:
            exif_count = len(clean_im.getexif())
        full_html = (tmp / "web_full" / "index.html").read_text(encoding="utf-8")
        pub_html = (tmp / "web_public" / "index.html").read_text(encoding="utf-8")
        pub_pl_html = (tmp / "web_public_pl" / "index.html").read_text(encoding="utf-8")
        ged_pub = tmp / "export_public.ged"
        export_gedcom(en_case, ged_pub, hide_living=True)
        ged_pub_txt = ged_pub.read_text(encoding="utf-8")
        check(
            "family-first default visibility, EXIF strip & opt-in --hide-living (EN + PL)",
            exif_count == 0
            and "Clara Vance" in full_html
            and "Clara Vance" not in pub_html
            and "Living Relative" in pub_html
            and "Żyjący krewny" in pub_pl_html
            and "Clara" not in ged_pub_txt
            and "Living /Relative/" in ged_pub_txt,
        )

        # 11. Pillar 1 Multi-Agent Harness: task locks, atomic patch + rollback, independence_group, chronology, gaps, archives
        lc1 = claim_lock(en_case, "L0001", owner="agent-a", note="checking metric book")
        lc_busy = claim_lock(en_case, "L0001", owner="agent-b")
        lr1 = release_lock(en_case, "L0001", owner="agent-a")
        check("parallel subagent task locks", lc1["ok"] and (not lc_busy["ok"]) and lr1["ok"])

        scan_reg = en_case / "scans" / "metric_1895.png"
        _make_sample_img(scan_reg, size=(900, 600), color=(244, 240, 232))
        f_entry = build_file_entry(en_case, scan_reg, provenance="TsDIAK demo")
        delta_ok = {
            "add_people": [
                {"temp_id": "$gf", "display_name": "Edward Vance", "living_status": "deceased", "sex": "M", "birth_year": 1925, "death_year": 1995, "birth_place": "Lviv"},
            ],
            "add_sources": [
                {
                    "temp_id": "$s_orig",
                    "title": "Parish Birth Register 1925",
                    "kind": "original_record",
                    "provenance": "TsDIAL demo",
                    "locator": "f. 201, op. 4a, spr. 10",
                    "independence_group": "IG_1925_BIRTH",
                    "files": [f_entry],
                }
            ],
            "add_claims": [
                {
                    "temp_id": "$c_orig",
                    "source_id": "$s_orig",
                    "subject_person_ids": ["$gf", "P0002"],
                    "text_as_written": "Arthur, son of Edward Vance, born 1955.",
                    "statement_kind": "source_statement",
                    "normalized_statement": "Edward Vance is father of Arthur Vance.",
                    "locator": "Entry 12",
                    "locator_bbox": [0.08, 0.30, 0.92, 0.46],
                    "reading_confidence": {"level": "high", "reason": "Clear handwriting."},
                }
            ],
            "add_links": [
                {
                    "temp_id": "$l_cand",
                    "kind": "parent_child",
                    "person_ids": ["$gf", "P0002"],
                    "roles": {"parent": "$gf", "child": "P0002"},
                    "status": "candidate",
                    "relationship_nature": "biological",
                    "claim_ids": ["$c_orig"],
                    "identity_confidence": {"level": "medium", "reason": "Awaiting marriage entry."},
                    "relationship_confidence": {"level": "medium", "reason": "Single entry."},
                    "revisit_if": "Check 1950 marriage register.",
                    "assessed_by": "agent-a",
                    "assessed_at": "2026-01-01",
                }
            ],
        }
        pr_dry = apply_patch(en_case, delta_ok, auto_ids=True, dry_run=True)
        pr_ok = apply_patch(en_case, delta_ok, auto_ids=True, dry_run=False)
        before_people = (en_case / "data" / "people.json").read_text(encoding="utf-8")
        pr_bad = apply_patch(
            en_case,
            {
                "add_people": [{"temp_id": "$badp", "display_name": "Impossible", "living_status": "deceased", "birth_year": 2005, "death_year": 1990}],
                "add_links": [{
                    "kind": "parent_child",
                    "person_ids": ["$badp", "P0002"],
                    "roles": {"parent": "$badp", "child": "P0002"},
                    "status": "candidate",
                    "claim_ids": [],
                    "identity_confidence": {"level": "low", "reason": "bad"},
                    "relationship_confidence": {"level": "low", "reason": "bad"},
                    "assessed_by": "test",
                    "assessed_at": "2026-01-01",
                }],
            },
            auto_ids=True,
            dry_run=False,
        )
        after_people = (en_case / "data" / "people.json").read_text(encoding="utf-8")
        bad_patch_codes = {it["code"] for it in pr_bad["validation"]["issues"]}
        check(
            "atomic rodovid patch + temp_id resolution + chronology rollback",
            pr_dry["ok"]
            and (not pr_dry["applied"])
            and pr_ok["ok"]
            and pr_ok["applied"]
            and "$gf" in pr_ok["id_map"]
            and (not pr_bad["ok"])
            and before_people == after_people
            and "impossible_lifespan" in bad_patch_codes
            and "impossible_parent_age" in bad_patch_codes,
        )

        # Eval: independence_group mirror warning
        ig_case = init_mod.init_case("ig-eval", lang="en", no_git=True, repo_root=mirror)
        (ig_case / "data" / "people.json").write_text(
            json.dumps([
                {"id": "P0001", "display_name": "Child A", "living_status": "deceased", "birth_year": 1900},
                {"id": "P0002", "display_name": "Parent A", "living_status": "deceased", "birth_year": 1872},
            ]),
            encoding="utf-8",
        )
        (ig_case / "data" / "sources.json").write_text(
            json.dumps([
                {"id": "S0001", "title": "Original Parish Entry", "kind": "original_record", "provenance": "Archive", "locator": "p.1", "independence_group": "IG_SAME"},
                {"id": "S0002", "title": "Online Index Mirror", "kind": "derivative_index", "provenance": "Index", "locator": "row 1", "independence_group": "IG_SAME"},
            ]),
            encoding="utf-8",
        )
        (ig_case / "data" / "claims.json").write_text(
            json.dumps([
                {"id": "C0001", "source_id": "S0001", "subject_person_ids": ["P0001", "P0002"], "text_as_written": "a", "statement_kind": "source_statement", "normalized_statement": "a", "locator": "1", "reading_confidence": {"level": "high", "reason": "ok"}},
                {"id": "C0002", "source_id": "S0002", "subject_person_ids": ["P0001", "P0002"], "text_as_written": "a", "statement_kind": "source_statement", "normalized_statement": "a", "locator": "1", "reading_confidence": {"level": "high", "reason": "ok"}},
            ]),
            encoding="utf-8",
        )
        (ig_case / "data" / "links.json").write_text(
            json.dumps([
                {
                    "id": "L0001", "kind": "parent_child", "person_ids": ["P0002", "P0001"],
                    "roles": {"parent": "P0002", "child": "P0001"}, "status": "supported",
                    "claim_ids": ["C0001", "C0002"],
                    "identity_confidence": {"level": "high", "reason": "ok"},
                    "relationship_confidence": {"level": "high", "reason": "ok"},
                    "basis": "ok", "conflicts": [], "alternative_search_scope": "ok",
                    "revisit_if": "ok", "assessed_by": "test", "assessed_at": "2026-01-01",
                }
            ]),
            encoding="utf-8",
        )
        ig_val = validate_case(ig_case)
        ig_codes = {it["code"] for it in ig_val["issues"]}
        gap_res = analyze_gaps(en_case)
        arch_fs = check_archive("https://www.familysearch.org/search")
        arch_pn = check_archive("https://pamyat-naroda.ru/heroes/")
        arch_duck = check_archive("https://inspector.duckarchive.com/en")
        arch_svrt = check_archive("https://1914.svrt.ru/")
        arch_gwar = check_archive("https://gwar.mil.ru/")
        check(
            "independence_group warning, gaps blast-radius & archive pacing (Pamyat Naroda, DuckArchive, SVRT; no untrusted GWAR)",
            "single_independence_group" in ig_codes
            and gap_res["summary"]["unproven_links"] >= 1
            and arch_fs["access_mode"] == "browser_session"
            and arch_pn["known"] and arch_pn["id"] == "pamyat_naroda"
            and arch_duck["known"] and arch_duck["id"] == "duckarchive_inspector"
            and arch_svrt["known"] and arch_svrt["id"] == "svrt_ww1"
            and (not arch_gwar["known"]),
        )

        # 12. Pillar 2 Flagship Ukraine / CEE & Diaspora Pack + scan-triage
        j_pod = resolve_jurisdiction("Podolia", year=1895, confession="Orthodox")
        j_gal = resolve_jurisdiction("Lviv", year=1902, confession="Greek-Catholic")
        j_dia = resolve_jurisdiction("Winnipeg", year=1912)
        nv = generate_surname_variants("Ковальський")
        gn = lookup_given_name("Іван")
        pt = generate_patronymic_variants("Петро")
        d19 = convert_date("1896-10-14", "julian")
        d20 = convert_date("1910-03-01", "julian")
        triage = build_triage_strips(scan_reg, tmp / "triage_out", crop_cols=(0.05, 0.50))
        check(
            "Ukraine/CEE pack (jurisdiction, name-variants, Julian/Gregorian, scan-triage)",
            bool(j_pod["matches"])
            and bool(j_gal["matches"])
            and bool(j_dia["matches"])
            and "Kowalski" in nv["polish"]
            and "Ioannes" in gn["by_script"].get("la", [])
            and "filius Petrus" in pt["latin_church_forms"]
            and d19["gregorian"] == "1896-10-26" and d19["offset_days"] == 12
            and d19["dual_pl"] == "14 [26] października 1896"
            and d20["gregorian"] == "1910-03-14" and d20["offset_days"] == 13
            and len(triage["sheets"]) == 1 and Path(triage["sheets"][0]).is_file(),
        )

        # 13. Pillar 3 Scan-to-Book / Scan-to-Web Bridge, quick-book (EN + UK + GEDCOM), Map Halos & EN/UK Kinship
        # Verify Web Atlas exports locator_bbox claim crop into web/assets/
        build_site(en_case, out_dir=tmp / "web_bbox")
        bbox_html = (tmp / "web_bbox" / "index.html").read_text(encoding="utf-8")
        cid_added = pr_ok["id_map"]["$c_orig"]
        check(
            "Web Atlas locator_bbox claim crop export",
            (tmp / "web_bbox" / "assets" / f"claim_{cid_added}.jpg").is_file()
            and f"assets/claim_{cid_added}.jpg" in bbox_html,
        )

        # Verify registry-driven book helpers + plate_from_claim + map uncertainty halo
        reg_book_pdf = tmp / "registry_bridge_test.pdf"
        bb.set_case_dir(en_case)
        rb_story = [
            Paragraph("COVER", S["cover_kicker"]),
            Paragraph("Registry Bridge Test", S["cover_title"]),
            PageBreak(),
            rail_tree_from_registry(en_case),
            Spacer(1, 3 * mm),
            lifespan_chart_from_registry(en_case),
            Spacer(1, 3 * mm),
            bb.make_migration_map(
                pins=[
                    {"id": "pod", "label": "Podolia", "years": "c. 1890", "lon": 27.5, "lat": 48.9, "uncertainty_km": 45, "hyp": True, "dx": 0, "dy": 14},
                    {"id": "kyiv", "label": "Kyiv", "years": "from 1920", "lon": 30.52, "lat": 50.45, "dest": True, "dx": 0, "dy": 12},
                ],
                routes=[{"from_id": "pod", "to_id": "kyiv", "dashed": True, "curve_dy": 16}],
                title="Uncertainty halo test",
                subtitle="Approximate province origin",
                map_caption="Test",
                height=215.0,
            ),
            PageBreak(),
            plate_from_claim(S, tmp / "rb_crops", en_case, cid_added, max_h_mm=56.0),
        ]
        rb_doc = SimpleDocTemplate(
            str(reg_book_pdf), pagesize=A4,
            leftMargin=bb.MARGIN_X, rightMargin=bb.MARGIN_X,
            topMargin=bb.MARGIN_TOP, bottomMargin=bb.MARGIN_BOTTOM,
        )
        rb_doc.build(rb_story, onFirstPage=bb.make_page_decorator("Registry Bridge"), onLaterPages=bb.make_page_decorator("Registry Bridge"))
        rb_aud = audit_pdf(reg_book_pdf, min_fill=0.65, skip_pages={1}, skip_last=True)
        check("registry book helpers + plate_from_claim + map uncertainty halo", reg_book_pdf.is_file() and rb_aud["flagged_count"] == 0)

        # Verify quick-book on GEDCOM + sample-family (EN, UK & PL)
        qb_ged = build_quick_book(ged_path, out_pdf=tmp / "qb_ged.pdf", lang="en")
        qb_en = build_quick_book(demo_dir, out_pdf=tmp / "qb_demo_en.pdf", lang="en") if demo_dir.is_dir() else {"flagged_count": 0, "pages": 3}
        qb_uk = build_quick_book(demo_dir, out_pdf=tmp / "qb_demo_uk.pdf", lang="uk") if demo_dir.is_dir() else {"flagged_count": 0, "pages": 3}
        qb_pl = build_quick_book(demo_dir, out_pdf=tmp / "qb_demo_pl.pdf", lang="pl") if demo_dir.is_dir() else {"flagged_count": 0, "pages": 3}
        check(
            "rodovid quick-book (GEDCOM + EN + UK + PL, 0 audit flags)",
            qb_ged["flagged_count"] == 0 and qb_en["flagged_count"] == 0 and qb_uk["flagged_count"] == 0 and qb_pl["flagged_count"] == 0,
        )

        # Verify EN/UK traditional kinship titles (maternal uncle = вуйко, paternal cousin = стриєчний брат)
        kin_case = init_mod.init_case("kinship-test", lang="uk", no_git=True, repo_root=mirror)
        (kin_case / "data" / "people.json").write_text(
            json.dumps([
                {"id": "P0001", "display_name": "Me", "living_status": "living", "sex": "M"},
                {"id": "P0002", "display_name": "Mother", "living_status": "living", "sex": "F"},
                {"id": "P0003", "display_name": "Father", "living_status": "living", "sex": "M"},
                {"id": "P0004", "display_name": "Maternal Grandfather", "living_status": "deceased", "sex": "M"},
                {"id": "P0005", "display_name": "Maternal Uncle", "living_status": "living", "sex": "M"},
                {"id": "P0006", "display_name": "Paternal Grandfather", "living_status": "deceased", "sex": "M"},
                {"id": "P0007", "display_name": "Paternal Uncle", "living_status": "living", "sex": "M"},
                {"id": "P0008", "display_name": "Paternal Cousin", "living_status": "living", "sex": "M"},
                {"id": "P0009", "display_name": "Maternal Grandfather Alt Record", "living_status": "deceased", "sex": "M"},
                {"id": "P0010", "display_name": "Maternal Great-Grandfather", "living_status": "deceased", "sex": "M"},
            ]),
            encoding="utf-8",
        )
        (kin_case / "data" / "links.json").write_text(
            json.dumps([
                {"id": "L0001", "kind": "parent_child", "person_ids": ["P0002", "P0001"], "roles": {"parent": "P0002", "child": "P0001"}, "status": "supported"},
                {"id": "L0002", "kind": "parent_child", "person_ids": ["P0003", "P0001"], "roles": {"parent": "P0003", "child": "P0001"}, "status": "supported"},
                {"id": "L0003", "kind": "parent_child", "person_ids": ["P0004", "P0002"], "roles": {"parent": "P0004", "child": "P0002"}, "status": "supported"},
                {"id": "L0004", "kind": "parent_child", "person_ids": ["P0004", "P0005"], "roles": {"parent": "P0004", "child": "P0005"}, "status": "candidate"},
                {"id": "L0005", "kind": "parent_child", "person_ids": ["P0006", "P0003"], "roles": {"parent": "P0006", "child": "P0003"}, "status": "supported"},
                {"id": "L0006", "kind": "parent_child", "person_ids": ["P0006", "P0007"], "roles": {"parent": "P0006", "child": "P0007"}, "status": "supported"},
                {"id": "L0007", "kind": "parent_child", "person_ids": ["P0007", "P0008"], "roles": {"parent": "P0007", "child": "P0008"}, "status": "supported"},
                {"id": "L0008", "kind": "identity", "person_ids": ["P0004", "P0009"], "roles": {"target": "P0004"}, "status": "candidate"},
                {"id": "L0009", "kind": "parent_child", "person_ids": ["P0010", "P0009"], "roles": {"parent": "P0010", "child": "P0009"}, "status": "supported"},
            ]),
            encoding="utf-8",
        )
        k_vuyko = find_kinship_path(kin_case, "P0001", "P0005")
        k_stryi = find_kinship_path(kin_case, "P0001", "P0008")
        k_ident = find_kinship_path(kin_case, "P0001", "P0010")
        check(
            "EN/UK/PL kinship titles (вуйко, Wuj, стриєчний/stryjeczny brat), identity bridge & weakest-link tracer",
            k_vuyko["connected"]
            and k_vuyko["label"]["en"] == "Maternal uncle"
            and "Вуйко" in k_vuyko["label"]["uk"]
            and "Wuj" in k_vuyko["label"]["pl"]
            and k_vuyko["weakest_link"]["status"] == "candidate"
            and k_stryi["connected"]
            and "Стриєчний брат" in k_stryi["label"]["uk"]
            and "Brat stryjeczny" in k_stryi["label"]["pl"]
            and k_ident["connected"]
            and k_ident["label"]["en"] == "Great-grandfather"
            and k_ident["label"]["uk"] == "Прадід"
            and k_ident["weakest_link"]["link_id"] == "L0008"
            and k_ident["weakest_link"]["status"] == "candidate",
        )

    print(f"\nSELF-TEST SUMMARY: {len(failures)} failure(s).")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--strict-main", action="store_true", help="Enforce public-main privacy checks")
    args = p.parse_args(argv)
    return run_self_test(strict_main=args.strict_main)


if __name__ == "__main__":
    raise SystemExit(main())
