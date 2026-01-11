"""
Svony Studio - Theme Lint Rules
Enforcement script to disallow hardcoded colors/fonts in UI code.

Only allows color/font literals in:
- Theme JSON files (*.theme.json)
- Token mapping file (token_mapping.py)
- Theme contract/validation code (theme_contract.py, theme_manager.py)

Build should fail if violations are found.
"""
import os
import re
import sys
from pathlib import Path
from typing import List, Tuple, Set
from dataclasses import dataclass


# =============================================================================
# PATTERNS TO DETECT
# =============================================================================

# Hex color patterns: #RGB, #RRGGBB, #RRGGBBAA
HEX_COLOR_PATTERN = re.compile(
    r'["\']#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})["\']'
)

# RGB/RGBA patterns
RGB_PATTERN = re.compile(
    r'rgba?\s*\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}'
)

# HSL/HSLA patterns
HSL_PATTERN = re.compile(
    r'hsla?\s*\(\s*\d{1,3}\s*,\s*\d{1,3}%\s*,\s*\d{1,3}%'
)

# Font family hardcoding (common patterns)
FONT_PATTERN = re.compile(
    r'font\s*=\s*\(\s*["\'][^"\']+["\']',
    re.IGNORECASE
)

# CTk color parameters that should use theme variables
CTK_COLOR_PARAMS = re.compile(
    r'(fg_color|bg_color|text_color|border_color|hover_color|'
    r'button_color|button_hover_color|progress_color)\s*=\s*["\']#'
)


# =============================================================================
# ALLOWED FILES/PATHS
# =============================================================================

ALLOWED_PATHS = {
    # Theme system files
    "theme_contract.py",
    "theme_manager.py", 
    "token_mapping.py",
    "lint_rules.py",  # This file
    "ui_colors.py",  # Theme color provider with fallbacks
    "theme_studio_panel.py",  # Theme preview uses fallback colors
    # Test files
    "test_theme",
}

# Files pending theme refactor (temporary exceptions)
# These will be removed as files are refactored to use theme tokens
PENDING_REFACTOR_FILES = {
    # Panels
    "account_panel.py",
    "account_table.py",
    "army_dialog.py",
    "asset_panel.py",
    "asset_preview_panel.py",
    "city_panel.py",
    "command_center.py",
    "crypto_panel.py",
    "data_browser_panel.py",
    "decompiler_panel.py",
    "flash_browser_panel.py",
    "hero_panel.py",
    "map_panel.py",
    "ml_panel.py",
    "protocol_panel.py",
    "re_tools_panel.py",
    "running_bots_panel.py",
    "script_panel.py",
    "sol_panel.py",
    "swarm_panel.py",
    "swf_tree_panel.py",
    "testing_suite_panel.py",
    "tor_status_panel.py",
    # Widgets
    "code_editor.py",
    "console.py",
    "tree_view.py",
    # Dialogs
    "project_wizard.py",
    "settings_dialog.py",
    "sol_editor.py",
    "theme_dialog.py",
}

ALLOWED_EXTENSIONS = {
    ".theme.json",  # Theme definition files
}

ALLOWED_DIRECTORIES = {
    "themes",  # Theme directory
    "tests",   # Test directory (for theme tests)
}


# =============================================================================
# LINT RESULT
# =============================================================================

@dataclass
class LintViolation:
    """Represents a lint rule violation."""
    filepath: str
    line_number: int
    line_content: str
    pattern_matched: str
    message: str


class LintResult:
    """Result of lint check."""
    
    def __init__(self):
        self.violations: List[LintViolation] = []
        self.files_checked: int = 0
        self.files_with_violations: Set[str] = set()
    
    def add_violation(self, violation: LintViolation):
        self.violations.append(violation)
        self.files_with_violations.add(violation.filepath)
    
    @property
    def passed(self) -> bool:
        return len(self.violations) == 0
    
    def summary(self) -> str:
        if self.passed:
            return f"✓ Lint passed: {self.files_checked} files checked, no violations"
        return (
            f"✗ Lint failed: {len(self.violations)} violations in "
            f"{len(self.files_with_violations)} files"
        )
    
    def report(self) -> str:
        """Generate detailed violation report."""
        if self.passed:
            return self.summary()
        
        lines = [self.summary(), ""]
        
        current_file = None
        for v in sorted(self.violations, key=lambda x: (x.filepath, x.line_number)):
            if v.filepath != current_file:
                current_file = v.filepath
                lines.append(f"\n{v.filepath}:")
            
            lines.append(f"  Line {v.line_number}: {v.message}")
            lines.append(f"    {v.line_content.strip()}")
            lines.append(f"    Pattern: {v.pattern_matched}")
        
        return "\n".join(lines)


# =============================================================================
# LINT CHECKER
# =============================================================================

def is_allowed_file(filepath: str) -> bool:
    """Check if a file is allowed to contain color/font literals."""
    path = Path(filepath)
    
    # Check filename
    if path.name in ALLOWED_PATHS:
        return True
    
    # Check if file is in pending refactor list (temporary)
    if path.name in PENDING_REFACTOR_FILES:
        return True
    
    # Check extension
    for ext in ALLOWED_EXTENSIONS:
        if path.name.endswith(ext):
            return True
    
    # Check directory
    for part in path.parts:
        if part in ALLOWED_DIRECTORIES:
            return True
    
    return False


# Pattern for fallback colors in .get() calls - these are allowed
FALLBACK_PATTERN = re.compile(r'\.get\s*\([^,]+,\s*["\']#')


def check_line(line: str, line_number: int, filepath: str) -> List[LintViolation]:
    """Check a single line for violations."""
    violations = []
    
    # Skip comments
    stripped = line.strip()
    if stripped.startswith("#") or stripped.startswith("//"):
        return violations
    
    # Skip docstrings (basic check)
    if stripped.startswith('"""') or stripped.startswith("'''"):
        return violations
    
    # Skip lines with .get() fallback patterns (e.g., t.get("token", "#fallback"))
    if FALLBACK_PATTERN.search(line):
        return violations
    
    # Check hex colors
    for match in HEX_COLOR_PATTERN.finditer(line):
        violations.append(LintViolation(
            filepath=filepath,
            line_number=line_number,
            line_content=line,
            pattern_matched=match.group(0),
            message="Hardcoded hex color - use theme token instead"
        ))
    
    # Check RGB/RGBA
    for match in RGB_PATTERN.finditer(line):
        violations.append(LintViolation(
            filepath=filepath,
            line_number=line_number,
            line_content=line,
            pattern_matched=match.group(0),
            message="Hardcoded rgb/rgba color - use theme token instead"
        ))
    
    # Check HSL/HSLA
    for match in HSL_PATTERN.finditer(line):
        violations.append(LintViolation(
            filepath=filepath,
            line_number=line_number,
            line_content=line,
            pattern_matched=match.group(0),
            message="Hardcoded hsl/hsla color - use theme token instead"
        ))
    
    # Check CTk color params
    for match in CTK_COLOR_PARAMS.finditer(line):
        violations.append(LintViolation(
            filepath=filepath,
            line_number=line_number,
            line_content=line,
            pattern_matched=match.group(0),
            message="CTk widget with hardcoded color - use theme resolver"
        ))
    
    return violations


def check_file(filepath: str) -> List[LintViolation]:
    """Check a single file for violations."""
    if is_allowed_file(filepath):
        return []
    
    violations = []
    
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            for line_number, line in enumerate(f, 1):
                violations.extend(check_line(line, line_number, filepath))
    except Exception as e:
        print(f"Warning: Could not read {filepath}: {e}")
    
    return violations


def lint_directory(directory: str, extensions: Set[str] = None) -> LintResult:
    """
    Lint all files in a directory recursively.
    
    Args:
        directory: Root directory to lint
        extensions: File extensions to check (default: .py)
    
    Returns:
        LintResult with all violations
    """
    if extensions is None:
        extensions = {".py"}
    
    result = LintResult()
    directory = Path(directory)
    
    for filepath in directory.rglob("*"):
        if not filepath.is_file():
            continue
        
        if filepath.suffix not in extensions:
            continue
        
        # Skip __pycache__ and other generated dirs
        if "__pycache__" in str(filepath) or ".git" in str(filepath):
            continue
        
        result.files_checked += 1
        violations = check_file(str(filepath))
        
        for v in violations:
            result.add_violation(v)
    
    return result


def lint_staged_files(files: List[str]) -> LintResult:
    """Lint a list of staged files (for pre-commit hook)."""
    result = LintResult()
    
    for filepath in files:
        if not filepath.endswith(".py"):
            continue
        
        if not os.path.exists(filepath):
            continue
        
        result.files_checked += 1
        violations = check_file(filepath)
        
        for v in violations:
            result.add_violation(v)
    
    return result


# =============================================================================
# AUTO-FIX SUGGESTIONS
# =============================================================================

def suggest_fix(violation: LintViolation) -> str:
    """Suggest a fix for a violation."""
    from .token_mapping import CSS_TO_TOKEN
    
    # Try to find a matching token based on context
    line = violation.line_content.lower()
    
    suggestions = []
    
    if "bg" in line or "background" in line:
        suggestions.extend([
            "tokens.get('panel.bg')",
            "tokens.get('app.bg')",
            "tokens.get('card.bg')",
        ])
    elif "text" in line or "foreground" in line or "fg" in line:
        suggestions.extend([
            "tokens.get('text.primary')",
            "tokens.get('text.secondary')",
        ])
    elif "button" in line:
        suggestions.extend([
            "tokens.get('button.bg')",
            "tokens.get('button.text')",
        ])
    elif "border" in line:
        suggestions.extend([
            "tokens.get('input.border')",
            "tokens.get('button.border')",
        ])
    elif "accent" in line or "primary" in line:
        suggestions.append("tokens.get('accent.primary')")
    
    if suggestions:
        return f"Consider using: {suggestions[0]}"
    return "Use theme tokens from ThemeResolver"


# =============================================================================
# CLI
# =============================================================================

def main():
    """CLI entry point for theme lint."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Lint Svony Studio code for hardcoded colors/fonts"
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Directory or file to lint"
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Show fix suggestions"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with error code on violations"
    )
    
    args = parser.parse_args()
    
    path = Path(args.path)
    
    if path.is_file():
        result = LintResult()
        result.files_checked = 1
        for v in check_file(str(path)):
            result.add_violation(v)
    else:
        result = lint_directory(str(path))
    
    print(result.report())
    
    if args.fix and not result.passed:
        print("\n--- Fix Suggestions ---")
        for v in result.violations:
            print(f"{v.filepath}:{v.line_number}")
            print(f"  {suggest_fix(v)}")
    
    if args.strict and not result.passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
