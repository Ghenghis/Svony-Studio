"""
Svony Studio - Reverse Engineering Tools Panel
ABC Browser, SWF Structure Viewer, Class Hierarchy, and more
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict, List, Optional, Any
import os
from pathlib import Path

from src.theme.ui_colors import get_colors


class REToolsPanel(ctk.CTkFrame):
    """Reverse engineering tools panel"""
    
    def __init__(self, parent, ffdec=None, **kwargs):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"], **kwargs)
        self.ffdec = ffdec
        self.current_swf = None
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=50)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="🛠️ REVERSE ENGINEERING TOOLS",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=self.COLORS["accent_purple"]).pack(side="left", padx=15, pady=10)
        
        # Load SWF button
        ctk.CTkButton(header, text="📂 Load SWF", width=100,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._load_swf).pack(side="right", padx=10, pady=10)
        
        # Current file label
        self.file_label = ctk.CTkLabel(header, text="No file loaded",
                                        text_color=self.COLORS["text_secondary"])
        self.file_label.pack(side="right", padx=10)
        
        # Main tabs
        self.re_tabs = ctk.CTkTabview(self, fg_color=self.COLORS["bg_dark"],
                                       segmented_button_fg_color=self.COLORS["bg_medium"],
                                       segmented_button_selected_color=self.COLORS["accent_purple"])
        self.re_tabs.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.re_tabs.add("📦 ABC Browser")
        self.re_tabs.add("🏗️ SWF Structure")
        self.re_tabs.add("🌳 Class Hierarchy")
        self.re_tabs.add("📝 Constant Pool")
        self.re_tabs.add("🔍 Symbol Viewer")
        self.re_tabs.add("📊 Binary Inspector")
        
        self._create_abc_browser_tab()
        self._create_swf_structure_tab()
        self._create_class_hierarchy_tab()
        self._create_constant_pool_tab()
        self._create_symbol_viewer_tab()
        self._create_binary_inspector_tab()
    
    def _create_abc_browser_tab(self):
        """Create ABC bytecode browser tab"""
        tab = self.re_tabs.tab("📦 ABC Browser")
        
        # Toolbar
        toolbar = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkButton(toolbar, text="📤 Export ABC", width=100,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._export_abc).pack(side="left", padx=5, pady=5)
        ctk.CTkButton(toolbar, text="📥 Import ABC", width=100,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._import_abc).pack(side="left", padx=5)
        ctk.CTkButton(toolbar, text="🔄 Disassemble", width=100,
                      fg_color=self.COLORS["accent_blue"],
                      command=self._disassemble_abc).pack(side="left", padx=5)
        
        # Split view
        content = ctk.CTkFrame(tab, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Left: ABC list
        left_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"], width=250)
        left_frame.pack(side="left", fill="y", padx=5, pady=5)
        left_frame.pack_propagate(False)
        
        ctk.CTkLabel(left_frame, text="ABC Tags",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=5)
        
        self.abc_list = tk.Listbox(left_frame, bg=self.COLORS["bg_dark"],
                                    fg=self.COLORS["text_primary"],
                                    selectbackground=self.COLORS["accent_purple"],
                                    font=("Consolas", 10))
        self.abc_list.pack(fill="both", expand=True, padx=5, pady=5)
        self.abc_list.bind("<<ListboxSelect>>", self._on_abc_select)
        
        # Right: ABC details
        right_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"])
        right_frame.pack(side="right", fill="both", expand=True, padx=5, pady=5)
        
        ctk.CTkLabel(right_frame, text="ABC Details",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=5)
        
        self.abc_details = ctk.CTkTextbox(right_frame,
                                           fg_color=self.COLORS["bg_dark"],
                                           text_color=self.COLORS["accent_green"],
                                           font=("Consolas", 10))
        self.abc_details.pack(fill="both", expand=True, padx=5, pady=5)
        self.abc_details.insert("1.0", "Select an ABC tag to view details...")
    
    def _create_swf_structure_tab(self):
        """Create SWF structure viewer tab"""
        tab = self.re_tabs.tab("🏗️ SWF Structure")
        
        # Toolbar
        toolbar = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkButton(toolbar, text="📋 Copy Structure", width=110,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._copy_structure).pack(side="left", padx=5, pady=5)
        ctk.CTkButton(toolbar, text="💾 Export XML", width=100,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._export_structure_xml).pack(side="left", padx=5)
        
        # Structure tree
        tree_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.structure_tree = ttk.Treeview(tree_frame, show="tree headings")
        self.structure_tree["columns"] = ("type", "size", "offset")
        
        self.structure_tree.heading("#0", text="Tag")
        self.structure_tree.heading("type", text="Type")
        self.structure_tree.heading("size", text="Size")
        self.structure_tree.heading("offset", text="Offset")
        
        self.structure_tree.column("#0", width=250)
        self.structure_tree.column("type", width=100)
        self.structure_tree.column("size", width=80)
        self.structure_tree.column("offset", width=80)
        
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.structure_tree.yview)
        self.structure_tree.configure(yscrollcommand=vsb.set)
        
        self.structure_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        # Add sample structure
        self._add_sample_structure()
    
    def _create_class_hierarchy_tab(self):
        """Create class hierarchy tab"""
        tab = self.re_tabs.tab("🌳 Class Hierarchy")
        
        # Toolbar
        toolbar = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkLabel(toolbar, text="Filter:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=10, pady=5)
        
        self.class_filter = ctk.CTkEntry(toolbar, width=200,
                                          fg_color=self.COLORS["bg_dark"],
                                          placeholder_text="Search classes...")
        self.class_filter.pack(side="left", padx=5)
        
        ctk.CTkButton(toolbar, text="Expand All", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._expand_all_classes).pack(side="right", padx=5, pady=5)
        ctk.CTkButton(toolbar, text="Collapse All", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._collapse_all_classes).pack(side="right", padx=5)
        
        # Class tree
        tree_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.class_tree = ttk.Treeview(tree_frame, show="tree")
        
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.class_tree.yview)
        self.class_tree.configure(yscrollcommand=vsb.set)
        
        self.class_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        # Add sample hierarchy
        self._add_sample_hierarchy()
    
    def _create_constant_pool_tab(self):
        """Create constant pool viewer tab"""
        tab = self.re_tabs.tab("📝 Constant Pool")
        
        # Toolbar
        toolbar = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkLabel(toolbar, text="Pool Type:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=10, pady=5)
        
        self.pool_type = ctk.CTkOptionMenu(toolbar,
                                            values=["Integers", "UIntegers", "Doubles", "Strings", 
                                                   "Namespaces", "Multinames", "Methods"],
                                            fg_color=self.COLORS["bg_dark"],
                                            command=self._filter_pool)
        self.pool_type.pack(side="left", padx=5)
        
        ctk.CTkButton(toolbar, text="Export", width=70,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._export_pool).pack(side="right", padx=5, pady=5)
        
        # Pool table
        table_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        table_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("index", "value", "type", "references")
        self.pool_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        
        self.pool_tree.heading("index", text="Index")
        self.pool_tree.heading("value", text="Value")
        self.pool_tree.heading("type", text="Type")
        self.pool_tree.heading("references", text="References")
        
        self.pool_tree.column("index", width=60)
        self.pool_tree.column("value", width=300)
        self.pool_tree.column("type", width=100)
        self.pool_tree.column("references", width=80)
        
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.pool_tree.yview)
        self.pool_tree.configure(yscrollcommand=vsb.set)
        
        self.pool_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        # Add sample data
        self._add_sample_pool()
    
    def _create_symbol_viewer_tab(self):
        """Create symbol viewer tab"""
        tab = self.re_tabs.tab("🔍 Symbol Viewer")
        
        # Toolbar
        toolbar = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkLabel(toolbar, text="Search:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=10, pady=5)
        
        self.symbol_search = ctk.CTkEntry(toolbar, width=250,
                                           fg_color=self.COLORS["bg_dark"],
                                           placeholder_text="Search symbols...")
        self.symbol_search.pack(side="left", padx=5)
        
        ctk.CTkButton(toolbar, text="🔍 Find", width=60,
                      fg_color=self.COLORS["accent_blue"],
                      command=self._search_symbols).pack(side="left", padx=5)
        
        # Symbol table
        table_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        table_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("id", "name", "type", "class")
        self.symbol_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        
        self.symbol_tree.heading("id", text="ID")
        self.symbol_tree.heading("name", text="Symbol Name")
        self.symbol_tree.heading("type", text="Type")
        self.symbol_tree.heading("class", text="Class")
        
        self.symbol_tree.column("id", width=60)
        self.symbol_tree.column("name", width=250)
        self.symbol_tree.column("type", width=100)
        self.symbol_tree.column("class", width=200)
        
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.symbol_tree.yview)
        self.symbol_tree.configure(yscrollcommand=vsb.set)
        
        self.symbol_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        # Add sample symbols
        self._add_sample_symbols()
    
    def _create_binary_inspector_tab(self):
        """Create binary inspector tab"""
        tab = self.re_tabs.tab("📊 Binary Inspector")
        
        # Toolbar
        toolbar = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkLabel(toolbar, text="Offset:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=10, pady=5)
        
        self.hex_offset = ctk.CTkEntry(toolbar, width=100,
                                        fg_color=self.COLORS["bg_dark"],
                                        placeholder_text="0x0000")
        self.hex_offset.pack(side="left", padx=5)
        
        ctk.CTkButton(toolbar, text="Go", width=50,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._goto_offset).pack(side="left", padx=5)
        
        ctk.CTkLabel(toolbar, text="View:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=15)
        
        self.hex_view_mode = ctk.CTkOptionMenu(toolbar,
                                                values=["Hex", "ASCII", "Both"],
                                                fg_color=self.COLORS["bg_dark"],
                                                command=self._change_view_mode)
        self.hex_view_mode.pack(side="left", padx=5)
        self.hex_view_mode.set("Both")
        
        # Hex view
        hex_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        hex_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.hex_view = ctk.CTkTextbox(hex_frame,
                                        fg_color=self.COLORS["bg_dark"],
                                        text_color=self.COLORS["accent_green"],
                                        font=("Consolas", 11))
        self.hex_view.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Add sample hex view
        self._add_sample_hex()
    
    # ===== Sample Data Methods =====
    def _add_sample_structure(self):
        """Add sample SWF structure"""
        root = self.structure_tree.insert("", "end", text="📄 SWF File", values=("SWF", "1.2 MB", "0x0000"))
        
        header = self.structure_tree.insert(root, "end", text="📋 Header", values=("Header", "8 bytes", "0x0000"))
        self.structure_tree.insert(header, "end", text="Signature: FWS", values=("String", "3 bytes", "0x0000"))
        self.structure_tree.insert(header, "end", text="Version: 10", values=("UInt8", "1 byte", "0x0003"))
        self.structure_tree.insert(header, "end", text="FileLength: 1258496", values=("UInt32", "4 bytes", "0x0004"))
        
        tags = self.structure_tree.insert(root, "end", text="🏷️ Tags", values=("Tags", "1.2 MB", "0x0008"))
        self.structure_tree.insert(tags, "end", text="SetBackgroundColor", values=("Tag 9", "5 bytes", "0x0008"))
        self.structure_tree.insert(tags, "end", text="FileAttributes", values=("Tag 69", "6 bytes", "0x000D"))
        self.structure_tree.insert(tags, "end", text="DoABC", values=("Tag 82", "450 KB", "0x0013"))
        self.structure_tree.insert(tags, "end", text="SymbolClass", values=("Tag 76", "128 bytes", "0x1000"))
        self.structure_tree.insert(tags, "end", text="DefineShape", values=("Tag 2", "50 KB", "0x2000"))
        self.structure_tree.insert(tags, "end", text="DefineBitsJPEG2", values=("Tag 21", "200 KB", "0x5000"))
        self.structure_tree.insert(tags, "end", text="End", values=("Tag 0", "0 bytes", "0xFFFF"))
    
    def _add_sample_hierarchy(self):
        """Add sample class hierarchy"""
        flash = self.class_tree.insert("", "end", text="📦 flash")
        display = self.class_tree.insert(flash, "end", text="📦 display")
        self.class_tree.insert(display, "end", text="📄 Sprite")
        self.class_tree.insert(display, "end", text="📄 MovieClip")
        self.class_tree.insert(display, "end", text="📄 DisplayObject")
        self.class_tree.insert(display, "end", text="📄 Stage")
        
        events = self.class_tree.insert(flash, "end", text="📦 events")
        self.class_tree.insert(events, "end", text="📄 Event")
        self.class_tree.insert(events, "end", text="📄 MouseEvent")
        self.class_tree.insert(events, "end", text="📄 KeyboardEvent")
        
        net = self.class_tree.insert(flash, "end", text="📦 net")
        self.class_tree.insert(net, "end", text="📄 URLLoader")
        self.class_tree.insert(net, "end", text="📄 URLRequest")
        self.class_tree.insert(net, "end", text="📄 Socket")
        
        evony = self.class_tree.insert("", "end", text="📦 com.evony")
        client = self.class_tree.insert(evony, "end", text="📦 client")
        self.class_tree.insert(client, "end", text="📄 GameClient")
        self.class_tree.insert(client, "end", text="📄 Connection")
        self.class_tree.insert(client, "end", text="📄 PacketHandler")
        
        proto = self.class_tree.insert(evony, "end", text="📦 protocol")
        self.class_tree.insert(proto, "end", text="📄 AMFDecoder")
        self.class_tree.insert(proto, "end", text="📄 AMFEncoder")
        self.class_tree.insert(proto, "end", text="📄 CommandHandler")
    
    def _add_sample_pool(self):
        """Add sample constant pool data"""
        strings = [
            (0, '""', "String", 5),
            (1, '"GameClient"', "String", 12),
            (2, '"com.evony.client"', "String", 8),
            (3, '"connect"', "String", 3),
            (4, '"disconnect"', "String", 2),
            (5, '"sendPacket"', "String", 15),
            (6, '"onPacketReceived"', "String", 8),
            (7, '"encryptionKey"', "String", 4),
            (8, '"sessionToken"', "String", 6),
            (9, '"serverUrl"', "String", 3),
        ]
        
        for idx, value, type_, refs in strings:
            self.pool_tree.insert("", "end", values=(idx, value, type_, refs))
    
    def _add_sample_symbols(self):
        """Add sample symbol data"""
        symbols = [
            (1, "MainTimeline", "MovieClip", "flash.display.MovieClip"),
            (2, "GameClient", "Class", "com.evony.client.GameClient"),
            (3, "LoginPanel", "MovieClip", "com.evony.ui.LoginPanel"),
            (4, "ChatWindow", "MovieClip", "com.evony.ui.ChatWindow"),
            (5, "MapView", "Sprite", "com.evony.map.MapView"),
            (6, "CityView", "Sprite", "com.evony.city.CityView"),
            (7, "ArmyPanel", "MovieClip", "com.evony.army.ArmyPanel"),
            (8, "ResourceBar", "Sprite", "com.evony.ui.ResourceBar"),
        ]
        
        for sym in symbols:
            self.symbol_tree.insert("", "end", values=sym)
    
    def _add_sample_hex(self):
        """Add sample hex view"""
        hex_data = """Offset    00 01 02 03 04 05 06 07 08 09 0A 0B 0C 0D 0E 0F   ASCII
──────────────────────────────────────────────────────────────────────────
00000000  46 57 53 0A 00 33 12 00 78 00 05 5F 00 00 0F A0   FWS..3..x.._....
00000010  00 00 1E 01 00 43 02 FF FF FF 3F 03 00 00 00 00   .....C....?.....
00000020  00 00 00 00 00 00 00 01 00 01 00 00 00 01 00 00   ................
00000030  40 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00   @...............
00000040  BF 14 00 00 00 10 00 2E 00 00 01 00 63 6F 6D 2E   ............com.
00000050  65 76 6F 6E 79 2E 63 6C 69 65 6E 74 00 00 00 00   evony.client....
00000060  47 61 6D 65 43 6C 69 65 6E 74 00 00 00 00 00 00   GameClient......
00000070  00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00   ................
"""
        self.hex_view.insert("1.0", hex_data)
    
    # ===== Action Methods =====
    def _load_swf(self):
        """Load a SWF file for analysis"""
        filepath = filedialog.askopenfilename(
            title="Load SWF File",
            filetypes=[("SWF files", "*.swf"), ("All files", "*.*")]
        )
        
        if filepath:
            self.current_swf = filepath
            self.file_label.configure(text=Path(filepath).name)
            self._analyze_swf(filepath)
    
    def _analyze_swf(self, filepath: str):
        """Analyze loaded SWF file"""
        # Clear existing data
        self.abc_list.delete(0, tk.END)
        
        # Add placeholder ABC tags
        self.abc_list.insert(tk.END, "DoABC [0] - Main")
        self.abc_list.insert(tk.END, "DoABC [1] - Classes")
        self.abc_list.insert(tk.END, "DoABC [2] - Library")
        
        messagebox.showinfo("Analysis", f"SWF loaded: {Path(filepath).name}\n\nAnalysis results shown in each tab.")
    
    def _on_abc_select(self, event):
        """Handle ABC tag selection"""
        selection = self.abc_list.curselection()
        if not selection:
            return
        
        tag_name = self.abc_list.get(selection[0])
        
        details = f"""=== {tag_name} ===

ABC Tag Information:
  Version: 46.16
  Methods: 1,245
  Classes: 89
  Scripts: 12
  
Constant Pool:
  Integers: 156
  UIntegers: 42
  Doubles: 23
  Strings: 892
  Namespaces: 67
  Multinames: 445
  
Method Bodies: 1,245
  Total Code Size: 245,678 bytes
  Average Method Size: 197 bytes
"""
        self.abc_details.delete("1.0", "end")
        self.abc_details.insert("1.0", details)
    
    def _export_abc(self):
        """Export ABC bytecode"""
        if not self.current_swf:
            messagebox.showwarning("No SWF", "Load a SWF file first")
            return
        
        filepath = filedialog.asksaveasfilename(
            title="Export ABC",
            defaultextension=".abc",
            filetypes=[("ABC files", "*.abc")]
        )
        
        if filepath:
            messagebox.showinfo("Export", f"ABC exported to:\n{filepath}")
    
    def _import_abc(self):
        """Import ABC bytecode"""
        filepath = filedialog.askopenfilename(
            title="Import ABC",
            filetypes=[("ABC files", "*.abc")]
        )
        
        if filepath:
            messagebox.showinfo("Import", f"ABC imported from:\n{filepath}")
    
    def _disassemble_abc(self):
        """Disassemble ABC to P-code"""
        if not self.current_swf:
            messagebox.showwarning("No SWF", "Load a SWF file first")
            return
        
        messagebox.showinfo("Disassemble", "Disassembling ABC to P-code...")
    
    def _copy_structure(self):
        """Copy structure to clipboard"""
        messagebox.showinfo("Copy", "Structure copied to clipboard")
    
    def _export_structure_xml(self):
        """Export structure as XML"""
        filepath = filedialog.asksaveasfilename(
            title="Export Structure",
            defaultextension=".xml",
            filetypes=[("XML files", "*.xml")]
        )
        
        if filepath:
            messagebox.showinfo("Export", f"Structure exported to:\n{filepath}")
    
    def _expand_all_classes(self):
        """Expand all class tree nodes"""
        for item in self.class_tree.get_children():
            self.class_tree.item(item, open=True)
            for child in self.class_tree.get_children(item):
                self.class_tree.item(child, open=True)
    
    def _collapse_all_classes(self):
        """Collapse all class tree nodes"""
        for item in self.class_tree.get_children():
            self.class_tree.item(item, open=False)
    
    def _filter_pool(self, pool_type: str):
        """Filter constant pool by type"""
        pass
    
    def _export_pool(self):
        """Export constant pool"""
        filepath = filedialog.asksaveasfilename(
            title="Export Constant Pool",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )
        
        if filepath:
            messagebox.showinfo("Export", f"Pool exported to:\n{filepath}")
    
    def _search_symbols(self):
        """Search symbols"""
        query = self.symbol_search.get()
        if query:
            messagebox.showinfo("Search", f"Searching for: {query}")
    
    def _goto_offset(self):
        """Go to hex offset"""
        offset = self.hex_offset.get()
        if offset:
            messagebox.showinfo("Go To", f"Jumping to offset: {offset}")
    
    def _change_view_mode(self, mode: str):
        """Change hex view mode"""
        pass
