#!/usr/bin/env python
"""
Svony Studio - Theme Lint Check Script
Run this as a pre-commit hook or build step to enforce theme token usage.

Usage:
    python scripts/theme_lint_check.py [--strict] [path]

Exit codes:
    0 = No violations
    1 = Violations found (in strict mode)
"""
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.theme.lint_rules import lint_directory, LintResult


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Check for hardcoded colors/fonts in Svony Studio code"
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=str(project_root / "src"),
        help="Directory to lint (default: src/)"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with error code on violations"
    )
    parser.add_argument(
        "--fix",
        action="store_true", 
        help="Show fix suggestions"
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("SVONY STUDIO THEME LINT CHECK")
    print("=" * 60)
    print(f"Scanning: {args.path}")
    print()
    
    result = lint_directory(args.path, extensions={".py"})
    
    print(result.report())
    
    if args.fix and not result.passed:
        print("\n--- Fix Suggestions ---")
        from src.theme.lint_rules import suggest_fix
        for v in result.violations[:10]:  # Limit to first 10
            print(f"\n{v.filepath}:{v.line_number}")
            print(f"  {suggest_fix(v)}")
        if len(result.violations) > 10:
            print(f"\n... and {len(result.violations) - 10} more violations")
    
    if args.strict and not result.passed:
        print("\n❌ Build failed due to theme lint violations")
        print("Fix violations or add files to ALLOWED_PATHS in lint_rules.py")
        sys.exit(1)
    
    if result.passed:
        print("\n✓ All checks passed!")
    
    sys.exit(0)


if __name__ == "__main__":
    main()
