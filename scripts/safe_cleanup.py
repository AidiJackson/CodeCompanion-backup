#!/usr/bin/env python3
"""
Safe Cleanup Utility for CodeCompanion

Lists suspected backup/duplicate/test junk files for review.
Does NOT delete anything - only provides a safe list for manual review.

Usage:
    python scripts/safe_cleanup.py [--dry-run] [--format=json]

Environment:
    CC_FEATURE_SAFE_CLEAN=true enables this utility
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Dict
from datetime import datetime


class SafeCleanupAnalyzer:
    """Analyzes files for safe cleanup candidates."""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.excluded_dirs = {
            ".git",
            ".ccenv",
            ".venv",
            "venv",
            "env",
            "__pycache__",
            "node_modules",
            ".npm",
            ".cache",
            ".pytest_cache",
            "data",
            "storage",
            "snapshots",  # Active database/storage dirs
        }
        self.excluded_files = {
            "codecompanion.db",
            "bandit_learning.db",
            "learning_engine.db",
            "cost_governance.db",
            "performance_tracking.db",
            "router_learning.db",
            "project_memory.db",
            "performance_store.db",  # Active databases
        }

    def is_excluded_path(self, path: Path) -> bool:
        """Check if path should be excluded from analysis."""
        # Check if any parent directory is excluded
        for part in path.parts:
            if part in self.excluded_dirs:
                return True

        # Check if filename is excluded
        if path.name in self.excluded_files:
            return True

        # Skip hidden files/dirs (except .bak files which we want to find)
        if path.name.startswith(".") and not path.name.endswith(".bak"):
            return True

        return False

    def find_backup_files(self) -> List[Dict]:
        """Find backup and temporary files."""
        candidates = []

        for path in self.project_root.rglob("*"):
            if self.is_excluded_path(path) or not path.is_file():
                continue

            file_info = {
                "path": str(path.relative_to(self.project_root)),
                "absolute_path": str(path),
                "size_bytes": path.stat().st_size,
                "modified": datetime.fromtimestamp(path.stat().st_mtime).isoformat(),
                "reason": [],
                "risk_level": "low",
            }

            # Check for backup file patterns
            if path.suffix == ".bak":
                file_info["reason"].append("backup_file")

            if path.name.endswith((".tmp", ".temp")):
                file_info["reason"].append("temporary_file")

            if path.suffix in [".diff", ".patch"] and "patch_" in path.name:
                file_info["reason"].append("patch_file")
                file_info["risk_level"] = "medium"  # Patches might be important

            if path.suffix == ".tgz" and "codecompanion" in path.name:
                file_info["reason"].append("archived_package")

            if "test-" in str(path) and path.is_dir():
                file_info["reason"].append("test_directory")

            # Look for duplicate files (same name in different locations)
            if self._looks_like_duplicate(path):
                file_info["reason"].append("potential_duplicate")

            # Only include files that match our criteria
            if file_info["reason"]:
                candidates.append(file_info)

        return candidates

    def _looks_like_duplicate(self, path: Path) -> bool:
        """Check if file looks like a duplicate based on naming patterns."""
        name = path.name.lower()

        # Common duplicate patterns
        duplicate_patterns = [
            "copy",
            "backup",
            "old",
            "orig",
            "duplicate",
            "_2",
            "_copy",
            "_backup",
            "_old",
        ]

        return any(pattern in name for pattern in duplicate_patterns)

    def find_large_files(self, min_size_mb: int = 50) -> List[Dict]:
        """Find unusually large files that might be logs or artifacts."""
        large_files = []
        min_size_bytes = min_size_mb * 1024 * 1024

        for path in self.project_root.rglob("*"):
            if self.is_excluded_path(path) or not path.is_file():
                continue

            if path.stat().st_size > min_size_bytes:
                large_files.append(
                    {
                        "path": str(path.relative_to(self.project_root)),
                        "absolute_path": str(path),
                        "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
                        "size_bytes": path.stat().st_size,
                        "modified": datetime.fromtimestamp(
                            path.stat().st_mtime
                        ).isoformat(),
                        "reason": ["large_file"],
                        "risk_level": "medium",
                    }
                )

        return sorted(large_files, key=lambda x: x["size_bytes"], reverse=True)

    def generate_report(self) -> Dict:
        """Generate comprehensive cleanup analysis report."""
        backup_files = self.find_backup_files()
        large_files = self.find_large_files()

        # Calculate totals
        total_files = len(backup_files) + len(large_files)
        total_size = sum(f["size_bytes"] for f in backup_files + large_files)

        return {
            "analysis_time": datetime.now().isoformat(),
            "project_root": str(self.project_root),
            "summary": {
                "total_candidates": total_files,
                "backup_files": len(backup_files),
                "large_files": len(large_files),
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "total_size_bytes": total_size,
            },
            "candidates": {"backup_files": backup_files, "large_files": large_files},
            "excluded_directories": list(self.excluded_dirs),
            "excluded_files": list(self.excluded_files),
            "disclaimer": "This is a SAFE ANALYSIS ONLY. No files have been deleted. Review all candidates before taking action.",
        }


def main():
    """Main entry point for safe cleanup analysis."""
    parser = argparse.ArgumentParser(description="Safe cleanup file analysis")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Perform analysis only (default behavior)",
    )
    parser.add_argument(
        "--format", choices=["text", "json"], default="text", help="Output format"
    )
    parser.add_argument(
        "--min-size",
        type=int,
        default=50,
        help="Minimum file size in MB for large file detection",
    )

    args = parser.parse_args()

    # Check feature flag
    if not os.getenv("CC_FEATURE_SAFE_CLEAN", "false").lower() == "true":
        print("❌ Safe cleanup utility is disabled")
        print("   Set CC_FEATURE_SAFE_CLEAN=true to enable")
        sys.exit(1)

    # Find project root
    project_root = Path(__file__).parent.parent
    if not project_root.exists():
        print(f"❌ Project root not found: {project_root}")
        sys.exit(1)

    print(f"🔍 Analyzing CodeCompanion project at: {project_root}")
    print("⚠️  SAFE MODE: This tool only lists files - no deletion occurs")
    print()

    # Run analysis
    analyzer = SafeCleanupAnalyzer(project_root)
    report = analyzer.generate_report()

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print_text_report(report)


def print_text_report(report: Dict):
    """Print human-readable text report."""
    print("📊 SAFE CLEANUP ANALYSIS REPORT")
    print("=" * 50)

    summary = report["summary"]
    print(f"Total candidates: {summary['total_candidates']}")
    print(f"Backup files: {summary['backup_files']}")
    print(f"Large files: {summary['large_files']}")
    print(f"Total size: {summary['total_size_mb']} MB")
    print()

    # Backup files
    if report["candidates"]["backup_files"]:
        print("🗂️  BACKUP & DUPLICATE FILES:")
        print("-" * 30)
        for f in report["candidates"]["backup_files"]:
            reasons = ", ".join(f["reason"])
            size_mb = round(f["size_bytes"] / (1024 * 1024), 2)
            risk = f["risk_level"].upper()
            print(f"  [{risk}] {f['path']} ({size_mb} MB) - {reasons}")
        print()

    # Large files
    if report["candidates"]["large_files"]:
        print("📁 LARGE FILES (>50MB):")
        print("-" * 30)
        for f in report["candidates"]["large_files"]:
            print(f"  [MEDIUM] {f['path']} ({f['size_mb']} MB)")
        print()

    # Safe exclusions
    print("✅ SAFELY EXCLUDED:")
    print(f"   Directories: {', '.join(sorted(report['excluded_directories']))}")
    print(f"   Files: {', '.join(sorted(report['excluded_files']))}")
    print()

    print("⚠️  DISCLAIMER:")
    print(report["disclaimer"])
    print()
    print("💡 NEXT STEPS:")
    print("   1. Review each candidate file manually")
    print("   2. Verify files are truly safe to remove")
    print("   3. Use standard file commands to remove if appropriate")
    print("   4. Consider archiving important files instead of deletion")


if __name__ == "__main__":
    main()
