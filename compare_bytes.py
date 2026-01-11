import socket, struct, threading, time
import pyamf
from pyamf import AMF3, ASObject

def decode_amf(data):
    try:
        if len(data) > 4:
            plen = struct.unpack('>I', data[:4])[0]
            stream = pyamf.decode(data[4:4+plen], encoding=AMF3)
            return stream.readElement()
    except: pass
    return None

def handle(c):
    c.recv(256)
    srv = socket.socket()
    srv.connect(('216.66.17.168', 443))
    c.send(b'\x00\x5a\x01\xbb\xd8\x42\x11\xa8')
    print('[+] CONNECTED - send a transport manually (any size)', flush=True)
    
    def fwd_cs(a,b):
        while True:
            try:
                d = a.recv(8192)
                if not d: break
                dec = decode_amf(d)
                if dec and isinstance(dec, dict):
                    cmd = dec.get('cmd', '')
                    if cmd == 'army.newArmy':
                        print('='*60, flush=True)
                        print(f'[RAW BYTES] Length: {len(d)}', flush=True)
                        print(f'[RAW HEX] {d[:200].hex()}', flush=True)
                        print(f'[DECODED] {dec}', flush=True)
                        print('='*60, flush=True)
                        
                        # Now build OUR version and compare
                        data = dec.get('data', {})
                        cid = data.get('castleId')
                        bean = data.get('newArmyBean', {})
                        troops = bean.get('troops', {})
                        carriage = troops.get('carriage', 0)
                        food = bean.get('resource', {}).get('food', 0)
                        target = bean.get('targetPoint', 0)
                        
                        # Build our packet
                        our_bean = ASObject({
                            'resource': ASObject({'iron': 0, 'wood': 0, 'food': food, 'gold': 0, 'stone': 0}),
                            'heroId': 0,
                            'useFlag': False,
                            'backAfterConstruct': False,
                            'troops': ASObject({
                                'swordsmen': 0, 'archer': 0, 'heavyCavalry': 0, 'batteringRam': 0,
                                'carriage': carriage, 'ballista': 0, 'lightCavalry': 0, 'catapult': 0,
                                'peasants': 0, 'scouter': 0, 'militia': 0, 'pikemen': 0
                            }),
                            'restTime': 0,
                            'targetPoint': target,
                            'missionType': 1,
                            'useItem': False
                        })
                        our_msg = {'cmd': 'army.newArmy', 'data': {'castleId': cid, 'newArmyBean': our_bean}}
                        our_enc = pyamf.encode(our_msg, encoding=AMF3).getvalue()
                        our_pkt = struct.pack('>I', len(our_enc)) + our_enc
                        
                        print(f'[OUR BYTES] Length: {len(our_pkt)}', flush=True)
                        print(f'[OUR HEX] {our_pkt[:200].hex()}', flush=True)
                        
                        if d[:4] == our_pkt[:4]:
                            print('[MATCH] Length prefix matches', flush=True)
                        else:
                            print(f'[DIFF] Length prefix: REAL={d[:4].hex()} OURS={our_pkt[:4].hex()}', flush=True)
                        
                        # Find first difference
                        for i in range(min(len(d), len(our_pkt))):
                            if d[i] != our_pkt[i]:
                                print(f'[FIRST DIFF] at byte {i}: REAL=0x{d[i]:02x} OURS=0x{our_pkt[i]:02x}', flush=True)
                                print(f'[CONTEXT] REAL bytes {i-5}:{i+10} = {d[max(0,i-5):i+10].hex()}', flush=True)
                                print(f'[CONTEXT] OURS bytes {i-5}:{i+10} = {our_pkt[max(0,i-5):i+10].hex()}', flush=True)
                                break
                        print('='*60, flush=True)
                b.sendall(d)
            except: break
    
    def fwd_sc(a,b):
        while True:
            try:
                d = a.recv(8192)
                if not d: break
                b.sendall(d)
            except: break
    
    threading.Thread(target=fwd_cs, args=(c,srv), daemon=True).start()
    threading.Thread(target=fwd_sc, args=(srv,c), daemon=True).start()
    while True: time.sleep(1)

s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 9100))
s.listen(5)
print('[*] BYTE COMPARISON - send any transport to compare', flush=True)
while True:
    c,_ = s.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
