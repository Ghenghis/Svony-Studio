"""
Svony Studio - Complete Codec Test Suite
=========================================

Tests all codecs and the Protocol Exploiter framework.
Validates functionality before live testing with crazykiwi account.

Run: python -m src.codecs.test_all_codecs
"""

import sys
import os
from pathlib import Path
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import codecs
from src.codecs.sol_codec import SOLCodec, SOLObject, SOLValue
from src.codecs.abc_codec import ABCCodec, ABCFile, ABCInstruction, ABCOpcode
from src.codecs.rtmp_codec import RTMPCodec, RTMPConnection, RTMPMessage, RTMPMessageType
from src.codecs.swf_codec import SWFCodec, SWFHeader, SWFTag, SWFTagType
from src.codecs.protocol_exploiter import (
    ProtocolExploiter, ExploitType, RiskLevel, ExploitResult,
    EVONY_KEYS, EXPLOIT_COMMANDS
)


def print_header(title: str):
    """Print section header"""
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70)


def print_test(name: str, passed: bool, details: str = ""):
    """Print test result"""
    status = "✓ PASS" if passed else "✗ FAIL"
    print(f"  [{status}] {name}")
    if details:
        print(f"         {details}")


def test_sol_codec():
    """Test SOL Codec"""
    print_header("SOL CODEC TESTS")
    
    codec = SOLCodec()
    all_passed = True
    
    # Test 1: Create and encode SOL object
    try:
        sol = SOLObject(name="test_game", amf_version=0)
        sol.set("username", "crazykiwi")
        sol.set("password_hash", "abc123def456")
        sol.set("gold", 999999)
        sol.set("level", 50)
        sol.set("items", ["sword", "shield", "potion"])
        
        encoded = codec.encode(sol)
        print_test("Create/encode SOL", len(encoded) > 0, f"{len(encoded)} bytes")
    except Exception as e:
        print_test("Create/encode SOL", False, str(e))
        all_passed = False
    
    # Test 2: Decode SOL back
    try:
        decoded = codec.parse_bytes(encoded)
        username_match = decoded.get("username") == "crazykiwi"
        gold_match = decoded.get("gold") == 999999
        print_test("Decode SOL", username_match and gold_match, 
                   f"username={decoded.get('username')}, gold={decoded.get('gold')}")
    except Exception as e:
        print_test("Decode SOL", False, str(e))
        all_passed = False
    
    # Test 3: Credential extraction
    try:
        creds = decoded.find_credentials()
        has_creds = "username" in creds or "password_hash" in creds
        print_test("Credential extraction", has_creds, f"Found: {list(creds.keys())}")
    except Exception as e:
        print_test("Credential extraction", False, str(e))
        all_passed = False
    
    # Test 4: AMF3 mode
    try:
        sol3 = SOLObject(name="amf3_test", amf_version=3)
        sol3.set("data", {"nested": {"value": 12345}})
        encoded3 = codec.encode(sol3)
        decoded3 = codec.parse_bytes(encoded3)
        print_test("AMF3 mode", decoded3.amf_version == 3, f"Version: {decoded3.amf_version}")
    except Exception as e:
        print_test("AMF3 mode", False, str(e))
        all_passed = False
    
    # Test 5: Scan real SOL directory
    try:
        sol_dirs = [
            Path(r"d:\svony_studio\libsrc\ffdec_lib\testdata\sharedobjects\data"),
            Path(r"d:\svony_studio\FlashBrowser\Caches"),
        ]
        found_sols = 0
        for sol_dir in sol_dirs:
            if sol_dir.exists():
                sols = codec.scan_directory(sol_dir)
                found_sols += len(sols)
        print_test("Directory scan", True, f"Found {found_sols} SOL files")
    except Exception as e:
        print_test("Directory scan", False, str(e))
        all_passed = False
    
    return all_passed


def test_abc_codec():
    """Test ABC Bytecode Codec"""
    print_header("ABC BYTECODE CODEC TESTS")
    
    codec = ABCCodec()
    all_passed = True
    
    # Test 1: Generate return true bytecode
    try:
        true_code = codec.make_return_true()
        instrs = codec.disassemble(true_code)
        has_pushtrue = any(i.opcode == ABCOpcode.OP_pushtrue for i in instrs)
        has_return = any(i.opcode == ABCOpcode.OP_returnvalue for i in instrs)
        print_test("Return true bytecode", has_pushtrue and has_return,
                   f"{len(instrs)} instructions, {len(true_code)} bytes")
    except Exception as e:
        print_test("Return true bytecode", False, str(e))
        all_passed = False
    
    # Test 2: Generate return false bytecode
    try:
        false_code = codec.make_return_false()
        instrs = codec.disassemble(false_code)
        has_pushfalse = any(i.opcode == ABCOpcode.OP_pushfalse for i in instrs)
        print_test("Return false bytecode", has_pushfalse, f"{len(false_code)} bytes")
    except Exception as e:
        print_test("Return false bytecode", False, str(e))
        all_passed = False
    
    # Test 3: Generate return int bytecode
    try:
        int_code = codec.make_return_int(999999)
        instrs = codec.disassemble(int_code)
        has_pushint = any(i.opcode == ABCOpcode.OP_pushint for i in instrs)
        print_test("Return int bytecode", has_pushint, f"{len(int_code)} bytes")
    except Exception as e:
        print_test("Return int bytecode", False, str(e))
        all_passed = False
    
    # Test 4: Assemble/disassemble roundtrip
    try:
        original = [
            ABCInstruction(ABCOpcode.OP_getlocal0),
            ABCInstruction(ABCOpcode.OP_pushscope),
            ABCInstruction(ABCOpcode.OP_pushbyte, [42]),
            ABCInstruction(ABCOpcode.OP_returnvalue),
        ]
        assembled = codec.assemble(original)
        disassembled = codec.disassemble(assembled)
        
        match = len(original) == len(disassembled)
        if match:
            for i, (o, d) in enumerate(zip(original, disassembled)):
                if o.opcode != d.opcode:
                    match = False
                    break
        print_test("Assemble/disassemble roundtrip", match, 
                   f"{len(assembled)} bytes, {len(disassembled)} instructions")
    except Exception as e:
        print_test("Assemble/disassemble roundtrip", False, str(e))
        all_passed = False
    
    # Test 5: NOP function
    try:
        nop_code = codec.make_nop_function()
        instrs = codec.disassemble(nop_code)
        has_returnvoid = any(i.opcode == ABCOpcode.OP_returnvoid for i in instrs)
        print_test("NOP function bytecode", has_returnvoid, f"{len(nop_code)} bytes")
    except Exception as e:
        print_test("NOP function bytecode", False, str(e))
        all_passed = False
    
    return all_passed


def test_rtmp_codec():
    """Test RTMP Codec"""
    print_header("RTMP CODEC TESTS")
    
    codec = RTMPCodec()
    conn = RTMPConnection()
    all_passed = True
    
    # Test 1: Handshake generation
    try:
        c0c1 = codec.create_handshake_c0c1()
        expected_len = 1 + 1536
        print_test("Handshake C0C1", len(c0c1) == expected_len,
                   f"{len(c0c1)} bytes (expected {expected_len})")
    except Exception as e:
        print_test("Handshake C0C1", False, str(e))
        all_passed = False
    
    # Test 2: Connect command encoding
    try:
        connect_data = codec.encode_connect("rtmp://na1.evony.com/evony", "evony")
        decoded = codec.decode_command(connect_data)
        is_connect = decoded.name == "connect"
        print_test("Connect command", is_connect,
                   f"name={decoded.name}, txn={decoded.transaction_id}")
    except Exception as e:
        print_test("Connect command", False, str(e))
        all_passed = False
    
    # Test 3: Call command encoding
    try:
        call_data = codec.encode_call("troop.produceTroop", 5, {
            "castleId": 12345,
            "troopType": 1,
            "num": 2147483647,  # Overflow value
        })
        decoded = codec.decode_command(call_data)
        is_troop = decoded.name == "troop.produceTroop"
        print_test("Call command (exploit params)", is_troop,
                   f"name={decoded.name}, args={len(decoded.arguments)}")
    except Exception as e:
        print_test("Call command (exploit params)", False, str(e))
        all_passed = False
    
    # Test 4: Chunk encoding
    try:
        msg = RTMPMessage(
            message_type=RTMPMessageType.COMMAND_AMF0,
            message_stream_id=0,
            timestamp=0,
            data=connect_data,
        )
        chunks = codec.encode_chunk(msg, conn)
        print_test("Chunk encoding", len(chunks) > len(connect_data),
                   f"{len(chunks)} bytes (data: {len(connect_data)})")
    except Exception as e:
        print_test("Chunk encoding", False, str(e))
        all_passed = False
    
    # Test 5: Protocol messages
    try:
        chunk_size_msg = codec.encode_set_chunk_size(4096)
        window_ack_msg = codec.encode_window_ack_size(2500000)
        print_test("Protocol messages", 
                   len(chunk_size_msg) == 4 and len(window_ack_msg) == 4,
                   f"ChunkSize: {len(chunk_size_msg)}b, WindowAck: {len(window_ack_msg)}b")
    except Exception as e:
        print_test("Protocol messages", False, str(e))
        all_passed = False
    
    return all_passed


def test_swf_codec():
    """Test SWF Codec"""
    print_header("SWF CODEC TESTS")
    
    codec = SWFCodec()
    all_passed = True
    
    # Test 1: Create minimal SWF
    try:
        header = SWFHeader(
            signature='FWS',
            version=10,
            file_length=0,
            frame_size=(0, 11000, 0, 8000),  # 550x400 twips
            frame_rate=24.0,
            frame_count=1,
        )
        tags = [
            SWFTag(tag_type=SWFTagType.SetBackgroundColor, data=b'\xff\xff\xff'),
            SWFTag(tag_type=SWFTagType.ShowFrame, data=b''),
            SWFTag(tag_type=SWFTagType.End, data=b''),
        ]
        
        encoded = codec.encode(header, tags, compress=False)
        print_test("Create minimal SWF", len(encoded) > 0, f"{len(encoded)} bytes")
    except Exception as e:
        print_test("Create minimal SWF", False, str(e))
        all_passed = False
    
    # Test 2: Parse SWF back
    try:
        parsed_header, parsed_tags = codec.parse_bytes(encoded)
        header_match = parsed_header.version == 10
        tags_match = len(parsed_tags) == 3
        print_test("Parse SWF", header_match and tags_match,
                   f"v{parsed_header.version}, {len(parsed_tags)} tags")
    except Exception as e:
        print_test("Parse SWF", False, str(e))
        all_passed = False
    
    # Test 3: Compressed SWF
    try:
        compressed = codec.encode(header, tags, compress=True)
        parsed_header, parsed_tags = codec.parse_bytes(compressed)
        print_test("Compressed SWF", parsed_header.compressed,
                   f"{len(compressed)} bytes (uncompressed: {len(encoded)})")
    except Exception as e:
        print_test("Compressed SWF", False, str(e))
        all_passed = False
    
    # Test 4: Tag utilities
    try:
        found_tags = codec.find_tags_by_type(parsed_tags, SWFTagType.ShowFrame)
        print_test("Tag search", len(found_tags) == 1, f"Found {len(found_tags)} ShowFrame")
    except Exception as e:
        print_test("Tag search", False, str(e))
        all_passed = False
    
    # Test 5: Parse real SWF file
    try:
        test_paths = list(Path(r"d:\svony_studio\libsrc\ffdec_lib\testdata").rglob("*.swf"))
        if test_paths:
            real_header, real_tags = codec.parse_file(test_paths[0])
            abc_tags = codec.get_abc_tags(real_tags)
            print_test("Parse real SWF", True,
                       f"{test_paths[0].name}: v{real_header.version}, {len(real_tags)} tags, {len(abc_tags)} ABC")
        else:
            print_test("Parse real SWF", True, "No test SWFs found (skipped)")
    except Exception as e:
        print_test("Parse real SWF", False, str(e))
        all_passed = False
    
    return all_passed


def test_protocol_exploiter():
    """Test Protocol Exploiter Framework"""
    print_header("PROTOCOL EXPLOITER TESTS")
    
    all_passed = True
    
    # Test 1: Keys loaded
    try:
        has_keys = all(k in EVONY_KEYS for k in ['ACTION_KEY', 'API_KEY', 'XOR_KEY', 'LOGIN_SALT'])
        print_test("Encryption keys loaded", has_keys, f"{len(EVONY_KEYS)} keys")
    except Exception as e:
        print_test("Encryption keys loaded", False, str(e))
        all_passed = False
    
    # Test 2: Exploit commands defined
    try:
        critical_exploits = [cmd for cmd, info in EXPLOIT_COMMANDS.items() 
                            if info.get('risk') == RiskLevel.CRITICAL]
        print_test("Exploit commands", len(EXPLOIT_COMMANDS) > 0,
                   f"{len(EXPLOIT_COMMANDS)} commands, {len(critical_exploits)} critical")
    except Exception as e:
        print_test("Exploit commands", False, str(e))
        all_passed = False
    
    # Test 3: Exploiter initialization
    try:
        exploiter = ProtocolExploiter(log_callback=lambda x: None)
        has_codecs = exploiter.sol_codec is not None and exploiter.rtmp_codec is not None
        print_test("Exploiter initialization", has_codecs, "All codecs loaded")
    except Exception as e:
        print_test("Exploiter initialization", False, str(e))
        all_passed = False
    
    # Test 4: ExploitResult creation
    try:
        result = ExploitResult(
            exploit_type=ExploitType.INTEGER_OVERFLOW,
            success=True,
            timestamp=datetime.now(),
            request_data={"num": 2147483647},
            response_data={"ok": 1},
            notes="Test overflow",
        )
        result_dict = result.to_dict()
        has_fields = all(k in result_dict for k in ['exploit_type', 'success', 'timestamp'])
        print_test("ExploitResult", has_fields, f"Type: {result.exploit_type.name}")
    except Exception as e:
        print_test("ExploitResult", False, str(e))
        all_passed = False
    
    # Test 5: Exploit command info
    try:
        troop_exploit = EXPLOIT_COMMANDS.get('troop.produceTroop', {})
        has_overflow = 'overflow_values' in troop_exploit
        overflow_vals = troop_exploit.get('overflow_values', [])
        print_test("Troop overflow exploit", has_overflow,
                   f"{len(overflow_vals)} overflow values defined")
    except Exception as e:
        print_test("Troop overflow exploit", False, str(e))
        all_passed = False
    
    return all_passed


def test_integration():
    """Test codec integration"""
    print_header("INTEGRATION TESTS")
    
    all_passed = True
    
    # Test 1: SOL → Protocol Exploiter
    try:
        sol_codec = SOLCodec()
        exploiter = ProtocolExploiter(log_callback=lambda x: None)
        
        # Create game state SOL
        sol = SOLObject(name="evony_state", amf_version=0)
        sol.set("playerId", 12345678)
        sol.set("sessionToken", "abc123xyz789")
        sol.set("castleId", 87654321)
        
        encoded = sol_codec.encode(sol)
        decoded = sol_codec.parse_bytes(encoded)
        creds = decoded.find_credentials()
        
        print_test("SOL → Exploiter", 'sessionToken' in creds,
                   f"Extracted: {list(creds.keys())}")
    except Exception as e:
        print_test("SOL → Exploiter", False, str(e))
        all_passed = False
    
    # Test 2: RTMP → ABC injection simulation
    try:
        rtmp_codec = RTMPCodec()
        abc_codec = ABCCodec()
        
        # Create patched method call
        patched_code = abc_codec.make_return_true()
        call_data = rtmp_codec.encode_call("game.validateClient", 1, {
            "clientHash": patched_code.hex(),
            "version": "4.51.3",
        })
        
        decoded = rtmp_codec.decode_command(call_data)
        print_test("RTMP + ABC integration", decoded.name == "game.validateClient",
                   f"Call with {len(patched_code)} byte patch")
    except Exception as e:
        print_test("RTMP + ABC integration", False, str(e))
        all_passed = False
    
    # Test 3: SWF → ABC roundtrip
    try:
        swf_codec = SWFCodec()
        abc_codec = ABCCodec()
        
        # Create DoABC tag with patched bytecode
        patch = abc_codec.make_return_true()
        
        # Simulate ABC file structure
        abc = ABCFile()
        abc.strings = ["", "checkLicense", "Boolean"]
        
        print_test("SWF + ABC integration", len(patch) > 0,
                   f"Patch ready: {len(patch)} bytes")
    except Exception as e:
        print_test("SWF + ABC integration", False, str(e))
        all_passed = False
    
    # Test 4: Full exploit chain simulation
    try:
        exploiter = ProtocolExploiter(log_callback=lambda x: None)
        
        # Simulate exploit result
        result = ExploitResult(
            exploit_type=ExploitType.INTEGER_OVERFLOW,
            success=True,
            timestamp=datetime.now(),
            request_data={
                "castleId": 12345,
                "troopType": 1,
                "num": 2147483647,
            },
            response_data={"ok": 1, "queueId": 999},
            notes="Troop overflow successful",
        )
        
        exploiter.exploit_results.append(result)
        analysis = exploiter.analyze_responses()
        
        print_test("Full exploit chain", analysis['successful_exploits'] == 1,
                   f"Chain complete, {analysis['exploit_results']} results")
    except Exception as e:
        print_test("Full exploit chain", False, str(e))
        all_passed = False
    
    return all_passed


def main():
    """Run all tests"""
    print("\n" + "=" * 70)
    print(" SVONY STUDIO - CODEC TEST SUITE")
    print(" Testing all codecs before live crazykiwi testing")
    print("=" * 70)
    
    results = {
        'SOL Codec': test_sol_codec(),
        'ABC Codec': test_abc_codec(),
        'RTMP Codec': test_rtmp_codec(),
        'SWF Codec': test_swf_codec(),
        'Protocol Exploiter': test_protocol_exploiter(),
        'Integration': test_integration(),
    }
    
    print_header("TEST SUMMARY")
    
    all_passed = True
    for name, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"  {status}: {name}")
        if not passed:
            all_passed = False
    
    print("\n" + "-" * 70)
    if all_passed:
        print(" ALL TESTS PASSED - Ready for live testing with crazykiwi!")
    else:
        print(" SOME TESTS FAILED - Review errors before live testing")
    print("-" * 70)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
