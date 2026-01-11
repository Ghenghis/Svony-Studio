"""
Svony Studio - Build System
Compiles and packages modified SWF files
"""
import os
import json
import shutil
import subprocess
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class BuildStatus(Enum):
    """Build status states"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BuildStep:
    """A single build step"""
    name: str
    command: str
    working_dir: str = ""
    status: BuildStatus = BuildStatus.PENDING
    output: str = ""
    duration: float = 0.0
    error: Optional[str] = None


@dataclass
class BuildConfig:
    """Build configuration"""
    name: str
    source_swf: str
    output_swf: str
    scripts_dir: str = ""
    assets_dir: str = ""
    patches: List[str] = field(default_factory=list)
    pre_build: List[str] = field(default_factory=list)
    post_build: List[str] = field(default_factory=list)
    ffdec_path: str = ""
    java_path: str = "java"
    

@dataclass
class BuildResult:
    """Result of a build"""
    success: bool
    output_file: Optional[str] = None
    steps: List[BuildStep] = field(default_factory=list)
    duration: float = 0.0
    error: Optional[str] = None
    checksum: Optional[str] = None


class SWFBuildSystem:
    """
    Build system for compiling modified SWF files
    Uses FFDec for SWF manipulation
    """
    
    def __init__(self, ffdec_path: Optional[str] = None, java_path: str = "java"):
        self.ffdec_path = ffdec_path or self._find_ffdec()
        self.java_path = java_path
        self.build_dir: Optional[Path] = None
        self.current_build: Optional[BuildResult] = None
        self._cancel_flag = False
    
    def _find_ffdec(self) -> Optional[str]:
        """Find FFDec installation"""
        search_paths = [
            Path(r"C:\Program Files\FFDec\ffdec.jar"),
            Path(r"C:\Program Files (x86)\FFDec\ffdec.jar"),
            Path(r"D:\FFDec\ffdec.jar"),
            Path(os.environ.get("FFDEC_PATH", "")) / "ffdec.jar",
        ]
        
        for path in search_paths:
            if path.exists():
                return str(path)
        return None
    
    def set_build_dir(self, path: str):
        """Set build output directory"""
        self.build_dir = Path(path)
        self.build_dir.mkdir(parents=True, exist_ok=True)
    
    def create_config(self, name: str, source_swf: str, output_dir: str) -> BuildConfig:
        """Create a new build configuration"""
        output_name = f"{Path(source_swf).stem}_modified.swf"
        
        return BuildConfig(
            name=name,
            source_swf=source_swf,
            output_swf=str(Path(output_dir) / output_name),
            scripts_dir=str(Path(output_dir) / "scripts"),
            assets_dir=str(Path(output_dir) / "assets"),
            ffdec_path=self.ffdec_path or "",
            java_path=self.java_path
        )
    
    def save_config(self, config: BuildConfig, path: str):
        """Save build configuration to file"""
        data = {
            "name": config.name,
            "source_swf": config.source_swf,
            "output_swf": config.output_swf,
            "scripts_dir": config.scripts_dir,
            "assets_dir": config.assets_dir,
            "patches": config.patches,
            "pre_build": config.pre_build,
            "post_build": config.post_build,
            "ffdec_path": config.ffdec_path,
            "java_path": config.java_path
        }
        Path(path).write_text(json.dumps(data, indent=2))
    
    def load_config(self, path: str) -> BuildConfig:
        """Load build configuration from file"""
        data = json.loads(Path(path).read_text())
        return BuildConfig(**data)
    
    def build(self, config: BuildConfig, on_progress: Optional[callable] = None) -> BuildResult:
        """Execute a full build"""
        self._cancel_flag = False
        start_time = datetime.now()
        
        result = BuildResult(success=False, steps=[])
        
        try:
            # Step 1: Validate inputs
            step = self._run_step("Validate", self._validate_config, config)
            result.steps.append(step)
            if step.status == BuildStatus.FAILED:
                raise Exception(step.error)
            if on_progress:
                on_progress(1, 6, "Validated")
            
            if self._cancel_flag:
                result.error = "Build cancelled"
                return result
            
            # Step 2: Create build directory
            step = self._run_step("Setup", self._setup_build_dir, config)
            result.steps.append(step)
            if on_progress:
                on_progress(2, 6, "Setup complete")
            
            # Step 3: Run pre-build commands
            if config.pre_build:
                step = self._run_step("Pre-build", self._run_commands, config.pre_build)
                result.steps.append(step)
            if on_progress:
                on_progress(3, 6, "Pre-build complete")
            
            if self._cancel_flag:
                result.error = "Build cancelled"
                return result
            
            # Step 4: Import modified scripts
            if config.scripts_dir and Path(config.scripts_dir).exists():
                step = self._run_step("Import Scripts", self._import_scripts, config)
                result.steps.append(step)
                if step.status == BuildStatus.FAILED:
                    raise Exception(step.error)
            if on_progress:
                on_progress(4, 6, "Scripts imported")
            
            # Step 5: Apply patches
            if config.patches:
                step = self._run_step("Apply Patches", self._apply_patches, config)
                result.steps.append(step)
            if on_progress:
                on_progress(5, 6, "Patches applied")
            
            if self._cancel_flag:
                result.error = "Build cancelled"
                return result
            
            # Step 6: Run post-build commands
            if config.post_build:
                step = self._run_step("Post-build", self._run_commands, config.post_build)
                result.steps.append(step)
            
            # Calculate checksum
            if Path(config.output_swf).exists():
                result.checksum = self._calculate_checksum(config.output_swf)
                result.output_file = config.output_swf
                result.success = True
            
            if on_progress:
                on_progress(6, 6, "Build complete")
                
        except Exception as e:
            result.error = str(e)
            result.success = False
        
        result.duration = (datetime.now() - start_time).total_seconds()
        self.current_build = result
        return result
    
    def _run_step(self, name: str, func: callable, *args) -> BuildStep:
        """Run a build step"""
        step = BuildStep(name=name, command=func.__name__)
        step.status = BuildStatus.RUNNING
        start = datetime.now()
        
        try:
            output = func(*args)
            step.output = str(output) if output else ""
            step.status = BuildStatus.SUCCESS
        except Exception as e:
            step.error = str(e)
            step.status = BuildStatus.FAILED
        
        step.duration = (datetime.now() - start).total_seconds()
        return step
    
    def _validate_config(self, config: BuildConfig) -> bool:
        """Validate build configuration"""
        if not config.source_swf or not Path(config.source_swf).exists():
            raise Exception(f"Source SWF not found: {config.source_swf}")
        
        if not config.ffdec_path or not Path(config.ffdec_path).exists():
            raise Exception(f"FFDec not found: {config.ffdec_path}")
        
        return True
    
    def _setup_build_dir(self, config: BuildConfig) -> str:
        """Setup build directory"""
        output_dir = Path(config.output_swf).parent
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Copy source to output
        if config.source_swf != config.output_swf:
            shutil.copy2(config.source_swf, config.output_swf)
        
        return str(output_dir)
    
    def _import_scripts(self, config: BuildConfig) -> str:
        """Import modified scripts into SWF using FFDec"""
        cmd = [
            self.java_path, "-jar", config.ffdec_path,
            "-replace", config.output_swf, config.output_swf,
            config.scripts_dir
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode != 0:
            raise Exception(f"FFDec import failed: {result.stderr}")
        
        return result.stdout
    
    def _apply_patches(self, config: BuildConfig) -> str:
        """Apply binary patches to SWF"""
        from .patches import get_patcher
        
        patcher = get_patcher()
        results = []
        
        for patch_name in config.patches:
            if hasattr(patcher, f"patch_{patch_name}"):
                method = getattr(patcher, f"patch_{patch_name}")
                result = method(config.output_swf, create_backup=False)
                results.append(f"{patch_name}: {'OK' if result.success else 'FAIL'}")
        
        return "\n".join(results)
    
    def _run_commands(self, commands: List[str]) -> str:
        """Run shell commands"""
        outputs = []
        for cmd in commands:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            outputs.append(f"{cmd}: {result.returncode}")
        return "\n".join(outputs)
    
    def _calculate_checksum(self, filepath: str) -> str:
        """Calculate MD5 checksum of file"""
        md5 = hashlib.md5()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                md5.update(chunk)
        return md5.hexdigest()
    
    def cancel(self):
        """Cancel current build"""
        self._cancel_flag = True
    
    def export_scripts(self, swf_path: str, output_dir: str) -> bool:
        """Export all scripts from SWF"""
        if not self.ffdec_path:
            return False
        
        cmd = [
            self.java_path, "-jar", self.ffdec_path,
            "-export", "script", output_dir, swf_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        return result.returncode == 0
    
    def export_assets(self, swf_path: str, output_dir: str, 
                      asset_types: List[str] = None) -> bool:
        """Export assets from SWF"""
        if not self.ffdec_path:
            return False
        
        types = asset_types or ["image", "shape", "sound", "sprite"]
        
        for asset_type in types:
            cmd = [
                self.java_path, "-jar", self.ffdec_path,
                "-export", asset_type, 
                str(Path(output_dir) / asset_type), 
                swf_path
            ]
            subprocess.run(cmd, capture_output=True, timeout=300)
        
        return True
    
    def get_swf_info(self, swf_path: str) -> Dict:
        """Get SWF file information"""
        info = {
            "path": swf_path,
            "size": 0,
            "version": 0,
            "frame_count": 0,
            "width": 0,
            "height": 0
        }
        
        if Path(swf_path).exists():
            info["size"] = Path(swf_path).stat().st_size
            
            # Read SWF header
            with open(swf_path, "rb") as f:
                header = f.read(8)
                if header[:3] in [b"FWS", b"CWS", b"ZWS"]:
                    info["version"] = header[3]
        
        return info


class BuildManager:
    """Manages multiple build configurations"""
    
    def __init__(self, project_dir: str):
        self.project_dir = Path(project_dir)
        self.builds_dir = self.project_dir / "builds"
        self.builds_dir.mkdir(exist_ok=True)
        self.build_system = SWFBuildSystem()
        self.configs: Dict[str, BuildConfig] = {}
    
    def add_config(self, config: BuildConfig):
        """Add a build configuration"""
        self.configs[config.name] = config
        self.save_config(config)
    
    def save_config(self, config: BuildConfig):
        """Save configuration to disk"""
        path = self.builds_dir / f"{config.name}.build.json"
        self.build_system.save_config(config, str(path))
    
    def load_all_configs(self):
        """Load all build configurations"""
        self.configs.clear()
        for path in self.builds_dir.glob("*.build.json"):
            try:
                config = self.build_system.load_config(str(path))
                self.configs[config.name] = config
            except Exception:
                pass
    
    def build(self, config_name: str, on_progress: callable = None) -> BuildResult:
        """Run a build by configuration name"""
        if config_name not in self.configs:
            return BuildResult(success=False, error=f"Config not found: {config_name}")
        
        return self.build_system.build(self.configs[config_name], on_progress)
    
    def get_build_history(self, config_name: str) -> List[Dict]:
        """Get build history for a configuration"""
        history_file = self.builds_dir / f"{config_name}.history.json"
        if history_file.exists():
            return json.loads(history_file.read_text())
        return []


# Singleton
_build_system: Optional[SWFBuildSystem] = None

def get_build_system() -> SWFBuildSystem:
    """Get singleton build system"""
    global _build_system
    if _build_system is None:
        _build_system = SWFBuildSystem()
    return _build_system
