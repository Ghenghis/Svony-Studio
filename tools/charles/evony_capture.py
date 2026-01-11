#!/usr/bin/env python3
"""
Evony Traffic Capture & Analysis for Charles Proxy 5.0.1

This script:
1. Parses Charles session files (.chls)
2. Decodes AMF packets from captured traffic
3. Extracts protocol structure for reverse engineering
4. Exports to format usable by our codecs

Usage:
    python evony_capture.py <charles_session.chls>
    python evony_capture.py --watch <export_directory>
"""

import sys
import json
import struct
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
import io
import base64

# Try to import pyamf for AMF decoding
try:
    import pyamf
    from pyamf import remoting
    PYAMF_AVAILABLE = True
except ImportError:
    PYAMF_AVAILABLE = False
    print("[!] pyamf not installed - AMF decoding limited")


@dataclass
class CapturedPacket:
    """Single captured packet"""
    timestamp: str
    direction: str  # 'request' or 'response'
    host: str
    port: int
    path: str
    method: str
    content_type: str
    raw_body: bytes
    decoded_body: Any = None
    headers: Dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        d = asdict(self)
        d['raw_body'] = base64.b64encode(self.raw_body).decode() if self.raw_body else None
        return d


@dataclass  
class EvonySession:
    """Captured Evony session"""
    capture_time: str
    server: str
    packets: List[CapturedPacket] = field(default_factory=list)
    commands_found: List[str] = field(default_factory=list)
    protocol_version: str = "unknown"
    
    def to_dict(self) -> Dict:
        return {
            'capture_time': self.capture_time,
            'server': self.server,
            'protocol_version': self.protocol_version,
            'commands_found': self.commands_found,
            'packet_count': len(self.packets),
            'packets': [p.to_dict() for p in self.packets]
        }


class CharlesSessionParser:
    """Parse Charles Proxy session files"""
    
    EVONY_HOSTS = [
        'evony.com',
        '.evony.com',
        '216.66.17.',  # Evony IP range
    ]
    
    def __init__(self):
        self.session = EvonySession(
            capture_time=datetime.now().isoformat(),
            server="unknown"
        )
        
    def parse_chls(self, filepath: Path) -> EvonySession:
        """Parse Charles .chls session file (ZIP format)"""
        print(f"[*] Parsing Charles session: {filepath}")
        
        with zipfile.ZipFile(filepath, 'r') as zf:
            # List contents
            for name in zf.namelist():
                print(f"    Found: {name}")
                
            # Parse session XML
            if 'session.xml' in zf.namelist():
                with zf.open('session.xml') as f:
                    self._parse_session_xml(f.read())
                    
        return self.session
    
    def parse_xml_export(self, filepath: Path) -> EvonySession:
        """Parse Charles XML export"""
        print(f"[*] Parsing Charles XML export: {filepath}")
        
        tree = ET.parse(filepath)
        root = tree.getroot()
        
        for transaction in root.findall('.//transaction'):
            self._parse_transaction(transaction)
            
        return self.session
    
    def parse_json_export(self, filepath: Path) -> EvonySession:
        """Parse Charles JSON export"""
        print(f"[*] Parsing Charles JSON export: {filepath}")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        if isinstance(data, list):
            for item in data:
                self._parse_json_transaction(item)
        else:
            self._parse_json_transaction(data)
            
        return self.session
    
    def _parse_session_xml(self, xml_data: bytes):
        """Parse session.xml from .chls file"""
        root = ET.fromstring(xml_data)
        
        for transaction in root.findall('.//transaction'):
            self._parse_transaction(transaction)
    
    def _parse_transaction(self, transaction: ET.Element):
        """Parse a single transaction element"""
        request = transaction.find('request')
        response = transaction.find('response')
        
        if request is not None:
            host = request.findtext('host', '')
            
            # Filter for Evony traffic
            if not self._is_evony_host(host):
                return
                
            port = int(request.findtext('port', '443'))
            path = request.findtext('path', '/')
            method = request.findtext('method', 'GET')
            
            # Get request body
            body_elem = request.find('body')
            raw_body = b''
            if body_elem is not None:
                body_text = body_elem.text or ''
                if body_elem.get('encoding') == 'base64':
                    raw_body = base64.b64decode(body_text)
                else:
                    raw_body = body_text.encode()
            
            # Get headers
            headers = {}
            for header in request.findall('.//header'):
                name = header.findtext('name', '')
                value = header.findtext('value', '')
                headers[name] = value
            
            content_type = headers.get('Content-Type', '')
            
            packet = CapturedPacket(
                timestamp=transaction.findtext('timestamp', ''),
                direction='request',
                host=host,
                port=port,
                path=path,
                method=method,
                content_type=content_type,
                raw_body=raw_body,
                headers=headers
            )
            
            # Try to decode AMF
            if raw_body and ('amf' in content_type.lower() or self._looks_like_amf(raw_body)):
                packet.decoded_body = self._decode_amf(raw_body)
                self._extract_commands(packet.decoded_body)
            
            self.session.packets.append(packet)
            
            # Update server info
            if 'evony.com' in host:
                self.session.server = host
        
        # Parse response similarly
        if response is not None:
            self._parse_response(response, transaction)
    
    def _parse_json_transaction(self, item: Dict):
        """Parse JSON export transaction"""
        host = item.get('host', '')
        
        if not self._is_evony_host(host):
            return
            
        # Request
        request = item.get('request', {})
        raw_body = b''
        body_data = request.get('body', {})
        if isinstance(body_data, dict):
            encoded = body_data.get('encoded', '')
            if encoded:
                raw_body = base64.b64decode(encoded)
        
        headers = {}
        for h in request.get('header', {}).get('headers', []):
            headers[h.get('name', '')] = h.get('value', '')
        
        packet = CapturedPacket(
            timestamp=item.get('times', {}).get('requestBegin', ''),
            direction='request',
            host=host,
            port=item.get('port', 443),
            path=item.get('path', '/'),
            method=item.get('method', 'GET'),
            content_type=headers.get('Content-Type', ''),
            raw_body=raw_body,
            headers=headers
        )
        
        if raw_body:
            packet.decoded_body = self._decode_amf(raw_body)
            self._extract_commands(packet.decoded_body)
        
        self.session.packets.append(packet)
        
        # Response
        response = item.get('response', {})
        if response:
            resp_body = b''
            resp_body_data = response.get('body', {})
            if isinstance(resp_body_data, dict):
                encoded = resp_body_data.get('encoded', '')
                if encoded:
                    resp_body = base64.b64decode(encoded)
            
            resp_packet = CapturedPacket(
                timestamp=item.get('times', {}).get('responseBegin', ''),
                direction='response',
                host=host,
                port=item.get('port', 443),
                path=item.get('path', '/'),
                method='RESPONSE',
                content_type=response.get('header', {}).get('headers', [{}])[0].get('value', ''),
                raw_body=resp_body,
                headers={}
            )
            
            if resp_body:
                resp_packet.decoded_body = self._decode_amf(resp_body)
                
            self.session.packets.append(resp_packet)
    
    def _parse_response(self, response: ET.Element, transaction: ET.Element):
        """Parse response element"""
        body_elem = response.find('body')
        raw_body = b''
        if body_elem is not None:
            body_text = body_elem.text or ''
            if body_elem.get('encoding') == 'base64':
                raw_body = base64.b64decode(body_text)
            else:
                raw_body = body_text.encode()
        
        if not raw_body:
            return
            
        request = transaction.find('request')
        host = request.findtext('host', '') if request is not None else ''
        
        packet = CapturedPacket(
            timestamp=transaction.findtext('timestamp', ''),
            direction='response',
            host=host,
            port=int(request.findtext('port', '443')) if request is not None else 443,
            path=request.findtext('path', '/') if request is not None else '/',
            method='RESPONSE',
            content_type='',
            raw_body=raw_body,
            headers={}
        )
        
        if raw_body:
            packet.decoded_body = self._decode_amf(raw_body)
            
        self.session.packets.append(packet)
    
    def _is_evony_host(self, host: str) -> bool:
        """Check if host is Evony-related"""
        for pattern in self.EVONY_HOSTS:
            if pattern in host:
                return True
        return False
    
    def _looks_like_amf(self, data: bytes) -> bool:
        """Check if data looks like AMF"""
        if len(data) < 4:
            return False
        # AMF0 starts with 0x00, AMF3 with 0x00 or type markers
        # Check for common AMF signatures
        if data[0:2] == b'\x00\x00':  # AMF packet version
            return True
        if data[0] == 0x0a:  # AMF3 array
            return True
        if data[0] == 0x09:  # AMF3 object
            return True
        # Check for length-prefixed AMF
        if len(data) >= 4:
            length = struct.unpack('>I', data[:4])[0]
            if 4 < length < len(data) + 4:
                return True
        return False
    
    def _decode_amf(self, data: bytes) -> Any:
        """Decode AMF data"""
        if not PYAMF_AVAILABLE:
            return {'raw_hex': data[:100].hex(), 'note': 'pyamf not available'}
        
        results = []
        
        # Try different decode approaches
        approaches = [
            ('AMF Packet', self._try_amf_packet),
            ('AMF3 Direct', self._try_amf3_direct),
            ('AMF0 Direct', self._try_amf0_direct),
            ('Length-Prefixed', self._try_length_prefixed),
        ]
        
        for name, method in approaches:
            try:
                result = method(data)
                if result is not None:
                    return {'method': name, 'decoded': self._serialize_amf(result)}
            except Exception as e:
                pass
        
        # Return raw hex if nothing worked
        return {
            'method': 'raw',
            'hex': data[:200].hex(),
            'length': len(data)
        }
    
    def _try_amf_packet(self, data: bytes) -> Any:
        """Try to decode as AMF remoting packet"""
        stream = io.BytesIO(data)
        return remoting.decode(stream)
    
    def _try_amf3_direct(self, data: bytes) -> Any:
        """Try AMF3 direct decode"""
        return pyamf.decode(data, encoding=pyamf.AMF3).next()
    
    def _try_amf0_direct(self, data: bytes) -> Any:
        """Try AMF0 direct decode"""
        return pyamf.decode(data, encoding=pyamf.AMF0).next()
    
    def _try_length_prefixed(self, data: bytes) -> Any:
        """Try length-prefixed AMF"""
        if len(data) < 4:
            return None
        length = struct.unpack('>I', data[:4])[0]
        if length > len(data) - 4:
            return None
        payload = data[4:4+length]
        # Try AMF3 first
        try:
            return pyamf.decode(payload, encoding=pyamf.AMF3).next()
        except:
            return pyamf.decode(payload, encoding=pyamf.AMF0).next()
    
    def _serialize_amf(self, obj: Any) -> Any:
        """Convert AMF objects to serializable format"""
        if obj is None:
            return None
        if isinstance(obj, (str, int, float, bool)):
            return obj
        if isinstance(obj, bytes):
            return {'_bytes': obj.hex()}
        if isinstance(obj, (list, tuple)):
            return [self._serialize_amf(x) for x in obj]
        if isinstance(obj, dict):
            return {str(k): self._serialize_amf(v) for k, v in obj.items()}
        if hasattr(obj, '__dict__'):
            return {'_class': type(obj).__name__, **{k: self._serialize_amf(v) for k, v in obj.__dict__.items()}}
        return str(obj)
    
    def _extract_commands(self, decoded: Any):
        """Extract command names from decoded data"""
        if decoded is None:
            return
            
        if isinstance(decoded, dict):
            # Look for cmd field
            cmd = decoded.get('cmd') or decoded.get('decoded', {}).get('cmd')
            if cmd and cmd not in self.session.commands_found:
                self.session.commands_found.append(cmd)
                print(f"    [+] Found command: {cmd}")
            
            # Recurse into values
            for v in decoded.values():
                self._extract_commands(v)
                
        elif isinstance(decoded, list):
            for item in decoded:
                self._extract_commands(item)


def analyze_raw_socket_capture(filepath: Path) -> Dict:
    """Analyze raw socket capture (pcap-style hex dump)"""
    print(f"[*] Analyzing raw capture: {filepath}")
    
    packets = []
    with open(filepath, 'rb') as f:
        data = f.read()
    
    # Try to find AMF packets in raw data
    offset = 0
    while offset < len(data) - 4:
        # Look for length-prefixed packets
        length = struct.unpack('>I', data[offset:offset+4])[0]
        if 0 < length < 10000 and offset + 4 + length <= len(data):
            packet_data = data[offset+4:offset+4+length]
            packets.append({
                'offset': offset,
                'length': length,
                'hex': packet_data[:100].hex()
            })
            offset += 4 + length
        else:
            offset += 1
    
    return {'packets': packets}


def export_for_codec(session: EvonySession, output_path: Path):
    """Export session in format for our codecs"""
    output = {
        'capture_info': {
            'time': session.capture_time,
            'server': session.server,
            'protocol_version': session.protocol_version,
        },
        'commands': session.commands_found,
        'packets': []
    }
    
    for pkt in session.packets:
        output['packets'].append({
            'direction': pkt.direction,
            'host': pkt.host,
            'port': pkt.port,
            'content_type': pkt.content_type,
            'decoded': pkt.decoded_body,
            'raw_hex': pkt.raw_body.hex() if pkt.raw_body else None
        })
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, default=str)
    
    print(f"[+] Exported to: {output_path}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nSupported formats:")
        print("  - .chls (Charles session file)")
        print("  - .xml (Charles XML export)")
        print("  - .json (Charles JSON export)")
        print("  - .bin/.raw (Raw packet capture)")
        return
    
    filepath = Path(sys.argv[1])
    
    if not filepath.exists():
        print(f"[!] File not found: {filepath}")
        return
    
    parser = CharlesSessionParser()
    
    # Parse based on extension
    if filepath.suffix == '.chls':
        session = parser.parse_chls(filepath)
    elif filepath.suffix == '.xml':
        session = parser.parse_xml_export(filepath)
    elif filepath.suffix == '.json':
        session = parser.parse_json_export(filepath)
    elif filepath.suffix in ['.bin', '.raw']:
        result = analyze_raw_socket_capture(filepath)
        print(json.dumps(result, indent=2))
        return
    else:
        print(f"[!] Unknown format: {filepath.suffix}")
        return
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"CAPTURE SUMMARY")
    print(f"{'='*60}")
    print(f"Server: {session.server}")
    print(f"Packets captured: {len(session.packets)}")
    print(f"Commands found: {len(session.commands_found)}")
    
    if session.commands_found:
        print(f"\nCommands:")
        for cmd in session.commands_found:
            print(f"  - {cmd}")
    
    # Export
    output_path = filepath.with_suffix('.analyzed.json')
    export_for_codec(session, output_path)
    
    # Also save full session
    full_output = filepath.with_suffix('.full.json')
    with open(full_output, 'w', encoding='utf-8') as f:
        json.dump(session.to_dict(), f, indent=2, default=str)
    print(f"[+] Full session saved to: {full_output}")


if __name__ == '__main__':
    main()
