#!/usr/bin/env python3
"""Decode captured Borg login packets"""
import struct
import json
import pyamf

# Login packet from capture
login_hex = '0000005e0a0b0109646174610a01097573657206255461726173646265407961686f6f2e636f6d0770776406513762313336356539393439353838643333303135323438633231393264666562643734393938393407636d64061b6c6f67696e2e6c6f67696e01'

payload = bytes.fromhex(login_hex)
print(f'Total length: {len(payload)} bytes')
print(f'Length prefix: {struct.unpack(">I", payload[:4])[0]}')

# Decode AMF3
amf_data = payload[4:]
print(f'AMF payload: {len(amf_data)} bytes')

try:
    decoded = next(pyamf.decode(amf_data, encoding=pyamf.AMF3))
    print(f'\n=== DECODED LOGIN PACKET ===')
    if hasattr(decoded, 'items'):
        for k, v in decoded.items():
            print(f'  {k}: {v}')
    else:
        print(decoded)
except Exception as e:
    print(f'Decode error: {e}')

# Version packet
version_hex = '0000002c0a0b01096461746106133039313130335f313107636d64062567616d65436c69656e742e76657273696f6e01'
payload2 = bytes.fromhex(version_hex)
amf_data2 = payload2[4:]

try:
    decoded2 = next(pyamf.decode(amf_data2, encoding=pyamf.AMF3))
    print(f'\n=== DECODED VERSION PACKET ===')
    if hasattr(decoded2, 'items'):
        for k, v in decoded2.items():
            print(f'  {k}: {v}')
    else:
        print(decoded2)
except Exception as e:
    print(f'Decode error: {e}')

print("\n=== PROTOCOL FORMAT DISCOVERED ===")
print("Packet structure:")
print("  [4 bytes] Length prefix (big-endian uint32)")
print("  [N bytes] AMF3 encoded object")
print("")
print("Login command format:")
print("  cmd: 'login.login'")
print("  data: {")
print("    user: '<email>'")
print("    pwd: '<md5_hash>'")
print("  }")
