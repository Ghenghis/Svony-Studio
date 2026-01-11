#!/usr/bin/env python3
"""
Live Monitor for Charles Exports

Watches a directory for new Charles export files and automatically analyzes them.
Useful during active capture sessions.

Usage:
    python live_monitor.py [watch_directory]
    
Default watch directory: Current directory
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime
from evony_capture import CharlesSessionParser, export_for_codec

WATCH_EXTENSIONS = {'.json', '.xml', '.chls'}


def monitor_directory(watch_dir: Path):
    """Monitor directory for new Charles exports"""
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║           EVONY CHARLES CAPTURE MONITOR                      ║
╠══════════════════════════════════════════════════════════════╣
║  Watching: {str(watch_dir)[:45]:<45} ║
║  Extensions: .json, .xml, .chls                              ║
║                                                              ║
║  Export from Charles to this directory to auto-analyze       ║
║  Press Ctrl+C to stop                                        ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    processed = set()
    
    # Mark existing files as already processed
    for ext in WATCH_EXTENSIONS:
        for f in watch_dir.glob(f'*{ext}'):
            if '.analyzed' not in f.name and '.full' not in f.name:
                processed.add(f)
    
    print(f"[*] Found {len(processed)} existing files (skipping)")
    print(f"[*] Waiting for new exports...\n")
    
    try:
        while True:
            for ext in WATCH_EXTENSIONS:
                for filepath in watch_dir.glob(f'*{ext}'):
                    # Skip our output files
                    if '.analyzed' in filepath.name or '.full' in filepath.name:
                        continue
                        
                    if filepath not in processed:
                        print(f"\n{'='*60}")
                        print(f"[+] New file detected: {filepath.name}")
                        print(f"    Time: {datetime.now().strftime('%H:%M:%S')}")
                        print(f"{'='*60}\n")
                        
                        try:
                            analyze_file(filepath)
                        except Exception as e:
                            print(f"[!] Error analyzing: {e}")
                        
                        processed.add(filepath)
                        print(f"\n[*] Waiting for more exports...")
            
            time.sleep(2)
            
    except KeyboardInterrupt:
        print(f"\n[*] Monitor stopped")


def analyze_file(filepath: Path):
    """Analyze a single Charles export file"""
    parser = CharlesSessionParser()
    
    if filepath.suffix == '.json':
        session = parser.parse_json_export(filepath)
    elif filepath.suffix == '.xml':
        session = parser.parse_xml_export(filepath)
    elif filepath.suffix == '.chls':
        session = parser.parse_chls(filepath)
    else:
        print(f"[!] Unknown format: {filepath.suffix}")
        return
    
    # Print quick summary
    print(f"\n┌─────────────────────────────────────")
    print(f"│ CAPTURE SUMMARY")
    print(f"├─────────────────────────────────────")
    print(f"│ Server: {session.server}")
    print(f"│ Packets: {len(session.packets)}")
    print(f"│ Commands: {len(session.commands_found)}")
    
    if session.commands_found:
        print(f"│")
        print(f"│ Commands Found:")
        for cmd in session.commands_found[:10]:
            print(f"│   • {cmd}")
        if len(session.commands_found) > 10:
            print(f"│   ... and {len(session.commands_found) - 10} more")
    
    # Show first decoded packet
    for pkt in session.packets:
        if pkt.decoded_body and pkt.direction == 'request':
            print(f"│")
            print(f"│ Sample Request:")
            decoded_str = json.dumps(pkt.decoded_body, indent=2, default=str)
            for line in decoded_str.split('\n')[:8]:
                print(f"│   {line}")
            if len(decoded_str.split('\n')) > 8:
                print(f"│   ...")
            break
    
    print(f"└─────────────────────────────────────\n")
    
    # Export
    export_for_codec(session, filepath.with_suffix('.analyzed.json'))
    
    # Save full
    full_path = filepath.with_suffix('.full.json')
    with open(full_path, 'w', encoding='utf-8') as f:
        json.dump(session.to_dict(), f, indent=2, default=str)
    print(f"[+] Full session: {full_path.name}")


def main():
    if len(sys.argv) > 1:
        watch_dir = Path(sys.argv[1])
    else:
        watch_dir = Path.cwd()
    
    if not watch_dir.exists():
        print(f"[!] Directory not found: {watch_dir}")
        return
    
    monitor_directory(watch_dir)


if __name__ == '__main__':
    main()
