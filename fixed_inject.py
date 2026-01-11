import socket, struct, threading, time
import pyamf
from pyamf import AMF3, ASObject

def build_pkt(cid, x, y, t, f):
    # CORRECT structure matching real AutoEvony packets
    newArmyBean = ASObject({
        'resource': ASObject({
            'iron': 0,
            'wood': 0, 
            'food': f,
            'gold': 0,
            'stone': 0
        }),
        'heroId': 0,  # Was -1, should be 0
        'useFlag': False,  # Was missing
        'backAfterConstruct': False,  # Was missing
        'troops': ASObject({
            'swordsmen': 0,
            'archer': 0,
            'heavyCavalry': 0,
            'batteringRam': 0,
            'carriage': t,
            'ballista': 0,
            'lightCavalry': 0,
            'catapult': 0,
            'peasants': 0,
            'scouter': 0,
            'militia': 0,
            'pikemen': 0
        }),
        'restTime': 0,
        'targetPoint': y * 800 + x,
        'missionType': 1,
        'useItem': False  # Was missing
    })
    
    msg = {
        'cmd': 'army.newArmy',
        'data': {
            'castleId': cid,
            'newArmyBean': newArmyBean
        }
    }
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
    # Test with FIXED packet structure - 50k transporters, 100M food
    pkt = build_pkt(1243391, 785, 793, 50000, 100000000)
    print('[INJECT] FIXED PACKET: t:50000 f:100M', flush=True)
    print('[INJECT] Using ASObject + all fields', flush=True)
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
print('[*] FIXED PACKET TEST: t:50000 f:100M', flush=True)
while True:
    c,_ = s.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
