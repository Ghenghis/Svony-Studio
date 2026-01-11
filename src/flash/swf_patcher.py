"""
SWF Patcher

Integration with FFDEC/JPEXS for modifying SWF files.
Supports injecting new code, replacing assets, and rebuilding SWFs.
"""

import logging
import subprocess
import shutil
import json
import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple
import threading
import tempfile

logger = logging.getLogger(__name__)


class PatchType(Enum):
    """Types of SWF patches"""
    REPLACE_ASSET = "replace_asset"
    INJECT_SCRIPT = "inject_script"
    MODIFY_SCRIPT = "modify_script"
    ADD_TAG = "add_tag"
    REMOVE_TAG = "remove_tag"
    REPLACE_TEXT = "replace_text"
    MODIFY_SHAPE = "modify_shape"


@dataclass
class PatchOperation:
    """A single patch operation to apply to a SWF"""
    patch_id: str
    patch_type: PatchType
    target: str  # Tag ID, class name, or asset path
    data: Dict[str, Any] = field(default_factory=dict)
    description: str = ""
    applied: bool = False
    error: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "patch_id": self.patch_id,
            "patch_type": self.patch_type.value,
            "target": self.target,
            "data": self.data,
            "description": self.description,
        }


@dataclass
class PatchSet:
    """Collection of patches to apply together"""
    name: str
    patches: List[PatchOperation] = field(default_factory=list)
    source_swf: str = ""
    output_swf: str = ""
    created_at: float = 0.0


class SWFPatcher:
    """
    SWF modification and patching using FFDEC/JPEXS.
    
    Features:
    - Extract SWF contents
    - Replace images, sounds, scripts
    - Inject new ActionScript code
    - Rebuild modified SWF
    - Batch patching with patch sets
    """
    
    # Common FFDEC paths
    FFDEC_PATHS = [
        "C:/Program Files/JPEXS/ffdec.jar",
        "C:/Program Files (x86)/JPEXS/ffdec.jar",
        "D:/Tools/ffdec/ffdec.jar",
        "ffdec/ffdec.jar",
    ]
    
    def __init__(self, ffdec_path: Optional[str] = None):
        self.ffdec_path = ffdec_path or self._find_ffdec()
        self.java_path = self._find_java()
        
        # Working directory for extracts
        self.work_dir = Path(tempfile.gettempdir()) / "svony_swf_work"
        self.work_dir.mkdir(exist_ok=True)
        
        # Patch history
        self._patch_history: List[PatchSet] = []
        
        # Thread safety
        self._lock = threading.RLock()
        
    @property
    def is_available(self) -> bool:
        """Check if FFDEC is available"""
        return self.ffdec_path is not None and self.java_path is not None
        
    def extract_swf(self, swf_path: str, output_dir: Optional[str] = None) -> Optional[str]:
        """Extract SWF contents to a directory"""
        if not self.is_available:
            logger.error("FFDEC not available")
            return None
            
        swf_path = Path(swf_path)
        if not swf_path.exists():
            logger.error(f"SWF not found: {swf_path}")
            return None
            
        # Create output directory
        if output_dir:
            out_path = Path(output_dir)
        else:
            out_path = self.work_dir / swf_path.stem
            
        out_path.mkdir(parents=True, exist_ok=True)
        
        try:
            # Run FFDEC extract
            cmd = [
                self.java_path, "-jar", self.ffdec_path,
                "-export", "all", str(out_path), str(swf_path)
            ]
            
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True,
                timeout=300
            )
            
            if result.returncode != 0:
                logger.error(f"FFDEC extract failed: {result.stderr}")
                return None
                
            logger.info(f"Extracted SWF to: {out_path}")
            return str(out_path)
            
        except subprocess.TimeoutExpired:
            logger.error("FFDEC extract timed out")
            return None
        except Exception as e:
            logger.error(f"Extract failed: {e}")
            return None
            
    def extract_scripts(self, swf_path: str, output_dir: Optional[str] = None) -> Optional[str]:
        """Extract only ActionScript from SWF"""
        if not self.is_available:
            return None
            
        swf_path = Path(swf_path)
        if output_dir:
            out_path = Path(output_dir)
        else:
            out_path = self.work_dir / f"{swf_path.stem}_scripts"
            
        out_path.mkdir(parents=True, exist_ok=True)
        
        try:
            cmd = [
                self.java_path, "-jar", self.ffdec_path,
                "-export", "script", str(out_path), str(swf_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                logger.info(f"Extracted scripts to: {out_path}")
                return str(out_path)
                
        except Exception as e:
            logger.error(f"Script extract failed: {e}")
            
        return None
        
    def extract_images(self, swf_path: str, output_dir: Optional[str] = None) -> Optional[str]:
        """Extract images from SWF"""
        if not self.is_available:
            return None
            
        swf_path = Path(swf_path)
        if output_dir:
            out_path = Path(output_dir)
        else:
            out_path = self.work_dir / f"{swf_path.stem}_images"
            
        out_path.mkdir(parents=True, exist_ok=True)
        
        try:
            cmd = [
                self.java_path, "-jar", self.ffdec_path,
                "-export", "image", str(out_path), str(swf_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                logger.info(f"Extracted images to: {out_path}")
                return str(out_path)
                
        except Exception as e:
            logger.error(f"Image extract failed: {e}")
            
        return None
        
    def replace_image(self, swf_path: str, tag_id: int, 
                      new_image_path: str, output_swf: Optional[str] = None) -> bool:
        """Replace an image in the SWF"""
        if not self.is_available:
            return False
            
        if not output_swf:
            swf = Path(swf_path)
            output_swf = str(swf.parent / f"{swf.stem}_modified{swf.suffix}")
            
        # Copy original
        shutil.copy(swf_path, output_swf)
        
        try:
            cmd = [
                self.java_path, "-jar", self.ffdec_path,
                "-replace", output_swf, str(tag_id), new_image_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                logger.info(f"Replaced image tag {tag_id}")
                return True
                
        except Exception as e:
            logger.error(f"Image replace failed: {e}")
            
        return False
        
    def inject_script(self, swf_path: str, script_path: str,
                      class_name: str, output_swf: Optional[str] = None) -> bool:
        """Inject ActionScript into SWF"""
        if not self.is_available:
            return False
            
        if not output_swf:
            swf = Path(swf_path)
            output_swf = str(swf.parent / f"{swf.stem}_modified{swf.suffix}")
            
        # Copy original
        shutil.copy(swf_path, output_swf)
        
        try:
            # FFDEC script injection
            cmd = [
                self.java_path, "-jar", self.ffdec_path,
                "-importScript", output_swf, script_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                logger.info(f"Injected script: {class_name}")
                return True
                
        except Exception as e:
            logger.error(f"Script injection failed: {e}")
            
        return False
        
    def modify_script(self, swf_path: str, class_name: str,
                      old_code: str, new_code: str,
                      output_swf: Optional[str] = None) -> bool:
        """Modify existing ActionScript in SWF"""
        # Extract scripts
        extract_dir = self.extract_scripts(swf_path)
        if not extract_dir:
            return False
            
        # Find and modify the script file
        class_path = class_name.replace(".", "/") + ".as"
        script_file = Path(extract_dir) / class_path
        
        if not script_file.exists():
            logger.error(f"Script not found: {class_path}")
            return False
            
        try:
            # Read and modify
            content = script_file.read_text()
            if old_code in content:
                content = content.replace(old_code, new_code)
                script_file.write_text(content)
                
                # Re-inject modified script
                return self.inject_script(swf_path, str(script_file), 
                                         class_name, output_swf)
            else:
                logger.warning(f"Code pattern not found in {class_name}")
                return False
                
        except Exception as e:
            logger.error(f"Script modification failed: {e}")
            return False
            
    def apply_patch(self, swf_path: str, patch: PatchOperation,
                    output_swf: Optional[str] = None) -> bool:
        """Apply a single patch to a SWF"""
        try:
            if patch.patch_type == PatchType.REPLACE_ASSET:
                tag_id = patch.data.get("tag_id", 0)
                new_asset = patch.data.get("new_asset", "")
                return self.replace_image(swf_path, tag_id, new_asset, output_swf)
                
            elif patch.patch_type == PatchType.INJECT_SCRIPT:
                script_path = patch.data.get("script_path", "")
                class_name = patch.data.get("class_name", "")
                return self.inject_script(swf_path, script_path, class_name, output_swf)
                
            elif patch.patch_type == PatchType.MODIFY_SCRIPT:
                class_name = patch.target
                old_code = patch.data.get("old_code", "")
                new_code = patch.data.get("new_code", "")
                return self.modify_script(swf_path, class_name, old_code, new_code, output_swf)
                
            else:
                logger.warning(f"Unsupported patch type: {patch.patch_type}")
                return False
                
        except Exception as e:
            patch.error = str(e)
            logger.error(f"Patch failed: {e}")
            return False
            
    def apply_patch_set(self, swf_path: str, patch_set: PatchSet) -> Tuple[int, int]:
        """Apply a set of patches, returns (success_count, fail_count)"""
        success = 0
        failed = 0
        
        # Create working copy
        work_swf = self.work_dir / f"patching_{Path(swf_path).name}"
        shutil.copy(swf_path, work_swf)
        
        for patch in patch_set.patches:
            if self.apply_patch(str(work_swf), patch):
                patch.applied = True
                success += 1
            else:
                failed += 1
                
        # Copy result to output
        if patch_set.output_swf:
            shutil.copy(work_swf, patch_set.output_swf)
        else:
            # Default output name
            orig = Path(swf_path)
            output = orig.parent / f"{orig.stem}_patched{orig.suffix}"
            shutil.copy(work_swf, output)
            patch_set.output_swf = str(output)
            
        # Record in history
        with self._lock:
            self._patch_history.append(patch_set)
            
        logger.info(f"Applied patch set: {success} success, {failed} failed")
        return success, failed
        
    def create_backup(self, swf_path: str) -> Optional[str]:
        """Create a backup of a SWF file"""
        try:
            swf = Path(swf_path)
            backup_dir = swf.parent / "backups"
            backup_dir.mkdir(exist_ok=True)
            
            import time
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            backup_path = backup_dir / f"{swf.stem}_{timestamp}{swf.suffix}"
            
            shutil.copy(swf_path, backup_path)
            logger.info(f"Created backup: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            return None
            
    def get_swf_info(self, swf_path: str) -> Optional[Dict[str, Any]]:
        """Get information about a SWF file"""
        if not self.is_available:
            return None
            
        try:
            cmd = [
                self.java_path, "-jar", self.ffdec_path,
                "-swfdump", swf_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                # Parse output
                info = {
                    "path": swf_path,
                    "raw_output": result.stdout,
                }
                
                # Extract key info from output
                for line in result.stdout.split("\n"):
                    if "Version:" in line:
                        info["version"] = line.split(":")[-1].strip()
                    elif "Frame count:" in line:
                        info["frame_count"] = int(line.split(":")[-1].strip())
                    elif "Width:" in line:
                        info["width"] = line.split(":")[-1].strip()
                    elif "Height:" in line:
                        info["height"] = line.split(":")[-1].strip()
                        
                return info
                
        except Exception as e:
            logger.error(f"SWF info failed: {e}")
            
        return None
        
    def list_tags(self, swf_path: str) -> List[Dict[str, Any]]:
        """List all tags in a SWF"""
        if not self.is_available:
            return []
            
        try:
            cmd = [
                self.java_path, "-jar", self.ffdec_path,
                "-dumpSWF", swf_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            tags = []
            if result.returncode == 0:
                for line in result.stdout.split("\n"):
                    if "Tag" in line:
                        tags.append({"raw": line.strip()})
                        
            return tags
            
        except Exception as e:
            logger.error(f"List tags failed: {e}")
            return []
            
    def get_patch_history(self) -> List[PatchSet]:
        """Get patch history"""
        with self._lock:
            return list(self._patch_history)
            
    def _find_ffdec(self) -> Optional[str]:
        """Find FFDEC installation"""
        for path in self.FFDEC_PATHS:
            if Path(path).exists():
                logger.info(f"Found FFDEC: {path}")
                return path
                
        # Check environment variable
        env_path = os.environ.get("FFDEC_PATH")
        if env_path and Path(env_path).exists():
            return env_path
            
        logger.warning("FFDEC not found. Install JPEXS Free Flash Decompiler.")
        return None
        
    def _find_java(self) -> Optional[str]:
        """Find Java installation"""
        # Check if java is in PATH
        try:
            result = subprocess.run(
                ["java", "-version"], 
                capture_output=True, 
                text=True
            )
            if result.returncode == 0:
                return "java"
        except:
            pass
            
        # Check common paths
        java_paths = [
            "C:/Program Files/Java/jre1.8.0_*/bin/java.exe",
            "C:/Program Files/Java/jdk*/bin/java.exe",
            "C:/Program Files/Eclipse Adoptium/*/bin/java.exe",
        ]
        
        import glob
        for pattern in java_paths:
            matches = glob.glob(pattern)
            if matches:
                return matches[0]
                
        logger.warning("Java not found. Install Java Runtime Environment.")
        return None


# Singleton
_patcher: Optional[SWFPatcher] = None

def get_swf_patcher() -> SWFPatcher:
    """Get singleton SWF patcher instance"""
    global _patcher
    if _patcher is None:
        _patcher = SWFPatcher()
    return _patcher
