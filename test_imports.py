#!/usr/bin/env python
"""Quick test of borg and evony_hub imports"""
import sys
sys.path.insert(0, r"D:\svony_studio")

print("Testing imports...")

# Test 1: Direct import from exploits
try:
    from src.borg.exploits import ExploitType, TROOP_COSTS, OVERFLOW_THRESHOLDS
    print(f"✓ ExploitType: {ExploitType.TROOP_GLITCH.value}")
    print(f"✓ Archer threshold: {OVERFLOW_THRESHOLDS.get('archer')}")
except Exception as e:
    print(f"✗ borg.exploits: {e}")

# Test 2: Direct import from glitch_calculator  
try:
    from src.evony_hub.glitch_calculator import GlitchCalculator
    gc = GlitchCalculator()
    print(f"✓ GlitchCalculator created")
except Exception as e:
    print(f"✗ evony_hub.glitch_calculator: {e}")

# Test 3: Direct import from borg_toolkit
try:
    from src.evony_hub.borg_toolkit import ENCRYPTION_KEYS
    print(f"✓ ENCRYPTION_KEYS: {list(ENCRYPTION_KEYS.keys())}")
except Exception as e:
    print(f"✗ evony_hub.borg_toolkit: {e}")

# Test 4: Protocol commands
try:
    from src.borg.protocol_commands import PROTOCOL_COMMANDS
    print(f"✓ Protocol categories: {len(PROTOCOL_COMMANDS)}")
except Exception as e:
    print(f"✗ borg.protocol_commands: {e}")

print("\nDone!")
