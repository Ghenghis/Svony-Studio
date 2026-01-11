"""
Quick Live Test - Uses existing Borg connection infrastructure
"""

import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
CONFIG_FILE = PROJECT_ROOT / "config" / "accounts.json"

def load_account(name: str = None) -> dict:
    """Load account from config"""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            config = json.load(f)
        accounts = config.get('accounts', {})
        if not name:
            name = config.get('default_account', '7of9')
        return accounts.get(name)
    return None

def test_with_borg_connection():
    """Test using existing Borg connection"""
    print("=" * 60)
    print(" SVONY STUDIO - QUICK LIVE TEST")
    print(" Using Borg Connection Infrastructure")
    print("=" * 60)
    
    # Load account
    account = load_account()
    if not account:
        print("[!] No account configured")
        return False
    
    print(f"\n[+] Account: {account.get('email')}")
    print(f"[+] Server: {account.get('server', 'na1')}")
    
    # Try importing borg connection
    try:
        from src.borg.connection import EvonyConnection
        print("[+] Borg connection module loaded")
    except ImportError as e:
        print(f"[!] Cannot import borg connection: {e}")
        print("\n[i] Trying direct socket test instead...")
        return test_direct_socket(account)
    
    # Connect
    print("\n[→] Connecting...")
    conn = EvonyConnection(account.get('server', 'na1'))
    
    if not conn.connect():
        print("[✗] Connection failed")
        return False
    
    print("[✓] Connected!")
    
    # Login
    print(f"\n[→] Logging in as {account.get('email')}...")
    if conn.login(account.get('email'), account.get('password')):
        print("[✓] Login successful!")
        
        # Try getting data
        print("\n[→] Fetching player data...")
        data = conn.get_player_data()
        if data:
            print(f"[✓] Player ID: {data.get('playerId')}")
            print(f"[✓] Castles: {len(data.get('castles', []))}")
        
        conn.close()
        return True
    else:
        print("[✗] Login failed")
        conn.close()
        return False

def test_direct_socket(account: dict):
    """Direct socket connection test"""
    import socket
    import struct
    
    server_ips = {
        'na1': '216.66.17.35', 'na2': '216.66.17.36', 'na3': '216.66.17.37',
        'na4': '216.66.17.38', 'na5': '216.66.17.39', 'na6': '216.66.17.40',
    }
    
    server = account.get('server', 'na1')
    host = server_ips.get(server, server)
    port = 443
    
    print(f"\n[→] Direct socket test to {host}:{port}")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        sock.connect((host, port))
        print(f"[✓] TCP connection established")
        
        # Try sending version handshake (like existing code)
        # Format: 4-byte length + AMF data
        
        # Simple test - just see what the server sends
        print("[→] Waiting for server response...")
        try:
            data = sock.recv(1024)
            print(f"[i] Received {len(data)} bytes")
            print(f"[i] First 50 bytes: {data[:50].hex()}")
        except socket.timeout:
            print("[i] No immediate response (server waits for client)")
        
        sock.close()
        print("[✓] Socket test complete")
        return True
        
    except Exception as e:
        print(f"[✗] Socket error: {e}")
        return False

def test_codecs_only():
    """Test codecs without live connection"""
    print("\n" + "=" * 60)
    print(" CODEC FUNCTIONALITY TEST (No Connection)")
    print("=" * 60)
    
    from src.codecs.sol_codec import SOLCodec
    from src.codecs.abc_codec import ABCCodec
    from src.codecs.rtmp_codec import RTMPCodec
    from src.codecs.protocol_exploiter import EVONY_KEYS, EXPLOIT_COMMANDS
    
    print("\n[1] SOL Codec:")
    sol = SOLCodec()
    test_sol = sol.parse_bytes(sol.encode(
        type('SOL', (), {'name': 'test', 'amf_version': 0, 'values': {}})()
    ))
    print(f"    ✓ Encode/decode working")
    
    print("\n[2] ABC Codec:")
    abc = ABCCodec()
    patch = abc.make_return_true()
    print(f"    ✓ Generated patch: {patch.hex()} ({len(patch)} bytes)")
    
    print("\n[3] RTMP Codec:")
    rtmp = RTMPCodec()
    cmd = rtmp.encode_call('troop.produceTroop', 1, {'num': 2147483647})
    decoded = rtmp.decode_command(cmd)
    print(f"    ✓ Encoded exploit call: {decoded.name}")
    
    print("\n[4] Keys Available:")
    for key in EVONY_KEYS:
        print(f"    ✓ {key}")
    
    print("\n[5] Exploits Defined:")
    for cmd in EXPLOIT_COMMANDS:
        print(f"    ✓ {cmd}")
    
    return True

if __name__ == "__main__":
    # Test codecs first
    test_codecs_only()
    
    # Then try live connection
    print("\n")
    test_with_borg_connection()
