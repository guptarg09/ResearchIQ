"""
reconcile_storage.py — ResearchIQ Storage Reconciliation Tool
=============================================================

Detects inconsistencies between the physical file storage directory and the
PostgreSQL documents table.

Reports:
  1. DB records whose physical file is missing from disk.
  2. Physical files on disk that have no corresponding DB record (orphans).

Default mode: DRY-RUN — reports only, no deletions performed.
Execute mode: Pass --execute to delete orphaned physical files after confirmation.
              DB records are NEVER deleted automatically; they must be handled manually.

Usage (from D:\\ResearchIQ\\backend):
  ..\\.venv\\Scripts\\python.exe scripts/reconcile_storage.py
  ..\\.venv\\Scripts\\python.exe scripts/reconcile_storage.py --execute

Requirements:
  - Run from the backend/ directory, or from the repository root.
  - Reads DATABASE_URL from the .env file (same as the application).
  - No additional dependencies beyond those already in requirements.txt.
"""

import argparse
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Path setup — make app/ importable whether run from backend/ or repo root
# ---------------------------------------------------------------------------
_SCRIPT_DIR = Path(__file__).resolve().parent          # backend/scripts/
_BACKEND_DIR = _SCRIPT_DIR.parent                      # backend/
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

# Now we can import from the application
from app.core.config import settings                   # noqa: E402
from app.db.session import engine                      # noqa: E402
from app.modules.documents.models import Document      # noqa: E402
from app.modules.documents.service import STORAGE_DIR  # noqa: E402
from sqlalchemy import select                          # noqa: E402
from sqlalchemy.orm import Session                     # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_db_file_paths(session: Session) -> set[str]:
    """Return the set of all file_path values stored in the documents table."""
    rows = session.execute(select(Document.file_path)).scalars().all()
    return {p for p in rows if p is not None}


def _walk_storage_files(storage_dir: Path) -> set[str]:
    """
    Recursively walk STORAGE_DIR and return a set of absolute path strings
    for every regular file found.
    """
    found: set[str] = set()
    if not storage_dir.exists():
        return found
    for root, _dirs, files in os.walk(storage_dir):
        for fname in files:
            found.add(str(Path(root) / fname))
    return found


def _print_section(title: str, items: list[str], indent: str = "  ") -> None:
    print(f"\n{'=' * 60}")
    print(f"  {title}  ({len(items)} item{'s' if len(items) != 1 else ''})")
    print(f"{'=' * 60}")
    if items:
        for item in sorted(items):
            print(f"{indent}{item}")
    else:
        print(f"{indent}(none)")


# ---------------------------------------------------------------------------
# Core reconciliation logic
# ---------------------------------------------------------------------------

def reconcile(execute: bool = False) -> None:
    print("\nResearchIQ Storage Reconciliation")
    print("=" * 60)
    print(f"  Storage directory : {STORAGE_DIR}")
    print(f"  Database URL      : {settings.DATABASE_URL[:40]}...")
    print(f"  Mode              : {'EXECUTE (deletions will be performed)' if execute else 'DRY-RUN (no changes)'}")
    print("=" * 60)

    with Session(engine) as session:
        db_paths: set[str] = _load_db_file_paths(session)

    disk_paths: set[str] = _walk_storage_files(STORAGE_DIR)

    # --- Category 1: DB records whose files are missing from disk -----------
    db_paths_normalised = {str(Path(p)) for p in db_paths}
    disk_paths_normalised = {str(Path(p)) for p in disk_paths}

    missing_files: list[str] = sorted(db_paths_normalised - disk_paths_normalised)
    orphaned_files: list[str] = sorted(disk_paths_normalised - db_paths_normalised)

    # --- Summary report -----------------------------------------------------
    _print_section(
        "DB records with MISSING physical files (data loss risk)",
        missing_files,
    )
    _print_section(
        "Physical files with NO DB record (orphaned files)",
        orphaned_files,
    )

    print(f"\n{'=' * 60}")
    print("  SUMMARY")
    print(f"{'=' * 60}")
    print(f"  Total DB document records : {len(db_paths)}")
    print(f"  Total physical files      : {len(disk_paths)}")
    print(f"  Missing files (DB->disk)   : {len(missing_files)}")
    print(f"  Orphaned files (disk->DB)  : {len(orphaned_files)}")

    if not missing_files and not orphaned_files:
        print("\n  [OK] Storage is fully consistent -- no action required.")
        return

    # --- Remediation guidance ----------------------------------------------
    if missing_files:
        print(
            "\n  [WARNING] MISSING FILES -- These DB records reference files that no longer exist on disk.\n"
            "     These documents cannot be downloaded. Options:\n"
            "     a) Restore files from backup.\n"
            "     b) Manually delete the DB records (DELETE FROM documents WHERE file_path = '...').\n"
            "     This tool never deletes DB records automatically."
        )

    if orphaned_files:
        print(
            "\n  [WARNING] ORPHANED FILES -- These physical files have no DB record and consume disk space.\n"
            "     They are safe to delete."
        )

    # --- Execute mode: delete orphaned files --------------------------------
    if execute and orphaned_files:
        print("\n" + "=" * 60)
        print("  EXECUTE MODE: Preparing to delete orphaned physical files.")
        print("=" * 60)
        answer = input(
            f"\n  You are about to permanently delete {len(orphaned_files)} orphaned file(s).\n"
            "  This action CANNOT be undone.\n"
            "  Type 'yes' to confirm: "
        ).strip().lower()

        if answer != "yes":
            print("\n  Aborted — no files were deleted.")
            return

        deleted = 0
        errors = 0
        for fpath in orphaned_files:
            try:
                os.remove(fpath)
                print(f"  Deleted: {fpath}")
                deleted += 1
            except OSError as exc:
                print(f"  ERROR deleting {fpath}: {exc}")
                errors += 1

        print(f"\n  Done. Deleted: {deleted}  Errors: {errors}")

    elif execute and not orphaned_files:
        print("\n  Nothing to delete — no orphaned files found.")

    else:
        # Dry-run — instruct how to proceed
        if orphaned_files:
            print(
                "\n  To delete the orphaned files listed above, re-run with the --execute flag:\n"
                f"    ..\\..\\venv\\Scripts\\python.exe {Path(__file__).name} --execute"
            )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "ResearchIQ storage reconciliation tool.\n"
            "Compares physical files in backend/storage/documents/ against "
            "the documents table and reports inconsistencies.\n\n"
            "Default mode is DRY-RUN (no changes). "
            "Pass --execute to delete orphaned files after confirmation."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        default=False,
        help=(
            "Delete orphaned physical files that have no DB record. "
            "Requires interactive confirmation. DB records are never deleted."
        ),
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    reconcile(execute=args.execute)
