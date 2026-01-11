"""
Flash Asset Library

Catalogs and manages extracted assets from Evony client and AutoEvony.
Provides organized access to sprites, icons, buttons, sounds, and UI components.
"""

import logging
import json
import os
import hashlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Dict, Optional, Set, Any, Tuple
from collections import defaultdict
import threading

logger = logging.getLogger(__name__)


class AssetCategory(Enum):
    """Categories of Flash assets"""
    BUTTON = "button"
    ICON = "icon"
    SPRITE = "sprite"
    BANNER = "banner"
    BACKGROUND = "background"
    SOUND = "sound"
    FONT = "font"
    SHAPE = "shape"
    MOVIECLIP = "movieclip"
    SCRIPT = "script"
    BINARY = "binary"
    IMAGE = "image"
    COMPONENT = "component"
    THEME = "theme"


class AssetSource(Enum):
    """Source of the asset"""
    EVONY_CLIENT = "evony_client"
    AUTOEVONY = "autoevony"
    CUSTOM = "custom"
    IMPORTED = "imported"


@dataclass
class AssetInfo:
    """Information about a Flash asset"""
    asset_id: str
    name: str
    category: AssetCategory
    source: AssetSource
    file_path: str
    description: str = ""
    tags: Set[str] = field(default_factory=set)
    dimensions: Tuple[int, int] = (0, 0)
    file_size: int = 0
    format: str = ""  # png, jpg, mp3, as3, etc.
    swf_tag_id: int = 0  # Original SWF tag ID
    class_name: str = ""  # ActionScript class name
    preview_path: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "asset_id": self.asset_id,
            "name": self.name,
            "category": self.category.value,
            "source": self.source.value,
            "file_path": self.file_path,
            "description": self.description,
            "tags": list(self.tags),
            "dimensions": self.dimensions,
            "file_size": self.file_size,
            "format": self.format,
            "swf_tag_id": self.swf_tag_id,
            "class_name": self.class_name,
        }
        
    @classmethod
    def from_dict(cls, data: Dict) -> "AssetInfo":
        return cls(
            asset_id=data["asset_id"],
            name=data["name"],
            category=AssetCategory(data["category"]),
            source=AssetSource(data["source"]),
            file_path=data["file_path"],
            description=data.get("description", ""),
            tags=set(data.get("tags", [])),
            dimensions=tuple(data.get("dimensions", (0, 0))),
            file_size=data.get("file_size", 0),
            format=data.get("format", ""),
            swf_tag_id=data.get("swf_tag_id", 0),
            class_name=data.get("class_name", ""),
        )


@dataclass
class AssetCollection:
    """Collection of related assets"""
    collection_id: str
    name: str
    description: str
    assets: List[str] = field(default_factory=list)  # Asset IDs
    created_at: float = 0.0


class AssetLibrary:
    """
    Central library for Flash assets.
    
    Features:
    - Catalog assets from extracted SWF files
    - Search and filter by category, tags, source
    - Preview assets
    - Export assets for use
    - Track asset usage
    """
    
    # Known asset paths to scan
    DEFAULT_ASSET_PATHS = [
        "assets",
        "assets/evony",
        "assets/autoevony",
        "extracted/client",
        "extracted/autoevony",
    ]
    
    # File extensions by category
    EXTENSIONS = {
        AssetCategory.IMAGE: [".png", ".jpg", ".jpeg", ".gif", ".bmp"],
        AssetCategory.SOUND: [".mp3", ".wav", ".ogg"],
        AssetCategory.SCRIPT: [".as", ".as3", ".abc"],
        AssetCategory.BINARY: [".bin", ".dat", ".swf"],
        AssetCategory.FONT: [".ttf", ".otf"],
    }
    
    def __init__(self, base_path: Optional[str] = None):
        self.base_path = Path(base_path) if base_path else Path(".")
        
        # Asset storage
        self._assets: Dict[str, AssetInfo] = {}
        self._collections: Dict[str, AssetCollection] = {}
        
        # Indexes for fast lookup
        self._by_category: Dict[AssetCategory, Set[str]] = defaultdict(set)
        self._by_source: Dict[AssetSource, Set[str]] = defaultdict(set)
        self._by_tag: Dict[str, Set[str]] = defaultdict(set)
        self._by_class: Dict[str, str] = {}  # class_name -> asset_id
        
        # Cache
        self._catalog_path = self.base_path / "assets" / "catalog.json"
        
        # Thread safety
        self._lock = threading.RLock()
        
        # Load existing catalog
        self._load_catalog()
        
    def scan_directory(self, directory: str, source: AssetSource = AssetSource.CUSTOM,
                       recursive: bool = True) -> int:
        """Scan a directory for assets and add to library"""
        dir_path = Path(directory)
        if not dir_path.exists():
            logger.warning(f"Directory not found: {directory}")
            return 0
            
        count = 0
        pattern = "**/*" if recursive else "*"
        
        for file_path in dir_path.glob(pattern):
            if file_path.is_file():
                asset = self._create_asset_from_file(file_path, source)
                if asset:
                    self.add_asset(asset)
                    count += 1
                    
        logger.info(f"Scanned {count} assets from {directory}")
        return count
        
    def scan_swf_extract(self, extract_dir: str, 
                         source: AssetSource = AssetSource.EVONY_CLIENT) -> int:
        """Scan a JPEXS/FFDEC extracted SWF directory"""
        dir_path = Path(extract_dir)
        if not dir_path.exists():
            return 0
            
        count = 0
        
        # Scan images folder
        images_dir = dir_path / "images"
        if images_dir.exists():
            for img in images_dir.glob("**/*"):
                if img.is_file() and img.suffix.lower() in [".png", ".jpg", ".jpeg"]:
                    asset = self._create_asset_from_file(img, source)
                    if asset:
                        asset.category = self._categorize_image(img.name)
                        self.add_asset(asset)
                        count += 1
                        
        # Scan sprites folder
        sprites_dir = dir_path / "sprites"
        if sprites_dir.exists():
            for sprite in sprites_dir.glob("**/*"):
                if sprite.is_file():
                    asset = self._create_asset_from_file(sprite, source)
                    if asset:
                        asset.category = AssetCategory.SPRITE
                        self.add_asset(asset)
                        count += 1
                        
        # Scan shapes folder
        shapes_dir = dir_path / "shapes"
        if shapes_dir.exists():
            for shape in shapes_dir.glob("**/*"):
                if shape.is_file():
                    asset = self._create_asset_from_file(shape, source)
                    if asset:
                        asset.category = AssetCategory.SHAPE
                        self.add_asset(asset)
                        count += 1
                        
        # Scan sounds folder
        sounds_dir = dir_path / "sounds"
        if sounds_dir.exists():
            for sound in sounds_dir.glob("**/*"):
                if sound.is_file() and sound.suffix.lower() in [".mp3", ".wav"]:
                    asset = self._create_asset_from_file(sound, source)
                    if asset:
                        asset.category = AssetCategory.SOUND
                        self.add_asset(asset)
                        count += 1
                        
        # Scan scripts folder
        scripts_dir = dir_path / "scripts"
        if scripts_dir.exists():
            for script in scripts_dir.glob("**/*.as"):
                asset = self._create_asset_from_file(script, source)
                if asset:
                    asset.category = AssetCategory.SCRIPT
                    # Extract class name from path
                    rel_path = script.relative_to(scripts_dir)
                    asset.class_name = str(rel_path).replace("/", ".").replace("\\", ".")[:-3]
                    self.add_asset(asset)
                    count += 1
                    
        logger.info(f"Scanned {count} assets from SWF extract: {extract_dir}")
        return count
        
    def add_asset(self, asset: AssetInfo) -> bool:
        """Add an asset to the library"""
        with self._lock:
            self._assets[asset.asset_id] = asset
            
            # Update indexes
            self._by_category[asset.category].add(asset.asset_id)
            self._by_source[asset.source].add(asset.asset_id)
            
            for tag in asset.tags:
                self._by_tag[tag].add(asset.asset_id)
                
            if asset.class_name:
                self._by_class[asset.class_name] = asset.asset_id
                
        return True
        
    def remove_asset(self, asset_id: str) -> bool:
        """Remove an asset from the library"""
        with self._lock:
            if asset_id not in self._assets:
                return False
                
            asset = self._assets.pop(asset_id)
            
            # Update indexes
            self._by_category[asset.category].discard(asset_id)
            self._by_source[asset.source].discard(asset_id)
            
            for tag in asset.tags:
                self._by_tag[tag].discard(asset_id)
                
            if asset.class_name:
                self._by_class.pop(asset.class_name, None)
                
        return True
        
    def get_asset(self, asset_id: str) -> Optional[AssetInfo]:
        """Get an asset by ID"""
        return self._assets.get(asset_id)
        
    def get_by_class(self, class_name: str) -> Optional[AssetInfo]:
        """Get an asset by ActionScript class name"""
        asset_id = self._by_class.get(class_name)
        if asset_id:
            return self._assets.get(asset_id)
        return None
        
    def search(self, query: str = "", 
               category: Optional[AssetCategory] = None,
               source: Optional[AssetSource] = None,
               tags: Optional[Set[str]] = None,
               limit: int = 100) -> List[AssetInfo]:
        """Search for assets"""
        with self._lock:
            # Start with all assets
            candidates = set(self._assets.keys())
            
            # Filter by category
            if category:
                candidates &= self._by_category.get(category, set())
                
            # Filter by source
            if source:
                candidates &= self._by_source.get(source, set())
                
            # Filter by tags (AND logic)
            if tags:
                for tag in tags:
                    candidates &= self._by_tag.get(tag, set())
                    
            # Filter by query (name/description)
            if query:
                query_lower = query.lower()
                candidates = {
                    aid for aid in candidates
                    if query_lower in self._assets[aid].name.lower()
                    or query_lower in self._assets[aid].description.lower()
                }
                
            # Get assets and limit
            results = [self._assets[aid] for aid in list(candidates)[:limit]]
            
        return results
        
    def get_by_category(self, category: AssetCategory) -> List[AssetInfo]:
        """Get all assets in a category"""
        with self._lock:
            asset_ids = self._by_category.get(category, set())
            return [self._assets[aid] for aid in asset_ids]
            
    def get_by_source(self, source: AssetSource) -> List[AssetInfo]:
        """Get all assets from a source"""
        with self._lock:
            asset_ids = self._by_source.get(source, set())
            return [self._assets[aid] for aid in asset_ids]
            
    def get_all_tags(self) -> List[str]:
        """Get all unique tags"""
        return list(self._by_tag.keys())
        
    def add_tag(self, asset_id: str, tag: str) -> bool:
        """Add a tag to an asset"""
        with self._lock:
            if asset_id not in self._assets:
                return False
            self._assets[asset_id].tags.add(tag)
            self._by_tag[tag].add(asset_id)
        return True
        
    def create_collection(self, name: str, description: str = "",
                          asset_ids: Optional[List[str]] = None) -> AssetCollection:
        """Create an asset collection"""
        import time
        import uuid
        
        collection = AssetCollection(
            collection_id=str(uuid.uuid4())[:8],
            name=name,
            description=description,
            assets=asset_ids or [],
            created_at=time.time(),
        )
        
        with self._lock:
            self._collections[collection.collection_id] = collection
            
        return collection
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get library statistics"""
        with self._lock:
            category_counts = {
                cat.value: len(ids) 
                for cat, ids in self._by_category.items()
            }
            source_counts = {
                src.value: len(ids)
                for src, ids in self._by_source.items()
            }
            
        return {
            "total_assets": len(self._assets),
            "total_collections": len(self._collections),
            "by_category": category_counts,
            "by_source": source_counts,
            "total_tags": len(self._by_tag),
        }
        
    def save_catalog(self) -> bool:
        """Save the asset catalog to disk"""
        try:
            self._catalog_path.parent.mkdir(parents=True, exist_ok=True)
            
            data = {
                "assets": [a.to_dict() for a in self._assets.values()],
                "collections": [
                    {
                        "collection_id": c.collection_id,
                        "name": c.name,
                        "description": c.description,
                        "assets": c.assets,
                    }
                    for c in self._collections.values()
                ],
            }
            
            with open(self._catalog_path, "w") as f:
                json.dump(data, f, indent=2)
                
            logger.info(f"Saved catalog with {len(self._assets)} assets")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save catalog: {e}")
            return False
            
    def _load_catalog(self) -> bool:
        """Load the asset catalog from disk"""
        if not self._catalog_path.exists():
            return False
            
        try:
            with open(self._catalog_path, "r") as f:
                data = json.load(f)
                
            for asset_data in data.get("assets", []):
                asset = AssetInfo.from_dict(asset_data)
                self.add_asset(asset)
                
            for coll_data in data.get("collections", []):
                collection = AssetCollection(
                    collection_id=coll_data["collection_id"],
                    name=coll_data["name"],
                    description=coll_data.get("description", ""),
                    assets=coll_data.get("assets", []),
                )
                self._collections[collection.collection_id] = collection
                
            logger.info(f"Loaded catalog with {len(self._assets)} assets")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load catalog: {e}")
            return False
            
    def _create_asset_from_file(self, file_path: Path, 
                                source: AssetSource) -> Optional[AssetInfo]:
        """Create an AssetInfo from a file"""
        try:
            # Generate asset ID from file hash
            file_hash = hashlib.md5(str(file_path).encode()).hexdigest()[:8]
            
            # Determine format
            fmt = file_path.suffix.lower().lstrip(".")
            
            # Determine category from extension
            category = self._categorize_by_extension(fmt)
            
            # Get file size
            file_size = file_path.stat().st_size if file_path.exists() else 0
            
            # Extract name
            name = file_path.stem
            
            # Auto-generate tags from path
            tags = set()
            for part in file_path.parts:
                if part.lower() in ["images", "sprites", "sounds", "scripts"]:
                    continue
                if len(part) > 2 and not part.startswith("."):
                    tags.add(part.lower())
                    
            return AssetInfo(
                asset_id=file_hash,
                name=name,
                category=category,
                source=source,
                file_path=str(file_path),
                format=fmt,
                file_size=file_size,
                tags=tags,
            )
            
        except Exception as e:
            logger.warning(f"Failed to create asset from {file_path}: {e}")
            return None
            
    def _categorize_by_extension(self, ext: str) -> AssetCategory:
        """Categorize asset by file extension"""
        ext = ext.lower()
        
        if ext in ["png", "jpg", "jpeg", "gif", "bmp"]:
            return AssetCategory.IMAGE
        elif ext in ["mp3", "wav", "ogg"]:
            return AssetCategory.SOUND
        elif ext in ["as", "as3", "abc"]:
            return AssetCategory.SCRIPT
        elif ext in ["ttf", "otf"]:
            return AssetCategory.FONT
        elif ext in ["swf", "bin", "dat"]:
            return AssetCategory.BINARY
        else:
            return AssetCategory.BINARY
            
    def _categorize_image(self, filename: str) -> AssetCategory:
        """Categorize an image based on naming patterns"""
        name_lower = filename.lower()
        
        if "btn" in name_lower or "button" in name_lower:
            return AssetCategory.BUTTON
        elif "icon" in name_lower or "ico_" in name_lower:
            return AssetCategory.ICON
        elif "banner" in name_lower:
            return AssetCategory.BANNER
        elif "bg" in name_lower or "background" in name_lower:
            return AssetCategory.BACKGROUND
        elif "sprite" in name_lower:
            return AssetCategory.SPRITE
        else:
            return AssetCategory.IMAGE


# Singleton
_library: Optional[AssetLibrary] = None

def get_asset_library() -> AssetLibrary:
    """Get singleton asset library instance"""
    global _library
    if _library is None:
        _library = AssetLibrary()
    return _library
