"""
SWF Codec - Flash SWF File Parser/Writer
=========================================

Parse and modify SWF (Shockwave Flash) files.
Complete structure parsing, tag manipulation, and ABC injection.

Features:
- SWF header parsing (compressed/uncompressed)
- Tag enumeration and parsing
- DoABC tag extraction for bytecode access
- Compression/decompression (zlib, LZMA)
- Tag injection and modification
"""

import struct
import io
import zlib
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import IntEnum

# Try LZMA support
try:
    import lzma
    HAS_LZMA = True
except ImportError:
    HAS_LZMA = False


class SWFTagType(IntEnum):
    """SWF tag types"""
    End = 0
    ShowFrame = 1
    DefineShape = 2
    PlaceObject = 4
    RemoveObject = 5
    DefineBits = 6
    DefineButton = 7
    JPEGTables = 8
    SetBackgroundColor = 9
    DefineFont = 10
    DefineText = 11
    DoAction = 12
    DefineFontInfo = 13
    DefineSound = 14
    StartSound = 15
    DefineButtonSound = 17
    SoundStreamHead = 18
    SoundStreamBlock = 19
    DefineBitsLossless = 20
    DefineBitsJPEG2 = 21
    DefineShape2 = 22
    DefineButtonCxform = 23
    Protect = 24
    PlaceObject2 = 26
    RemoveObject2 = 28
    DefineShape3 = 32
    DefineText2 = 33
    DefineButton2 = 34
    DefineBitsJPEG3 = 35
    DefineBitsLossless2 = 36
    DefineEditText = 37
    DefineSprite = 39
    FrameLabel = 43
    SoundStreamHead2 = 45
    DefineMorphShape = 46
    DefineFont2 = 48
    ExportAssets = 56
    ImportAssets = 57
    EnableDebugger = 58
    DoInitAction = 59
    DefineVideoStream = 60
    VideoFrame = 61
    DefineFontInfo2 = 62
    EnableDebugger2 = 64
    ScriptLimits = 65
    SetTabIndex = 66
    FileAttributes = 69
    PlaceObject3 = 70
    ImportAssets2 = 71
    DefineFontAlignZones = 73
    CSMTextSettings = 74
    DefineFont3 = 75
    SymbolClass = 76
    Metadata = 77
    DefineScalingGrid = 78
    DoABC = 82
    DefineShape4 = 83
    DefineMorphShape2 = 84
    DefineSceneAndFrameLabelData = 86
    DefineBinaryData = 87
    DefineFontName = 88
    StartSound2 = 89
    DefineBitsJPEG4 = 90
    DefineFont4 = 91
    EnableTelemetry = 93


@dataclass
class SWFTag:
    """SWF tag"""
    tag_type: int
    data: bytes
    offset: int = 0
    
    @property
    def name(self) -> str:
        try:
            return SWFTagType(self.tag_type).name
        except ValueError:
            return f"Tag_{self.tag_type}"
    
    @property
    def is_abc(self) -> bool:
        return self.tag_type == SWFTagType.DoABC
    
    def __repr__(self):
        return f"SWFTag({self.name}, {len(self.data)} bytes)"


@dataclass
class SWFHeader:
    """SWF file header"""
    signature: str  # 'FWS', 'CWS', 'ZWS'
    version: int
    file_length: int
    frame_size: Tuple[int, int, int, int]  # (xmin, xmax, ymin, ymax)
    frame_rate: float
    frame_count: int
    compressed: bool = False
    lzma_compressed: bool = False
    
    @property
    def width(self) -> int:
        return (self.frame_size[1] - self.frame_size[0]) // 20
    
    @property
    def height(self) -> int:
        return (self.frame_size[3] - self.frame_size[2]) // 20
    
    def __repr__(self):
        comp = "LZMA" if self.lzma_compressed else ("zlib" if self.compressed else "none")
        return f"SWFHeader(v{self.version}, {self.width}x{self.height}, {self.frame_count} frames, compression={comp})"


@dataclass
class DoABCTag:
    """DoABC tag with parsed ABC data"""
    flags: int
    name: str
    abc_data: bytes
    
    @property
    def lazy_initialize(self) -> bool:
        return bool(self.flags & 1)


class SWFCodec:
    """
    SWF File Codec
    
    Usage:
        codec = SWFCodec()
        
        # Parse SWF
        header, tags = codec.parse_file("game.swf")
        
        # Find ABC tags
        abc_tags = codec.get_abc_tags(tags)
        
        # Modify ABC
        for tag in abc_tags:
            abc = abc_codec.parse(tag.abc_data)
            abc_codec.patch_method_return_true(abc, "checkLicense")
            tag.abc_data = abc_codec.encode(abc)
        
        # Write modified SWF
        codec.write_file("patched.swf", header, tags)
    """
    
    def __init__(self):
        pass
    
    def parse_file(self, filepath: Union[str, Path]) -> Tuple[SWFHeader, List[SWFTag]]:
        """Parse SWF file"""
        filepath = Path(filepath)
        with open(filepath, 'rb') as f:
            data = f.read()
        return self.parse_bytes(data)
    
    def parse_bytes(self, data: bytes) -> Tuple[SWFHeader, List[SWFTag]]:
        """Parse SWF from bytes"""
        stream = io.BytesIO(data)
        
        # Read signature
        signature = stream.read(3).decode('ascii')
        
        # Determine compression
        compressed = (signature == 'CWS')
        lzma_compressed = (signature == 'ZWS')
        
        if signature not in ('FWS', 'CWS', 'ZWS'):
            raise ValueError(f"Invalid SWF signature: {signature}")
        
        # Read version and length
        version = struct.unpack('B', stream.read(1))[0]
        file_length = struct.unpack('<I', stream.read(4))[0]
        
        # Decompress if needed
        if lzma_compressed:
            if not HAS_LZMA:
                raise ImportError("LZMA support not available")
            # LZMA compressed
            compressed_size = struct.unpack('<I', stream.read(4))[0]
            lzma_props = stream.read(5)
            compressed_data = stream.read()
            decompressor = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[
                {'id': lzma.FILTER_LZMA1, 'preset': 6}
            ])
            body = decompressor.decompress(lzma_props + compressed_data)
        elif compressed:
            # zlib compressed
            body = zlib.decompress(stream.read())
        else:
            body = stream.read()
        
        body_stream = io.BytesIO(body)
        
        # Parse frame size (RECT)
        frame_size = self._read_rect(body_stream)
        
        # Frame rate and count
        frame_rate_raw = struct.unpack('<H', body_stream.read(2))[0]
        frame_rate = frame_rate_raw / 256.0
        frame_count = struct.unpack('<H', body_stream.read(2))[0]
        
        header = SWFHeader(
            signature=signature,
            version=version,
            file_length=file_length,
            frame_size=frame_size,
            frame_rate=frame_rate,
            frame_count=frame_count,
            compressed=compressed,
            lzma_compressed=lzma_compressed,
        )
        
        # Parse tags
        tags = []
        while body_stream.tell() < len(body):
            tag = self._read_tag(body_stream)
            if tag is None:
                break
            tags.append(tag)
            if tag.tag_type == SWFTagType.End:
                break
        
        return header, tags
    
    def write_file(self, filepath: Union[str, Path], header: SWFHeader, 
                   tags: List[SWFTag], compress: bool = None):
        """Write SWF file"""
        filepath = Path(filepath)
        data = self.encode(header, tags, compress)
        with open(filepath, 'wb') as f:
            f.write(data)
    
    def encode(self, header: SWFHeader, tags: List[SWFTag], 
               compress: bool = None) -> bytes:
        """Encode SWF to bytes"""
        # Build body
        body = io.BytesIO()
        
        # Write frame size
        self._write_rect(body, header.frame_size)
        
        # Frame rate and count
        body.write(struct.pack('<H', int(header.frame_rate * 256)))
        body.write(struct.pack('<H', header.frame_count))
        
        # Write tags
        for tag in tags:
            self._write_tag(body, tag)
        
        body_data = body.getvalue()
        
        # Determine compression
        if compress is None:
            compress = header.compressed
        
        # Build output
        output = io.BytesIO()
        
        if compress:
            output.write(b'CWS')
        else:
            output.write(b'FWS')
        
        output.write(struct.pack('B', header.version))
        
        # File length (uncompressed)
        file_length = 8 + len(body_data)
        output.write(struct.pack('<I', file_length))
        
        if compress:
            output.write(zlib.compress(body_data, 9))
        else:
            output.write(body_data)
        
        return output.getvalue()
    
    def _read_rect(self, stream: io.BytesIO) -> Tuple[int, int, int, int]:
        """Read RECT structure"""
        first_byte = struct.unpack('B', stream.read(1))[0]
        nbits = first_byte >> 3
        
        # Calculate total bits needed
        total_bits = 5 + nbits * 4
        total_bytes = (total_bits + 7) // 8
        
        # Read remaining bytes
        stream.seek(-1, 1)
        data = stream.read(total_bytes)
        
        # Extract values
        bits = ''.join(f'{b:08b}' for b in data)
        pos = 5
        
        def read_bits(n):
            nonlocal pos
            val = int(bits[pos:pos+n], 2) if n > 0 else 0
            # Handle signed
            if n > 0 and bits[pos] == '1':
                val -= (1 << n)
            pos += n
            return val
        
        xmin = read_bits(nbits)
        xmax = read_bits(nbits)
        ymin = read_bits(nbits)
        ymax = read_bits(nbits)
        
        return (xmin, xmax, ymin, ymax)
    
    def _write_rect(self, stream: io.BytesIO, rect: Tuple[int, int, int, int]):
        """Write RECT structure"""
        xmin, xmax, ymin, ymax = rect
        
        # Calculate nbits needed
        max_val = max(abs(xmin), abs(xmax), abs(ymin), abs(ymax))
        if max_val == 0:
            nbits = 1
        else:
            nbits = max_val.bit_length() + 1  # +1 for sign
        
        # Build bit string
        bits = f'{nbits:05b}'
        
        def to_bits(val, n):
            if val < 0:
                val = (1 << n) + val
            return f'{val:0{n}b}'
        
        bits += to_bits(xmin, nbits)
        bits += to_bits(xmax, nbits)
        bits += to_bits(ymin, nbits)
        bits += to_bits(ymax, nbits)
        
        # Pad to byte boundary
        while len(bits) % 8:
            bits += '0'
        
        # Convert to bytes
        data = bytes(int(bits[i:i+8], 2) for i in range(0, len(bits), 8))
        stream.write(data)
    
    def _read_tag(self, stream: io.BytesIO) -> Optional[SWFTag]:
        """Read SWF tag"""
        offset = stream.tell()
        
        tag_header = stream.read(2)
        if len(tag_header) < 2:
            return None
        
        tag_code_and_length = struct.unpack('<H', tag_header)[0]
        tag_type = tag_code_and_length >> 6
        length = tag_code_and_length & 0x3F
        
        # Long tag
        if length == 0x3F:
            length = struct.unpack('<I', stream.read(4))[0]
        
        data = stream.read(length)
        
        return SWFTag(tag_type=tag_type, data=data, offset=offset)
    
    def _write_tag(self, stream: io.BytesIO, tag: SWFTag):
        """Write SWF tag"""
        length = len(tag.data)
        
        if length < 0x3F:
            # Short tag
            tag_code_and_length = (tag.tag_type << 6) | length
            stream.write(struct.pack('<H', tag_code_and_length))
        else:
            # Long tag
            tag_code_and_length = (tag.tag_type << 6) | 0x3F
            stream.write(struct.pack('<H', tag_code_and_length))
            stream.write(struct.pack('<I', length))
        
        stream.write(tag.data)
    
    # ==================== ABC Tag Helpers ====================
    
    def get_abc_tags(self, tags: List[SWFTag]) -> List[DoABCTag]:
        """Extract DoABC tags"""
        abc_tags = []
        
        for tag in tags:
            if tag.tag_type == SWFTagType.DoABC:
                abc_tag = self._parse_doabc(tag.data)
                if abc_tag:
                    abc_tags.append(abc_tag)
        
        return abc_tags
    
    def _parse_doabc(self, data: bytes) -> Optional[DoABCTag]:
        """Parse DoABC tag data"""
        stream = io.BytesIO(data)
        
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
        
        return DoABCTag(flags=flags, name=name, abc_data=abc_data)
    
    def create_doabc_tag(self, abc_tag: DoABCTag) -> SWFTag:
        """Create DoABC tag from parsed data"""
        stream = io.BytesIO()
        stream.write(struct.pack('<I', abc_tag.flags))
        stream.write(abc_tag.name.encode('utf-8'))
        stream.write(b'\x00')
        stream.write(abc_tag.abc_data)
        
        return SWFTag(tag_type=SWFTagType.DoABC, data=stream.getvalue())
    
    def replace_abc(self, tags: List[SWFTag], abc_index: int, 
                    new_abc_data: bytes) -> bool:
        """Replace ABC data in a DoABC tag"""
        abc_count = 0
        for i, tag in enumerate(tags):
            if tag.tag_type == SWFTagType.DoABC:
                if abc_count == abc_index:
                    # Parse existing
                    abc_tag = self._parse_doabc(tag.data)
                    if abc_tag:
                        abc_tag.abc_data = new_abc_data
                        tags[i] = self.create_doabc_tag(abc_tag)
                        return True
                abc_count += 1
        return False
    
    # ==================== Tag Utilities ====================
    
    def find_tags_by_type(self, tags: List[SWFTag], tag_type: int) -> List[SWFTag]:
        """Find all tags of a specific type"""
        return [t for t in tags if t.tag_type == tag_type]
    
    def get_metadata(self, tags: List[SWFTag]) -> Optional[str]:
        """Get SWF metadata (XML)"""
        for tag in tags:
            if tag.tag_type == SWFTagType.Metadata:
                return tag.data.decode('utf-8', errors='replace')
        return None
    
    def get_symbol_classes(self, tags: List[SWFTag]) -> Dict[int, str]:
        """Get symbol class mappings"""
        symbols = {}
        for tag in tags:
            if tag.tag_type == SWFTagType.SymbolClass:
                stream = io.BytesIO(tag.data)
                count = struct.unpack('<H', stream.read(2))[0]
                for _ in range(count):
                    char_id = struct.unpack('<H', stream.read(2))[0]
                    name_bytes = []
                    while True:
                        b = stream.read(1)
                        if not b or b == b'\x00':
                            break
                        name_bytes.append(b)
                    name = b''.join(name_bytes).decode('utf-8', errors='replace')
                    symbols[char_id] = name
        return symbols
    
    def inject_tag(self, tags: List[SWFTag], new_tag: SWFTag, 
                   after_type: int = None, position: int = None) -> bool:
        """Inject a new tag into the tag list"""
        if position is not None:
            tags.insert(position, new_tag)
            return True
        
        if after_type is not None:
            for i, tag in enumerate(tags):
                if tag.tag_type == after_type:
                    tags.insert(i + 1, new_tag)
                    return True
        
        # Insert before End tag
        for i, tag in enumerate(tags):
            if tag.tag_type == SWFTagType.End:
                tags.insert(i, new_tag)
                return True
        
        tags.append(new_tag)
        return True


def test_swf_codec():
    """Test SWF codec"""
    print("=" * 60)
    print("SWF CODEC TEST")
    print("=" * 60)
    
    codec = SWFCodec()
    
    # Look for test SWF files
    test_paths = [
        Path(r"d:\svony_studio\libsrc\ffdec_lib\testdata"),
        Path(r"d:\svony_studio\FlashBrowser"),
    ]
    
    for test_path in test_paths:
        if test_path.exists():
            print(f"\n[+] Scanning: {test_path}")
            for swf_file in test_path.rglob("*.swf"):
                try:
                    print(f"\n    Parsing: {swf_file.name}")
                    header, tags = codec.parse_file(swf_file)
                    print(f"    Header: {header}")
                    print(f"    Tags: {len(tags)}")
                    
                    # Count tag types
                    tag_counts = {}
                    for tag in tags:
                        tag_counts[tag.name] = tag_counts.get(tag.name, 0) + 1
                    
                    print(f"    Tag types: {len(tag_counts)}")
                    
                    # Show ABC tags
                    abc_tags = codec.get_abc_tags(tags)
                    if abc_tags:
                        print(f"    DoABC tags: {len(abc_tags)}")
                        for abc in abc_tags[:3]:
                            print(f"      - {abc.name}: {len(abc.abc_data)} bytes")
                    
                    # Show symbols
                    symbols = codec.get_symbol_classes(tags)
                    if symbols:
                        print(f"    Symbols: {len(symbols)}")
                    
                    break  # Just test first SWF
                    
                except Exception as e:
                    print(f"    Error: {e}")
    
    print("\n[+] SWF Codec ready for use")


if __name__ == "__main__":
    test_swf_codec()
