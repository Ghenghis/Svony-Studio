"""
Svony Studio - Live Crazykiwi Test Runner
==========================================

Run this script to perform real-time exploit testing.
Requires actual account credentials.

Usage:
    python -m src.codecs.run_live_test
    
Or with arguments:
    python -m src.codecs.run_live_test --server na1 --email your@email.com
"""

import sys
import argparse
import getpass
import json
from pathlib import Path
from datetime import datetime

# Add project root
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Config file location
CONFIG_FILE = PROJECT_ROOT / "config" / "accounts.json"

from src.codecs.protocol_exploiter import (
    ProtocolExploiter, EVONY_KEYS, EXPLOIT_COMMANDS, 
    ExploitType, RiskLevel
)
from src.codecs.sol_codec import SOLCodec


def load_account_config(account_name: str = None) -> dict:
    """Load account from config file"""
    if not CONFIG_FILE.exists():
        return None
    
    try:
        with open(CONFIG_FILE) as f:
            config = json.load(f)
        
        accounts = config.get('accounts', {})
        if not account_name:
            account_name = config.get('default_account', 'crazykiwi')
        
        return accounts.get(account_name)
    except Exception as e:
        print(f"[!] Error loading config: {e}")
        return None


def print_banner():
    print("""
╔═══════════════════════════════════════════════════════════════════════╗
║                     SVONY STUDIO - LIVE TEST                          ║
║                   Protocol Exploiter Framework                        ║
╠═══════════════════════════════════════════════════════════════════════╣
║  WARNING: Use only on accounts you own. Test responsibly.             ║
╚═══════════════════════════════════════════════════════════════════════╝
""")


def extract_sol_credentials():
    """Try to extract credentials from local SOL files"""
    print("\n[1] Scanning for cached credentials in SOL files...")
    
    sol_codec = SOLCodec()
    sol_dirs = [
        Path(r"C:\Users\Admin\AppData\Roaming\Macromedia\Flash Player\#SharedObjects"),
        Path(r"d:\svony_studio\FlashBrowser\Caches\Pepper Data\Shockwave Flash\WritableRoot"),
        Path.home() / "AppData" / "Roaming" / "Macromedia" / "Flash Player" / "#SharedObjects",
    ]
    
    all_creds = {}
    for sol_dir in sol_dirs:
        if sol_dir.exists():
            print(f"    Scanning: {sol_dir}")
            try:
                creds = sol_codec.extract_all_credentials(sol_dir)
                all_creds.update(creds)
            except Exception as e:
                print(f"    Error: {e}")
    
    if all_creds:
        print(f"\n    Found credentials in {len(all_creds)} SOL files:")
        for filepath, info in list(all_creds.items())[:5]:
            print(f"      - {Path(filepath).name}")
            for key in list(info.get('credentials', {}).keys())[:3]:
                print(f"        • {key}")
    else:
        print("    No cached credentials found")
    
    return all_creds


def show_available_exploits():
    """Display available exploits"""
    print("\n[2] Available Exploits:")
    print("    " + "-" * 60)
    
    by_risk = {'CRITICAL': [], 'HIGH': [], 'MEDIUM': [], 'LOW': []}
    
    for cmd, info in EXPLOIT_COMMANDS.items():
        risk = info.get('risk', RiskLevel.LOW)
        risk_name = risk.value.upper() if hasattr(risk, 'value') else str(risk)
        by_risk.get(risk_name, by_risk['LOW']).append((cmd, info))
    
    for risk_level in ['CRITICAL', 'HIGH', 'MEDIUM']:
        if by_risk[risk_level]:
            print(f"\n    [{risk_level}]")
            for cmd, info in by_risk[risk_level]:
                exploit_type = info.get('exploit', ExploitType.INTEGER_OVERFLOW)
                type_name = exploit_type.name if hasattr(exploit_type, 'name') else str(exploit_type)
                print(f"      • {cmd}")
                print(f"        Type: {type_name}")
                print(f"        Desc: {info.get('description', 'N/A')}")


def show_keys():
    """Display available encryption keys"""
    print("\n[3] Encryption Keys Loaded:")
    print("    " + "-" * 60)
    for key, value in EVONY_KEYS.items():
        if key == 'XOR_KEY':
            print(f"    • {key}: 0x{value:02X}")
        else:
            masked = str(value)[:25] + "..." if len(str(value)) > 25 else str(value)
            print(f"    • {key}: {masked}")


def run_interactive_test(server: str, email: str, password: str, castle_id: int = None):
    """Run interactive exploit testing"""
    print("\n" + "=" * 70)
    print(" STARTING LIVE TEST SESSION")
    print("=" * 70)
    
    exploiter = ProtocolExploiter()
    
    # Connect
    print(f"\n[→] Connecting to {server}...")
    if not exploiter.connect(server):
        print("[✗] Connection failed!")
        return False
    
    print("[✓] Connected!")
    
    # Login
    print(f"\n[→] Logging in as {email}...")
    if not exploiter.login(email, password):
        print("[✗] Login failed!")
        exploiter.close()
        return False
    
    print("[✓] Logged in!")
    
    # Interactive menu
    while True:
        print("\n" + "-" * 50)
        print(" EXPLOIT MENU")
        print("-" * 50)
        print(" 1. Test Troop Overflow (INTEGER_OVERFLOW)")
        print(" 2. Test Quest Race Condition")
        print(" 3. Test Negative Purchase")
        print(" 4. Send Custom Command")
        print(" 5. View Packet Log")
        print(" 6. Analyze Responses")
        print(" 7. Export Results")
        print(" 0. Exit")
        print("-" * 50)
        
        try:
            choice = input("\nSelect option: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        
        if choice == '0':
            break
        
        elif choice == '1':
            if castle_id is None:
                try:
                    castle_id = int(input("Enter castle ID: "))
                except ValueError:
                    print("Invalid castle ID")
                    continue
            
            print("\n[→] Testing troop overflow...")
            result = exploiter.test_troop_overflow(castle_id)
            if result:
                print(f"[✓] Test complete: {result.exploit_type.name}")
        
        elif choice == '2':
            try:
                cid = int(input("Castle ID: "))
                qid = int(input("Quest ID: "))
                num = int(input("Number of requests (default 10): ") or "10")
            except ValueError:
                print("Invalid input")
                continue
            
            print(f"\n[→] Testing race condition with {num} requests...")
            results = exploiter.test_race_condition(cid, qid, num)
            print(f"[✓] Sent {len(results)} requests")
        
        elif choice == '3':
            try:
                cid = int(input("Castle ID: "))
                iid = int(input("Item ID: "))
            except ValueError:
                print("Invalid input")
                continue
            
            print("\n[→] Testing negative purchase...")
            result = exploiter.test_negative_purchase(cid, iid)
            print(f"[✓] Test complete")
        
        elif choice == '4':
            cmd = input("Command (e.g., castle.getCastleFieldInfo): ")
            params_str = input("Params JSON (e.g., {\"castleId\": 123}): ")
            try:
                import json
                params = json.loads(params_str) if params_str else {}
                print(f"\n[→] Sending {cmd}...")
                response = exploiter.send_command(cmd, params)
                print(f"[✓] Response: {response}")
            except Exception as e:
                print(f"[✗] Error: {e}")
        
        elif choice == '5':
            print(f"\n[i] Packet Log ({len(exploiter.packet_log)} entries):")
            for i, pkt in enumerate(exploiter.packet_log[-20:]):
                print(f"  {i}: [{pkt.direction}] {pkt.command} ({pkt.raw_size}b)")
        
        elif choice == '6':
            analysis = exploiter.analyze_responses()
            print(f"\n[i] Analysis complete")
        
        elif choice == '7':
            filename = f"exploit_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            exploiter.export_results(filename)
            print(f"[✓] Exported to {filename}")
    
    # Cleanup
    exploiter.close()
    print("\n[✓] Session closed")
    return True


def main():
    parser = argparse.ArgumentParser(description='Svony Studio Live Test')
    parser.add_argument('--server', '-s', default='na1', help='Server (na1, na2, etc.)')
    parser.add_argument('--email', '-e', help='Account email')
    parser.add_argument('--castle', '-c', type=int, help='Castle ID')
    parser.add_argument('--account', '-a', help='Account name from config (7of9, 1bamf, etc.)')
    parser.add_argument('--scan-only', action='store_true', help='Only scan for credentials')
    args = parser.parse_args()
    
    print_banner()
    
    # Extract SOL credentials
    cached_creds = extract_sol_credentials()
    
    # Show available exploits and keys
    show_available_exploits()
    show_keys()
    
    if args.scan_only:
        print("\n[i] Scan complete. Use --email to run live test.")
        return 0
    
    # Get credentials
    print("\n" + "=" * 70)
    print(" ACCOUNT CREDENTIALS")
    print("=" * 70)
    
    # Try to load from config first
    account_config = load_account_config(args.account)
    
    email = args.email
    server = args.server
    castle_id = args.castle
    
    password = None
    if account_config:
        print(f"\n[i] Found account config: {args.account or '7of9'}")
        if not email:
            email = account_config.get('email')
        if server == 'na1' and account_config.get('server'):
            server = account_config.get('server')
        if not castle_id:
            castle_id = account_config.get('castle_id')
        password = account_config.get('password')
    
    if not email or email == "YOUR_EMAIL_HERE":
        email = input("\nEnter email (or 'skip' to exit): ").strip()
        if email.lower() == 'skip':
            print("\n[i] Exiting. Run with --email to provide credentials.")
            return 0
    
    if not password:
        password = getpass.getpass("Enter password: ")
    
    # Run test
    success = run_interactive_test(args.server, email, password, args.castle)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
