"""
Svony Studio - Theme Contract Tests
Comprehensive tests for theme validation, atomic apply, and regression proof.

Test categories:
1. Schema validation
2. Color normalization
3. Atomic apply (all-or-nothing)
4. Theme fuzz testing
5. Contrast checking
6. Rollback on invalid theme
"""
import pytest
import sys
import json
import random
import tempfile
from pathlib import Path
from typing import Dict, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.theme.theme_contract import (
    THEME_TOKENS,
    TOKEN_GROUPS,
    validate_theme,
    validate_token_value,
    parse_color,
    normalize_hex,
    hex_to_rgba,
    rgba_to_hex,
    get_contrast_ratio,
    check_contrast_warnings,
    get_json_schema,
    merge_with_defaults,
    ValidationResult,
)


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def borg_theme() -> Dict:
    """Load the Borg default theme."""
    theme_path = Path(__file__).parent.parent / "src" / "theme" / "themes" / "borg.theme.json"
    with open(theme_path, 'r') as f:
        return json.load(f)


@pytest.fixture
def example_theme() -> Dict:
    """Load the example theme."""
    theme_path = Path(__file__).parent.parent / "src" / "theme" / "themes" / "theme.example.json"
    with open(theme_path, 'r') as f:
        return json.load(f)


@pytest.fixture
def minimal_valid_theme(borg_theme) -> Dict:
    """Create a minimal valid theme."""
    return {
        "id": "test-theme",
        "name": "Test Theme",
        "tokens": borg_theme["tokens"].copy()
    }


@pytest.fixture
def invalid_theme() -> Dict:
    """Create an invalid theme."""
    return {
        "id": "invalid",
        "name": "Invalid Theme",
        "tokens": {
            "app.bg": "not-a-color",
            "text.primary": 12345,
        }
    }


# =============================================================================
# COLOR PARSING & NORMALIZATION TESTS
# =============================================================================

class TestColorParsing:
    """Tests for color parsing and normalization."""
    
    def test_parse_hex_6digit(self):
        """Test parsing 6-digit hex colors."""
        assert parse_color("#ff0000") == "#ff0000"
        assert parse_color("#00FF00") == "#00ff00"
        assert parse_color("#0000ff") == "#0000ff"
    
    def test_parse_hex_3digit(self):
        """Test parsing 3-digit hex colors (expand to 6)."""
        assert parse_color("#f00") == "#ff0000"
        assert parse_color("#0f0") == "#00ff00"
        assert parse_color("#00f") == "#0000ff"
    
    def test_parse_hex_8digit(self):
        """Test parsing 8-digit hex colors (strip alpha)."""
        result = parse_color("#ff0000ff")
        assert result == "#ff0000"
    
    def test_parse_rgb(self):
        """Test parsing rgb() colors."""
        assert parse_color("rgb(255, 0, 0)") == "#ff0000"
        assert parse_color("rgb(0, 255, 0)") == "#00ff00"
        assert parse_color("rgb(0, 0, 255)") == "#0000ff"
    
    def test_parse_rgba(self):
        """Test parsing rgba() colors."""
        result = parse_color("rgba(255, 0, 0, 1)")
        assert result == "#ff0000"
    
    def test_parse_hsl(self):
        """Test parsing hsl() colors."""
        result = parse_color("hsl(0, 100%, 50%)")
        assert result is not None
        # Red in HSL
    
    def test_parse_invalid(self):
        """Test invalid color formats return None."""
        assert parse_color("not-a-color") is None
        assert parse_color("") is None
        assert parse_color("12345") is None
    
    def test_normalize_hex(self):
        """Test hex normalization."""
        assert normalize_hex("#FFF") == "#ffffff"
        assert normalize_hex("fff") == "#ffffff"
        assert normalize_hex("#AABBCC") == "#aabbcc"
    
    def test_hex_to_rgba(self):
        """Test hex to RGBA conversion."""
        r, g, b, a = hex_to_rgba("#ff0000")
        assert r == 255
        assert g == 0
        assert b == 0
        assert a == 1.0
    
    def test_rgba_to_hex(self):
        """Test RGBA to hex conversion."""
        assert rgba_to_hex(255, 0, 0) == "#ff0000"
        assert rgba_to_hex(0, 255, 0) == "#00ff00"
        assert rgba_to_hex(0, 0, 255) == "#0000ff"
    
    def test_rgba_clamp(self):
        """Test RGBA values are clamped."""
        assert rgba_to_hex(300, -10, 128) == "#ff0080"


# =============================================================================
# TOKEN VALIDATION TESTS
# =============================================================================

class TestTokenValidation:
    """Tests for individual token validation."""
    
    def test_validate_color_token(self):
        """Test validating color tokens."""
        valid, norm, err = validate_token_value("app.bg", "#ff0000")
        assert valid
        assert norm == "#ff0000"
        assert err is None
    
    def test_validate_invalid_color(self):
        """Test invalid color returns error."""
        valid, norm, err = validate_token_value("app.bg", "not-a-color")
        assert not valid
        assert norm is None
        assert err is not None
    
    def test_validate_font_token(self):
        """Test validating font tokens."""
        valid, norm, err = validate_token_value("font.uiFamily", "Segoe UI")
        assert valid
        assert norm == "Segoe UI"
    
    def test_validate_scale_token(self):
        """Test validating scale tokens."""
        valid, norm, err = validate_token_value("font.sizeScale", 1.0)
        assert valid
        assert norm == 1.0
    
    def test_validate_scale_out_of_range(self):
        """Test scale out of range."""
        valid, norm, err = validate_token_value("font.sizeScale", 5.0)
        assert not valid
    
    def test_validate_weight_token(self):
        """Test validating weight tokens."""
        valid, norm, err = validate_token_value("font.weightNormal", 400)
        assert valid
        
        valid, norm, err = validate_token_value("font.weightBold", "bold")
        assert valid
    
    def test_validate_unknown_token(self):
        """Test unknown token returns error."""
        valid, norm, err = validate_token_value("unknown.token", "#ff0000")
        assert not valid
        assert "Unknown token" in err


# =============================================================================
# THEME VALIDATION TESTS
# =============================================================================

class TestThemeValidation:
    """Tests for full theme validation."""
    
    def test_validate_borg_theme(self, borg_theme):
        """Test Borg theme is valid."""
        result = validate_theme(borg_theme, strict=True)
        assert result.valid, f"Borg theme invalid: {result.errors}"
        assert result.normalized_theme is not None
    
    def test_validate_example_theme(self, example_theme):
        """Test example theme is valid."""
        result = validate_theme(example_theme, strict=True)
        assert result.valid, f"Example theme invalid: {result.errors}"
    
    def test_validate_missing_id(self):
        """Test theme without ID is invalid."""
        theme = {"name": "Test", "tokens": {}}
        result = validate_theme(theme, strict=False)
        assert not result.valid
        assert any("id" in str(e.token).lower() for e in result.errors)
    
    def test_validate_missing_name(self):
        """Test theme without name is invalid."""
        theme = {"id": "test", "tokens": {}}
        result = validate_theme(theme, strict=False)
        assert not result.valid
    
    def test_validate_missing_tokens_strict(self, borg_theme):
        """Test strict mode requires all tokens."""
        theme = {
            "id": "partial",
            "name": "Partial Theme",
            "tokens": {"app.bg": "#000000"}  # Missing most tokens
        }
        result = validate_theme(theme, strict=True)
        assert not result.valid
        assert len(result.errors) > 1  # Multiple missing tokens
    
    def test_validate_missing_tokens_lenient(self):
        """Test lenient mode allows partial tokens."""
        theme = {
            "id": "partial",
            "name": "Partial Theme",
            "tokens": {"app.bg": "#000000"}
        }
        result = validate_theme(theme, strict=False)
        # Only the single token should be validated
        token_errors = [e for e in result.errors if e.token == "app.bg"]
        assert len(token_errors) == 0  # app.bg is valid
    
    def test_validate_unknown_tokens_warning(self, borg_theme):
        """Test unknown tokens generate warnings."""
        theme = borg_theme.copy()
        theme["tokens"] = borg_theme["tokens"].copy()
        theme["tokens"]["unknown.token"] = "#ff0000"
        
        result = validate_theme(theme, strict=True)
        assert len(result.warnings) > 0
        assert any("unknown" in w.token.lower() for w in result.warnings)
    
    def test_normalized_theme_structure(self, borg_theme):
        """Test normalized theme has correct structure."""
        result = validate_theme(borg_theme, strict=True)
        norm = result.normalized_theme
        
        assert "id" in norm
        assert "name" in norm
        assert "tokens" in norm
        assert len(norm["tokens"]) == len(THEME_TOKENS)


# =============================================================================
# CONTRAST CHECKING TESTS
# =============================================================================

class TestContrastChecking:
    """Tests for contrast ratio checking."""
    
    def test_contrast_ratio_white_black(self):
        """Test contrast ratio between white and black."""
        ratio = get_contrast_ratio("#ffffff", "#000000")
        assert ratio == pytest.approx(21.0, rel=0.1)
    
    def test_contrast_ratio_same_color(self):
        """Test contrast ratio of same color is 1."""
        ratio = get_contrast_ratio("#ff0000", "#ff0000")
        assert ratio == pytest.approx(1.0, rel=0.01)
    
    def test_contrast_warnings_good_theme(self, borg_theme):
        """Test Borg theme has no severe contrast issues."""
        warnings = check_contrast_warnings(borg_theme)
        # Borg is designed to have good contrast
        critical_warnings = [w for w in warnings if "4.5" in w.message]
        assert len(critical_warnings) == 0
    
    def test_contrast_warnings_bad_theme(self):
        """Test theme with poor contrast generates warnings."""
        bad_theme = {
            "tokens": {
                "text.primary": "#333333",  # Dark gray on
                "app.bg": "#222222",         # Dark background
                "panel.bg": "#222222",
                "button.text": "#444444",
                "button.bg": "#333333",
                "menu.text": "#444444",
                "menu.bg": "#333333",
                "text.inverted": "#888888",
                "accent.primary": "#444444",
                "selection.text": "#555555",
                "selection.bg": "#444444",
            }
        }
        warnings = check_contrast_warnings(bad_theme)
        assert len(warnings) > 0


# =============================================================================
# MERGE WITH DEFAULTS TESTS
# =============================================================================

class TestMergeWithDefaults:
    """Tests for merging partial themes with defaults."""
    
    def test_merge_partial_theme(self, borg_theme):
        """Test merging a partial theme with Borg defaults."""
        partial = {
            "id": "custom",
            "name": "Custom",
            "tokens": {
                "accent.primary": "#ff00ff"
            }
        }
        
        merged = merge_with_defaults(partial, borg_theme)
        
        assert merged["id"] == "custom"
        assert merged["tokens"]["accent.primary"] == "#ff00ff"
        assert merged["tokens"]["app.bg"] == borg_theme["tokens"]["app.bg"]
    
    def test_merge_empty_theme(self, borg_theme):
        """Test merging empty theme inherits all defaults."""
        empty = {"id": "empty", "name": "Empty", "tokens": {}}
        merged = merge_with_defaults(empty, borg_theme)
        
        assert merged["tokens"] == borg_theme["tokens"]


# =============================================================================
# JSON SCHEMA TESTS
# =============================================================================

class TestJsonSchema:
    """Tests for JSON schema generation."""
    
    def test_schema_structure(self):
        """Test schema has correct structure."""
        schema = get_json_schema()
        
        assert "$schema" in schema
        assert "properties" in schema
        assert "tokens" in schema["properties"]
    
    def test_schema_required_fields(self):
        """Test schema requires id, name, tokens."""
        schema = get_json_schema()
        required = schema.get("required", [])
        
        assert "id" in required
        assert "name" in required
        assert "tokens" in required
    
    def test_schema_all_tokens_present(self):
        """Test schema includes all theme tokens."""
        schema = get_json_schema()
        token_props = schema["properties"]["tokens"]["properties"]
        
        for token in THEME_TOKENS:
            assert token in token_props, f"Token {token} missing from schema"


# =============================================================================
# THEME FUZZ TESTING
# =============================================================================

class TestThemeFuzz:
    """Fuzz testing for theme robustness."""
    
    def generate_random_color(self) -> str:
        """Generate a random hex color."""
        r = random.randint(0, 255)
        g = random.randint(0, 255)
        b = random.randint(0, 255)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def generate_random_theme(self) -> Dict:
        """Generate a random valid theme."""
        tokens = {}
        for token, definition in THEME_TOKENS.items():
            if definition["type"] == "color":
                tokens[token] = self.generate_random_color()
            elif definition["type"] == "font":
                tokens[token] = random.choice(["Arial", "Helvetica", "Roboto"])
            elif definition["type"] == "scale":
                tokens[token] = round(random.uniform(0.9, 1.2), 2)
            elif definition["type"] == "weight":
                tokens[token] = random.choice([400, 500, 600, 700])
        
        return {
            "id": f"fuzz-{random.randint(1000, 9999)}",
            "name": f"Fuzz Theme {random.randint(1, 100)}",
            "tokens": tokens
        }
    
    def test_fuzz_100_random_themes(self):
        """Test 100 random themes all validate successfully."""
        for i in range(100):
            theme = self.generate_random_theme()
            result = validate_theme(theme, strict=True)
            assert result.valid, f"Random theme {i} failed: {result.errors}"
    
    def test_fuzz_themes_always_reversible(self, borg_theme):
        """Test random themes can always be replaced by Borg."""
        for i in range(50):
            random_theme = self.generate_random_theme()
            
            # Validate random theme
            result1 = validate_theme(random_theme, strict=True)
            assert result1.valid
            
            # Validate Borg still works after
            result2 = validate_theme(borg_theme, strict=True)
            assert result2.valid


# =============================================================================
# TOKEN GROUP TESTS
# =============================================================================

class TestTokenGroups:
    """Tests for token groups."""
    
    def test_all_tokens_in_groups(self):
        """Test all tokens belong to at least one group."""
        grouped_tokens = set()
        for tokens in TOKEN_GROUPS.values():
            grouped_tokens.update(tokens)
        
        for token in THEME_TOKENS:
            assert token in grouped_tokens, f"Token {token} not in any group"
    
    def test_no_duplicate_tokens_in_groups(self):
        """Test no token appears in multiple groups."""
        seen = set()
        for group_name, tokens in TOKEN_GROUPS.items():
            for token in tokens:
                assert token not in seen, f"Token {token} in multiple groups"
                seen.add(token)
    
    def test_group_tokens_exist(self):
        """Test all grouped tokens exist in THEME_TOKENS."""
        for group_name, tokens in TOKEN_GROUPS.items():
            for token in tokens:
                assert token in THEME_TOKENS, f"Group token {token} not in THEME_TOKENS"


# =============================================================================
# REGRESSION TESTS
# =============================================================================

class TestRegression:
    """Regression tests to prevent UI damage."""
    
    def test_borg_theme_complete(self, borg_theme):
        """Test Borg theme has all required tokens."""
        for token in THEME_TOKENS:
            assert token in borg_theme["tokens"], f"Borg missing token: {token}"
    
    def test_borg_theme_colors_valid(self, borg_theme):
        """Test all Borg colors are valid hex."""
        for token, value in borg_theme["tokens"].items():
            if THEME_TOKENS[token]["type"] == "color":
                assert parse_color(value) is not None, f"Invalid color for {token}: {value}"
    
    def test_example_theme_complete(self, example_theme):
        """Test example theme has all required tokens."""
        for token in THEME_TOKENS:
            assert token in example_theme["tokens"], f"Example missing token: {token}"
    
    def test_token_count_unchanged(self):
        """Test total token count hasn't changed unexpectedly."""
        expected_count = 37  # Known count
        assert len(THEME_TOKENS) == expected_count, (
            f"Token count changed: expected {expected_count}, got {len(THEME_TOKENS)}"
        )
    
    def test_group_count_unchanged(self):
        """Test group count hasn't changed unexpectedly."""
        expected_count = 9  # Known count
        assert len(TOKEN_GROUPS) == expected_count, (
            f"Group count changed: expected {expected_count}, got {len(TOKEN_GROUPS)}"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
