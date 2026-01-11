import socket, struct, threading, time
import pyamf
from pyamf import AMF3

def decode_amf(data):
    try:
        if len(data) > 4:
            plen = struct.unpack('>I', data[:4])[0]
            stream = pyamf.decode(data[4:4+plen], encoding=AMF3)
            return stream.readElement()
    except Exception as e:
        pass
    return None

def handle(c):
    c.recv(256)
    srv = socket.socket()
    srv.connect(('216.66.17.168', 443))
    c.send(b'\x00\x5a\x01\xbb\xd8\x42\x11\xa8')
    print('[+] CONNECTED - send manual transport NOW (20k+ troops)', flush=True)
    
    def fwd_cs(a,b):
        while True:
            try:
                d = a.recv(8192)
                if not d: break
                dec = decode_amf(d)
                if dec and isinstance(dec, dict):
                    cmd = dec.get('cmd', '')
                    # Catch ALL army-related commands
                    if 'army' in cmd.lower() or 'Army' in cmd or 'troop' in cmd.lower():
                        print('='*60, flush=True)
                        print(f'[CAPTURED] cmd: {cmd}', flush=True)
                        data = dec.get('data', {})
                        print(f'[CAPTURED] FULL DATA:', flush=True)
                        if isinstance(data, dict):
                            for k, v in data.items():
                                print(f'  {k}: {v} (type: {type(v).__name__})', flush=True)
                            if 'newArmyBean' in data:
                                bean = data.get('newArmyBean', {})
                                print(f'[BEAN DETAILS]:', flush=True)
                                if isinstance(bean, dict):
                                    for k, v in bean.items():
                                        print(f'    {k}: {v} (type: {type(v).__name__})', flush=True)
                                        # Nested dicts like troops, resource
                                        if isinstance(v, dict):
                                            for k2, v2 in v.items():
                                                print(f'      {k2}: {v2} (type: {type(v2).__name__})', flush=True)
                        print('='*60, flush=True)
                b.sendall(d)
            except: break
    
    def fwd_sc(a,b):
        while True:
            try:
                d = a.recv(8192)
                if not d: break
                # Also check server responses for errors
                dec = decode_amf(d)
                if dec and isinstance(dec, dict):
                    if 'error' in str(dec).lower() or 'fail' in str(dec).lower() or 'army' in str(dec.get('cmd','')).lower():
                        print(f'[SERVER RESPONSE] {dec}', flush=True)
                b.sendall(d)
            except: break
    
    threading.Thread(target=fwd_cs, args=(c,srv), daemon=True).start()
    threading.Thread(target=fwd_sc, args=(srv,c), daemon=True).start()
    while True: time.sleep(1)

s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 9100))
s.listen(5)
print('[*] DEEP CAPTURE - send 20k+ transport NOW', flush=True)
print('[*] Will show ALL fields with types', flush=True)
while True:
    c,_ = s.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
