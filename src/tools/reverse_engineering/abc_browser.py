"""
Svony Studio - ABC Browser
Browse and analyze ActionScript Bytecode (ABC) from SWF files
"""
import struct
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
import io


@dataclass
class ABCConstantPool:
    """ABC constant pool data"""
    integers: List[int] = field(default_factory=list)
    uintegers: List[int] = field(default_factory=list)
    doubles: List[float] = field(default_factory=list)
    strings: List[str] = field(default_factory=list)
    namespaces: List[Dict] = field(default_factory=list)
    ns_sets: List[List[int]] = field(default_factory=list)
    multinames: List[Dict] = field(default_factory=list)


@dataclass
class ABCMethodInfo:
    """ABC method information"""
    index: int
    name: str
    param_count: int
    return_type: str
    param_types: List[str]
    flags: int
    options: List[Any] = field(default_factory=list)
    param_names: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "index": self.index,
            "name": self.name,
            "params": self.param_count,
            "return_type": self.return_type,
            "flags": hex(self.flags)
        }


@dataclass
class ABCClassInfo:
    """ABC class information"""
    index: int
    name: str
    super_name: str
    flags: int
    interfaces: List[str]
    instance_traits: List[Dict]
    static_traits: List[Dict]
    
    def to_dict(self) -> Dict:
        return {
            "index": self.index,
            "name": self.name,
            "super": self.super_name,
            "flags": hex(self.flags),
            "interfaces": self.interfaces,
            "instance_traits": len(self.instance_traits),
            "static_traits": len(self.static_traits)
        }


@dataclass 
class ABCScriptInfo:
    """ABC script information"""
    index: int
    init_method: int
    traits: List[Dict]
    
    def to_dict(self) -> Dict:
        return {
            "index": self.index,
            "init_method": self.init_method,
            "traits": len(self.traits)
        }


@dataclass
class ABCFile:
    """Parsed ABC file"""
    major_version: int
    minor_version: int
    constant_pool: ABCConstantPool
    methods: List[ABCMethodInfo]
    classes: List[ABCClassInfo]
    scripts: List[ABCScriptInfo]
    method_bodies: List[Dict]
    
    def to_dict(self) -> Dict:
        return {
            "version": f"{self.major_version}.{self.minor_version}",
            "constants": {
                "integers": len(self.constant_pool.integers),
                "uintegers": len(self.constant_pool.uintegers),
                "doubles": len(self.constant_pool.doubles),
                "strings": len(self.constant_pool.strings),
                "namespaces": len(self.constant_pool.namespaces),
                "multinames": len(self.constant_pool.multinames)
            },
            "methods": len(self.methods),
            "classes": len(self.classes),
            "scripts": len(self.scripts),
            "method_bodies": len(self.method_bodies)
        }


class ABCBrowser:
    """
    Browse and analyze ABC bytecode from SWF files.
    Parses ABC tags and provides access to classes, methods, and constants.
    """
    
    # Namespace kinds
    NS_NAMESPACE = 0x08
    NS_PACKAGE = 0x16
    NS_INTERNAL = 0x17
    NS_PROTECTED = 0x18
    NS_EXPLICIT = 0x19
    NS_STATIC_PROTECTED = 0x1A
    NS_PRIVATE = 0x05
    
    # Multiname kinds
    MN_QNAME = 0x07
    MN_QNAME_A = 0x0D
    MN_RTQNAME = 0x0F
    MN_RTQNAME_A = 0x10
    MN_RTQNAME_L = 0x11
    MN_RTQNAME_LA = 0x12
    MN_MULTINAME = 0x09
    MN_MULTINAME_A = 0x0E
    MN_MULTINAME_L = 0x1B
    MN_MULTINAME_LA = 0x1C
    MN_TYPENAME = 0x1D
    
    def __init__(self):
        self.abc_files: List[ABCFile] = []
        self._current_abc: Optional[ABCFile] = None
    
    def parse_abc(self, data: bytes) -> ABCFile:
        """Parse ABC bytecode data"""
        stream = io.BytesIO(data)
        
        # Read version
        minor = struct.unpack('<H', stream.read(2))[0]
        major = struct.unpack('<H', stream.read(2))[0]
        
        # Read constant pool
        constant_pool = self._read_constant_pool(stream)
        
        # Read methods
        method_count = self._read_u30(stream)
        methods = []
        for i in range(method_count):
            methods.append(self._read_method_info(stream, i, constant_pool))
        
        # Read metadata (skip for now)
        metadata_count = self._read_u30(stream)
        for _ in range(metadata_count):
            self._skip_metadata(stream)
        
        # Read classes
        class_count = self._read_u30(stream)
        classes = []
        instances = []
        
        # Instance info
        for i in range(class_count):
            instances.append(self._read_instance_info(stream, constant_pool))
        
        # Class info
        for i in range(class_count):
            class_info = self._read_class_info(stream, instances[i], constant_pool)
            classes.append(class_info)
        
        # Read scripts
        script_count = self._read_u30(stream)
        scripts = []
        for i in range(script_count):
            scripts.append(self._read_script_info(stream, i, constant_pool))
        
        # Read method bodies
        body_count = self._read_u30(stream)
        method_bodies = []
        for _ in range(body_count):
            method_bodies.append(self._read_method_body(stream))
        
        abc = ABCFile(
            major_version=major,
            minor_version=minor,
            constant_pool=constant_pool,
            methods=methods,
            classes=classes,
            scripts=scripts,
            method_bodies=method_bodies
        )
        
        self.abc_files.append(abc)
        self._current_abc = abc
        
        return abc
    
    def _read_u30(self, stream: io.BytesIO) -> int:
        """Read variable-length unsigned 30-bit integer"""
        result = 0
        shift = 0
        
        while True:
            byte = struct.unpack('B', stream.read(1))[0]
            result |= (byte & 0x7F) << shift
            
            if not (byte & 0x80):
                break
            shift += 7
            
            if shift >= 35:
                break
        
        return result
    
    def _read_s32(self, stream: io.BytesIO) -> int:
        """Read variable-length signed 32-bit integer"""
        result = self._read_u30(stream)
        if result & 0x10000000:
            result -= 0x20000000
        return result
    
    def _read_constant_pool(self, stream: io.BytesIO) -> ABCConstantPool:
        """Read ABC constant pool"""
        pool = ABCConstantPool()
        
        # Integers
        int_count = self._read_u30(stream)
        pool.integers = [0]
        for _ in range(int_count - 1):
            pool.integers.append(self._read_s32(stream))
        
        # Unsigned integers
        uint_count = self._read_u30(stream)
        pool.uintegers = [0]
        for _ in range(uint_count - 1):
            pool.uintegers.append(self._read_u30(stream))
        
        # Doubles
        double_count = self._read_u30(stream)
        pool.doubles = [0.0]
        for _ in range(double_count - 1):
            pool.doubles.append(struct.unpack('<d', stream.read(8))[0])
        
        # Strings
        string_count = self._read_u30(stream)
        pool.strings = [""]
        for _ in range(string_count - 1):
            length = self._read_u30(stream)
            if length > 0:
                pool.strings.append(stream.read(length).decode('utf-8', errors='replace'))
            else:
                pool.strings.append("")
        
        # Namespaces
        ns_count = self._read_u30(stream)
        pool.namespaces = [{}]
        for _ in range(ns_count - 1):
            kind = struct.unpack('B', stream.read(1))[0]
            name_idx = self._read_u30(stream)
            pool.namespaces.append({
                "kind": kind,
                "name": pool.strings[name_idx] if name_idx < len(pool.strings) else ""
            })
        
        # Namespace sets
        ns_set_count = self._read_u30(stream)
        pool.ns_sets = [[]]
        for _ in range(ns_set_count - 1):
            count = self._read_u30(stream)
            ns_set = []
            for _ in range(count):
                ns_set.append(self._read_u30(stream))
            pool.ns_sets.append(ns_set)
        
        # Multinames
        mn_count = self._read_u30(stream)
        pool.multinames = [{}]
        for _ in range(mn_count - 1):
            kind = struct.unpack('B', stream.read(1))[0]
            mn = {"kind": kind}
            
            if kind in [self.MN_QNAME, self.MN_QNAME_A]:
                mn["ns"] = self._read_u30(stream)
                mn["name"] = self._read_u30(stream)
            elif kind in [self.MN_RTQNAME, self.MN_RTQNAME_A]:
                mn["name"] = self._read_u30(stream)
            elif kind in [self.MN_RTQNAME_L, self.MN_RTQNAME_LA]:
                pass
            elif kind in [self.MN_MULTINAME, self.MN_MULTINAME_A]:
                mn["name"] = self._read_u30(stream)
                mn["ns_set"] = self._read_u30(stream)
            elif kind in [self.MN_MULTINAME_L, self.MN_MULTINAME_LA]:
                mn["ns_set"] = self._read_u30(stream)
            elif kind == self.MN_TYPENAME:
                mn["name"] = self._read_u30(stream)
                param_count = self._read_u30(stream)
                mn["params"] = [self._read_u30(stream) for _ in range(param_count)]
            
            pool.multinames.append(mn)
        
        return pool
    
    def _read_method_info(self, stream: io.BytesIO, index: int, 
                          pool: ABCConstantPool) -> ABCMethodInfo:
        """Read method info"""
        param_count = self._read_u30(stream)
        return_type = self._read_u30(stream)
        
        param_types = []
        for _ in range(param_count):
            param_types.append(self._read_u30(stream))
        
        name_idx = self._read_u30(stream)
        flags = struct.unpack('B', stream.read(1))[0]
        
        options = []
        if flags & 0x08:  # HAS_OPTIONAL
            option_count = self._read_u30(stream)
            for _ in range(option_count):
                val = self._read_u30(stream)
                kind = struct.unpack('B', stream.read(1))[0]
                options.append({"value": val, "kind": kind})
        
        param_names = []
        if flags & 0x80:  # HAS_PARAM_NAMES
            for _ in range(param_count):
                param_names.append(self._read_u30(stream))
        
        name = pool.strings[name_idx] if name_idx < len(pool.strings) else f"method_{index}"
        
        return ABCMethodInfo(
            index=index,
            name=name,
            param_count=param_count,
            return_type=self._get_multiname(return_type, pool),
            param_types=[self._get_multiname(t, pool) for t in param_types],
            flags=flags,
            options=options,
            param_names=[pool.strings[n] if n < len(pool.strings) else "" for n in param_names]
        )
    
    def _read_instance_info(self, stream: io.BytesIO, pool: ABCConstantPool) -> Dict:
        """Read instance info"""
        name = self._read_u30(stream)
        super_name = self._read_u30(stream)
        flags = struct.unpack('B', stream.read(1))[0]
        
        protected_ns = 0
        if flags & 0x08:
            protected_ns = self._read_u30(stream)
        
        interface_count = self._read_u30(stream)
        interfaces = [self._read_u30(stream) for _ in range(interface_count)]
        
        iinit = self._read_u30(stream)
        
        trait_count = self._read_u30(stream)
        traits = [self._read_trait(stream, pool) for _ in range(trait_count)]
        
        return {
            "name": name,
            "super_name": super_name,
            "flags": flags,
            "protected_ns": protected_ns,
            "interfaces": interfaces,
            "iinit": iinit,
            "traits": traits
        }
    
    def _read_class_info(self, stream: io.BytesIO, instance: Dict, 
                         pool: ABCConstantPool) -> ABCClassInfo:
        """Read class info"""
        cinit = self._read_u30(stream)
        
        trait_count = self._read_u30(stream)
        traits = [self._read_trait(stream, pool) for _ in range(trait_count)]
        
        return ABCClassInfo(
            index=len(self.abc_files[-1].classes) if self.abc_files else 0,
            name=self._get_multiname(instance["name"], pool),
            super_name=self._get_multiname(instance["super_name"], pool),
            flags=instance["flags"],
            interfaces=[self._get_multiname(i, pool) for i in instance["interfaces"]],
            instance_traits=instance["traits"],
            static_traits=traits
        )
    
    def _read_script_info(self, stream: io.BytesIO, index: int,
                          pool: ABCConstantPool) -> ABCScriptInfo:
        """Read script info"""
        init = self._read_u30(stream)
        
        trait_count = self._read_u30(stream)
        traits = [self._read_trait(stream, pool) for _ in range(trait_count)]
        
        return ABCScriptInfo(
            index=index,
            init_method=init,
            traits=traits
        )
    
    def _read_trait(self, stream: io.BytesIO, pool: ABCConstantPool) -> Dict:
        """Read trait info"""
        name = self._read_u30(stream)
        kind_byte = struct.unpack('B', stream.read(1))[0]
        kind = kind_byte & 0x0F
        attrs = (kind_byte >> 4) & 0x0F
        
        trait = {
            "name": self._get_multiname(name, pool),
            "kind": kind,
            "attrs": attrs
        }
        
        if kind in [0, 6]:  # Slot, Const
            trait["slot_id"] = self._read_u30(stream)
            trait["type_name"] = self._read_u30(stream)
            trait["vindex"] = self._read_u30(stream)
            if trait["vindex"]:
                trait["vkind"] = struct.unpack('B', stream.read(1))[0]
        elif kind in [1, 2, 3]:  # Method, Getter, Setter
            trait["disp_id"] = self._read_u30(stream)
            trait["method"] = self._read_u30(stream)
        elif kind == 4:  # Class
            trait["slot_id"] = self._read_u30(stream)
            trait["classi"] = self._read_u30(stream)
        elif kind == 5:  # Function
            trait["slot_id"] = self._read_u30(stream)
            trait["function"] = self._read_u30(stream)
        
        if attrs & 0x04:  # METADATA
            metadata_count = self._read_u30(stream)
            trait["metadata"] = [self._read_u30(stream) for _ in range(metadata_count)]
        
        return trait
    
    def _read_method_body(self, stream: io.BytesIO) -> Dict:
        """Read method body"""
        method = self._read_u30(stream)
        max_stack = self._read_u30(stream)
        local_count = self._read_u30(stream)
        init_scope_depth = self._read_u30(stream)
        max_scope_depth = self._read_u30(stream)
        
        code_length = self._read_u30(stream)
        code = stream.read(code_length)
        
        exception_count = self._read_u30(stream)
        exceptions = []
        for _ in range(exception_count):
            exceptions.append({
                "from": self._read_u30(stream),
                "to": self._read_u30(stream),
                "target": self._read_u30(stream),
                "exc_type": self._read_u30(stream),
                "var_name": self._read_u30(stream)
            })
        
        trait_count = self._read_u30(stream)
        # Skip trait reading for method bodies
        for _ in range(trait_count):
            self._read_u30(stream)  # name
            kind = struct.unpack('B', stream.read(1))[0] & 0x0F
            if kind in [0, 6]:
                self._read_u30(stream)
                self._read_u30(stream)
                vindex = self._read_u30(stream)
                if vindex:
                    stream.read(1)
            elif kind in [1, 2, 3]:
                self._read_u30(stream)
                self._read_u30(stream)
            elif kind in [4, 5]:
                self._read_u30(stream)
                self._read_u30(stream)
        
        return {
            "method": method,
            "max_stack": max_stack,
            "local_count": local_count,
            "init_scope_depth": init_scope_depth,
            "max_scope_depth": max_scope_depth,
            "code_length": code_length,
            "exception_count": exception_count
        }
    
    def _skip_metadata(self, stream: io.BytesIO):
        """Skip metadata entry"""
        self._read_u30(stream)  # name
        item_count = self._read_u30(stream)
        for _ in range(item_count):
            self._read_u30(stream)  # key
            self._read_u30(stream)  # value
    
    def _get_multiname(self, index: int, pool: ABCConstantPool) -> str:
        """Get multiname string representation"""
        if index == 0 or index >= len(pool.multinames):
            return "*"
        
        mn = pool.multinames[index]
        kind = mn.get("kind", 0)
        
        if kind in [self.MN_QNAME, self.MN_QNAME_A]:
            name_idx = mn.get("name", 0)
            ns_idx = mn.get("ns", 0)
            
            name = pool.strings[name_idx] if name_idx < len(pool.strings) else ""
            ns = pool.namespaces[ns_idx] if ns_idx < len(pool.namespaces) else {}
            ns_name = ns.get("name", "")
            
            if ns_name:
                return f"{ns_name}::{name}"
            return name
        
        elif kind in [self.MN_MULTINAME, self.MN_MULTINAME_A]:
            name_idx = mn.get("name", 0)
            return pool.strings[name_idx] if name_idx < len(pool.strings) else ""
        
        return f"multiname_{index}"
    
    # Public API
    def get_classes(self) -> List[ABCClassInfo]:
        """Get all classes from loaded ABC files"""
        classes = []
        for abc in self.abc_files:
            classes.extend(abc.classes)
        return classes
    
    def get_methods(self) -> List[ABCMethodInfo]:
        """Get all methods from loaded ABC files"""
        methods = []
        for abc in self.abc_files:
            methods.extend(abc.methods)
        return methods
    
    def get_strings(self) -> List[str]:
        """Get all strings from constant pools"""
        strings = []
        for abc in self.abc_files:
            strings.extend(abc.constant_pool.strings)
        return strings
    
    def find_class(self, name: str) -> Optional[ABCClassInfo]:
        """Find class by name"""
        for abc in self.abc_files:
            for cls in abc.classes:
                if name.lower() in cls.name.lower():
                    return cls
        return None
    
    def find_method(self, name: str) -> List[ABCMethodInfo]:
        """Find methods by name"""
        results = []
        for abc in self.abc_files:
            for method in abc.methods:
                if name.lower() in method.name.lower():
                    results.append(method)
        return results
    
    def search_strings(self, pattern: str) -> List[Tuple[int, str]]:
        """Search strings in constant pools"""
        results = []
        for abc_idx, abc in enumerate(self.abc_files):
            for str_idx, s in enumerate(abc.constant_pool.strings):
                if pattern.lower() in s.lower():
                    results.append((abc_idx, s))
        return results
