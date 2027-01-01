#!/usr/bin/env python3
"""
rodovid-studio — Unified command-line interface.

Commands:
    rodovid init [<slug>] [--dir <path>] [--lang en|uk|pl] [--title "..."]
    rodovid validate <case_dir> [--hashes] [--json]
    rodovid hash-scan <case_dir> <scan_path> [--provenance "..."]
    rodovid evidence-catalog <case_dir> [--out ...] [--json]
    rodovid patch <case_dir> <delta.json> [--auto-ids] [--dry-run] [--json]
    rodovid lock claim|release|list <case_dir> ...
    rodovid gaps <case_dir> [--json]
    rodovid archives check|list ...
    rodovid jurisdiction --region <place> [--year YYYY] [--confession ...] [--json]
    rodovid name-variants <surname> [--given ...] [--patronymic ...] [--json]
    rodovid dates <YYYY-MM-DD> [--from julian|gregorian] [--json]
    rodovid scan-triage <input> --out <dir> [--crop-cols x0,x1] [--json]
    rodovid quick-book <gedcom_or_case> [--lang en|uk|pl] [--out ...] [--hide-living]
    rodovid audit-pdf <pdf_path...> [--min-fill 0.65] [--forbid ...] [--json]
    rodovid build-site <case_dir> [--lang ...] [--out ...] [--no-pdfs] [--hide-living]
    rodovid gedcom export|import ...
    rodovid kinship <case_dir> <from_id> <to_id> [--json]
    rodovid dna-cluster|dna-segments|dna-report ...
    rodovid check-privacy [--strict-main] [--ref ...] [--json]
    rodovid install-hooks [--force]
    rodovid self-test [--strict-main]
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def _print_help() -> None:
    print(__doc__.strip())


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        _print_help()
        return 0

    cmd, rest = args[0], args[1:]

    if cmd == "init":
        from engine.init_case import main as fn
    elif cmd == "validate":
        from skills.registry.validator import main as fn
    elif cmd == "hash-scan":
        from skills.registry.hash_scan import main as fn
    elif cmd == "evidence-catalog":
        from skills.registry.evidence_catalog import main as fn
    elif cmd == "patch":
        from skills.research.patch import main as fn
    elif cmd == "lock":
        from skills.research.locks import main as fn
    elif cmd == "gaps":
        from skills.research.gaps import main as fn
    elif cmd == "archives":
        from skills.research.archives import main as fn
    elif cmd == "jurisdiction":
        from skills.research.cee_archives import main as fn
    elif cmd == "name-variants":
        from skills.research.name_variants import main as fn
    elif cmd == "dates":
        from skills.research.dates import main as fn
    elif cmd == "scan-triage":
        from skills.research.paleography import main as fn
    elif cmd == "quick-book":
        from skills.book_builder.quick_book import main as fn
    elif cmd == "build-site":
        from skills.web_atlas.build_site import main as fn
    elif cmd == "audit-pdf":
        from skills.book_builder.audit_pdf import main as fn
    elif cmd == "gedcom":
        from skills.family_tree.gedcom import main as fn
    elif cmd == "kinship":
        from skills.family_tree.kinship import main as fn
    elif cmd == "dna-cluster":
        from skills.dna.cluster import main as fn
    elif cmd == "dna-segments":
        from skills.dna.segments import main as fn
    elif cmd == "dna-report":
        from skills.dna.report import main as fn
    elif cmd == "check-privacy":
        from engine.privacy import main as fn
    elif cmd == "install-hooks":
        from engine.hooks import main as fn
    elif cmd == "self-test":
        from engine.self_test import main as fn
    else:
        print(f"Unknown command: {cmd}\n", file=sys.stderr)
        _print_help()
        return 2

    return int(fn(rest))


if __name__ == "__main__":
    raise SystemExit(main())
