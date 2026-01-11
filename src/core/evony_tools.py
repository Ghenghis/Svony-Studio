"""
Evony SWF Studio - Evony-Specific Tools
Specialized tools for working with Evony game SWF files.
"""

import os
import re
import json
import logging
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from .ffdec_extended import FFDecExtended, DeobfuscationLevel

# Configure module logger
logger = logging.getLogger(__name__)


class EvonyFileType(Enum):
    """Known Evony SWF file types"""
    MAIN_CLIENT = "main_client"
    RESOURCE_PACK = "resource_pack"
    UI_MODULE = "ui_module"
    MAP_DATA = "map_data"
    ANIMATION = "animation"
    SOUND_PACK = "sound_pack"
    CONFIG = "config"
    UNKNOWN = "unknown"


@dataclass
class EvonyAsset:
    """Represents an Evony game asset"""
    name: str
    asset_type: str
    file_path: str
    character_id: Optional[int] = None
    class_name: Optional[str] = None
    size: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EvonyConfig:
    """Evony configuration data extracted from SWF"""
    server_urls: List[str] = field(default_factory=list)
    version_info: Dict[str, str] = field(default_factory=dict)
    feature_flags: Dict[str, bool] = field(default_factory=dict)
    resource_paths: Dict[str, str] = field(default_factory=dict)
    raw_data: Dict[str, Any] = field(default_factory=dict)


class EvonyTools:
    """
    Evony-specific SWF analysis and modification tools.
    Built on top of FFDecExtended for game-specific operations.
    """

    # Known Evony class patterns
    EVONY_PATTERNS = {
        "server_config": [
            r"com\.evony\..*[Ss]erver",
            r"com\.evony\..*[Cc]onfig",
            r"ServerManager",
            r"ConfigManager",
        ],
        "network": [
            r"com\.evony\..*[Nn]etwork",
            r"com\.evony\..*[Ss]ocket",
            r"com\.evony\..*[Pp]rotocol",
            r"AMFConnection",
        ],
        "ui": [
            r"com\.evony\..*[Uu][Ii]",
            r"com\.evony\..*[Vv]iew",
            r"com\.evony\..*[Pp]anel",
            r"com\.evony\..*[Dd]ialog",
        ],
        "game_logic": [
            r"com\.evony\..*[Gg]ame",
            r"com\.evony\..*[Bb]attle",
            r"com\.evony\..*[Mm]ap",
            r"com\.evony\..*[Cc]ity",
        ],
        "resources": [
            r"com\.evony\..*[Rr]esource",
            r"com\.evony\..*[Aa]sset",
            r"com\.evony\..*[Ll]oader",
        ],
    }

    # Known obfuscation patterns in Evony
    OBFUSCATION_PATTERNS = [
        r"^[a-z]{1,3}$",  # Single/double/triple letter names
        r"^_[a-z0-9]+$",  # Underscore prefix with random chars
        r"^[A-Z][a-z][A-Z][a-z]",  # Alternating case
    ]

    def __init__(self, ffdec: Optional[FFDecExtended] = None):
        """Initialize Evony tools.

        Args:
            ffdec: FFDecExtended instance (created if not provided)
        """
        self.ffdec = ffdec or FFDecExtended()
        self._cache: Dict[str, Any] = {}

    def identify_file_type(self, swf_path: str) -> EvonyFileType:
        """Identify the type of Evony SWF file"""
        path = Path(swf_path)
        name = path.stem.lower()

        # Check filename patterns
        if "main" in name or "client" in name or "evony" in name:
            return EvonyFileType.MAIN_CLIENT
        elif "resource" in name or "res" in name or "pack" in name:
            return EvonyFileType.RESOURCE_PACK
        elif "ui" in name or "panel" in name or "dialog" in name:
            return EvonyFileType.UI_MODULE
        elif "map" in name or "world" in name:
            return EvonyFileType.MAP_DATA
        elif "anim" in name or "effect" in name:
            return EvonyFileType.ANIMATION
        elif "sound" in name or "audio" in name or "music" in name:
            return EvonyFileType.SOUND_PACK
        elif "config" in name or "setting" in name:
            return EvonyFileType.CONFIG

        # Analyze content if filename doesn't match
        try:
            classes = self.ffdec.list_as3_classes(swf_path)
            class_names = [c.full_name for c in classes]

            # Check for Evony-specific classes
            for class_name in class_names:
                if "evony" in class_name.lower():
                    if "main" in class_name.lower():
                        return EvonyFileType.MAIN_CLIENT
                    elif "ui" in class_name.lower():
                        return EvonyFileType.UI_MODULE
        except FileNotFoundError:
            logger.error(f"SWF file not found: {swf_path}")
        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout analyzing SWF: {swf_path}")
        except Exception as e:
            logger.debug(f"Could not analyze SWF content: {e}")

        return EvonyFileType.UNKNOWN

    def analyze_evony_swf(self, swf_path: str) -> Dict[str, Any]:
        """Comprehensive analysis of an Evony SWF file"""
        analysis = {
            "file_path": swf_path,
            "file_type": self.identify_file_type(swf_path).value,
            "swf_info": None,
            "classes": {"total": 0, "by_category": {}},
            "obfuscation": {"detected": False, "level": "none", "patterns": []},
            "network": {"endpoints": [], "protocols": []},
            "resources": {"images": 0, "sounds": 0, "binary": 0},
            "recommendations": [],
        }

        # Get basic SWF info
        try:
            info = self.ffdec.get_swf_info(swf_path)
            analysis["swf_info"] = {
                "version": info.version,
                "compression": info.compression.value,
                "dimensions": f"{info.width}x{info.height}",
                "frame_rate": info.frame_rate,
                "file_size": info.file_size,
            }
        except Exception as e:
            analysis["swf_info"] = {"error": str(e)}

        # Analyze classes
        try:
            classes = self.ffdec.list_as3_classes(swf_path)
            analysis["classes"]["total"] = len(classes)

            # Categorize classes
            for category, patterns in self.EVONY_PATTERNS.items():
                matching = []
                for cls in classes:
                    for pattern in patterns:
                        if re.search(pattern, cls.full_name):
                            matching.append(cls.full_name)
                            break
                analysis["classes"]["by_category"][category] = matching

            # Detect obfuscation
            obfuscated_count = 0
            obf_patterns_found = set()
            for cls in classes:
                for pattern in self.OBFUSCATION_PATTERNS:
                    if re.match(pattern, cls.name):
                        obfuscated_count += 1
                        obf_patterns_found.add(pattern)
                        break

            if obfuscated_count > len(classes) * 0.3:
                analysis["obfuscation"]["detected"] = True
                analysis["obfuscation"]["level"] = "heavy"
                analysis["obfuscation"]["patterns"] = list(obf_patterns_found)
                analysis["recommendations"].append(
                    "Heavy obfuscation detected. Run deobfuscation before analysis."
                )
            elif obfuscated_count > len(classes) * 0.1:
                analysis["obfuscation"]["detected"] = True
                analysis["obfuscation"]["level"] = "moderate"
                analysis["obfuscation"]["patterns"] = list(obf_patterns_found)

        except Exception as e:
            analysis["classes"]["error"] = str(e)

        return analysis

    def extract_server_config(self, swf_path: str) -> EvonyConfig:
        """Extract server configuration from Evony SWF"""
        config = EvonyConfig()

        # Search for server URLs in constant pool
        try:
            pool = self.ffdec.get_constant_pool(swf_path)

            for string in pool.get("strings", []):
                # Look for URLs
                if re.match(r'https?://', string):
                    config.server_urls.append(string)
                # Look for version strings
                elif re.match(r'\d+\.\d+\.\d+', string):
                    config.version_info["detected_version"] = string

            config.raw_data["constant_pool_strings"] = pool.get("strings", [])[:100]

        except Exception as e:
            config.raw_data["error"] = str(e)

        return config

    def find_network_endpoints(self, swf_path: str) -> List[Dict[str, str]]:
        """Find network endpoints and API calls in Evony SWF.

        Args:
            swf_path: Path to Evony SWF file

        Returns:
            List of endpoint dictionaries with url/type and context
        """
        logger.info(f"Finding network endpoints in: {Path(swf_path).name}")
        endpoints = []

        try:
            # Search for URL patterns
            matches = self.ffdec.search_text(swf_path, "http")
            for match in matches:
                url_match = re.search(r'https?://[^\s"\'<>]+', match.get("line", ""))
                if url_match:
                    endpoints.append({
                        "type": "HTTP",
                        "url": url_match.group(0),
                        "context": match.get("line", "")[:100]
                    })

            # Search for AMF endpoints
            amf_matches = self.ffdec.search_text(swf_path, "amf")
            for match in amf_matches:
                endpoints.append({
                    "type": "AMF",
                    "context": match.get("line", "")[:100]
                })

            logger.debug(f"Found {len(endpoints)} network endpoints")

        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout searching for endpoints in: {swf_path}")
        except FileNotFoundError as e:
            logger.error(f"File not found: {e}")
        except Exception as e:
            logger.debug(f"Error finding network endpoints: {e}")

        return endpoints

    def analyze_amf_protocol(self, swf_path: str) -> Dict[str, Any]:
        """Analyze AMF (Action Message Format) protocol usage in Evony SWF.

        Identifies AMF classes, remote object calls, and message patterns
        used for client-server communication.

        Args:
            swf_path: Path to Evony SWF file

        Returns:
            Dictionary with AMF analysis results
        """
        logger.info(f"Analyzing AMF protocol in: {Path(swf_path).name}")

        analysis = {
            "amf_classes": [],
            "remote_objects": [],
            "message_types": [],
            "channels": [],
            "endpoints": [],
            "serialization_patterns": []
        }

        try:
            classes = self.ffdec.list_as3_classes(swf_path)

            # Find AMF-related classes
            amf_patterns = [
                (r"mx\.messaging", "messaging"),
                (r"mx\.rpc", "rpc"),
                (r"flash\.net\.NetConnection", "netconnection"),
                (r"RemoteObject", "remoteobject"),
                (r"AMF|amf", "amf_core"),
                (r".*Message$", "message_type"),
                (r".*Channel$", "channel"),
                (r"IExternalizable", "serialization"),
            ]

            for cls in classes:
                for pattern, category in amf_patterns:
                    if re.search(pattern, cls.full_name, re.IGNORECASE):
                        entry = {
                            "class": cls.full_name,
                            "category": category,
                            "package": cls.package
                        }

                        if category == "amf_core":
                            analysis["amf_classes"].append(entry)
                        elif category == "remoteobject":
                            analysis["remote_objects"].append(entry)
                        elif category == "message_type":
                            analysis["message_types"].append(entry)
                        elif category == "channel":
                            analysis["channels"].append(entry)
                        elif category == "serialization":
                            analysis["serialization_patterns"].append(entry)
                        break

            # Search for AMF endpoints in constant pool
            pool = self.ffdec.get_constant_pool(swf_path)
            for string in pool.get("strings", []):
                if "amf" in string.lower() or "messagebroker" in string.lower():
                    analysis["endpoints"].append(string)

            # Count and log results
            total = sum(len(v) for v in analysis.values() if isinstance(v, list))
            logger.info(f"AMF analysis complete: {total} items found")

        except Exception as e:
            analysis["error"] = str(e)
            logger.error(f"AMF analysis failed: {e}")

        return analysis

    def find_game_commands(self, swf_path: str) -> List[Dict[str, Any]]:
        """Find game command classes and methods in Evony SWF.

        Identifies command pattern implementations used for game actions.

        Args:
            swf_path: Path to Evony SWF file

        Returns:
            List of command info dictionaries
        """
        logger.info(f"Finding game commands in: {Path(swf_path).name}")
        commands = []

        try:
            classes = self.ffdec.list_as3_classes(swf_path)

            # Patterns for game commands
            command_patterns = [
                r".*Command$",
                r".*Cmd$",
                r".*Action$",
                r".*Request$",
                r".*Handler$",
                r".*Controller$",
            ]

            for cls in classes:
                for pattern in command_patterns:
                    if re.match(pattern, cls.name, re.IGNORECASE):
                        commands.append({
                            "name": cls.name,
                            "full_name": cls.full_name,
                            "package": cls.package,
                            "type": pattern.replace(".*", "").replace("$", "")
                        })
                        break

            logger.debug(f"Found {len(commands)} game commands")

        except Exception as e:
            logger.error(f"Error finding game commands: {e}")

        return commands

    def extract_game_assets(self, swf_path: str, output_dir: str,
                            asset_types: Optional[List[str]] = None) -> List[EvonyAsset]:
        """Extract game assets from Evony SWF.

        Args:
            swf_path: Path to Evony SWF file
            output_dir: Directory for extracted assets
            asset_types: List of asset types to extract (default: image, sound, binaryData)

        Returns:
            List of EvonyAsset objects representing extracted files
        """
        logger.info(f"Extracting game assets from: {Path(swf_path).name}")
        assets = []
        asset_types = asset_types or ["image", "sound", "binaryData"]

        os.makedirs(output_dir, exist_ok=True)

        for asset_type in asset_types:
            type_dir = os.path.join(output_dir, asset_type)
            os.makedirs(type_dir, exist_ok=True)

            try:
                if asset_type == "image":
                    self.ffdec.export_images(swf_path, type_dir)
                elif asset_type == "sound":
                    self.ffdec.export_sounds(swf_path, type_dir)
                elif asset_type == "binaryData":
                    self.ffdec.export_binary_data(swf_path, type_dir)

                # Catalog extracted assets
                for file_path in Path(type_dir).rglob("*"):
                    if file_path.is_file():
                        assets.append(EvonyAsset(
                            name=file_path.name,
                            asset_type=asset_type,
                            file_path=str(file_path),
                            size=file_path.stat().st_size
                        ))

                logger.debug(f"Extracted {len(assets)} {asset_type} assets")

            except subprocess.TimeoutExpired:
                logger.warning(f"Timeout extracting {asset_type} assets")
            except PermissionError as e:
                logger.error(f"Permission denied writing to {type_dir}: {e}")
            except Exception as e:
                logger.warning(f"Error extracting {asset_type}: {e}")

        logger.info(f"Total assets extracted: {len(assets)}")
        return assets

    def deobfuscate_evony(self, swf_path: str, output_path: str,
                          aggressive: bool = False) -> Tuple[bool, Dict[str, Any]]:
        """Deobfuscate Evony SWF with game-specific optimizations.

        Args:
            swf_path: Path to obfuscated SWF
            output_path: Path for deobfuscated output
            aggressive: Whether to use aggressive deobfuscation

        Returns:
            Tuple of (success_bool, report_dict)
        """
        logger.info(f"Deobfuscating Evony SWF: {Path(swf_path).name} (aggressive={aggressive})")

        report = {
            "original_path": swf_path,
            "output_path": output_path,
            "success": False,
            "steps": [],
            "renamed_count": 0,
        }

        level = DeobfuscationLevel.FULL if aggressive else DeobfuscationLevel.MEDIUM

        try:
            # Step 1: Basic deobfuscation
            report["steps"].append("Running FFDec deobfuscation...")
            success = self.ffdec.deobfuscate(swf_path, output_path, level)

            if success:
                report["steps"].append("Deobfuscation completed successfully")
                report["success"] = True
                logger.info("Deobfuscation successful")

                # Step 2: Rename identifiers
                if aggressive:
                    report["steps"].append("Renaming invalid identifiers...")
                    self.ffdec.rename_identifiers(output_path, output_path)
                    logger.debug("Identifier renaming completed")
            else:
                logger.warning("Deobfuscation returned unsuccessful status")

        except subprocess.TimeoutExpired:
            error_msg = "Deobfuscation timed out"
            report["steps"].append(f"Error: {error_msg}")
            logger.error(error_msg)
        except FileNotFoundError as e:
            report["steps"].append(f"Error: File not found - {e}")
            logger.error(f"File not found during deobfuscation: {e}")
        except Exception as e:
            report["steps"].append(f"Error: {str(e)}")
            logger.exception(f"Unexpected error during deobfuscation: {e}")

        return report["success"], report

    def compare_evony_versions(self, swf1_path: str, swf2_path: str) -> Dict[str, Any]:
        """Compare two versions of Evony SWF files.

        Args:
            swf1_path: Path to first (older) SWF
            swf2_path: Path to second (newer) SWF

        Returns:
            Dictionary with comparison results
        """
        logger.info(f"Comparing Evony versions: {Path(swf1_path).name} vs {Path(swf2_path).name}")

        comparison = {
            "file1": swf1_path,
            "file2": swf2_path,
            "basic_diff": {},
            "class_diff": {"added": [], "removed": [], "modified": []},
            "size_change": 0,
        }

        try:
            # Basic comparison
            basic = self.ffdec.compare_swfs(swf1_path, swf2_path)
            comparison["basic_diff"] = basic
            comparison["size_change"] = basic.get("size_diff", 0)

            # Class comparison
            classes1 = set(c.full_name for c in self.ffdec.list_as3_classes(swf1_path))
            classes2 = set(c.full_name for c in self.ffdec.list_as3_classes(swf2_path))

            comparison["class_diff"]["added"] = list(classes2 - classes1)
            comparison["class_diff"]["removed"] = list(classes1 - classes2)

            logger.info(f"Comparison complete: {len(comparison['class_diff']['added'])} added, "
                       f"{len(comparison['class_diff']['removed'])} removed")

        except FileNotFoundError as e:
            comparison["error"] = f"File not found: {e}"
            logger.error(comparison["error"])
        except Exception as e:
            comparison["error"] = str(e)
            logger.exception(f"Error comparing SWF versions: {e}")

        return comparison

    def create_mod_package(self, swf_path: str, output_dir: str,
                           mod_name: str) -> Dict[str, str]:
        """Create a modding package from Evony SWF.

        Args:
            swf_path: Path to source SWF
            output_dir: Base directory for mod package
            mod_name: Name of the mod

        Returns:
            Dictionary with paths to created directories
        """
        logger.info(f"Creating mod package '{mod_name}' from {Path(swf_path).name}")

        package_dir = os.path.join(output_dir, mod_name)
        os.makedirs(package_dir, exist_ok=True)

        paths = {
            "base_dir": package_dir,
            "scripts": os.path.join(package_dir, "scripts"),
            "assets": os.path.join(package_dir, "assets"),
            "config": os.path.join(package_dir, "config"),
        }

        for path in paths.values():
            os.makedirs(path, exist_ok=True)

        # Export scripts
        self.ffdec.export_scripts(swf_path, paths["scripts"])

        # Export assets
        self.extract_game_assets(swf_path, paths["assets"])

        # Create mod config
        config = {
            "mod_name": mod_name,
            "source_swf": os.path.basename(swf_path),
            "created_by": "Svony Studio",
            "file_type": self.identify_file_type(swf_path).value,
        }

        config_path = os.path.join(paths["config"], "mod.json")
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)

        paths["config_file"] = config_path
        return paths
