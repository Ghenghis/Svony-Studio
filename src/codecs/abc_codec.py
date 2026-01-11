"""
ABC Codec - ActionScript ByteCode Parser/Writer
================================================

Parse and modify ActionScript Byte Code (ABC) from SWF files.
Enables runtime patching without external tools like FFDec.

Features:
- Full ABC file structure parsing
- Method body reading/modification
- Constant pool manipulation
- Class/trait injection
- Opcode-level bytecode editing

ABC Format:
- Constant pools (ints, uints, doubles, strings, namespaces, etc.)
- Methods, metadata, classes, scripts
- Method bodies with opcodes
"""

import struct
import io
import zlib
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import IntEnum


class ABCOpcode(IntEnum):
    """AVM2 Opcodes (partial list - most common)"""
    OP_bkpt = 0x01
    OP_nop = 0x02
    OP_throw = 0x03
    OP_getsuper = 0x04
    OP_setsuper = 0x05
    OP_dxns = 0x06
    OP_dxnslate = 0x07
    OP_kill = 0x08
    OP_label = 0x09
    OP_ifnlt = 0x0C
    OP_ifnle = 0x0D
    OP_ifngt = 0x0E
    OP_ifnge = 0x0F
    OP_jump = 0x10
    OP_iftrue = 0x11
    OP_iffalse = 0x12
    OP_ifeq = 0x13
    OP_ifne = 0x14
    OP_iflt = 0x15
    OP_ifle = 0x16
    OP_ifgt = 0x17
    OP_ifge = 0x18
    OP_ifstricteq = 0x19
    OP_ifstrictne = 0x1A
    OP_lookupswitch = 0x1B
    OP_pushwith = 0x1C
    OP_popscope = 0x1D
    OP_nextname = 0x1E
    OP_hasnext = 0x1F
    OP_pushnull = 0x20
    OP_pushundefined = 0x21
    OP_pushconstant = 0x22
    OP_nextvalue = 0x23
    OP_pushbyte = 0x24
    OP_pushshort = 0x25
    OP_pushtrue = 0x26
    OP_pushfalse = 0x27
    OP_pushnan = 0x28
    OP_pop = 0x29
    OP_dup = 0x2A
    OP_swap = 0x2B
    OP_pushstring = 0x2C
    OP_pushint = 0x2D
    OP_pushuint = 0x2E
    OP_pushdouble = 0x2F
    OP_pushscope = 0x30
    OP_pushnamespace = 0x31
    OP_hasnext2 = 0x32
    OP_newfunction = 0x40
    OP_call = 0x41
    OP_construct = 0x42
    OP_callmethod = 0x43
    OP_callstatic = 0x44
    OP_callsuper = 0x45
    OP_callproperty = 0x46
    OP_returnvoid = 0x47
    OP_returnvalue = 0x48
    OP_constructsuper = 0x49
    OP_constructprop = 0x4A
    OP_callsuperid = 0x4B
    OP_callproplex = 0x4C
    OP_callinterface = 0x4D
    OP_callsupervoid = 0x4E
    OP_callpropvoid = 0x4F
    OP_newobject = 0x55
    OP_newarray = 0x56
    OP_newactivation = 0x57
    OP_newclass = 0x58
    OP_getdescendants = 0x59
    OP_newcatch = 0x5A
    OP_findpropstrict = 0x5D
    OP_findproperty = 0x5E
    OP_finddef = 0x5F
    OP_getlex = 0x60
    OP_setproperty = 0x61
    OP_getlocal = 0x62
    OP_setlocal = 0x63
    OP_getglobalscope = 0x64
    OP_getscopeobject = 0x65
    OP_getproperty = 0x66
    OP_getouterscope = 0x67
    OP_initproperty = 0x68
    OP_setpropertylate = 0x69
    OP_deleteproperty = 0x6A
    OP_deletepropertylate = 0x6B
    OP_getslot = 0x6C
    OP_setslot = 0x6D
    OP_getglobalslot = 0x6E
    OP_setglobalslot = 0x6F
    OP_convert_s = 0x70
    OP_esc_xelem = 0x71
    OP_esc_xattr = 0x72
    OP_convert_i = 0x73
    OP_convert_u = 0x74
    OP_convert_d = 0x75
    OP_convert_b = 0x76
    OP_convert_o = 0x77
    OP_checkfilter = 0x78
    OP_coerce = 0x80
    OP_coerce_b = 0x81
    OP_coerce_a = 0x82
    OP_coerce_i = 0x83
    OP_coerce_d = 0x84
    OP_coerce_s = 0x85
    OP_astype = 0x86
    OP_astypelate = 0x87
    OP_coerce_u = 0x88
    OP_coerce_o = 0x89
    OP_negate = 0x90
    OP_increment = 0x91
    OP_inclocal = 0x92
    OP_decrement = 0x93
    OP_declocal = 0x94
    OP_typeof = 0x95
    OP_not = 0x96
    OP_bitnot = 0x97
    OP_add = 0xA0
    OP_subtract = 0xA1
    OP_multiply = 0xA2
    OP_divide = 0xA3
    OP_modulo = 0xA4
    OP_lshift = 0xA5
    OP_rshift = 0xA6
    OP_urshift = 0xA7
    OP_bitand = 0xA8
    OP_bitor = 0xA9
    OP_bitxor = 0xAA
    OP_equals = 0xAB
    OP_strictequals = 0xAC
    OP_lessthan = 0xAD
    OP_lessequals = 0xAE
    OP_greaterthan = 0xAF
    OP_greaterequals = 0xB0
    OP_instanceof = 0xB1
    OP_istype = 0xB2
    OP_istypelate = 0xB3
    OP_in = 0xB4
    OP_increment_i = 0xC0
    OP_decrement_i = 0xC1
    OP_inclocal_i = 0xC2
    OP_declocal_i = 0xC3
    OP_negate_i = 0xC4
    OP_add_i = 0xC5
    OP_subtract_i = 0xC6
    OP_multiply_i = 0xC7
    OP_getlocal0 = 0xD0
    OP_getlocal1 = 0xD1
    OP_getlocal2 = 0xD2
    OP_getlocal3 = 0xD3
    OP_setlocal0 = 0xD4
    OP_setlocal1 = 0xD5
    OP_setlocal2 = 0xD6
    OP_setlocal3 = 0xD7
    OP_debug = 0xEF
    OP_debugline = 0xF0
    OP_debugfile = 0xF1
    OP_bkptline = 0xF2


# Opcode argument counts
OPCODE_ARGS = {
    0x24: 1,  # pushbyte
    0x25: 1,  # pushshort
    0x2C: 1,  # pushstring
    0x2D: 1,  # pushint
    0x2E: 1,  # pushuint
    0x2F: 1,  # pushdouble
    0x31: 1,  # pushnamespace
    0x40: 1,  # newfunction
    0x41: 1,  # call
    0x42: 1,  # construct
    0x43: 2,  # callmethod
    0x44: 2,  # callstatic
    0x45: 2,  # callsuper
    0x46: 2,  # callproperty
    0x49: 1,  # constructsuper
    0x4A: 2,  # constructprop
    0x4C: 2,  # callproplex
    0x4E: 2,  # callsupervoid
    0x4F: 2,  # callpropvoid
    0x55: 1,  # newobject
    0x56: 1,  # newarray
    0x58: 1,  # newclass
    0x59: 1,  # getdescendants
    0x5A: 1,  # newcatch
    0x5D: 1,  # findpropstrict
    0x5E: 1,  # findproperty
    0x60: 1,  # getlex
    0x61: 1,  # setproperty
    0x62: 1,  # getlocal
    0x63: 1,  # setlocal
    0x65: 1,  # getscopeobject
    0x66: 1,  # getproperty
    0x68: 1,  # initproperty
    0x6A: 1,  # deleteproperty
    0x6C: 1,  # getslot
    0x6D: 1,  # setslot
    0x6E: 1,  # getglobalslot
    0x6F: 1,  # setglobalslot
    0x80: 1,  # coerce
    0x86: 1,  # astype
    0x92: 1,  # inclocal
    0x94: 1,  # declocal
    0xB2: 1,  # istype
    0xC2: 1,  # inclocal_i
    0xC3: 1,  # declocal_i
    0x10: 1,  # jump (s24)
    0x11: 1,  # iftrue (s24)
    0x12: 1,  # iffalse (s24)
    0x13: 1,  # ifeq (s24)
    0x14: 1,  # ifne (s24)
    0x15: 1,  # iflt (s24)
    0x16: 1,  # ifle (s24)
    0x17: 1,  # ifgt (s24)
    0x18: 1,  # ifge (s24)
    0x04: 1,  # getsuper
    0x05: 1,  # setsuper
    0x06: 1,  # dxns
    0x08: 1,  # kill
    0x32: 2,  # hasnext2
}


@dataclass
class ABCInstruction:
    """A single bytecode instruction"""
    opcode: int
    args: List[int] = field(default_factory=list)
    offset: int = 0
    
    @property
    def name(self) -> str:
        try:
            return ABCOpcode(self.opcode).name
        except ValueError:
            return f"OP_0x{self.opcode:02X}"
    
    def __repr__(self):
        if self.args:
            return f"{self.name}({', '.join(map(str, self.args))})"
        return self.name


@dataclass
class ABCMethod:
    """ABC Method definition"""
    index: int
    name: str = ""
    param_count: int = 0
    return_type: int = 0
    param_types: List[int] = field(default_factory=list)
    flags: int = 0
    body_index: int = -1
    
    # Method body (if present)
    max_stack: int = 0
    local_count: int = 0
    init_scope_depth: int = 0
    max_scope_depth: int = 0
    code: bytes = b""
    instructions: List[ABCInstruction] = field(default_factory=list)
    exceptions: List[Dict] = field(default_factory=list)
    traits: List[Dict] = field(default_factory=list)


@dataclass
class ABCClass:
    """ABC Class definition"""
    index: int
    name: str = ""
    super_name: str = ""
    flags: int = 0
    interfaces: List[int] = field(default_factory=list)
    iinit: int = 0  # Instance initializer method
    cinit: int = 0  # Class initializer method
    traits: List[Dict] = field(default_factory=list)
    instance_traits: List[Dict] = field(default_factory=list)


@dataclass
class ABCFile:
    """Parsed ABC file"""
    major_version: int = 46
    minor_version: int = 16
    
    # Constant pools
    ints: List[int] = field(default_factory=lambda: [0])
    uints: List[int] = field(default_factory=lambda: [0])
    doubles: List[float] = field(default_factory=lambda: [0.0])
    strings: List[str] = field(default_factory=lambda: [""])
    namespaces: List[Dict] = field(default_factory=list)
    ns_sets: List[List[int]] = field(default_factory=list)
    multinames: List[Dict] = field(default_factory=list)
    
    # Definitions
    methods: List[ABCMethod] = field(default_factory=list)
    metadata: List[Dict] = field(default_factory=list)
    classes: List[ABCClass] = field(default_factory=list)
    scripts: List[Dict] = field(default_factory=list)
    method_bodies: List[Dict] = field(default_factory=list)
    
    def get_string(self, index: int) -> str:
        """Get string from constant pool"""
        if 0 <= index < len(self.strings):
            return self.strings[index]
        return ""
    
    def add_string(self, s: str) -> int:
        """Add string to constant pool, return index"""
        if s in self.strings:
            return self.strings.index(s)
        self.strings.append(s)
        return len(self.strings) - 1
    
    def find_method_by_name(self, name: str) -> Optional[ABCMethod]:
        """Find method by name"""
        for method in self.methods:
            if method.name == name:
                return method
        return None
    
    def find_class_by_name(self, name: str) -> Optional[ABCClass]:
        """Find class by name"""
        for cls in self.classes:
            if cls.name == name:
                return cls
        return None


class ABCCodec:
    """
    ActionScript ByteCode Codec
    
    Usage:
        codec = ABCCodec()
        
        # Parse ABC from bytes
        abc = codec.parse(abc_bytes)
        
        # Find and modify method
        method = abc.find_method_by_name("checkLicense")
        method.code = codec.make_return_true()
        
        # Write modified ABC
        new_bytes = codec.encode(abc)
        
        # Inject into SWF
        swf_codec.replace_abc(swf_data, new_bytes)
    """
    
    def __init__(self):
        self._stream: Optional[io.BytesIO] = None
    
    def parse(self, data: bytes) -> ABCFile:
        """Parse ABC file from bytes"""
        self._stream = io.BytesIO(data)
        abc = ABCFile()
        
        # Version
        abc.minor_version = struct.unpack('<H', self._stream.read(2))[0]
        abc.major_version = struct.unpack('<H', self._stream.read(2))[0]
        
        # Constant pools
        self._read_constant_pool(abc)
        
        # Methods
        method_count = self._read_u30()
        for i in range(method_count):
            abc.methods.append(self._read_method(i))
        
        # Metadata
        metadata_count = self._read_u30()
        for _ in range(metadata_count):
            abc.metadata.append(self._read_metadata())
        
        # Classes
        class_count = self._read_u30()
        for i in range(class_count):
            abc.classes.append(self._read_instance(i, abc))
        
        # Class static initializers
        for i in range(class_count):
            abc.classes[i].cinit = self._read_u30()
            trait_count = self._read_u30()
            for _ in range(trait_count):
                abc.classes[i].traits.append(self._read_trait())
        
        # Scripts
        script_count = self._read_u30()
        for _ in range(script_count):
            script = {'init': self._read_u30(), 'traits': []}
            trait_count = self._read_u30()
            for _ in range(trait_count):
                script['traits'].append(self._read_trait())
            abc.scripts.append(script)
        
        # Method bodies
        body_count = self._read_u30()
        for _ in range(body_count):
            body = self._read_method_body()
            abc.method_bodies.append(body)
            
            # Link body to method
            if body['method'] < len(abc.methods):
                method = abc.methods[body['method']]
                method.body_index = len(abc.method_bodies) - 1
                method.max_stack = body['max_stack']
                method.local_count = body['local_count']
                method.init_scope_depth = body['init_scope_depth']
                method.max_scope_depth = body['max_scope_depth']
                method.code = body['code']
                method.instructions = self.disassemble(body['code'])
        
        return abc
    
    def encode(self, abc: ABCFile) -> bytes:
        """Encode ABCFile to bytes"""
        self._stream = io.BytesIO()
        
        # Version
        self._stream.write(struct.pack('<H', abc.minor_version))
        self._stream.write(struct.pack('<H', abc.major_version))
        
        # Constant pools
        self._write_constant_pool(abc)
        
        # Methods
        self._write_u30(len(abc.methods))
        for method in abc.methods:
            self._write_method(method)
        
        # Metadata
        self._write_u30(len(abc.metadata))
        for meta in abc.metadata:
            self._write_metadata(meta)
        
        # Instance info (classes)
        self._write_u30(len(abc.classes))
        for cls in abc.classes:
            self._write_instance(cls, abc)
        
        # Class info
        for cls in abc.classes:
            self._write_u30(cls.cinit)
            self._write_u30(len(cls.traits))
            for trait in cls.traits:
                self._write_trait(trait)
        
        # Scripts
        self._write_u30(len(abc.scripts))
        for script in abc.scripts:
            self._write_u30(script['init'])
            self._write_u30(len(script['traits']))
            for trait in script['traits']:
                self._write_trait(trait)
        
        # Method bodies
        self._write_u30(len(abc.method_bodies))
        for body in abc.method_bodies:
            self._write_method_body(body)
        
        return self._stream.getvalue()
    
    def disassemble(self, code: bytes) -> List[ABCInstruction]:
        """Disassemble bytecode to instructions"""
        instructions = []
        stream = io.BytesIO(code)
        
        while stream.tell() < len(code):
            offset = stream.tell()
            opcode = struct.unpack('B', stream.read(1))[0]
            args = []
            
            # Read arguments based on opcode
            arg_count = OPCODE_ARGS.get(opcode, 0)
            
            if opcode == 0x1B:  # lookupswitch
                default_offset = self._read_s24_from(stream)
                case_count = self._read_u30_from(stream) + 1
                args = [default_offset] + [self._read_s24_from(stream) for _ in range(case_count)]
            elif opcode == 0xEF:  # debug
                args = [
                    struct.unpack('B', stream.read(1))[0],
                    self._read_u30_from(stream),
                    struct.unpack('B', stream.read(1))[0],
                    self._read_u30_from(stream),
                ]
            elif opcode in (0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1A):
                # Jump/branch instructions use s24
                args = [self._read_s24_from(stream)]
            elif opcode == 0x24:  # pushbyte
                args = [struct.unpack('b', stream.read(1))[0]]
            elif opcode == 0x25:  # pushshort
                args = [self._read_u30_from(stream)]
            elif arg_count > 0:
                args = [self._read_u30_from(stream) for _ in range(arg_count)]
            
            instructions.append(ABCInstruction(opcode=opcode, args=args, offset=offset))
        
        return instructions
    
    def assemble(self, instructions: List[ABCInstruction]) -> bytes:
        """Assemble instructions to bytecode"""
        stream = io.BytesIO()
        
        for instr in instructions:
            stream.write(struct.pack('B', instr.opcode))
            
            if instr.opcode == 0x1B:  # lookupswitch
                self._write_s24_to(stream, instr.args[0])
                self._write_u30_to(stream, len(instr.args) - 2)
                for case_offset in instr.args[1:]:
                    self._write_s24_to(stream, case_offset)
            elif instr.opcode == 0xEF:  # debug
                stream.write(struct.pack('B', instr.args[0]))
                self._write_u30_to(stream, instr.args[1])
                stream.write(struct.pack('B', instr.args[2]))
                self._write_u30_to(stream, instr.args[3])
            elif instr.opcode in (0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1A):
                self._write_s24_to(stream, instr.args[0] if instr.args else 0)
            elif instr.opcode == 0x24:  # pushbyte
                stream.write(struct.pack('b', instr.args[0] if instr.args else 0))
            elif instr.opcode == 0x25:  # pushshort
                self._write_u30_to(stream, instr.args[0] if instr.args else 0)
            else:
                for arg in instr.args:
                    self._write_u30_to(stream, arg)
        
        return stream.getvalue()
    
    # ==================== Bytecode Patches ====================
    
    def make_return_true(self) -> bytes:
        """Create bytecode that returns true"""
        return self.assemble([
            ABCInstruction(ABCOpcode.OP_getlocal0),
            ABCInstruction(ABCOpcode.OP_pushscope),
            ABCInstruction(ABCOpcode.OP_pushtrue),
            ABCInstruction(ABCOpcode.OP_returnvalue),
        ])
    
    def make_return_false(self) -> bytes:
        """Create bytecode that returns false"""
        return self.assemble([
            ABCInstruction(ABCOpcode.OP_getlocal0),
            ABCInstruction(ABCOpcode.OP_pushscope),
            ABCInstruction(ABCOpcode.OP_pushfalse),
            ABCInstruction(ABCOpcode.OP_returnvalue),
        ])
    
    def make_return_int(self, value: int) -> bytes:
        """Create bytecode that returns integer"""
        return self.assemble([
            ABCInstruction(ABCOpcode.OP_getlocal0),
            ABCInstruction(ABCOpcode.OP_pushscope),
            ABCInstruction(ABCOpcode.OP_pushint, [value]),
            ABCInstruction(ABCOpcode.OP_returnvalue),
        ])
    
    def make_nop_function(self) -> bytes:
        """Create empty function (returnvoid)"""
        return self.assemble([
            ABCInstruction(ABCOpcode.OP_getlocal0),
            ABCInstruction(ABCOpcode.OP_pushscope),
            ABCInstruction(ABCOpcode.OP_returnvoid),
        ])
    
    def patch_method_return_true(self, abc: ABCFile, method_name: str) -> bool:
        """Patch a method to always return true"""
        method = abc.find_method_by_name(method_name)
        if method and method.body_index >= 0:
            method.code = self.make_return_true()
            method.instructions = self.disassemble(method.code)
            abc.method_bodies[method.body_index]['code'] = method.code
            return True
        return False
    
    def patch_method_return_value(self, abc: ABCFile, method_name: str, value: int) -> bool:
        """Patch a method to return specific integer"""
        method = abc.find_method_by_name(method_name)
        if method and method.body_index >= 0:
            method.code = self.make_return_int(value)
            method.instructions = self.disassemble(method.code)
            abc.method_bodies[method.body_index]['code'] = method.code
            return True
        return False
    
    # ==================== U30/S24 Reading ====================
    
    def _read_u30(self) -> int:
        """Read variable-length unsigned 30-bit integer"""
        return self._read_u30_from(self._stream)
    
    def _read_u30_from(self, stream: io.BytesIO) -> int:
        result = 0
        shift = 0
        for _ in range(5):
            b = struct.unpack('B', stream.read(1))[0]
            result |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
        return result
    
    def _read_s24_from(self, stream: io.BytesIO) -> int:
        """Read signed 24-bit integer"""
        data = stream.read(3)
        value = data[0] | (data[1] << 8) | (data[2] << 16)
        if value & 0x800000:
            value -= 0x1000000
        return value
    
    def _write_u30(self, value: int):
        self._write_u30_to(self._stream, value)
    
    def _write_u30_to(self, stream: io.BytesIO, value: int):
        """Write variable-length unsigned 30-bit integer"""
        while True:
            byte = value & 0x7F
            value >>= 7
            if value:
                byte |= 0x80
            stream.write(struct.pack('B', byte))
            if not value:
                break
    
    def _write_s24_to(self, stream: io.BytesIO, value: int):
        """Write signed 24-bit integer"""
        if value < 0:
            value += 0x1000000
        stream.write(bytes([value & 0xFF, (value >> 8) & 0xFF, (value >> 16) & 0xFF]))
    
    # ==================== Constant Pool ====================
    
    def _read_constant_pool(self, abc: ABCFile):
        """Read constant pools"""
        # Integers
        count = self._read_u30()
        abc.ints = [0]
        for _ in range(count - 1 if count > 0 else 0):
            abc.ints.append(self._read_s32())
        
        # Unsigned integers
        count = self._read_u30()
        abc.uints = [0]
        for _ in range(count - 1 if count > 0 else 0):
            abc.uints.append(self._read_u30())
        
        # Doubles
        count = self._read_u30()
        abc.doubles = [float('nan')]
        for _ in range(count - 1 if count > 0 else 0):
            abc.doubles.append(struct.unpack('<d', self._stream.read(8))[0])
        
        # Strings
        count = self._read_u30()
        abc.strings = [""]
        for _ in range(count - 1 if count > 0 else 0):
            length = self._read_u30()
            abc.strings.append(self._stream.read(length).decode('utf-8'))
        
        # Namespaces
        count = self._read_u30()
        abc.namespaces = [{}]
        for _ in range(count - 1 if count > 0 else 0):
            kind = struct.unpack('B', self._stream.read(1))[0]
            name = self._read_u30()
            abc.namespaces.append({'kind': kind, 'name': name})
        
        # Namespace sets
        count = self._read_u30()
        abc.ns_sets = [[]]
        for _ in range(count - 1 if count > 0 else 0):
            ns_count = self._read_u30()
            abc.ns_sets.append([self._read_u30() for _ in range(ns_count)])
        
        # Multinames
        count = self._read_u30()
        abc.multinames = [{}]
        for _ in range(count - 1 if count > 0 else 0):
            abc.multinames.append(self._read_multiname())
    
    def _read_s32(self) -> int:
        """Read signed 32-bit variable-length integer"""
        result = self._read_u30()
        if result & 0x80000000:
            result -= 0x100000000
        return result
    
    def _read_multiname(self) -> Dict:
        """Read multiname from constant pool"""
        kind = struct.unpack('B', self._stream.read(1))[0]
        mn = {'kind': kind}
        
        if kind in (0x07, 0x0D):  # QName, QNameA
            mn['ns'] = self._read_u30()
            mn['name'] = self._read_u30()
        elif kind in (0x0F, 0x10):  # RTQName, RTQNameA
            mn['name'] = self._read_u30()
        elif kind in (0x11, 0x12):  # RTQNameL, RTQNameLA
            pass
        elif kind in (0x09, 0x0E):  # Multiname, MultinameA
            mn['name'] = self._read_u30()
            mn['ns_set'] = self._read_u30()
        elif kind in (0x1B, 0x1C):  # MultinameL, MultinameLA
            mn['ns_set'] = self._read_u30()
        elif kind == 0x1D:  # TypeName
            mn['name'] = self._read_u30()
            param_count = self._read_u30()
            mn['params'] = [self._read_u30() for _ in range(param_count)]
        
        return mn
    
    def _write_constant_pool(self, abc: ABCFile):
        """Write constant pools"""
        # Integers
        self._write_u30(len(abc.ints))
        for i in abc.ints[1:]:
            self._write_s32(i)
        
        # Unsigned integers
        self._write_u30(len(abc.uints))
        for u in abc.uints[1:]:
            self._write_u30(u)
        
        # Doubles
        self._write_u30(len(abc.doubles))
        for d in abc.doubles[1:]:
            self._stream.write(struct.pack('<d', d))
        
        # Strings
        self._write_u30(len(abc.strings))
        for s in abc.strings[1:]:
            data = s.encode('utf-8')
            self._write_u30(len(data))
            self._stream.write(data)
        
        # Namespaces
        self._write_u30(len(abc.namespaces))
        for ns in abc.namespaces[1:]:
            self._stream.write(struct.pack('B', ns.get('kind', 0)))
            self._write_u30(ns.get('name', 0))
        
        # Namespace sets
        self._write_u30(len(abc.ns_sets))
        for ns_set in abc.ns_sets[1:]:
            self._write_u30(len(ns_set))
            for ns in ns_set:
                self._write_u30(ns)
        
        # Multinames
        self._write_u30(len(abc.multinames))
        for mn in abc.multinames[1:]:
            self._write_multiname(mn)
    
    def _write_s32(self, value: int):
        """Write signed 32-bit variable-length integer"""
        if value < 0:
            value += 0x100000000
        self._write_u30(value)
    
    def _write_multiname(self, mn: Dict):
        """Write multiname"""
        kind = mn.get('kind', 0)
        self._stream.write(struct.pack('B', kind))
        
        if kind in (0x07, 0x0D):
            self._write_u30(mn.get('ns', 0))
            self._write_u30(mn.get('name', 0))
        elif kind in (0x0F, 0x10):
            self._write_u30(mn.get('name', 0))
        elif kind in (0x09, 0x0E):
            self._write_u30(mn.get('name', 0))
            self._write_u30(mn.get('ns_set', 0))
        elif kind in (0x1B, 0x1C):
            self._write_u30(mn.get('ns_set', 0))
        elif kind == 0x1D:
            self._write_u30(mn.get('name', 0))
            params = mn.get('params', [])
            self._write_u30(len(params))
            for p in params:
                self._write_u30(p)
    
    # ==================== Methods ====================
    
    def _read_method(self, index: int) -> ABCMethod:
        """Read method info"""
        method = ABCMethod(index=index)
        method.param_count = self._read_u30()
        method.return_type = self._read_u30()
        method.param_types = [self._read_u30() for _ in range(method.param_count)]
        name_idx = self._read_u30()
        method.flags = struct.unpack('B', self._stream.read(1))[0]
        
        if method.flags & 0x08:  # Has optional params
            opt_count = self._read_u30()
            for _ in range(opt_count):
                self._read_u30()  # value
                struct.unpack('B', self._stream.read(1))[0]  # kind
        
        if method.flags & 0x80:  # Has param names
            for _ in range(method.param_count):
                self._read_u30()
        
        return method
    
    def _write_method(self, method: ABCMethod):
        """Write method info"""
        self._write_u30(method.param_count)
        self._write_u30(method.return_type)
        for pt in method.param_types:
            self._write_u30(pt)
        self._write_u30(0)  # name index
        self._stream.write(struct.pack('B', method.flags))
    
    def _read_metadata(self) -> Dict:
        """Read metadata"""
        name = self._read_u30()
        item_count = self._read_u30()
        items = [(self._read_u30(), self._read_u30()) for _ in range(item_count)]
        return {'name': name, 'items': items}
    
    def _write_metadata(self, meta: Dict):
        """Write metadata"""
        self._write_u30(meta.get('name', 0))
        items = meta.get('items', [])
        self._write_u30(len(items))
        for key, value in items:
            self._write_u30(key)
            self._write_u30(value)
    
    def _read_instance(self, index: int, abc: ABCFile) -> ABCClass:
        """Read instance info"""
        cls = ABCClass(index=index)
        name_idx = self._read_u30()
        super_idx = self._read_u30()
        cls.flags = struct.unpack('B', self._stream.read(1))[0]
        
        if cls.flags & 0x08:  # Protected namespace
            self._read_u30()
        
        interface_count = self._read_u30()
        cls.interfaces = [self._read_u30() for _ in range(interface_count)]
        cls.iinit = self._read_u30()
        
        trait_count = self._read_u30()
        cls.instance_traits = [self._read_trait() for _ in range(trait_count)]
        
        # Resolve names
        if 0 < name_idx < len(abc.multinames):
            mn = abc.multinames[name_idx]
            name_str_idx = mn.get('name', 0)
            if 0 < name_str_idx < len(abc.strings):
                cls.name = abc.strings[name_str_idx]
        
        return cls
    
    def _write_instance(self, cls: ABCClass, abc: ABCFile):
        """Write instance info"""
        self._write_u30(0)  # name
        self._write_u30(0)  # super
        self._stream.write(struct.pack('B', cls.flags))
        
        if cls.flags & 0x08:
            self._write_u30(0)
        
        self._write_u30(len(cls.interfaces))
        for iface in cls.interfaces:
            self._write_u30(iface)
        
        self._write_u30(cls.iinit)
        self._write_u30(len(cls.instance_traits))
        for trait in cls.instance_traits:
            self._write_trait(trait)
    
    def _read_trait(self) -> Dict:
        """Read trait"""
        name = self._read_u30()
        kind_byte = struct.unpack('B', self._stream.read(1))[0]
        kind = kind_byte & 0x0F
        attrs = (kind_byte >> 4) & 0x0F
        
        trait = {'name': name, 'kind': kind, 'attrs': attrs}
        
        if kind in (0, 6):  # Slot, Const
            trait['slot_id'] = self._read_u30()
            trait['type_name'] = self._read_u30()
            trait['vindex'] = self._read_u30()
            if trait['vindex']:
                trait['vkind'] = struct.unpack('B', self._stream.read(1))[0]
        elif kind in (1, 2, 3):  # Method, Getter, Setter
            trait['disp_id'] = self._read_u30()
            trait['method'] = self._read_u30()
        elif kind == 4:  # Class
            trait['slot_id'] = self._read_u30()
            trait['classi'] = self._read_u30()
        elif kind == 5:  # Function
            trait['slot_id'] = self._read_u30()
            trait['function'] = self._read_u30()
        
        if attrs & 0x04:  # Has metadata
            meta_count = self._read_u30()
            trait['metadata'] = [self._read_u30() for _ in range(meta_count)]
        
        return trait
    
    def _write_trait(self, trait: Dict):
        """Write trait"""
        self._write_u30(trait.get('name', 0))
        kind = trait.get('kind', 0)
        attrs = trait.get('attrs', 0)
        self._stream.write(struct.pack('B', kind | (attrs << 4)))
        
        if kind in (0, 6):
            self._write_u30(trait.get('slot_id', 0))
            self._write_u30(trait.get('type_name', 0))
            vindex = trait.get('vindex', 0)
            self._write_u30(vindex)
            if vindex:
                self._stream.write(struct.pack('B', trait.get('vkind', 0)))
        elif kind in (1, 2, 3):
            self._write_u30(trait.get('disp_id', 0))
            self._write_u30(trait.get('method', 0))
        elif kind == 4:
            self._write_u30(trait.get('slot_id', 0))
            self._write_u30(trait.get('classi', 0))
        elif kind == 5:
            self._write_u30(trait.get('slot_id', 0))
            self._write_u30(trait.get('function', 0))
        
        if attrs & 0x04:
            metadata = trait.get('metadata', [])
            self._write_u30(len(metadata))
            for m in metadata:
                self._write_u30(m)
    
    def _read_method_body(self) -> Dict:
        """Read method body"""
        body = {
            'method': self._read_u30(),
            'max_stack': self._read_u30(),
            'local_count': self._read_u30(),
            'init_scope_depth': self._read_u30(),
            'max_scope_depth': self._read_u30(),
        }
        
        code_length = self._read_u30()
        body['code'] = self._stream.read(code_length)
        
        exception_count = self._read_u30()
        body['exceptions'] = []
        for _ in range(exception_count):
            body['exceptions'].append({
                'from': self._read_u30(),
                'to': self._read_u30(),
                'target': self._read_u30(),
                'exc_type': self._read_u30(),
                'var_name': self._read_u30(),
            })
        
        trait_count = self._read_u30()
        body['traits'] = [self._read_trait() for _ in range(trait_count)]
        
        return body
    
    def _write_method_body(self, body: Dict):
        """Write method body"""
        self._write_u30(body.get('method', 0))
        self._write_u30(body.get('max_stack', 0))
        self._write_u30(body.get('local_count', 0))
        self._write_u30(body.get('init_scope_depth', 0))
        self._write_u30(body.get('max_scope_depth', 0))
        
        code = body.get('code', b'')
        self._write_u30(len(code))
        self._stream.write(code)
        
        exceptions = body.get('exceptions', [])
        self._write_u30(len(exceptions))
        for exc in exceptions:
            self._write_u30(exc.get('from', 0))
            self._write_u30(exc.get('to', 0))
            self._write_u30(exc.get('target', 0))
            self._write_u30(exc.get('exc_type', 0))
            self._write_u30(exc.get('var_name', 0))
        
        traits = body.get('traits', [])
        self._write_u30(len(traits))
        for trait in traits:
            self._write_trait(trait)


def test_abc_codec():
    """Test ABC codec"""
    print("=" * 60)
    print("ABC CODEC TEST")
    print("=" * 60)
    
    codec = ABCCodec()
    
    # Test bytecode generation
    print("\n[+] Testing bytecode generation:")
    
    true_code = codec.make_return_true()
    print(f"    return true: {true_code.hex()}")
    instrs = codec.disassemble(true_code)
    for instr in instrs:
        print(f"      {instr}")
    
    false_code = codec.make_return_false()
    print(f"\n    return false: {false_code.hex()}")
    
    int_code = codec.make_return_int(999999)
    print(f"    return 999999: {int_code.hex()}")
    
    print("\n[+] ABC Codec ready for SWF patching")


if __name__ == "__main__":
    test_abc_codec()
