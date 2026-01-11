import socket, struct, threading, time
from collections import OrderedDict
import pyamf
from pyamf import AMF3, ASObject

def build_pkt(cid, x, y, t, f):
    # MUST use exact field order from real packets
    # Real packet has 'data' BEFORE 'cmd' at top level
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
    
    # CRITICAL: 'data' must come before 'cmd' to match real packet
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
    print('[+] CONNECTED', flush=True)
    
    def fwd(a,b):
        while True:
            try:
                d = a.recv(8192)
                if not d: break
                b.sendall(d)
            except: break
    
    threading.Thread(target=fwd, args=(c,srv), daemon=True).start()
    threading.Thread(target=fwd, args=(srv,c), daemon=True).start()
    
    time.sleep(6)
    # Test with 50k transporters
    pkt = build_pkt(1243391, 785, 793, 50000, 100000000)
    print(f'[INJECT] t:50000 f:100M (field order fixed)', flush=True)
    print(f'[PKT LEN] {len(pkt)} bytes', flush=True)
    try:
        srv.sendall(pkt)
        print('[SENT]', flush=True)
    except Exception as e:
        print(f'[ERR]{e}', flush=True)
    
    while True: time.sleep(1)

s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 9100))
s.listen(5)
print('[*] FIELD ORDER FIX TEST: t:50000', flush=True)
while True:
    c,_ = s.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
