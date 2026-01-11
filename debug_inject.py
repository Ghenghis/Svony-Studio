import socket, struct, threading, time
import pyamf
from pyamf import AMF3

# Check ASObject location
try:
    from pyamf import ASObject
    print('[+] ASObject from pyamf', flush=True)
except:
    try:
        from pyamf.amf3 import ASObject
        print('[+] ASObject from pyamf.amf3', flush=True)
    except:
        ASObject = dict
        print('[!] Using regular dict as ASObject', flush=True)

def decode_amf(data):
    try:
        if len(data) > 4:
            plen = struct.unpack('>I', data[:4])[0]
            stream = pyamf.decode(data[4:4+plen], encoding=AMF3)
            return stream.readElement()
    except: pass
    return None

def build_pkt(cid, x, y, t, f):
    newArmyBean = ASObject({
        'resource': ASObject({
            'iron': 0, 'wood': 0, 'food': f, 'gold': 0, 'stone': 0
        }),
        'heroId': 0,
        'useFlag': False,
        'backAfterConstruct': False,
        'troops': ASObject({
            'swordsmen': 0, 'archer': 0, 'heavyCavalry': 0, 'batteringRam': 0,
            'carriage': t, 'ballista': 0, 'lightCavalry': 0, 'catapult': 0,
            'peasants': 0, 'scouter': 0, 'militia': 0, 'pikemen': 0
        }),
        'restTime': 0,
        'targetPoint': y * 800 + x,
        'missionType': 1,
        'useItem': False
    })
    
    msg = {'cmd': 'army.newArmy', 'data': {'castleId': cid, 'newArmyBean': newArmyBean}}
    enc = pyamf.encode(msg, encoding=AMF3).getvalue()
    return struct.pack('>I', len(enc)) + enc

def handle(c):
    c.recv(256)
    srv = socket.socket()
    srv.connect(('216.66.17.168', 443))
    c.send(b'\x00\x5a\x01\xbb\xd8\x42\x11\xa8')
    print('[+] CONNECTED', flush=True)
    
    def fwd_cs(a,b):
        while True:
            try:
                d = a.recv(8192)
                if not d: break
                b.sendall(d)
            except: break
    
    def fwd_sc(a,b):
        while True:
            try:
                d = a.recv(8192)
                if not d: break
                # Capture ALL server responses after inject
                dec = decode_amf(d)
                if dec:
                    print(f'[SERVER] {dec}', flush=True)
                b.sendall(d)
            except: break
    
    threading.Thread(target=fwd_cs, args=(c,srv), daemon=True).start()
    threading.Thread(target=fwd_sc, args=(srv,c), daemon=True).start()
    
    time.sleep(6)
    pkt = build_pkt(1243391, 785, 793, 50000, 100000000)
    print('[INJECT] t:50000 f:100M - watching for server response...', flush=True)
    try:
        srv.sendall(pkt)
        print('[SENT] - check server responses below:', flush=True)
    except Exception as e:
        print(f'[ERR]{e}', flush=True)
    
    # Wait to capture response
    time.sleep(5)
    print('[DONE] Check above for server response', flush=True)
    
    while True: time.sleep(1)

s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 9100))
s.listen(5)
print('[*] TEST WITH SERVER RESPONSE CAPTURE', flush=True)
while True:
    c,_ = s.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
