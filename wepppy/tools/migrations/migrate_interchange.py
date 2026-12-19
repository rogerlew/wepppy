#!/usr/bin/env python3
"""
Migrate WEPP runs to generate Parquet interchange files.

This script converts legacy WEPP text output files to Parquet format,
enabling faster queries and modern analytics workflows. It's idempotent
and safe to run multiple times.

Usage:
    python scripts/migrate_interchange.py /path/to/run/directory
    python scripts/migrate_interchange.py /wc1/runs/bi/biogeographic-six
    python scripts/migrate_interchange.py /wc1/runs/bi/biogeographic-six --force
"""

import os
import sys

from wepppy.tools.migrations.interchange import migrate_interchange


def migrate_run_interchange(run_dir: str, force: bool = False) -> bool:
    """Use the same non-destructive migration and pass family as the application."""
    ok, message = migrate_interchange(run_dir, force=force)
    print(message)
    return ok


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Migrate WEPP runs to generate Parquet interchange files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Migrate a run (skip if interchange already exists)
  python scripts/migrate_interchange.py /wc1/runs/bi/biogeographic-six
  
  # Recheck eligibility without replacing existing results
  python scripts/migrate_interchange.py /wc1/runs/bi/biogeographic-six --force
  
  # Process multiple runs
  for run in /wc1/runs/bi/*; do
    python scripts/migrate_interchange.py "$run"
  done
"""
    )
    
    parser.add_argument("run_dir", help="Path to the run directory")
    parser.add_argument("--force", action="store_true", 
                       help="Recheck eligibility without replacing existing results")
    
    args = parser.parse_args()
    
    if not os.path.isdir(args.run_dir):
        print(f"❌ Directory not found: {args.run_dir}")
        sys.exit(1)
    
    if not migrate_run_interchange(args.run_dir, force=args.force):
        sys.exit(1)


if __name__ == "__main__":
    main()
