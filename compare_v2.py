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

def build_pkt_v2(cid, x, y, t, f):
    # Build with exact field order
    newArmyBean = ASObject()
    newArmyBean['resource'] = ASObject()
    newArmyBean['resource']['iron'] = 0
    newArmyBean['resource']['wood'] = 0
    newArmyBean['resource']['food'] = f
    newArmyBean['resource']['gold'] = 0
    newArmyBean['resource']['stone'] = 0
    newArmyBean['heroId'] = 0
    newArmyBean['useFlag'] = False
    newArmyBean['backAfterConstruct'] = False
    newArmyBean['troops'] = ASObject()
    newArmyBean['troops']['swordsmen'] = 0
    newArmyBean['troops']['archer'] = 0
    newArmyBean['troops']['heavyCavalry'] = 0
    newArmyBean['troops']['batteringRam'] = 0
    newArmyBean['troops']['carriage'] = t
    newArmyBean['troops']['ballista'] = 0
    newArmyBean['troops']['lightCavalry'] = 0
    newArmyBean['troops']['catapult'] = 0
    newArmyBean['troops']['peasants'] = 0
    newArmyBean['troops']['scouter'] = 0
    newArmyBean['troops']['militia'] = 0
    newArmyBean['troops']['pikemen'] = 0
    newArmyBean['restTime'] = 0
    newArmyBean['targetPoint'] = y * 800 + x
    newArmyBean['missionType'] = 1
    newArmyBean['useItem'] = False
    
    data_obj = ASObject()
    data_obj['castleId'] = cid
    data_obj['newArmyBean'] = newArmyBean
    
    msg = ASObject()
    msg['data'] = data_obj
    msg['cmd'] = 'army.newArmy'
    
    enc = pyamf.encode(msg, encoding=AMF3).getvalue()
    return struct.pack('>I', len(enc)) + enc

def handle(c):
    c.recv(256)
    srv = socket.socket()
    srv.connect(('216.66.17.168', 443))
    c.send(b'\x00\x5a\x01\xbb\xd8\x42\x11\xa8')
    print('[+] CONNECTED - send manual transport to compare', flush=True)
    
    def fwd_cs(a,b):
        while True:
            try:
                d = a.recv(8192)
                if not d: break
                dec = decode_amf(d)
                if dec and isinstance(dec, dict):
                    cmd = dec.get('cmd', '')
                    if cmd == 'army.newArmy':
                        data = dec.get('data', {})
                        cid = data.get('castleId')
                        bean = data.get('newArmyBean', {})
                        troops = bean.get('troops', {})
                        carriage = troops.get('carriage', 0)
                        food = bean.get('resource', {}).get('food', 0)
                        target = bean.get('targetPoint', 0)
                        tx = target % 800
                        ty = target // 800
                        
                        our_pkt = build_pkt_v2(cid, tx, ty, carriage, food)
                        
                        print('='*70, flush=True)
                        print(f'[REAL] {len(d)} bytes', flush=True)
                        print(f'[OURS] {len(our_pkt)} bytes', flush=True)
                        
                        # Show byte-by-byte diff
                        diffs = []
                        for i in range(min(len(d), len(our_pkt))):
                            if d[i] != our_pkt[i]:
                                diffs.append((i, d[i], our_pkt[i]))
                        
                        print(f'[DIFFERENCES] {len(diffs)} bytes differ', flush=True)
                        for pos, real, ours in diffs[:20]:
                            print(f'  byte {pos}: REAL=0x{real:02x} OURS=0x{ours:02x}', flush=True)
                        
                        # Show hex around first diff
                        if diffs:
                            pos = diffs[0][0]
                            print(f'[REAL @ {pos}] ...{d[max(0,pos-10):pos+20].hex()}...', flush=True)
                            print(f'[OURS @ {pos}] ...{our_pkt[max(0,pos-10):pos+20].hex()}...', flush=True)
                        
                        print('='*70, flush=True)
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
print('[*] DETAILED BYTE COMPARISON V2', flush=True)
while True:
    c,_ = s.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
