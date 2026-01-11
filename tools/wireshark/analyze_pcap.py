#!/usr/bin/env python3
"""
Evony PCAP Analyzer - Decode captured Wireshark/tshark traffic

Extracts and decodes AMF packets from Evony game traffic.
Works with pcapng, pcap, or tshark JSON/hex exports.

Usage:
    python analyze_pcap.py capture.pcapng
    python analyze_pcap.py capture.json
    python analyze_pcap.py capture.hex
"""

import sys
import json
import struct
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import re

# Try pyshark for direct pcap parsing
try:
    import pyshark
    PYSHARK_AVAILABLE = True
except ImportError:
    PYSHARK_AVAILABLE = False

# Try pyamf for AMF decoding
try:
    import pyamf
    PYAMF_AVAILABLE = True
except ImportError:
    PYAMF_AVAILABLE = False


@dataclass
class EvonyPacket:
    """Decoded Evony packet"""
    frame_num: int
    timestamp: str
    direction: str  # 'C2S' (client to server) or 'S2C'
    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    payload_hex: str
    payload_bytes: bytes = b''
    decoded_amf: Any = None
    command: str = ""
    
    def to_dict(self) -> Dict:
        return {
            'frame': self.frame_num,
            'time': self.timestamp,
            'direction': self.direction,
            'src': f"{self.src_ip}:{self.src_port}",
            'dst': f"{self.dst_ip}:{self.dst_port}",
            'payload_len': len(self.payload_bytes),
            'payload_hex': self.payload_hex[:200] if self.payload_hex else "",
            'command': self.command,
            'decoded': self.decoded_amf
        }


class EvonyPcapAnalyzer:
    """Analyze Evony traffic from pcap files"""
    
    EVONY_IPS = ['216.66.17.']
    EVONY_PORT = 443
    
    def __init__(self):
        self.packets: List[EvonyPacket] = []
        self.commands_found: List[str] = []
        self.protocol_info: Dict[str, Any] = {}
        
    def analyze_file(self, filepath: Path) -> bool:
        """Analyze capture file based on extension"""
        suffix = filepath.suffix.lower()
        
        if suffix in ['.pcap', '.pcapng']:
            return self._analyze_pcap(filepath)
        elif suffix == '.json':
            return self._analyze_json(filepath)
        elif suffix == '.hex':
            return self._analyze_hex(filepath)
        else:
            print(f"[!] Unknown format: {suffix}")
            return False
    
    def _analyze_pcap(self, filepath: Path) -> bool:
        """Analyze pcap/pcapng file"""
        if PYSHARK_AVAILABLE:
            return self._analyze_with_pyshark(filepath)
        else:
            return self._analyze_with_tshark(filepath)
    
    def _analyze_with_pyshark(self, filepath: Path) -> bool:
        """Use pyshark for pcap analysis"""
        print(f"[*] Analyzing with pyshark: {filepath}")
        
        try:
            cap = pyshark.FileCapture(
                str(filepath),
                display_filter=f'tcp.port == {self.EVONY_PORT}'
            )
            
            for pkt in cap:
                try:
                    if hasattr(pkt, 'tcp') and hasattr(pkt.tcp, 'payload'):
                        self._process_packet(
                            frame_num=int(pkt.frame_info.number),
                            timestamp=str(pkt.sniff_time),
                            src_ip=pkt.ip.src,
                            dst_ip=pkt.ip.dst,
                            src_port=int(pkt.tcp.srcport),
                            dst_port=int(pkt.tcp.dstport),
                            payload_hex=pkt.tcp.payload.replace(':', '')
                        )
                except AttributeError:
                    continue
                    
            cap.close()
            return True
            
        except Exception as e:
            print(f"[!] pyshark error: {e}")
            return False
    
    def _analyze_with_tshark(self, filepath: Path) -> bool:
        """Use tshark CLI for pcap analysis"""
        print(f"[*] Analyzing with tshark: {filepath}")
        
        # Find tshark
        tshark = self._find_tshark()
        if not tshark:
            print("[!] tshark not found")
            return False
        
        try:
            # Extract TCP payload data
            result = subprocess.run([
                tshark, '-r', str(filepath),
                '-Y', f'tcp.port == {self.EVONY_PORT} and tcp.payload',
                '-T', 'fields',
                '-e', 'frame.number',
                '-e', 'frame.time',
                '-e', 'ip.src',
                '-e', 'ip.dst',
                '-e', 'tcp.srcport',
                '-e', 'tcp.dstport',
                '-e', 'tcp.payload',
                '-E', 'separator=|'
            ], capture_output=True, text=True, timeout=60)
            
            for line in result.stdout.strip().split('\n'):
                if not line:
                    continue
                parts = line.split('|')
                if len(parts) >= 7:
                    self._process_packet(
                        frame_num=int(parts[0]),
                        timestamp=parts[1],
                        src_ip=parts[2],
                        dst_ip=parts[3],
                        src_port=int(parts[4]),
                        dst_port=int(parts[5]),
                        payload_hex=parts[6].replace(':', '')
                    )
            
            return True
            
        except Exception as e:
            print(f"[!] tshark error: {e}")
            return False
    
    def _analyze_json(self, filepath: Path) -> bool:
        """Analyze tshark JSON export"""
        print(f"[*] Analyzing JSON export: {filepath}")
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        for pkt in data:
            try:
                layers = pkt.get('_source', {}).get('layers', {})
                frame = layers.get('frame', {})
                ip = layers.get('ip', {})
                tcp = layers.get('tcp', {})
                
                if tcp.get('tcp.payload'):
                    self._process_packet(
                        frame_num=int(frame.get('frame.number', 0)),
                        timestamp=frame.get('frame.time', ''),
                        src_ip=ip.get('ip.src', ''),
                        dst_ip=ip.get('ip.dst', ''),
                        src_port=int(tcp.get('tcp.srcport', 0)),
                        dst_port=int(tcp.get('tcp.dstport', 0)),
                        payload_hex=tcp.get('tcp.payload', '').replace(':', '')
                    )
            except (KeyError, ValueError):
                continue
        
        return True
    
    def _analyze_hex(self, filepath: Path) -> bool:
        """Analyze tshark hex export (CSV format)"""
        print(f"[*] Analyzing hex export: {filepath}")
        
        with open(filepath, 'r') as f:
            for line in f:
                parts = line.strip().split(',')
                if len(parts) >= 6 and parts[5]:
                    try:
                        self._process_packet(
                            frame_num=int(parts[0]),
                            timestamp="",
                            src_ip=parts[1],
                            dst_ip=parts[2],
                            src_port=int(parts[3]),
                            dst_port=int(parts[4]),
                            payload_hex=parts[5].replace(':', '')
                        )
                    except ValueError:
                        continue
        
        return True
    
    def _process_packet(self, frame_num: int, timestamp: str, src_ip: str, 
                        dst_ip: str, src_port: int, dst_port: int, payload_hex: str):
        """Process a single packet"""
        # Determine direction
        is_to_server = any(ip in dst_ip for ip in self.EVONY_IPS) or dst_port == self.EVONY_PORT
        direction = 'C2S' if is_to_server else 'S2C'
        
        # Convert hex to bytes
        try:
            payload_bytes = bytes.fromhex(payload_hex)
        except ValueError:
            payload_bytes = b''
        
        packet = EvonyPacket(
            frame_num=frame_num,
            timestamp=timestamp,
            direction=direction,
            src_ip=src_ip,
            dst_ip=dst_ip,
            src_port=src_port,
            dst_port=dst_port,
            payload_hex=payload_hex,
            payload_bytes=payload_bytes
        )
        
        # Try to decode AMF
        if payload_bytes:
            packet.decoded_amf = self._decode_payload(payload_bytes)
            packet.command = self._extract_command(packet.decoded_amf)
            
            if packet.command and packet.command not in self.commands_found:
                self.commands_found.append(packet.command)
        
        self.packets.append(packet)
    
    def _decode_payload(self, data: bytes) -> Any:
        """Decode packet payload"""
        if not data:
            return None
        
        result = {
            'raw_length': len(data),
            'first_bytes': data[:20].hex()
        }
        
        # Check for policy file response
        if data.startswith(b'<cross-domain-policy') or data.startswith(b'<policy'):
            result['type'] = 'policy_response'
            result['content'] = data.decode('utf-8', errors='ignore')
            return result
        
        # Check for policy file request
        if data.startswith(b'<policy-file-request'):
            result['type'] = 'policy_request'
            return result
        
        # Try length-prefixed AMF
        if len(data) >= 4:
            length = struct.unpack('>I', data[:4])[0]
            result['length_prefix'] = length
            
            if 0 < length <= len(data) - 4:
                payload = data[4:4+length]
                result['payload_length'] = len(payload)
                
                if PYAMF_AVAILABLE:
                    amf_result = self._try_amf_decode(payload)
                    if amf_result:
                        result['amf'] = amf_result
                        result['type'] = 'amf_packet'
                        return result
        
        # Try direct AMF decode
        if PYAMF_AVAILABLE:
            amf_result = self._try_amf_decode(data)
            if amf_result:
                result['amf'] = amf_result
                result['type'] = 'amf_direct'
                return result
        
        # Analyze structure
        result['type'] = 'unknown'
        result['structure'] = self._analyze_structure(data)
        
        return result
    
    def _try_amf_decode(self, data: bytes) -> Optional[Dict]:
        """Try various AMF decode methods"""
        methods = [
            ('AMF3', lambda d: pyamf.decode(d, encoding=pyamf.AMF3)),
            ('AMF0', lambda d: pyamf.decode(d, encoding=pyamf.AMF0)),
        ]
        
        for name, decoder in methods:
            try:
                result = decoder(data)
                decoded = next(result)
                return {
                    'encoding': name,
                    'data': self._serialize_obj(decoded)
                }
            except:
                continue
        
        return None
    
    def _serialize_obj(self, obj: Any) -> Any:
        """Convert object to JSON-serializable format"""
        if obj is None or isinstance(obj, (str, int, float, bool)):
            return obj
        if isinstance(obj, bytes):
            return {'_bytes': obj.hex()}
        if isinstance(obj, (list, tuple)):
            return [self._serialize_obj(x) for x in obj]
        if isinstance(obj, dict):
            return {str(k): self._serialize_obj(v) for k, v in obj.items()}
        if hasattr(obj, '__dict__'):
            return {'_class': type(obj).__name__, **{k: self._serialize_obj(v) for k, v in obj.__dict__.items()}}
        return str(obj)
    
    def _analyze_structure(self, data: bytes) -> Dict:
        """Analyze unknown data structure"""
        analysis = {
            'length': len(data),
            'printable_ratio': sum(32 <= b < 127 for b in data) / max(len(data), 1),
        }
        
        # Look for string patterns
        strings = re.findall(rb'[\x20-\x7e]{4,}', data)
        if strings:
            analysis['strings'] = [s.decode('ascii') for s in strings[:10]]
        
        # Check for common markers
        if data[0:1] == b'\x00':
            analysis['starts_with_null'] = True
        if data[0:1] == b'\x0a':
            analysis['possible_amf3_array'] = True
        if data[0:1] == b'\x09':
            analysis['possible_amf3_object'] = True
        
        return analysis
    
    def _extract_command(self, decoded: Any) -> str:
        """Extract command name from decoded data"""
        if not decoded:
            return ""
        
        if isinstance(decoded, dict):
            # Check common command field names
            for key in ['cmd', 'command', 'action', 'method']:
                if key in decoded:
                    return str(decoded[key])
            
            # Check nested
            if 'amf' in decoded and isinstance(decoded['amf'], dict):
                data = decoded['amf'].get('data', {})
                if isinstance(data, dict):
                    for key in ['cmd', 'command']:
                        if key in data:
                            return str(data[key])
        
        return ""
    
    def _find_tshark(self) -> Optional[str]:
        """Find tshark executable"""
        paths = [
            r"C:\Program Files\Wireshark\tshark.exe",
            r"C:\Program Files (x86)\Wireshark\tshark.exe",
            "/usr/bin/tshark",
            "/usr/local/bin/tshark",
        ]
        
        for path in paths:
            if Path(path).exists():
                return path
        
        # Try PATH
        try:
            result = subprocess.run(['tshark', '--version'], capture_output=True)
            if result.returncode == 0:
                return 'tshark'
        except:
            pass
        
        return None
    
    def get_summary(self) -> Dict:
        """Get analysis summary"""
        c2s = [p for p in self.packets if p.direction == 'C2S']
        s2c = [p for p in self.packets if p.direction == 'S2C']
        
        return {
            'total_packets': len(self.packets),
            'client_to_server': len(c2s),
            'server_to_client': len(s2c),
            'commands_found': self.commands_found,
            'unique_commands': len(self.commands_found),
        }
    
    def export(self, output_path: Path):
        """Export analysis results"""
        output = {
            'analysis_time': datetime.now().isoformat(),
            'summary': self.get_summary(),
            'packets': [p.to_dict() for p in self.packets]
        }
        
        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2, default=str)
        
        print(f"[+] Exported to: {output_path}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    filepath = Path(sys.argv[1])
    if not filepath.exists():
        print(f"[!] File not found: {filepath}")
        return
    
    analyzer = EvonyPcapAnalyzer()
    
    if not analyzer.analyze_file(filepath):
        print("[!] Analysis failed")
        return
    
    # Print summary
    summary = analyzer.get_summary()
    
    print(f"""
╔═══════════════════════════════════════════════════════════════╗
║                    CAPTURE ANALYSIS                           ║
╠═══════════════════════════════════════════════════════════════╣
║  Total Packets:     {summary['total_packets']:<40} ║
║  Client → Server:   {summary['client_to_server']:<40} ║
║  Server → Client:   {summary['server_to_client']:<40} ║
║  Commands Found:    {summary['unique_commands']:<40} ║
╚═══════════════════════════════════════════════════════════════╝
""")
    
    if summary['commands_found']:
        print("Commands:")
        for cmd in summary['commands_found']:
            print(f"  • {cmd}")
    
    # Show sample packets
    print("\n=== SAMPLE PACKETS ===")
    for pkt in analyzer.packets[:5]:
        print(f"\n[Frame {pkt.frame_num}] {pkt.direction} {pkt.src_ip}:{pkt.src_port} → {pkt.dst_ip}:{pkt.dst_port}")
        if pkt.command:
            print(f"  Command: {pkt.command}")
        if pkt.decoded_amf:
            print(f"  Decoded: {json.dumps(pkt.decoded_amf, indent=4, default=str)[:500]}")
        else:
            print(f"  Payload ({len(pkt.payload_bytes)} bytes): {pkt.payload_hex[:60]}...")
    
    # Export
    output_path = filepath.with_suffix('.analyzed.json')
    analyzer.export(output_path)


if __name__ == '__main__':
    main()
