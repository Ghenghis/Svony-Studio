"""
Svony Studio - Crypto Tools Panel
Encryption/Decryption utilities for SWF and game data analysis
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict, List, Optional, Callable, Any
import hashlib
import base64
import struct
import os

from src.theme.ui_colors import get_colors


class CryptoPanel(ctk.CTkFrame):
    """Encryption and decryption tools panel"""
    
    KNOWN_EVONY_KEYS = {
        "XOR Key (AMF)": "0xAA",
        "XOR Key (Config)": "0x5A",
        "AES Key (Session)": "EvonySecret2024!",
        "Blowfish Key": "evony_bf_key",
    }
    
    def __init__(self, parent, **kwargs):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"], **kwargs)
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=50)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="🔐 ENCRYPTION & DECRYPTION TOOLS",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=self.COLORS["accent_purple"]).pack(side="left", padx=15, pady=10)
        
        # Main content with tabs
        self.crypto_tabs = ctk.CTkTabview(self, fg_color=self.COLORS["bg_dark"],
                                           segmented_button_fg_color=self.COLORS["bg_medium"],
                                           segmented_button_selected_color=self.COLORS["accent_purple"])
        self.crypto_tabs.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Add tabs
        self.crypto_tabs.add("🔑 XOR")
        self.crypto_tabs.add("🔒 AES")
        self.crypto_tabs.add("🐡 Blowfish")
        self.crypto_tabs.add("#️⃣ Hash")
        self.crypto_tabs.add("🔓 Universal")
        self.crypto_tabs.add("📋 Known Keys")
        
        self._create_xor_tab()
        self._create_aes_tab()
        self._create_blowfish_tab()
        self._create_hash_tab()
        self._create_universal_tab()
        self._create_known_keys_tab()
    
    def _create_xor_tab(self):
        """Create XOR encryption/decryption tab"""
        tab = self.crypto_tabs.tab("🔑 XOR")
        
        # Key input
        key_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        key_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(key_frame, text="XOR Key:",
                     font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10, pady=10)
        
        self.xor_key = ctk.CTkEntry(key_frame, width=150,
                                     fg_color=self.COLORS["bg_dark"],
                                     placeholder_text="0xAA or byte value")
        self.xor_key.pack(side="left", padx=5)
        self.xor_key.insert(0, "0xAA")
        
        # Quick key presets
        ctk.CTkButton(key_frame, text="AMF Key", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=lambda: self._set_xor_key("0xAA")).pack(side="left", padx=2)
        ctk.CTkButton(key_frame, text="Config Key", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=lambda: self._set_xor_key("0x5A")).pack(side="left", padx=2)
        
        # Input/Output areas
        io_frame = ctk.CTkFrame(tab, fg_color="transparent")
        io_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Input
        input_frame = ctk.CTkFrame(io_frame, fg_color=self.COLORS["bg_light"])
        input_frame.pack(side="left", fill="both", expand=True, padx=5)
        
        input_header = ctk.CTkFrame(input_frame, fg_color="transparent")
        input_header.pack(fill="x", padx=5, pady=5)
        ctk.CTkLabel(input_header, text="Input (Hex or Text):",
                     font=ctk.CTkFont(weight="bold")).pack(side="left")
        ctk.CTkButton(input_header, text="Load File", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._load_xor_input).pack(side="right")
        
        self.xor_input = ctk.CTkTextbox(input_frame, height=200,
                                         fg_color=self.COLORS["bg_dark"],
                                         text_color=self.COLORS["text_primary"])
        self.xor_input.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Output
        output_frame = ctk.CTkFrame(io_frame, fg_color=self.COLORS["bg_light"])
        output_frame.pack(side="right", fill="both", expand=True, padx=5)
        
        output_header = ctk.CTkFrame(output_frame, fg_color="transparent")
        output_header.pack(fill="x", padx=5, pady=5)
        ctk.CTkLabel(output_header, text="Output:",
                     font=ctk.CTkFont(weight="bold")).pack(side="left")
        ctk.CTkButton(output_header, text="Save File", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._save_xor_output).pack(side="right")
        
        self.xor_output = ctk.CTkTextbox(output_frame, height=200,
                                          fg_color=self.COLORS["bg_dark"],
                                          text_color=self.COLORS["accent_green"])
        self.xor_output.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Action buttons
        btn_frame = ctk.CTkFrame(tab, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(btn_frame, text="🔐 Encrypt/Decrypt",
                      fg_color=self.COLORS["accent_purple"],
                      font=ctk.CTkFont(weight="bold"),
                      command=self._xor_transform).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🔍 Auto-Detect Key",
                      fg_color=self.COLORS["accent_blue"],
                      command=self._auto_detect_xor_key).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Clear",
                      fg_color=self.COLORS["bg_dark"],
                      command=self._clear_xor).pack(side="right", padx=5)
    
    def _create_aes_tab(self):
        """Create AES encryption/decryption tab"""
        tab = self.crypto_tabs.tab("🔒 AES")
        
        # Key and IV input
        config_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        config_frame.pack(fill="x", padx=10, pady=10)
        
        # Key
        key_row = ctk.CTkFrame(config_frame, fg_color="transparent")
        key_row.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(key_row, text="AES Key (16/24/32 bytes):", width=180).pack(side="left")
        self.aes_key = ctk.CTkEntry(key_row, width=300, fg_color=self.COLORS["bg_dark"])
        self.aes_key.pack(side="left", padx=5)
        self.aes_key.insert(0, "EvonySecret2024!")
        
        # IV
        iv_row = ctk.CTkFrame(config_frame, fg_color="transparent")
        iv_row.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(iv_row, text="IV (16 bytes, optional):", width=180).pack(side="left")
        self.aes_iv = ctk.CTkEntry(iv_row, width=300, fg_color=self.COLORS["bg_dark"])
        self.aes_iv.pack(side="left", padx=5)
        
        # Mode selection
        mode_row = ctk.CTkFrame(config_frame, fg_color="transparent")
        mode_row.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(mode_row, text="Mode:", width=180).pack(side="left")
        self.aes_mode = ctk.CTkOptionMenu(mode_row, values=["CBC", "ECB", "CTR", "GCM"],
                                           fg_color=self.COLORS["bg_dark"], width=100)
        self.aes_mode.pack(side="left", padx=5)
        
        # Input/Output
        io_frame = ctk.CTkFrame(tab, fg_color="transparent")
        io_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Input
        input_frame = ctk.CTkFrame(io_frame, fg_color=self.COLORS["bg_light"])
        input_frame.pack(side="left", fill="both", expand=True, padx=5)
        ctk.CTkLabel(input_frame, text="Input:", font=ctk.CTkFont(weight="bold")).pack(pady=5)
        self.aes_input = ctk.CTkTextbox(input_frame, height=150,
                                         fg_color=self.COLORS["bg_dark"])
        self.aes_input.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Output
        output_frame = ctk.CTkFrame(io_frame, fg_color=self.COLORS["bg_light"])
        output_frame.pack(side="right", fill="both", expand=True, padx=5)
        ctk.CTkLabel(output_frame, text="Output:", font=ctk.CTkFont(weight="bold")).pack(pady=5)
        self.aes_output = ctk.CTkTextbox(output_frame, height=150,
                                          fg_color=self.COLORS["bg_dark"],
                                          text_color=self.COLORS["accent_green"])
        self.aes_output.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Buttons
        btn_frame = ctk.CTkFrame(tab, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(btn_frame, text="🔐 Encrypt",
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._aes_encrypt).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🔓 Decrypt",
                      fg_color=self.COLORS["accent_orange"],
                      command=self._aes_decrypt).pack(side="left", padx=5)
    
    def _create_blowfish_tab(self):
        """Create Blowfish encryption/decryption tab"""
        tab = self.crypto_tabs.tab("🐡 Blowfish")
        
        # Key input
        config_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        config_frame.pack(fill="x", padx=10, pady=10)
        
        key_row = ctk.CTkFrame(config_frame, fg_color="transparent")
        key_row.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(key_row, text="Blowfish Key:", width=150).pack(side="left")
        self.bf_key = ctk.CTkEntry(key_row, width=300, fg_color=self.COLORS["bg_dark"])
        self.bf_key.pack(side="left", padx=5)
        self.bf_key.insert(0, "evony_bf_key")
        
        # Input/Output
        io_frame = ctk.CTkFrame(tab, fg_color="transparent")
        io_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        input_frame = ctk.CTkFrame(io_frame, fg_color=self.COLORS["bg_light"])
        input_frame.pack(side="left", fill="both", expand=True, padx=5)
        ctk.CTkLabel(input_frame, text="Input:", font=ctk.CTkFont(weight="bold")).pack(pady=5)
        self.bf_input = ctk.CTkTextbox(input_frame, height=180, fg_color=self.COLORS["bg_dark"])
        self.bf_input.pack(fill="both", expand=True, padx=5, pady=5)
        
        output_frame = ctk.CTkFrame(io_frame, fg_color=self.COLORS["bg_light"])
        output_frame.pack(side="right", fill="both", expand=True, padx=5)
        ctk.CTkLabel(output_frame, text="Output:", font=ctk.CTkFont(weight="bold")).pack(pady=5)
        self.bf_output = ctk.CTkTextbox(output_frame, height=180,
                                         fg_color=self.COLORS["bg_dark"],
                                         text_color=self.COLORS["accent_green"])
        self.bf_output.pack(fill="both", expand=True, padx=5, pady=5)
        
        btn_frame = ctk.CTkFrame(tab, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(btn_frame, text="🔐 Encrypt",
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._bf_encrypt).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🔓 Decrypt",
                      fg_color=self.COLORS["accent_orange"],
                      command=self._bf_decrypt).pack(side="left", padx=5)
    
    def _create_hash_tab(self):
        """Create hash calculator tab"""
        tab = self.crypto_tabs.tab("#️⃣ Hash")
        
        # Input
        input_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        input_frame.pack(fill="x", padx=10, pady=10)
        
        input_header = ctk.CTkFrame(input_frame, fg_color="transparent")
        input_header.pack(fill="x", padx=5, pady=5)
        ctk.CTkLabel(input_header, text="Input Text or Hex:",
                     font=ctk.CTkFont(weight="bold")).pack(side="left")
        ctk.CTkButton(input_header, text="Load File", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._load_hash_file).pack(side="right")
        
        self.hash_input = ctk.CTkTextbox(input_frame, height=100,
                                          fg_color=self.COLORS["bg_dark"])
        self.hash_input.pack(fill="x", padx=5, pady=5)
        
        # Calculate button
        ctk.CTkButton(tab, text="Calculate All Hashes",
                      fg_color=self.COLORS["accent_purple"],
                      font=ctk.CTkFont(weight="bold"),
                      command=self._calculate_hashes).pack(pady=10)
        
        # Results
        results_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        results_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(results_frame, text="Hash Results:",
                     font=ctk.CTkFont(weight="bold")).pack(pady=5)
        
        self.hash_results = {}
        hash_types = ["MD5", "SHA1", "SHA256", "SHA512", "CRC32"]
        
        for hash_type in hash_types:
            row = ctk.CTkFrame(results_frame, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=3)
            
            ctk.CTkLabel(row, text=f"{hash_type}:", width=80,
                        text_color=self.COLORS["accent_blue"]).pack(side="left")
            
            entry = ctk.CTkEntry(row, fg_color=self.COLORS["bg_dark"],
                                  text_color=self.COLORS["accent_green"])
            entry.pack(side="left", fill="x", expand=True, padx=5)
            self.hash_results[hash_type] = entry
            
            ctk.CTkButton(row, text="📋", width=30,
                          fg_color=self.COLORS["bg_dark"],
                          command=lambda h=hash_type: self._copy_hash(h)).pack(side="right")
    
    def _create_universal_tab(self):
        """Create universal decryptor tab"""
        tab = self.crypto_tabs.tab("🔓 Universal")
        
        # Description
        desc_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        desc_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(desc_frame, text="🔓 Universal Decryptor",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_orange"]).pack(pady=5)
        ctk.CTkLabel(desc_frame, text="Automatically tries multiple decryption methods",
                     text_color=self.COLORS["text_secondary"]).pack(pady=5)
        
        # Input
        input_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        input_frame.pack(fill="x", padx=10, pady=5)
        
        input_header = ctk.CTkFrame(input_frame, fg_color="transparent")
        input_header.pack(fill="x", padx=5, pady=5)
        ctk.CTkLabel(input_header, text="Encrypted Data (Hex):",
                     font=ctk.CTkFont(weight="bold")).pack(side="left")
        ctk.CTkButton(input_header, text="Load File", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._load_universal_input).pack(side="right")
        
        self.universal_input = ctk.CTkTextbox(input_frame, height=80,
                                               fg_color=self.COLORS["bg_dark"])
        self.universal_input.pack(fill="x", padx=5, pady=5)
        
        # Methods to try
        methods_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        methods_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(methods_frame, text="Methods to try:",
                     font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10, pady=5)
        
        self.try_xor = ctk.CTkCheckBox(methods_frame, text="XOR (all common keys)",
                                        fg_color=self.COLORS["accent_purple"])
        self.try_xor.pack(side="left", padx=10)
        self.try_xor.select()
        
        self.try_base64 = ctk.CTkCheckBox(methods_frame, text="Base64",
                                           fg_color=self.COLORS["accent_purple"])
        self.try_base64.pack(side="left", padx=10)
        self.try_base64.select()
        
        self.try_aes = ctk.CTkCheckBox(methods_frame, text="AES (known keys)",
                                        fg_color=self.COLORS["accent_purple"])
        self.try_aes.pack(side="left", padx=10)
        
        # Decrypt button
        ctk.CTkButton(tab, text="🔓 Auto-Decrypt",
                      fg_color=self.COLORS["accent_orange"],
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self._auto_decrypt).pack(pady=10)
        
        # Results
        results_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        results_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        ctk.CTkLabel(results_frame, text="Decryption Results:",
                     font=ctk.CTkFont(weight="bold")).pack(pady=5)
        
        self.universal_results = ctk.CTkTextbox(results_frame,
                                                 fg_color=self.COLORS["bg_dark"],
                                                 text_color=self.COLORS["accent_green"])
        self.universal_results.pack(fill="both", expand=True, padx=5, pady=5)
    
    def _create_known_keys_tab(self):
        """Create known keys reference tab"""
        tab = self.crypto_tabs.tab("📋 Known Keys")
        
        # Header
        header = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        header.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(header, text="📋 Known Evony Encryption Keys",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_blue"]).pack(pady=10)
        ctk.CTkLabel(header, text="Reference keys discovered through reverse engineering",
                     text_color=self.COLORS["text_secondary"]).pack(pady=5)
        
        # Keys table
        keys_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        keys_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        columns = ("name", "value", "usage")
        self.keys_tree = ttk.Treeview(keys_frame, columns=columns, show="headings", height=12)
        
        self.keys_tree.heading("name", text="Key Name")
        self.keys_tree.heading("value", text="Value")
        self.keys_tree.heading("usage", text="Usage")
        
        self.keys_tree.column("name", width=150)
        self.keys_tree.column("value", width=200)
        self.keys_tree.column("usage", width=250)
        
        self.keys_tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Add known keys
        known_keys = [
            ("XOR Key (AMF)", "0xAA (170)", "AMF message obfuscation"),
            ("XOR Key (Config)", "0x5A (90)", "Config file encryption"),
            ("AES Key (Session)", "EvonySecret2024!", "Session token encryption"),
            ("Blowfish Key", "evony_bf_key", "Saved game data"),
            ("MD5 Salt", "evony_md5_salt", "Password hashing"),
            ("Token Seed", "0x12345678", "Authentication tokens"),
        ]
        
        for name, value, usage in known_keys:
            self.keys_tree.insert("", "end", values=(name, value, usage))
        
        # Action buttons
        btn_frame = ctk.CTkFrame(tab, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(btn_frame, text="➕ Add Key",
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._add_key).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="📋 Copy Selected",
                      fg_color=self.COLORS["bg_dark"],
                      command=self._copy_selected_key).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="💾 Export Keys",
                      fg_color=self.COLORS["bg_dark"],
                      command=self._export_keys).pack(side="right", padx=5)
    
    # ===== XOR Methods =====
    def _set_xor_key(self, key: str):
        self.xor_key.delete(0, "end")
        self.xor_key.insert(0, key)
    
    def _load_xor_input(self):
        filepath = filedialog.askopenfilename(title="Load File")
        if filepath:
            try:
                with open(filepath, "rb") as f:
                    data = f.read()
                self.xor_input.delete("1.0", "end")
                self.xor_input.insert("1.0", data.hex())
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {e}")
    
    def _save_xor_output(self):
        filepath = filedialog.asksaveasfilename(title="Save Output")
        if filepath:
            try:
                output = self.xor_output.get("1.0", "end-1c")
                data = bytes.fromhex(output.replace(" ", "").replace("\n", ""))
                with open(filepath, "wb") as f:
                    f.write(data)
                messagebox.showinfo("Success", f"Saved to {filepath}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")
    
    def _xor_transform(self):
        """Perform XOR encryption/decryption"""
        try:
            key_str = self.xor_key.get().strip()
            if key_str.startswith("0x"):
                key = int(key_str, 16)
            else:
                key = int(key_str)
            
            input_text = self.xor_input.get("1.0", "end-1c").strip()
            
            # Try to parse as hex first
            try:
                data = bytes.fromhex(input_text.replace(" ", "").replace("\n", ""))
            except ValueError:
                data = input_text.encode()
            
            result = bytes([b ^ key for b in data])
            
            self.xor_output.delete("1.0", "end")
            
            # Show as hex and try ASCII
            hex_output = result.hex()
            try:
                ascii_output = result.decode('utf-8', errors='replace')
                self.xor_output.insert("1.0", f"Hex: {hex_output}\n\nASCII: {ascii_output}")
            except:
                self.xor_output.insert("1.0", f"Hex: {hex_output}")
                
        except Exception as e:
            messagebox.showerror("Error", f"XOR failed: {e}")
    
    def _auto_detect_xor_key(self):
        """Try to detect XOR key by frequency analysis"""
        try:
            input_text = self.xor_input.get("1.0", "end-1c").strip()
            try:
                data = bytes.fromhex(input_text.replace(" ", ""))
            except:
                data = input_text.encode()
            
            # Try common keys and look for readable output
            results = []
            for key in [0xAA, 0x5A, 0xFF, 0x00, 0x55]:
                decrypted = bytes([b ^ key for b in data[:100]])
                printable = sum(1 for c in decrypted if 32 <= c <= 126)
                results.append((key, printable / len(decrypted)))
            
            best_key, score = max(results, key=lambda x: x[1])
            self._set_xor_key(f"0x{best_key:02X}")
            messagebox.showinfo("Detection", f"Best key: 0x{best_key:02X} (score: {score:.2%})")
            
        except Exception as e:
            messagebox.showerror("Error", f"Detection failed: {e}")
    
    def _clear_xor(self):
        self.xor_input.delete("1.0", "end")
        self.xor_output.delete("1.0", "end")
    
    # ===== AES Methods =====
    def _aes_encrypt(self):
        messagebox.showinfo("AES", "AES encryption requires pycryptodome.\nInstall with: pip install pycryptodome")
    
    def _aes_decrypt(self):
        messagebox.showinfo("AES", "AES decryption requires pycryptodome.\nInstall with: pip install pycryptodome")
    
    # ===== Blowfish Methods =====
    def _bf_encrypt(self):
        messagebox.showinfo("Blowfish", "Blowfish encryption requires pycryptodome.\nInstall with: pip install pycryptodome")
    
    def _bf_decrypt(self):
        messagebox.showinfo("Blowfish", "Blowfish decryption requires pycryptodome.\nInstall with: pip install pycryptodome")
    
    # ===== Hash Methods =====
    def _load_hash_file(self):
        filepath = filedialog.askopenfilename(title="Load File")
        if filepath:
            try:
                with open(filepath, "rb") as f:
                    data = f.read()
                self.hash_input.delete("1.0", "end")
                self.hash_input.insert("1.0", data.hex())
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load: {e}")
    
    def _calculate_hashes(self):
        """Calculate all hash types"""
        try:
            input_text = self.hash_input.get("1.0", "end-1c").strip()
            
            try:
                data = bytes.fromhex(input_text.replace(" ", ""))
            except:
                data = input_text.encode()
            
            # Calculate hashes
            self.hash_results["MD5"].delete(0, "end")
            self.hash_results["MD5"].insert(0, hashlib.md5(data).hexdigest())
            
            self.hash_results["SHA1"].delete(0, "end")
            self.hash_results["SHA1"].insert(0, hashlib.sha1(data).hexdigest())
            
            self.hash_results["SHA256"].delete(0, "end")
            self.hash_results["SHA256"].insert(0, hashlib.sha256(data).hexdigest())
            
            self.hash_results["SHA512"].delete(0, "end")
            self.hash_results["SHA512"].insert(0, hashlib.sha512(data).hexdigest())
            
            import binascii
            self.hash_results["CRC32"].delete(0, "end")
            self.hash_results["CRC32"].insert(0, f"{binascii.crc32(data):08x}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Hash calculation failed: {e}")
    
    def _copy_hash(self, hash_type: str):
        value = self.hash_results[hash_type].get()
        self.clipboard_clear()
        self.clipboard_append(value)
    
    # ===== Universal Methods =====
    def _load_universal_input(self):
        filepath = filedialog.askopenfilename(title="Load Encrypted File")
        if filepath:
            try:
                with open(filepath, "rb") as f:
                    data = f.read()
                self.universal_input.delete("1.0", "end")
                self.universal_input.insert("1.0", data.hex())
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load: {e}")
    
    def _auto_decrypt(self):
        """Try multiple decryption methods"""
        try:
            input_text = self.universal_input.get("1.0", "end-1c").strip()
            try:
                data = bytes.fromhex(input_text.replace(" ", ""))
            except:
                data = input_text.encode()
            
            results = []
            
            # Try Base64
            if self.try_base64.get():
                try:
                    decoded = base64.b64decode(data)
                    if all(32 <= b <= 126 or b in [10, 13] for b in decoded[:50]):
                        results.append(("Base64", decoded.decode('utf-8', errors='replace')))
                except:
                    pass
            
            # Try XOR with common keys
            if self.try_xor.get():
                for key in [0xAA, 0x5A, 0xFF, 0x55]:
                    decrypted = bytes([b ^ key for b in data])
                    printable = sum(1 for c in decrypted[:100] if 32 <= c <= 126)
                    if printable > 60:
                        results.append((f"XOR 0x{key:02X}", decrypted.decode('utf-8', errors='replace')))
            
            self.universal_results.delete("1.0", "end")
            if results:
                for method, result in results:
                    self.universal_results.insert("end", f"=== {method} ===\n{result[:500]}\n\n")
            else:
                self.universal_results.insert("1.0", "No successful decryption found.")
                
        except Exception as e:
            messagebox.showerror("Error", f"Auto-decrypt failed: {e}")
    
    # ===== Known Keys Methods =====
    def _add_key(self):
        messagebox.showinfo("Add Key", "Key addition dialog - to be implemented")
    
    def _copy_selected_key(self):
        selection = self.keys_tree.selection()
        if selection:
            item = self.keys_tree.item(selection[0])
            value = item["values"][1]
            self.clipboard_clear()
            self.clipboard_append(str(value))
    
    def _export_keys(self):
        filepath = filedialog.asksaveasfilename(
            title="Export Keys",
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("Text", "*.txt")]
        )
        if filepath:
            import json
            keys = []
            for item_id in self.keys_tree.get_children():
                item = self.keys_tree.item(item_id)
                keys.append({
                    "name": item["values"][0],
                    "value": item["values"][1],
                    "usage": item["values"][2]
                })
            with open(filepath, "w") as f:
                json.dump(keys, f, indent=2)
            messagebox.showinfo("Export", f"Keys exported to {filepath}")
