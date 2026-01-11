"""SOCKS4 Proxy with Packet Injection for Evony

CORRECT PACKET FORMAT DISCOVERED:
- Field order matters in AMF3 (string reference tables)
- Real packets have: data FIRST, then cmd
- Use OrderedDict to preserve field order

Mission Types:
  1 = Transport
  2 = Reinforce  
  3 = Scout
  4 = Build City
  5 = Attack

Troop Types:
  worker, warrior, scout, pikemen, swordsmen, archer,
  cavalry, cataphract, carriage (transporter), ballista,
  batteringram, catapult
"""
import socket
import struct
import threading
from collections import OrderedDict
import pyamf
from pyamf import AMF3

# Global reference to server socket for injection
SERVER_SOCKET = None
INJECT_LOCK = threading.Lock()
CURRENT_CASTLE_ID = None  # Auto-captured from traffic

# =============================================================================
# PACKET BUILDERS - Using correct field order (data first, cmd second)
# =============================================================================

def build_packet(cmd: str, data: dict) -> bytes:
    """Build AMF3 packet with correct field order (data first, cmd second)"""
    msg = OrderedDict([
        ('data', data),
        ('cmd', cmd)
    ])
    encoded = pyamf.encode(msg, encoding=AMF3).getvalue()
    return struct.pack('>I', len(encoded)) + encoded


def build_army_packet(castle_id, target_x, target_y, mission_type, troops, resources=None, hero_id=0):
    """Build army.newArmy packet for any mission type
    
    Args:
        castle_id: Source castle ID
        target_x, target_y: Target coordinates
        mission_type: 1=transport, 2=reinforce, 3=scout, 5=attack
        troops: Dict of troop types and counts, e.g. {'carriage': 1000, 'archer': 5000}
        resources: Dict of resources (for transport), e.g. {'food': 1000000}
        hero_id: Hero ID to lead army (0 for no hero)
    """
    target_field_id = target_y * 800 + target_x
    
    # Default troops structure
    troop_data = {
        'carriage': 0, 'scouter': 0, 'militia': 0, 'pikemen': 0,
        'swordsmen': 0, 'archer': 0, 'cavalry': 0, 'cataphract': 0,
        'ballista': 0, 'batteringram': 0, 'catapult': 0, 'worker': 0
    }
    troop_data.update(troops)
    
    # Default resources
    res_data = {'gold': 0, 'food': 0, 'wood': 0, 'stone': 0, 'iron': 0}
    if resources:
        res_data.update(resources)
    
    data = OrderedDict([
        ('castleId', castle_id),
        ('newArmyBean', OrderedDict([
            ('resource', res_data),
            ('heroId', hero_id),
            ('troops', troop_data),
            ('restTime', 0),
            ('targetPoint', target_field_id),
            ('missionType', mission_type),
            ('useFlag', 0),
            ('useItem', False)
        ]))
    ])
    
    return build_packet('army.newArmy', data)


def build_transport_packet(castle_id, target_x, target_y, transporters=1, food=0, wood=0, stone=0, iron=0, gold=0):
    """Build transport packet (mission type 1)"""
    return build_army_packet(
        castle_id, target_x, target_y,
        mission_type=1,
        troops={'carriage': transporters},
        resources={'food': food, 'wood': wood, 'stone': stone, 'iron': iron, 'gold': gold}
    )


def build_attack_packet(castle_id, target_x, target_y, troops, hero_id=0):
    """Build attack packet (mission type 5)"""
    return build_army_packet(
        castle_id, target_x, target_y,
        mission_type=5,
        troops=troops,
        hero_id=hero_id
    )


def build_scout_packet(castle_id, target_x, target_y, scouts=1):
    """Build scout packet (mission type 3)"""
    return build_army_packet(
        castle_id, target_x, target_y,
        mission_type=3,
        troops={'scouter': scouts}
    )


def build_reinforce_packet(castle_id, target_x, target_y, troops, hero_id=0):
    """Build reinforce packet (mission type 2)"""
    return build_army_packet(
        castle_id, target_x, target_y,
        mission_type=2,
        troops=troops,
        hero_id=hero_id
    )


def build_troop_produce_packet(castle_id, position_id, troop_type, num, is_share=False, to_idle=False):
    """Build troop.produceTroop packet for training troops
    
    Troop types: 1=worker, 2=warrior, 3=scout, 4=pikemen, 5=swordsmen,
                 6=archer, 7=cavalry, 8=cataphract, 9=transporter,
                 10=ballista, 11=batteringram, 12=catapult
    """
    data = {
        'castleId': castle_id,
        'positionId': position_id,
        'troopType': troop_type,
        'num': num,
        'isShare': is_share,
        'toIdle': to_idle
    }
    return build_packet('troop.produceTroop', data)


def build_tax_levy_packet(castle_id):
    """Build interior.taxLevy packet"""
    return build_packet('interior.taxLevy', {'castleId': castle_id})


def build_comforting_packet(castle_id, comfort_type=1):
    """Build interior.comforting packet (type: 1=normal, 2=disaster relief)"""
    return build_packet('interior.comforting', {'castleId': castle_id, 'type': comfort_type})

def inject_packet(packet):
    """Inject packet through the authenticated session"""
    global SERVER_SOCKET
    with INJECT_LOCK:
        if SERVER_SOCKET:
            try:
                SERVER_SOCKET.sendall(packet)
                print(f'[INJECT] Sent {len(packet)} bytes', flush=True)
                return True
            except Exception as e:
                print(f'[INJECT] Error: {e}', flush=True)
        else:
            print('[INJECT] No active connection', flush=True)
    return False

def decode_amf(data):
    """Decode AMF3 packet"""
    try:
        if len(data) > 4:
            plen = struct.unpack('>I', data[:4])[0]
            stream = pyamf.decode(data[4:4+plen], encoding=AMF3)
            return stream.readElement()
    except:
        pass
    return None


def handle_client(client, addr):
    global SERVER_SOCKET, CURRENT_CASTLE_ID
    print(f'[+] Client: {addr}', flush=True)
    
    # Read SOCKS4 request
    data = client.recv(256)
    
    # Connect to Evony CC2
    srv = socket.socket()
    srv.connect(('216.66.17.168', 443))
    
    # Store for injection
    SERVER_SOCKET = srv
    
    # SOCKS4 success response
    client.send(b'\x00\x5a\x01\xbb\xd8\x42\x11\xa8')
    print('[+] CONNECTED TO EVONY', flush=True)
    
    def relay_with_capture(src, dst, name):
        global CURRENT_CASTLE_ID
        try:
            while True:
                b = src.recv(8192)
                if not b:
                    break
                # Auto-capture castle ID from client packets
                if name == 'C>S':
                    dec = decode_amf(b)
                    if dec and isinstance(dec, dict) and 'data' in dec:
                        d = dec.get('data', {})
                        if isinstance(d, dict) and 'castleId' in d:
                            cid = d['castleId']
                            if cid != CURRENT_CASTLE_ID:
                                CURRENT_CASTLE_ID = cid
                                print(f'[CASTLE] Active: {cid}', flush=True)
                dst.sendall(b)
        except:
            pass
    
    t1 = threading.Thread(target=relay_with_capture, args=(client, srv, 'C>S'), daemon=True)
    t2 = threading.Thread(target=relay_with_capture, args=(srv, client, 'S>C'), daemon=True)
    t1.start()
    t2.start()
    t1.join()
    
    SERVER_SOCKET = None
    client.close()
    srv.close()

def start_proxy(port=9100):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('127.0.0.1', port))
    s.listen(5)
    print(f'[*] SOCKS4 Proxy on 127.0.0.1:{port}', flush=True)
    print('[*] Waiting for AutoEvony...', flush=True)
    
    while True:
        c, a = s.accept()
        threading.Thread(target=handle_client, args=(c, a), daemon=True).start()

def print_help():
    print('''
=== SVONY INJECTION COMMANDS ==="""
  castle                     - Show current castle ID
  castle <id>                - Set castle ID manually
  
  transport <x,y> <t> <food> - Send transporters with food
  attack <x,y> <troops>      - Attack target (troops: a:1000,c:500)
  scout <x,y> [count]        - Scout target
  reinforce <x,y> <troops>   - Reinforce ally
  
  train <type> <num>         - Train troops (type: 1-12)
  tax                        - Collect taxes
  comfort                    - Comfort population
  
  raw <cmd> <json_data>      - Send raw command
  help                       - Show this help
  quit                       - Exit

Troop format: a:archers,c:cavalry,p:pikemen,s:swordsmen,t:transporters
Example: attack 500,400 a:10000,c:5000
''')


def parse_troops(troop_str):
    """Parse troop string like 'a:1000,c:500' into dict"""
    mapping = {
        'w': 'worker', 'wo': 'worker',
        'wa': 'warrior',
        's': 'scouter', 'sc': 'scouter',
        'p': 'pikemen', 'pi': 'pikemen',
        'sw': 'swordsmen',
        'a': 'archer', 'ar': 'archer',
        'c': 'cavalry', 'ca': 'cavalry',
        'ct': 'cataphract', 'cat': 'cataphract',
        't': 'carriage', 'tr': 'carriage',
        'b': 'ballista', 'ba': 'ballista',
        'r': 'batteringram', 'ram': 'batteringram',
        'cp': 'catapult'
    }
    troops = {}
    for part in troop_str.split(','):
        if ':' in part:
            k, v = part.split(':')
            troop_type = mapping.get(k.lower(), k)
            troops[troop_type] = int(v)
    return troops


if __name__ == '__main__':
    import sys
    import time
    import json
    
    # Start proxy in background
    proxy_thread = threading.Thread(target=start_proxy, daemon=True)
    proxy_thread.start()
    
    print('=== SVONY INJECTION PROXY ===')
    print('Waiting for AutoEvony to connect...')
    print('Type "help" for commands\n')
    
    while True:
        try:
            cmd = input('svony> ').strip()
            if not cmd:
                continue
            
            parts = cmd.split()
            action = parts[0].lower()
            
            if action == 'quit' or action == 'exit':
                break
            
            elif action == 'help':
                print_help()
            
            elif action == 'castle':
                if len(parts) > 1:
                    CURRENT_CASTLE_ID = int(parts[1])
                    print(f'Castle ID set to: {CURRENT_CASTLE_ID}')
                else:
                    print(f'Current castle ID: {CURRENT_CASTLE_ID}')
            
            elif action == 'transport':
                if not CURRENT_CASTLE_ID:
                    print('No castle ID - click something in game first')
                    continue
                if len(parts) < 4:
                    print('Usage: transport <x,y> <transporters> <food>')
                    continue
                coords = parts[1].split(',')
                x, y = int(coords[0]), int(coords[1])
                t = int(parts[2])
                f = int(parts[3])
                pkt = build_transport_packet(CURRENT_CASTLE_ID, x, y, t, food=f)
                inject_packet(pkt)
            
            elif action == 'attack':
                if not CURRENT_CASTLE_ID:
                    print('No castle ID - click something in game first')
                    continue
                if len(parts) < 3:
                    print('Usage: attack <x,y> <troops> (e.g., attack 500,400 a:10000,c:5000)')
                    continue
                coords = parts[1].split(',')
                x, y = int(coords[0]), int(coords[1])
                troops = parse_troops(parts[2])
                pkt = build_attack_packet(CURRENT_CASTLE_ID, x, y, troops)
                inject_packet(pkt)
            
            elif action == 'scout':
                if not CURRENT_CASTLE_ID:
                    print('No castle ID - click something in game first')
                    continue
                if len(parts) < 2:
                    print('Usage: scout <x,y> [count]')
                    continue
                coords = parts[1].split(',')
                x, y = int(coords[0]), int(coords[1])
                count = int(parts[2]) if len(parts) > 2 else 1
                pkt = build_scout_packet(CURRENT_CASTLE_ID, x, y, count)
                inject_packet(pkt)
            
            elif action == 'reinforce':
                if not CURRENT_CASTLE_ID:
                    print('No castle ID - click something in game first')
                    continue
                if len(parts) < 3:
                    print('Usage: reinforce <x,y> <troops>')
                    continue
                coords = parts[1].split(',')
                x, y = int(coords[0]), int(coords[1])
                troops = parse_troops(parts[2])
                pkt = build_reinforce_packet(CURRENT_CASTLE_ID, x, y, troops)
                inject_packet(pkt)
            
            elif action == 'train':
                if not CURRENT_CASTLE_ID:
                    print('No castle ID - click something in game first')
                    continue
                if len(parts) < 3:
                    print('Usage: train <type:1-12> <num>')
                    print('Types: 1=worker,2=warrior,3=scout,4=pike,5=sword,6=archer,7=cav,8=cata,9=trans,10=ball,11=ram,12=catapult')
                    continue
                troop_type = int(parts[1])
                num = int(parts[2])
                pkt = build_troop_produce_packet(CURRENT_CASTLE_ID, 1, troop_type, num)
                inject_packet(pkt)
            
            elif action == 'tax':
                if not CURRENT_CASTLE_ID:
                    print('No castle ID - click something in game first')
                    continue
                pkt = build_tax_levy_packet(CURRENT_CASTLE_ID)
                inject_packet(pkt)
            
            elif action == 'comfort':
                if not CURRENT_CASTLE_ID:
                    print('No castle ID - click something in game first')
                    continue
                pkt = build_comforting_packet(CURRENT_CASTLE_ID)
                inject_packet(pkt)
            
            elif action == 'raw':
                if len(parts) < 3:
                    print('Usage: raw <cmd> <json_data>')
                    continue
                raw_cmd = parts[1]
                raw_data = json.loads(' '.join(parts[2:]))
                pkt = build_packet(raw_cmd, raw_data)
                inject_packet(pkt)
            
            else:
                print(f'Unknown command: {action}. Type "help" for commands.')
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f'Error: {e}')
    
    print('Exiting...')
