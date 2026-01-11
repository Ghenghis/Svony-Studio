"""
Svony Studio - SWF Structure Analyzer
Parse and analyze SWF file structure, tags, and metadata
"""
import struct
import zlib
import lzma
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
import io


# SWF Tag definitions
SWF_TAGS = {
    0: "End",
    1: "ShowFrame",
    2: "DefineShape",
    4: "PlaceObject",
    5: "RemoveObject",
    6: "DefineBits",
    7: "DefineButton",
    8: "JPEGTables",
    9: "SetBackgroundColor",
    10: "DefineFont",
    11: "DefineText",
    12: "DoAction",
    13: "DefineFontInfo",
    14: "DefineSound",
    15: "StartSound",
    17: "DefineButtonSound",
    18: "SoundStreamHead",
    19: "SoundStreamBlock",
    20: "DefineBitsLossless",
    21: "DefineBitsJPEG2",
    22: "DefineShape2",
    23: "DefineButtonCxform",
    24: "Protect",
    26: "PlaceObject2",
    28: "RemoveObject2",
    32: "DefineShape3",
    33: "DefineText2",
    34: "DefineButton2",
    35: "DefineBitsJPEG3",
    36: "DefineBitsLossless2",
    37: "DefineEditText",
    39: "DefineSprite",
    43: "FrameLabel",
    45: "SoundStreamHead2",
    46: "DefineMorphShape",
    48: "DefineFont2",
    56: "ExportAssets",
    57: "ImportAssets",
    58: "EnableDebugger",
    59: "DoInitAction",
    60: "DefineVideoStream",
    61: "VideoFrame",
    62: "DefineFontInfo2",
    64: "EnableDebugger2",
    65: "ScriptLimits",
    66: "SetTabIndex",
    69: "FileAttributes",
    70: "PlaceObject3",
    71: "ImportAssets2",
    73: "DefineFontAlignZones",
    74: "CSMTextSettings",
    75: "DefineFont3",
    76: "SymbolClass",
    77: "Metadata",
    78: "DefineScalingGrid",
    82: "DoABC",
    83: "DefineShape4",
    84: "DefineMorphShape2",
    86: "DefineSceneAndFrameLabelData",
    87: "DefineBinaryData",
    88: "DefineFontName",
    89: "StartSound2",
    90: "DefineBitsJPEG4",
    91: "DefineFont4",
    93: "EnableTelemetry",
}


@dataclass
class SWFRect:
    """SWF rectangle (bounding box)"""
    x_min: int = 0
    x_max: int = 0
    y_min: int = 0
    y_max: int = 0
    
    @property
    def width(self) -> int:
        return (self.x_max - self.x_min) // 20
    
    @property
    def height(self) -> int:
        return (self.y_max - self.y_min) // 20
    
    def to_dict(self) -> Dict:
        return {
            "width": self.width,
            "height": self.height,
            "x_min": self.x_min,
            "x_max": self.x_max,
            "y_min": self.y_min,
            "y_max": self.y_max
        }


@dataclass
class SWFHeader:
    """SWF file header"""
    signature: str
    version: int
    file_length: int
    frame_size: SWFRect
    frame_rate: float
    frame_count: int
    compressed: bool
    compression_type: str  # "none", "zlib", "lzma"
    
    def to_dict(self) -> Dict:
        return {
            "signature": self.signature,
            "version": self.version,
            "file_length": self.file_length,
            "compressed": self.compressed,
            "compression": self.compression_type,
            "frame_size": self.frame_size.to_dict(),
            "frame_rate": self.frame_rate,
            "frame_count": self.frame_count
        }


@dataclass
class SWFTag:
    """SWF tag"""
    code: int
    name: str
    length: int
    offset: int
    data: bytes = field(default=b"", repr=False)
    parsed_data: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "code": self.code,
            "name": self.name,
            "length": self.length,
            "offset": hex(self.offset),
            "data_preview": self.data[:32].hex() if self.data else ""
        }


@dataclass
class SWFFile:
    """Parsed SWF file"""
    path: str
    header: SWFHeader
    tags: List[SWFTag]
    raw_data: bytes = field(default=b"", repr=False)
    
    def get_tags_by_type(self, code: int) -> List[SWFTag]:
        return [t for t in self.tags if t.code == code]
    
    def get_abc_tags(self) -> List[SWFTag]:
        return self.get_tags_by_type(82)  # DoABC
    
    def get_symbol_class(self) -> Optional[SWFTag]:
        tags = self.get_tags_by_type(76)
        return tags[0] if tags else None
    
    def to_dict(self) -> Dict:
        tag_summary = {}
        for tag in self.tags:
            tag_summary[tag.name] = tag_summary.get(tag.name, 0) + 1
        
        return {
            "path": self.path,
            "header": self.header.to_dict(),
            "tag_count": len(self.tags),
            "tag_summary": tag_summary,
            "abc_count": len(self.get_abc_tags())
        }


class SWFStructureAnalyzer:
    """
    Analyze SWF file structure.
    Parses headers, tags, and provides access to internal data.
    """
    
    def __init__(self):
        self.swf_files: List[SWFFile] = []
        self._current_swf: Optional[SWFFile] = None
    
    def parse_file(self, filepath: str) -> SWFFile:
        """Parse SWF file from path"""
        with open(filepath, 'rb') as f:
            data = f.read()
        
        swf = self.parse_data(data, filepath)
        return swf
    
    def parse_data(self, data: bytes, name: str = "memory") -> SWFFile:
        """Parse SWF data from bytes"""
        stream = io.BytesIO(data)
        
        # Read signature
        signature = stream.read(3).decode('ascii')
        
        if signature not in ['FWS', 'CWS', 'ZWS']:
            raise ValueError(f"Invalid SWF signature: {signature}")
        
        # Determine compression
        if signature == 'FWS':
            compressed = False
            compression_type = "none"
        elif signature == 'CWS':
            compressed = True
            compression_type = "zlib"
        else:  # ZWS
            compressed = True
            compression_type = "lzma"
        
        # Read version and file length
        version = struct.unpack('B', stream.read(1))[0]
        file_length = struct.unpack('<I', stream.read(4))[0]
        
        # Decompress if needed
        if compressed:
            compressed_data = stream.read()
            
            if compression_type == "zlib":
                decompressed = zlib.decompress(compressed_data)
            else:  # lzma
                # LZMA decompression for ZWS
                try:
                    # Skip LZMA header bytes
                    decompressed = lzma.decompress(compressed_data[4:])
                except:
                    decompressed = compressed_data
            
            stream = io.BytesIO(decompressed)
        
        # Read frame size (RECT)
        frame_size = self._read_rect(stream)
        
        # Read frame rate and count
        frame_rate_raw = struct.unpack('<H', stream.read(2))[0]
        frame_rate = frame_rate_raw / 256.0
        frame_count = struct.unpack('<H', stream.read(2))[0]
        
        header = SWFHeader(
            signature=signature,
            version=version,
            file_length=file_length,
            frame_size=frame_size,
            frame_rate=frame_rate,
            frame_count=frame_count,
            compressed=compressed,
            compression_type=compression_type
        )
        
        # Read tags
        tags = []
        while stream.tell() < len(stream.getvalue()):
            tag = self._read_tag(stream)
            if tag is None:
                break
            tags.append(tag)
            
            # End tag
            if tag.code == 0:
                break
        
        swf = SWFFile(
            path=name,
            header=header,
            tags=tags,
            raw_data=data
        )
        
        self.swf_files.append(swf)
        self._current_swf = swf
        
        return swf
    
    def _read_rect(self, stream: io.BytesIO) -> SWFRect:
        """Read RECT structure"""
        # First byte contains Nbits in top 5 bits
        first_byte = struct.unpack('B', stream.read(1))[0]
        nbits = first_byte >> 3
        
        if nbits == 0:
            return SWFRect()
        
        # Read remaining bits
        bits_needed = 5 + (4 * nbits)
        bytes_needed = (bits_needed + 7) // 8
        
        # Put back the first byte and read all needed bytes
        stream.seek(-1, 1)
        rect_bytes = stream.read(bytes_needed)
        
        # Parse bit fields
        bit_array = ''.join(format(b, '08b') for b in rect_bytes)
        
        pos = 5  # Skip nbits
        x_min = self._bits_to_signed(bit_array[pos:pos+nbits], nbits)
        pos += nbits
        x_max = self._bits_to_signed(bit_array[pos:pos+nbits], nbits)
        pos += nbits
        y_min = self._bits_to_signed(bit_array[pos:pos+nbits], nbits)
        pos += nbits
        y_max = self._bits_to_signed(bit_array[pos:pos+nbits], nbits)
        
        return SWFRect(x_min=x_min, x_max=x_max, y_min=y_min, y_max=y_max)
    
    def _bits_to_signed(self, bits: str, nbits: int) -> int:
        """Convert bit string to signed integer"""
        value = int(bits, 2)
        if value >= (1 << (nbits - 1)):
            value -= (1 << nbits)
        return value
    
    def _read_tag(self, stream: io.BytesIO) -> Optional[SWFTag]:
        """Read a single SWF tag"""
        offset = stream.tell()
        
        # Read tag header
        try:
            tag_code_and_length = struct.unpack('<H', stream.read(2))[0]
        except struct.error:
            return None
        
        code = tag_code_and_length >> 6
        length = tag_code_and_length & 0x3F
        
        # Long tag format
        if length == 0x3F:
            length = struct.unpack('<I', stream.read(4))[0]
        
        # Read tag data
        data = stream.read(length)
        
        name = SWF_TAGS.get(code, f"Unknown_{code}")
        
        tag = SWFTag(
            code=code,
            name=name,
            length=length,
            offset=offset,
            data=data
        )
        
        # Parse specific tags
        self._parse_tag_data(tag)
        
        return tag
    
    def _parse_tag_data(self, tag: SWFTag):
        """Parse specific tag data"""
        if tag.code == 9:  # SetBackgroundColor
            if len(tag.data) >= 3:
                tag.parsed_data = {
                    "r": tag.data[0],
                    "g": tag.data[1],
                    "b": tag.data[2]
                }
        
        elif tag.code == 69:  # FileAttributes
            if tag.data:
                flags = tag.data[0]
                tag.parsed_data = {
                    "use_direct_blit": bool(flags & 0x40),
                    "use_gpu": bool(flags & 0x20),
                    "has_metadata": bool(flags & 0x10),
                    "actionscript3": bool(flags & 0x08),
                    "use_network": bool(flags & 0x01)
                }
        
        elif tag.code == 77:  # Metadata
            try:
                tag.parsed_data = {"xml": tag.data.decode('utf-8')}
            except:
                pass
        
        elif tag.code == 76:  # SymbolClass
            self._parse_symbol_class(tag)
        
        elif tag.code == 82:  # DoABC
            self._parse_do_abc(tag)
    
    def _parse_symbol_class(self, tag: SWFTag):
        """Parse SymbolClass tag"""
        stream = io.BytesIO(tag.data)
        
        try:
            num_symbols = struct.unpack('<H', stream.read(2))[0]
            symbols = []
            
            for _ in range(num_symbols):
                tag_id = struct.unpack('<H', stream.read(2))[0]
                
                # Read null-terminated string
                name_bytes = []
                while True:
                    b = stream.read(1)
                    if not b or b == b'\x00':
                        break
                    name_bytes.append(b)
                
                name = b''.join(name_bytes).decode('utf-8', errors='replace')
                symbols.append({"id": tag_id, "name": name})
            
            tag.parsed_data = {"symbols": symbols}
        except:
            pass
    
    def _parse_do_abc(self, tag: SWFTag):
        """Parse DoABC tag header"""
        stream = io.BytesIO(tag.data)
        
        try:
            flags = struct.unpack('<I', stream.read(4))[0]
            
            # Read null-terminated name
            name_bytes = []
            while True:
                b = stream.read(1)
                if not b or b == b'\x00':
                    break
                name_bytes.append(b)
            
            name = b''.join(name_bytes).decode('utf-8', errors='replace')
            
            abc_data = stream.read()
            
            tag.parsed_data = {
                "flags": flags,
                "lazy_initialize": bool(flags & 1),
                "name": name,
                "abc_size": len(abc_data)
            }
        except:
            pass
    
    # Public API
    def get_current(self) -> Optional[SWFFile]:
        """Get current SWF file"""
        return self._current_swf
    
    def get_header(self) -> Optional[SWFHeader]:
        """Get current SWF header"""
        return self._current_swf.header if self._current_swf else None
    
    def get_tags(self, code: int = None) -> List[SWFTag]:
        """Get tags, optionally filtered by code"""
        if not self._current_swf:
            return []
        
        if code is not None:
            return self._current_swf.get_tags_by_type(code)
        return self._current_swf.tags
    
    def get_tag_summary(self) -> Dict[str, int]:
        """Get summary of tag types"""
        if not self._current_swf:
            return {}
        
        summary = {}
        for tag in self._current_swf.tags:
            summary[tag.name] = summary.get(tag.name, 0) + 1
        return summary
    
    def get_abc_data(self) -> List[bytes]:
        """Get raw ABC bytecode from DoABC tags"""
        if not self._current_swf:
            return []
        
        abc_data = []
        for tag in self._current_swf.get_abc_tags():
            if tag.data:
                # Skip DoABC header (flags + name)
                stream = io.BytesIO(tag.data)
                stream.read(4)  # flags
                while stream.read(1) != b'\x00':  # Skip name
                    pass
                abc_data.append(stream.read())
        
        return abc_data
    
    def get_symbols(self) -> List[Dict]:
        """Get symbol class mappings"""
        if not self._current_swf:
            return []
        
        tag = self._current_swf.get_symbol_class()
        if tag and "symbols" in tag.parsed_data:
            return tag.parsed_data["symbols"]
        return []
    
    def get_metadata(self) -> Optional[str]:
        """Get SWF metadata XML"""
        if not self._current_swf:
            return None
        
        tags = self._current_swf.get_tags_by_type(77)
        if tags and "xml" in tags[0].parsed_data:
            return tags[0].parsed_data["xml"]
        return None
    
    def export_structure(self, format: str = "json") -> str:
        """Export SWF structure"""
        if not self._current_swf:
            return ""
        
        import json
        
        if format == "json":
            data = {
                "header": self._current_swf.header.to_dict(),
                "tags": [t.to_dict() for t in self._current_swf.tags],
                "symbols": self.get_symbols()
            }
            return json.dumps(data, indent=2)
        
        elif format == "text":
            lines = [
                f"SWF File: {self._current_swf.path}",
                f"Version: {self._current_swf.header.version}",
                f"Size: {self._current_swf.header.file_length} bytes",
                f"Compressed: {self._current_swf.header.compression_type}",
                f"Frame Size: {self._current_swf.header.frame_size.width}x{self._current_swf.header.frame_size.height}",
                f"Frame Rate: {self._current_swf.header.frame_rate} fps",
                f"Frame Count: {self._current_swf.header.frame_count}",
                "",
                "Tags:",
            ]
            
            for tag in self._current_swf.tags:
                lines.append(f"  [{tag.code:3d}] {tag.name}: {tag.length} bytes @ {hex(tag.offset)}")
            
            return "\n".join(lines)
        
        return ""
