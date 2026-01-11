"""
Svony Studio - Theme Contract
JSON schema definition + validation for theme tokens.

All UI theming must flow through this contract.
"""
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
import re
import json

# =============================================================================
# TOKEN DEFINITIONS - Complete coverage of all theme tokens
# =============================================================================

THEME_TOKENS = {
    # Application backgrounds
    "app.bg": {"type": "color", "description": "Main application background"},
    "panel.bg": {"type": "color", "description": "Panel background"},
    "panel.bg2": {"type": "color", "description": "Panel secondary/alternate background"},
    "card.bg": {"type": "color", "description": "Card/container background"},
    "input.bg": {"type": "color", "description": "Input field background"},
    "input.border": {"type": "color", "description": "Input field border"},
    "divider": {"type": "color", "description": "Divider/separator lines"},
    
    # Text colors
    "text.primary": {"type": "color", "description": "Primary text color"},
    "text.secondary": {"type": "color", "description": "Secondary text color"},
    "text.muted": {"type": "color", "description": "Muted/disabled text"},
    "text.inverted": {"type": "color", "description": "Inverted text (on accent bg)"},
    "text.accent": {"type": "color", "description": "Accent colored text"},
    "text.disabled": {"type": "color", "description": "Disabled text color"},
    
    # Button colors
    "button.bg": {"type": "color", "description": "Button background"},
    "button.bgHover": {"type": "color", "description": "Button hover background"},
    "button.bgActive": {"type": "color", "description": "Button active/pressed background"},
    "button.border": {"type": "color", "description": "Button border color"},
    "button.text": {"type": "color", "description": "Button text color"},
    "button.textDisabled": {"type": "color", "description": "Disabled button text"},
    
    # Menu colors
    "menu.bg": {"type": "color", "description": "Menu background"},
    "menu.text": {"type": "color", "description": "Menu text color"},
    "menu.textHover": {"type": "color", "description": "Menu item hover text"},
    "menu.textActive": {"type": "color", "description": "Menu item active text"},
    
    # Toolbar colors
    "toolbar.bg": {"type": "color", "description": "Toolbar background"},
    "toolbar.icon": {"type": "color", "description": "Toolbar icon color"},
    
    # Accent colors
    "accent.primary": {"type": "color", "description": "Primary accent color"},
    "accent.secondary": {"type": "color", "description": "Secondary accent color"},
    "accent.glow": {"type": "color", "description": "Accent glow effect color"},
    "accent.border": {"type": "color", "description": "Accent border color"},
    
    # Status colors
    "status.success": {"type": "color", "description": "Success state color"},
    "status.warn": {"type": "color", "description": "Warning state color"},
    "status.error": {"type": "color", "description": "Error state color"},
    "status.info": {"type": "color", "description": "Info state color"},
    
    # Focus/Selection
    "focus.ring": {"type": "color", "description": "Focus ring color"},
    "selection.bg": {"type": "color", "description": "Selection background"},
    "selection.text": {"type": "color", "description": "Selection text color"},
    
    # Font settings
    "font.uiFamily": {"type": "font", "description": "UI font family"},
    "font.monoFamily": {"type": "font", "description": "Monospace font family"},
    "font.sizeScale": {"type": "scale", "description": "Font size scale (0.9-1.2)"},
    "font.weightNormal": {"type": "weight", "description": "Normal font weight"},
    "font.weightBold": {"type": "weight", "description": "Bold font weight"},
}

# Token groups for UI organization
TOKEN_GROUPS = {
    "backgrounds": ["app.bg", "panel.bg", "panel.bg2", "card.bg", "input.bg", "input.border", "divider"],
    "text": ["text.primary", "text.secondary", "text.muted", "text.inverted", "text.accent", "text.disabled"],
    "buttons": ["button.bg", "button.bgHover", "button.bgActive", "button.border", "button.text", "button.textDisabled"],
    "menus": ["menu.bg", "menu.text", "menu.textHover", "menu.textActive"],
    "toolbar": ["toolbar.bg", "toolbar.icon"],
    "accents": ["accent.primary", "accent.secondary", "accent.glow", "accent.border"],
    "status": ["status.success", "status.warn", "status.error", "status.info"],
    "selection": ["focus.ring", "selection.bg", "selection.text"],
    "fonts": ["font.uiFamily", "font.monoFamily", "font.sizeScale", "font.weightNormal", "font.weightBold"],
}

# =============================================================================
# COLOR VALIDATION & NORMALIZATION
# =============================================================================

HEX_PATTERN = re.compile(r'^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$')
RGBA_PATTERN = re.compile(r'^rgba?\s*\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*([\d.]+))?\s*\)$')
HSLA_PATTERN = re.compile(r'^hsla?\s*\(\s*(\d{1,3})\s*,\s*(\d{1,3})%\s*,\s*(\d{1,3})%\s*(?:,\s*([\d.]+))?\s*\)$')


def normalize_hex(value: str) -> str:
    """Normalize hex color to 6-digit lowercase format."""
    value = value.strip().lower()
    if not value.startswith('#'):
        value = '#' + value
    
    # Expand 3-digit hex
    if len(value) == 4:
        value = '#' + value[1]*2 + value[2]*2 + value[3]*2
    
    # Strip alpha from 8-digit hex (convert to 6)
    if len(value) == 9:
        value = value[:7]
    
    return value


def hex_to_rgba(hex_color: str) -> tuple:
    """Convert hex to RGBA tuple."""
    hex_color = normalize_hex(hex_color)
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    a = 1.0
    if len(hex_color) == 9:
        a = int(hex_color[7:9], 16) / 255.0
    return (r, g, b, a)


def rgba_to_hex(r: int, g: int, b: int, a: float = 1.0) -> str:
    """Convert RGBA to hex string."""
    r = max(0, min(255, int(r)))
    g = max(0, min(255, int(g)))
    b = max(0, min(255, int(b)))
    if a < 1.0:
        a = max(0, min(1, a))
        return f'#{r:02x}{g:02x}{b:02x}{int(a * 255):02x}'
    return f'#{r:02x}{g:02x}{b:02x}'


def parse_color(value: str) -> Optional[str]:
    """
    Parse and normalize a color value to canonical hex format.
    Accepts: #RGB, #RRGGBB, #RRGGBBAA, rgb(), rgba(), hsl(), hsla()
    Returns: Normalized #rrggbb or None if invalid.
    """
    if not isinstance(value, str):
        return None
    
    value = value.strip()
    
    # Hex format
    if HEX_PATTERN.match(value):
        return normalize_hex(value)
    
    # RGB/RGBA format
    rgba_match = RGBA_PATTERN.match(value)
    if rgba_match:
        r, g, b = int(rgba_match.group(1)), int(rgba_match.group(2)), int(rgba_match.group(3))
        a = float(rgba_match.group(4)) if rgba_match.group(4) else 1.0
        return rgba_to_hex(r, g, b, a)
    
    # HSL/HSLA format - convert to RGB
    hsla_match = HSLA_PATTERN.match(value)
    if hsla_match:
        h = int(hsla_match.group(1)) / 360
        s = int(hsla_match.group(2)) / 100
        l = int(hsla_match.group(3)) / 100
        a = float(hsla_match.group(4)) if hsla_match.group(4) else 1.0
        
        # HSL to RGB conversion
        if s == 0:
            r = g = b = int(l * 255)
        else:
            def hue_to_rgb(p, q, t):
                if t < 0: t += 1
                if t > 1: t -= 1
                if t < 1/6: return p + (q - p) * 6 * t
                if t < 1/2: return q
                if t < 2/3: return p + (q - p) * (2/3 - t) * 6
                return p
            
            q = l * (1 + s) if l < 0.5 else l + s - l * s
            p = 2 * l - q
            r = int(hue_to_rgb(p, q, h + 1/3) * 255)
            g = int(hue_to_rgb(p, q, h) * 255)
            b = int(hue_to_rgb(p, q, h - 1/3) * 255)
        
        return rgba_to_hex(r, g, b, a)
    
    return None


def validate_font(value: str) -> bool:
    """Validate font family string."""
    if not isinstance(value, str):
        return False
    return len(value.strip()) > 0


def validate_scale(value: Union[int, float]) -> bool:
    """Validate font size scale (0.9-1.2)."""
    try:
        v = float(value)
        return 0.5 <= v <= 2.0
    except (ValueError, TypeError):
        return False


def validate_weight(value: Union[int, str]) -> bool:
    """Validate font weight (100-900 or named)."""
    if isinstance(value, int):
        return 100 <= value <= 900
    if isinstance(value, str):
        return value.lower() in ['normal', 'bold', 'lighter', 'bolder']
    return False


# =============================================================================
# THEME VALIDATION
# =============================================================================

@dataclass
class ValidationError:
    """Represents a theme validation error."""
    token: str
    message: str
    value: Any = None


@dataclass  
class ValidationResult:
    """Result of theme validation."""
    valid: bool
    errors: List[ValidationError] = field(default_factory=list)
    warnings: List[ValidationError] = field(default_factory=list)
    normalized_theme: Optional[Dict] = None


def validate_token_value(token: str, value: Any) -> tuple:
    """
    Validate a single token value.
    Returns: (is_valid, normalized_value, error_message)
    """
    if token not in THEME_TOKENS:
        return (False, None, f"Unknown token: {token}")
    
    token_def = THEME_TOKENS[token]
    token_type = token_def["type"]
    
    if token_type == "color":
        normalized = parse_color(value)
        if normalized is None:
            return (False, None, f"Invalid color format: {value}")
        return (True, normalized, None)
    
    elif token_type == "font":
        if validate_font(value):
            return (True, value.strip(), None)
        return (False, None, f"Invalid font family: {value}")
    
    elif token_type == "scale":
        if validate_scale(value):
            return (True, float(value), None)
        return (False, None, f"Invalid scale (must be 0.5-2.0): {value}")
    
    elif token_type == "weight":
        if validate_weight(value):
            return (True, value, None)
        return (False, None, f"Invalid font weight: {value}")
    
    return (False, None, f"Unknown token type: {token_type}")


def validate_theme(theme: Dict, strict: bool = True) -> ValidationResult:
    """
    Validate a theme dictionary against the contract.
    
    Args:
        theme: Theme dictionary with token values
        strict: If True, all tokens must be present
    
    Returns:
        ValidationResult with validation status and normalized theme
    """
    errors = []
    warnings = []
    normalized = {}
    
    # Check required metadata
    if "id" not in theme:
        errors.append(ValidationError("id", "Theme must have an 'id' field"))
    elif not isinstance(theme["id"], str) or not theme["id"].strip():
        errors.append(ValidationError("id", "Theme 'id' must be a non-empty string"))
    else:
        normalized["id"] = theme["id"].strip()
    
    if "name" not in theme:
        errors.append(ValidationError("name", "Theme must have a 'name' field"))
    elif not isinstance(theme["name"], str) or not theme["name"].strip():
        errors.append(ValidationError("name", "Theme 'name' must be a non-empty string"))
    else:
        normalized["name"] = theme["name"].strip()
    
    # Optional metadata
    normalized["description"] = theme.get("description", "")
    normalized["author"] = theme.get("author", "")
    normalized["version"] = theme.get("version", "1.0.0")
    
    # Validate tokens
    tokens = theme.get("tokens", {})
    normalized["tokens"] = {}
    
    for token in THEME_TOKENS:
        if token in tokens:
            is_valid, norm_value, error = validate_token_value(token, tokens[token])
            if is_valid:
                normalized["tokens"][token] = norm_value
            else:
                errors.append(ValidationError(token, error, tokens[token]))
        elif strict:
            errors.append(ValidationError(token, f"Missing required token: {token}"))
    
    # Check for unknown tokens
    for token in tokens:
        if token not in THEME_TOKENS:
            warnings.append(ValidationError(token, f"Unknown token will be ignored: {token}", tokens[token]))
    
    return ValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        normalized_theme=normalized if len(errors) == 0 else None
    )


def get_missing_tokens(theme: Dict) -> List[str]:
    """Get list of missing tokens from a theme."""
    tokens = theme.get("tokens", {})
    return [t for t in THEME_TOKENS if t not in tokens]


def merge_with_defaults(theme: Dict, defaults: Dict) -> Dict:
    """Merge a partial theme with defaults."""
    merged = {
        "id": theme.get("id", defaults.get("id", "custom")),
        "name": theme.get("name", defaults.get("name", "Custom Theme")),
        "description": theme.get("description", ""),
        "author": theme.get("author", ""),
        "version": theme.get("version", "1.0.0"),
        "tokens": {}
    }
    
    default_tokens = defaults.get("tokens", {})
    theme_tokens = theme.get("tokens", {})
    
    for token in THEME_TOKENS:
        if token in theme_tokens:
            merged["tokens"][token] = theme_tokens[token]
        elif token in default_tokens:
            merged["tokens"][token] = default_tokens[token]
    
    return merged


# =============================================================================
# CONTRAST CHECKING (Soft Guardrails)
# =============================================================================

def get_luminance(hex_color: str) -> float:
    """Calculate relative luminance of a color."""
    r, g, b, _ = hex_to_rgba(hex_color)
    
    def adjust(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    
    return 0.2126 * adjust(r) + 0.7152 * adjust(g) + 0.0722 * adjust(b)


def get_contrast_ratio(color1: str, color2: str) -> float:
    """Calculate WCAG contrast ratio between two colors."""
    l1 = get_luminance(color1)
    l2 = get_luminance(color2)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def check_contrast_warnings(theme: Dict) -> List[ValidationError]:
    """
    Check theme for potential contrast issues.
    Returns warnings (non-blocking) for low contrast combinations.
    """
    warnings = []
    tokens = theme.get("tokens", {})
    
    # Critical pairs to check (foreground, background, min_ratio)
    contrast_pairs = [
        ("text.primary", "app.bg", 4.5),
        ("text.primary", "panel.bg", 4.5),
        ("text.secondary", "panel.bg", 3.0),
        ("button.text", "button.bg", 4.5),
        ("menu.text", "menu.bg", 4.5),
        ("text.inverted", "accent.primary", 4.5),
        ("selection.text", "selection.bg", 4.5),
    ]
    
    for fg_token, bg_token, min_ratio in contrast_pairs:
        fg = tokens.get(fg_token)
        bg = tokens.get(bg_token)
        
        if fg and bg:
            ratio = get_contrast_ratio(fg, bg)
            if ratio < min_ratio:
                warnings.append(ValidationError(
                    f"{fg_token}/{bg_token}",
                    f"Low contrast ({ratio:.1f}:1, recommended {min_ratio}:1)",
                    {"foreground": fg, "background": bg, "ratio": ratio}
                ))
    
    return warnings


# =============================================================================
# JSON SCHEMA EXPORT
# =============================================================================

def get_json_schema() -> Dict:
    """Generate JSON Schema for theme validation."""
    token_properties = {}
    
    for token, definition in THEME_TOKENS.items():
        token_type = definition["type"]
        
        if token_type == "color":
            token_properties[token] = {
                "type": "string",
                "description": definition["description"],
                "pattern": "^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$|^rgba?\\(.*\\)$|^hsla?\\(.*\\)$"
            }
        elif token_type == "font":
            token_properties[token] = {
                "type": "string",
                "description": definition["description"],
                "minLength": 1
            }
        elif token_type == "scale":
            token_properties[token] = {
                "type": "number",
                "description": definition["description"],
                "minimum": 0.5,
                "maximum": 2.0
            }
        elif token_type == "weight":
            token_properties[token] = {
                "oneOf": [
                    {"type": "integer", "minimum": 100, "maximum": 900},
                    {"type": "string", "enum": ["normal", "bold", "lighter", "bolder"]}
                ],
                "description": definition["description"]
            }
    
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "$id": "https://svony-studio/theme-contract.json",
        "title": "Svony Studio Theme",
        "description": "Theme definition for Svony Studio UI",
        "type": "object",
        "required": ["id", "name", "tokens"],
        "properties": {
            "id": {
                "type": "string",
                "description": "Unique theme identifier",
                "pattern": "^[a-z][a-z0-9_-]*$"
            },
            "name": {
                "type": "string",
                "description": "Display name for the theme",
                "minLength": 1
            },
            "description": {
                "type": "string",
                "description": "Optional theme description"
            },
            "author": {
                "type": "string",
                "description": "Theme author"
            },
            "version": {
                "type": "string",
                "description": "Theme version",
                "pattern": "^\\d+\\.\\d+\\.\\d+$"
            },
            "tokens": {
                "type": "object",
                "description": "Theme tokens",
                "required": list(THEME_TOKENS.keys()),
                "properties": token_properties,
                "additionalProperties": False
            }
        },
        "additionalProperties": False
    }


def export_schema(filepath: str) -> None:
    """Export JSON schema to file."""
    schema = get_json_schema()
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(schema, f, indent=2)
