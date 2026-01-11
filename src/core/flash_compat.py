"""
Flash Player Compatibility Checker and Emulator Integration
Integrates Ruffle WebAssembly emulator, legacy Flash Player detection,
and Flash 11.2 r202 compatibility checking.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class FlashCompatibilityChecker:
    """Checks ActionScript code for Flash Player 11.2 r202 compatibility."""

    FLASH_VERSION = "11.2"
    FLASH_BUILD = "202"

    # Features not available in Flash 11.2
    INCOMPATIBLE_FEATURES = {
        "Vector.<*>": "Vector type parameters (AS3)",
        "flash.utils.Dictionary": "Dictionary class (use Object instead)",
        "flash.net.URLStream": "URLStream class (use URLLoader)",
        "flash.net.SharedObject.preventBackup": "preventBackup property",
        "flash.desktop": "AIR desktop APIs",
        "flash.filesystem": "AIR filesystem APIs",
        "NativeWindow": "AIR native window",
        "NativeApplication": "AIR application APIs",
        "stage3D": "Stage3D APIs (Flash 11.4+)",
        "Context3D": "3D context (Flash 11.4+)",
    }

    # Deprecated features with warnings
    DEPRECATED_FEATURES = {
        "getURL": "Use navigateToURL instead",
        "loadMovie": "Use Loader class instead",
        "attachMovie": "Use addChild instead (AS3)",
        "_root": "Use stage/root reference instead",
        "_global": "Use static class properties instead",
    }

    def __init__(self):
        self.issues: List[Dict] = []

    def check_code(self, code: str, filename: str = "") -> List[Dict]:
        """Check ActionScript code for compatibility issues."""
        self.issues = []

        # Check for incompatible features
        for feature, description in self.INCOMPATIBLE_FEATURES.items():
            if feature in code:
                self.issues.append({
                    "type": "error",
                    "severity": "incompatible",
                    "feature": feature,
                    "description": description,
                    "filename": filename,
                    "line": self._find_line_number(code, feature)
                })

        # Check for deprecated features
        for feature, description in self.DEPRECATED_FEATURES.items():
            if feature in code:
                self.issues.append({
                    "type": "warning",
                    "severity": "deprecated",
                    "feature": feature,
                    "description": description,
                    "filename": filename,
                    "line": self._find_line_number(code, feature)
                })

        # Check for ActionScript version hints
        self._check_as_version(code, filename)

        return self.issues

    def _check_as_version(self, code: str, filename: str):
        """Detect ActionScript version from code patterns."""
        # AS3 indicators
        as3_patterns = [
            r'\bpackage\s+[\w.]+\s*{',
            r'\bpublic\s+class\b',
            r'\bimport\s+flash\.',
            r'\baddEventListener\s*\(',
        ]

        # AS2 indicators
        as2_patterns = [
            r'\bclass\s+\w+\s+extends\b',
            r'\b_root\b',
            r'\battachMovie\s*\(',
            r'\bthis\.onEnterFrame\b',
        ]

        as3_count = sum(1 for p in as3_patterns if re.search(p, code))
        as2_count = sum(1 for p in as2_patterns if re.search(p, code))

        if as2_count > as3_count:
            self.issues.append({
                "type": "info",
                "severity": "info",
                "feature": "ActionScript 2.0",
                "description": "Code appears to be AS2 - verify Flash Player 11 compatibility",
                "filename": filename,
                "line": None
            })

    def _find_line_number(self, code: str, feature: str) -> Optional[int]:
        """Find the line number where a feature appears."""
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            if feature in line:
                return i
        return None

    def format_issues(self, issues: Optional[List[Dict]] = None) -> str:
        """Format issues into a readable string."""
        issues = issues or self.issues
        if not issues:
            return f"✓ No Flash {self.FLASH_VERSION} compatibility issues found."

        result = f"Flash Player {self.FLASH_VERSION} r{self.FLASH_BUILD} Compatibility Report:\n\n"

        errors = [i for i in issues if i["type"] == "error"]
        warnings = [i for i in issues if i["type"] == "warning"]
        info = [i for i in issues if i["type"] == "info"]

        if errors:
            result += f"❌ ERRORS ({len(errors)}):\n"
            for issue in errors:
                line_info = f" (line {issue['line']})" if issue['line'] else ""
                result += f"  • {issue['feature']}{line_info}: {issue['description']}\n"
            result += "\n"

        if warnings:
            result += f"⚠️ WARNINGS ({len(warnings)}):\n"
            for issue in warnings:
                line_info = f" (line {issue['line']})" if issue['line'] else ""
                result += f"  • {issue['feature']}{line_info}: {issue['description']}\n"
            result += "\n"

        if info:
            result += f"ℹ️ INFO ({len(info)}):\n"
            for issue in info:
                result += f"  • {issue['feature']}: {issue['description']}\n"

        return result


class FlashPlayerManager:
    """Manages Flash Player installations and Ruffle emulator."""

    SUPPORTED_PLAYERS = {
        "Flash Player 11": {"version": "11.2.202", "type": "native"},
        "Flash Player Debug": {"version": "11.2.202", "type": "debug"},
        "Ruffle": {"version": "latest", "type": "emulator"},
        "Ruffle (Desktop)": {"version": "latest", "type": "emulator_desktop"},
    }

    def __init__(self):
        self.detected_players = {}
        self._detect_players()

    def _detect_players(self):
        """Detect installed Flash Player versions."""
        self.detected_players = {}

        # Check for Ruffle
        ruffle_paths = [
            Path(r"D:\EvonyToolKit\flash\tools\ruffle"),
            Path(r"D:\EvonyToolKit\flash_toolkit_v2\tools\ruffle"),
            Path(os.path.expanduser("~")) / "Ruffle",
            Path("C:/Ruffle"),
        ]

        for path in ruffle_paths:
            for exe_name in ["ruffle.exe", "ruffle_desktop.exe", "ruffle"]:
                exe = path / exe_name
                if exe.exists():
                    self.detected_players["Ruffle"] = {
                        "path": str(exe),
                        "type": "emulator",
                        "version": self._get_ruffle_version(str(exe))
                    }
                    break

        # Check for standalone Flash Player
        flash_paths = [
            Path(r"C:\Windows\System32\Macromed\Flash"),
            Path(os.environ.get("LOCALAPPDATA", "")) / "Adobe" / "Flash Player",
            Path(r"D:\EvonyToolKit\flash\players"),
        ]

        for path in flash_paths:
            if not path.exists():
                continue
            for player in ["flashplayer.exe", "flashplayerdebugger.exe", "FlashPlayer.exe"]:
                exe = path / player
                if exe.exists():
                    player_type = "debug" if "debug" in player.lower() else "native"
                    self.detected_players[f"Flash Player ({player_type})"] = {
                        "path": str(exe),
                        "type": player_type,
                        "version": "11.2"
                    }

    def _get_ruffle_version(self, ruffle_path: str) -> str:
        """Get Ruffle version string."""
        try:
            result = subprocess.run(
                [ruffle_path, "--version"],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                # Parse version from output
                match = re.search(r'(\d+\.\d+\.\d+)', result.stdout)
                if match:
                    return match.group(1)
        except Exception:
            pass
        return "unknown"

    def get_available_players(self) -> List[str]:
        """Get list of available player names."""
        return list(self.detected_players.keys()) or ["Ruffle (Web)"]

    def run_swf(self, swf_path: str, player: str = "Ruffle") -> bool:
        """Run SWF with specified player."""
        if player == "Ruffle (Web)":
            # Open in Ruffle web demo
            import webbrowser
            webbrowser.open(f"https://ruffle.rs/demo/?url=file:///{swf_path}")
            return True

        if player in self.detected_players:
            player_info = self.detected_players[player]
            try:
                subprocess.Popen([player_info["path"], swf_path])
                return True
            except Exception as e:
                logger.error(f"Failed to run SWF: {e}")
                return False
        return False

    def get_player_info(self, player: str) -> Dict:
        """Get info about a specific player."""
        return self.detected_players.get(player, {})


class AudioPlayer:
    """Simple audio player for extracted SWF sounds."""

    def __init__(self):
        self.current_file = None
        self.is_playing = False
        self._process = None

    def play(self, audio_path: str) -> bool:
        """Play an audio file using system player."""
        if not os.path.exists(audio_path):
            return False

        self.stop()
        self.current_file = audio_path

        try:
            # Try different players based on OS
            if os.name == 'nt':  # Windows
                # Use Windows Media Player or built-in
                os.startfile(audio_path)
                self.is_playing = True
                return True
            else:
                # Linux/Mac - try common players
                for player in ['aplay', 'afplay', 'mpv', 'vlc']:
                    if shutil.which(player):
                        self._process = subprocess.Popen(
                            [player, audio_path],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL
                        )
                        self.is_playing = True
                        return True
        except Exception as e:
            logger.error(f"Audio playback error: {e}")

        return False

    def stop(self):
        """Stop current playback."""
        if self._process:
            try:
                self._process.terminate()
            except Exception:
                pass
        self._process = None
        self.is_playing = False

    def get_audio_files(self, directory: str) -> List[Dict]:
        """Get list of audio files in directory with metadata."""
        audio_extensions = {'.mp3', '.wav', '.ogg', '.flac', '.aac', '.m4a'}
        files = []

        dir_path = Path(directory)
        if not dir_path.exists():
            return files

        for f in dir_path.rglob("*"):
            if f.suffix.lower() in audio_extensions:
                files.append({
                    "name": f.name,
                    "path": str(f),
                    "size": f.stat().st_size,
                    "format": f.suffix.upper()[1:]
                })

        return sorted(files, key=lambda x: x["name"])


def check_flash_compatibility(code: str, filename: str = "") -> Tuple[bool, str]:
    """
    Check if ActionScript code is compatible with Flash Player 11.2 r202.

    Args:
        code: The ActionScript code to check
        filename: The name of the file being checked

    Returns:
        Tuple of (is_compatible, detailed_message)
    """
    checker = FlashCompatibilityChecker()
    issues = checker.check_code(code, filename)
    is_compatible = not any(i["type"] == "error" for i in issues)
    return is_compatible, checker.format_issues(issues)
