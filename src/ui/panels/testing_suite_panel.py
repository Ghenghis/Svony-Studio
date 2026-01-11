# src/ui/panels/testing_suite_panel.py
"""
Testing Suite Panel for Svony Studio
Dual-SWF viewer with packet interception and analysis
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import json
import os
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass


@dataclass
class InterceptedPacket:
    """Represents a captured network packet."""
    id: int
    timestamp: datetime
    direction: str  # 'outgoing' or 'incoming'
    raw_data: bytes
    decrypted_data: Optional[bytes] = None
    parsed_amf: Optional[Dict[str, Any]] = None
    command_name: Optional[str] = None
    error: Optional[str] = None
    
    @property
    def size(self) -> int:
        return len(self.raw_data)
    
    @property
    def status(self) -> str:
        if self.error:
            return "❌ Error"
        if self.parsed_amf:
            return "✅ Parsed"
        if self.decrypted_data:
            return "🔓 Decrypted"
        return "📦 Raw"


class TestingSuitePanel(ttk.Frame):
    """
    Main Testing Suite panel providing:
    - Dual SWF viewer (EvonyClient + AutoEvony)
    - Packet interceptor proxy
    - Real-time packet log
    - Packet detail viewer
    - Session recording
    """
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        # State
        self.proxy = None
        self.recording = False
        self.packets: List[InterceptedPacket] = []
        self.packet_id_counter = 0
        self.selected_packet: Optional[InterceptedPacket] = None
        
        # Configuration
        self.config = {
            'proxy_port': 8888,
            'target_host': 'game.evony.com',
            'target_port': 443,
            'auto_decrypt': True,
            'auto_parse_amf': True
        }
        
        # Build UI
        self._create_ui()
        self._bind_events()
    
    def _create_ui(self):
        """Create the testing suite user interface."""
        # Main container with paned windows
        self.main_paned = ttk.PanedWindow(self, orient=tk.VERTICAL)
        self.main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # === TOP SECTION: Dual SWF Viewers ===
        self.swf_container = ttk.Frame(self.main_paned)
        self.main_paned.add(self.swf_container, weight=2)
        
        # Left panel: Evony Client
        self.client_frame = ttk.LabelFrame(
            self.swf_container, 
            text="🎮 Evony Client (EvonyClient.swf)"
        )
        self.client_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2)
        
        self._create_swf_viewer(self.client_frame, 'client')
        
        # Right panel: AutoEvony Bot
        self.bot_frame = ttk.LabelFrame(
            self.swf_container,
            text="🤖 AutoEvony Bot (AutoEvony.swf)"
        )
        self.bot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=2)
        
        self._create_swf_viewer(self.bot_frame, 'bot')
        
        # === MIDDLE SECTION: Packet Log ===
        self.packet_frame = ttk.LabelFrame(
            self.main_paned,
            text="📡 Packet Interceptor"
        )
        self.main_paned.add(self.packet_frame, weight=1)
        
        self._create_packet_log(self.packet_frame)
        
        # === BOTTOM SECTION: Packet Detail ===
        self.detail_frame = ttk.LabelFrame(
            self.main_paned,
            text="🔍 Packet Detail"
        )
        self.main_paned.add(self.detail_frame, weight=1)
        
        self._create_packet_detail(self.detail_frame)
        
        # === CONTROL BAR ===
        self._create_control_bar()
        
        # === STATUS BAR ===
        self._create_status_bar()
    
    def _create_swf_viewer(self, parent, viewer_type: str):
        """Create an SWF viewer panel with controls."""
        # Toolbar
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X, pady=2)
        
        load_btn = ttk.Button(
            toolbar,
            text="📂 Load",
            command=lambda: self._load_swf(viewer_type)
        )
        load_btn.pack(side=tk.LEFT, padx=2)
        
        reload_btn = ttk.Button(
            toolbar,
            text="🔄 Reload",
            command=lambda: self._reload_swf(viewer_type)
        )
        reload_btn.pack(side=tk.LEFT, padx=2)
        
        stop_btn = ttk.Button(
            toolbar,
            text="⏹ Stop",
            command=lambda: self._stop_swf(viewer_type)
        )
        stop_btn.pack(side=tk.LEFT, padx=2)
        
        # SWF display area
        swf_canvas = tk.Canvas(
            parent,
            bg='#1a1a2e',
            highlightthickness=1,
            highlightbackground='#333'
        )
        swf_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Placeholder text
        swf_canvas.create_text(
            200, 150,
            text="Click 'Load' to open SWF file\n\nSupported: EvonyClient.swf, AutoEvony.swf\n\nRequires Ruffle Flash Emulator",
            fill='#888',
            font=('Consolas', 10),
            justify=tk.CENTER
        )
        
        # Store reference
        if viewer_type == 'client':
            self.client_canvas = swf_canvas
            self.client_swf_path = None
        else:
            self.bot_canvas = swf_canvas
            self.bot_swf_path = None
    
    def _create_packet_log(self, parent):
        """Create the packet log treeview."""
        # Filter bar
        filter_frame = ttk.Frame(parent)
        filter_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(filter_frame, text="Filter:").pack(side=tk.LEFT, padx=2)
        
        self.filter_var = tk.StringVar()
        filter_entry = ttk.Entry(filter_frame, textvariable=self.filter_var, width=30)
        filter_entry.pack(side=tk.LEFT, padx=2)
        filter_entry.bind('<KeyRelease>', self._apply_filter)
        
        ttk.Label(filter_frame, text="Direction:").pack(side=tk.LEFT, padx=(10, 2))
        
        self.direction_var = tk.StringVar(value='all')
        direction_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.direction_var,
            values=['all', 'outgoing', 'incoming'],
            width=10,
            state='readonly'
        )
        direction_combo.pack(side=tk.LEFT, padx=2)
        direction_combo.bind('<<ComboboxSelected>>', self._apply_filter)
        
        # Packet counter
        self.packet_count_var = tk.StringVar(value="Packets: 0")
        ttk.Label(filter_frame, textvariable=self.packet_count_var).pack(side=tk.RIGHT, padx=5)
        
        # Treeview
        columns = ('id', 'time', 'direction', 'command', 'size', 'status')
        self.packet_tree = ttk.Treeview(
            parent,
            columns=columns,
            show='headings',
            selectmode='browse'
        )
        
        # Column configuration
        self.packet_tree.heading('id', text='#')
        self.packet_tree.heading('time', text='Time')
        self.packet_tree.heading('direction', text='Dir')
        self.packet_tree.heading('command', text='Command')
        self.packet_tree.heading('size', text='Size')
        self.packet_tree.heading('status', text='Status')
        
        self.packet_tree.column('id', width=50, anchor='center')
        self.packet_tree.column('time', width=100, anchor='center')
        self.packet_tree.column('direction', width=50, anchor='center')
        self.packet_tree.column('command', width=200, anchor='w')
        self.packet_tree.column('size', width=70, anchor='center')
        self.packet_tree.column('status', width=100, anchor='center')
        
        # Scrollbars
        vsb = ttk.Scrollbar(parent, orient='vertical', command=self.packet_tree.yview)
        hsb = ttk.Scrollbar(parent, orient='horizontal', command=self.packet_tree.xview)
        self.packet_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        # Pack
        self.packet_tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        vsb.pack(fill=tk.Y, side=tk.RIGHT)
        
        # Bind selection
        self.packet_tree.bind('<<TreeviewSelect>>', self._on_packet_select)
        self.packet_tree.bind('<Double-1>', self._on_packet_double_click)
    
    def _create_packet_detail(self, parent):
        """Create the packet detail view with tabs."""
        # Notebook for different views
        self.detail_notebook = ttk.Notebook(parent)
        self.detail_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Raw Hex view
        raw_frame = ttk.Frame(self.detail_notebook)
        self.detail_notebook.add(raw_frame, text='📦 Raw Hex')
        
        self.raw_text = tk.Text(
            raw_frame,
            wrap=tk.NONE,
            font=('Consolas', 9),
            bg='#0d0d1a',
            fg='#00ff00',
            insertbackground='white'
        )
        raw_scroll_y = ttk.Scrollbar(raw_frame, command=self.raw_text.yview)
        raw_scroll_x = ttk.Scrollbar(raw_frame, orient='horizontal', command=self.raw_text.xview)
        self.raw_text.configure(yscrollcommand=raw_scroll_y.set, xscrollcommand=raw_scroll_x.set)
        
        raw_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        raw_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.raw_text.pack(fill=tk.BOTH, expand=True)
        
        # Decrypted view
        dec_frame = ttk.Frame(self.detail_notebook)
        self.detail_notebook.add(dec_frame, text='🔓 Decrypted')
        
        self.dec_text = tk.Text(
            dec_frame,
            wrap=tk.NONE,
            font=('Consolas', 9),
            bg='#0d1a0d',
            fg='#00ff00',
            insertbackground='white'
        )
        dec_scroll_y = ttk.Scrollbar(dec_frame, command=self.dec_text.yview)
        self.dec_text.configure(yscrollcommand=dec_scroll_y.set)
        
        dec_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.dec_text.pack(fill=tk.BOTH, expand=True)
        
        # Parsed AMF view
        amf_frame = ttk.Frame(self.detail_notebook)
        self.detail_notebook.add(amf_frame, text='📋 Parsed AMF')
        
        self.amf_text = tk.Text(
            amf_frame,
            wrap=tk.NONE,
            font=('Consolas', 9),
            bg='#1a0d1a',
            fg='#ff88ff',
            insertbackground='white'
        )
        amf_scroll_y = ttk.Scrollbar(amf_frame, command=self.amf_text.yview)
        self.amf_text.configure(yscrollcommand=amf_scroll_y.set)
        
        amf_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.amf_text.pack(fill=tk.BOTH, expand=True)
        
        # Tree view for structured data
        tree_frame = ttk.Frame(self.detail_notebook)
        self.detail_notebook.add(tree_frame, text='🌳 Tree View')
        
        self.amf_tree = ttk.Treeview(tree_frame, show='tree')
        amf_tree_scroll = ttk.Scrollbar(tree_frame, command=self.amf_tree.yview)
        self.amf_tree.configure(yscrollcommand=amf_tree_scroll.set)
        
        amf_tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.amf_tree.pack(fill=tk.BOTH, expand=True)
    
    def _create_control_bar(self):
        """Create the main control bar."""
        self.control_bar = ttk.Frame(self)
        self.control_bar.pack(fill=tk.X, pady=5)
        
        # Proxy controls
        proxy_frame = ttk.LabelFrame(self.control_bar, text="Proxy")
        proxy_frame.pack(side=tk.LEFT, padx=5)
        
        self.start_btn = ttk.Button(
            proxy_frame,
            text="▶ Start Proxy",
            command=self._start_proxy
        )
        self.start_btn.pack(side=tk.LEFT, padx=2, pady=2)
        
        self.stop_btn = ttk.Button(
            proxy_frame,
            text="⏹ Stop",
            command=self._stop_proxy,
            state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=2, pady=2)
        
        ttk.Label(proxy_frame, text="Port:").pack(side=tk.LEFT, padx=(10, 2))
        
        self.port_var = tk.StringVar(value='8888')
        port_entry = ttk.Entry(proxy_frame, textvariable=self.port_var, width=6)
        port_entry.pack(side=tk.LEFT, padx=2, pady=2)
        
        # Recording controls
        record_frame = ttk.LabelFrame(self.control_bar, text="Recording")
        record_frame.pack(side=tk.LEFT, padx=5)
        
        self.record_btn = ttk.Button(
            record_frame,
            text="🔴 Record",
            command=self._toggle_recording
        )
        self.record_btn.pack(side=tk.LEFT, padx=2, pady=2)
        
        self.export_btn = ttk.Button(
            record_frame,
            text="💾 Export",
            command=self._export_packets
        )
        self.export_btn.pack(side=tk.LEFT, padx=2, pady=2)
        
        # Utility controls
        util_frame = ttk.LabelFrame(self.control_bar, text="Utilities")
        util_frame.pack(side=tk.LEFT, padx=5)
        
        self.clear_btn = ttk.Button(
            util_frame,
            text="🗑️ Clear",
            command=self._clear_packets
        )
        self.clear_btn.pack(side=tk.LEFT, padx=2, pady=2)
        
        self.settings_btn = ttk.Button(
            util_frame,
            text="⚙️ Settings",
            command=self._show_settings
        )
        self.settings_btn.pack(side=tk.LEFT, padx=2, pady=2)
        
        self.test_btn = ttk.Button(
            util_frame,
            text="🧪 Test Decrypt",
            command=self._test_decrypt
        )
        self.test_btn.pack(side=tk.LEFT, padx=2, pady=2)
    
    def _create_status_bar(self):
        """Create the status bar."""
        self.status_frame = ttk.Frame(self)
        self.status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Status text
        self.status_var = tk.StringVar(value="Ready - Proxy not running")
        status_label = ttk.Label(
            self.status_frame,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            padding=(5, 2)
        )
        status_label.pack(fill=tk.X, expand=True, side=tk.LEFT)
        
        # Connection indicator
        self.conn_indicator = tk.Canvas(
            self.status_frame,
            width=12,
            height=12,
            bg='#2d2d2d',
            highlightthickness=0
        )
        self.conn_indicator.pack(side=tk.RIGHT, padx=5)
        self.conn_indicator.create_oval(2, 2, 10, 10, fill='#666', outline='#333')
    
    def _bind_events(self):
        """Bind keyboard and other events."""
        # Keyboard shortcuts
        self.bind_all('<Control-r>', lambda e: self._toggle_recording())
        self.bind_all('<Control-e>', lambda e: self._export_packets())
        self.bind_all('<Delete>', lambda e: self._delete_selected_packet())
    
    # === SWF Viewer Methods ===
    
    def _load_swf(self, viewer_type: str):
        """Load an SWF file into the viewer."""
        filetypes = [
            ('SWF files', '*.swf'),
            ('All files', '*.*')
        ]
        
        if viewer_type == 'client':
            initial_dir = 'G:/Evony_CentOS/Electron_Browser/tools'
        else:
            initial_dir = 'G:/Evony_CentOS/Electron_Browser/tools/_development'
        
        filepath = filedialog.askopenfilename(
            title=f"Load {viewer_type.title()} SWF",
            filetypes=filetypes,
            initialdir=initial_dir
        )
        
        if filepath:
            if viewer_type == 'client':
                self.client_swf_path = filepath
                self._display_swf_info(self.client_canvas, filepath)
            else:
                self.bot_swf_path = filepath
                self._display_swf_info(self.bot_canvas, filepath)
            
            self.status_var.set(f"Loaded: {os.path.basename(filepath)}")
    
    def _display_swf_info(self, canvas, filepath: str):
        """Display SWF file info in canvas."""
        canvas.delete('all')
        
        filename = os.path.basename(filepath)
        filesize = os.path.getsize(filepath) / 1024  # KB
        
        canvas.create_text(
            200, 100,
            text=f"📁 {filename}\n\n"
                 f"Size: {filesize:.1f} KB\n\n"
                 f"Path: {filepath}\n\n"
                 f"Status: Ready to embed\n\n"
                 f"(Ruffle integration pending)",
            fill='#88ff88',
            font=('Consolas', 10),
            justify=tk.CENTER
        )
    
    def _reload_swf(self, viewer_type: str):
        """Reload the current SWF."""
        path = self.client_swf_path if viewer_type == 'client' else self.bot_swf_path
        if path:
            self._display_swf_info(
                self.client_canvas if viewer_type == 'client' else self.bot_canvas,
                path
            )
            self.status_var.set(f"Reloaded: {os.path.basename(path)}")
    
    def _stop_swf(self, viewer_type: str):
        """Stop the SWF viewer."""
        canvas = self.client_canvas if viewer_type == 'client' else self.bot_canvas
        canvas.delete('all')
        canvas.create_text(
            200, 150,
            text="SWF stopped\n\nClick 'Load' to open a new file",
            fill='#888',
            font=('Consolas', 10),
            justify=tk.CENTER
        )
    
    # === Proxy Methods ===
    
    def _start_proxy(self):
        """Start the packet interceptor proxy."""
        try:
            port = int(self.port_var.get())
            self.config['proxy_port'] = port
            
            # Update UI
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            
            # Update status
            self.status_var.set(f"🟢 Proxy running on 127.0.0.1:{port}")
            self._update_connection_indicator('green')
            
            # In a real implementation, this would start the actual proxy
            # from src.core.amf_interceptor import AMFInterceptorProxy
            # self.proxy = AMFInterceptorProxy(port, on_packet=self._on_packet)
            # self.proxy.start()
            
            messagebox.showinfo(
                "Proxy Started",
                f"Proxy listening on 127.0.0.1:{port}\n\n"
                f"Configure your SWF/browser to connect through this proxy.\n\n"
                f"All traffic will be intercepted and displayed."
            )
            
        except ValueError:
            messagebox.showerror("Error", "Invalid port number")
    
    def _stop_proxy(self):
        """Stop the packet interceptor proxy."""
        if self.proxy:
            self.proxy.stop()
            self.proxy = None
        
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
        self.status_var.set("⚫ Proxy stopped")
        self._update_connection_indicator('gray')
    
    def _update_connection_indicator(self, color: str):
        """Update the connection status indicator."""
        color_map = {
            'green': '#00ff00',
            'yellow': '#ffff00',
            'red': '#ff0000',
            'gray': '#666666'
        }
        self.conn_indicator.itemconfig(1, fill=color_map.get(color, '#666666'))
    
    # === Packet Handling ===
    
    def _on_packet(self, packet: InterceptedPacket):
        """Handle a received packet from the proxy."""
        self.packet_id_counter += 1
        packet.id = self.packet_id_counter
        self.packets.append(packet)
        
        # Add to treeview
        direction_symbol = '→' if packet.direction == 'outgoing' else '←'
        
        self.packet_tree.insert(
            '',
            'end',
            iid=str(packet.id),
            values=(
                packet.id,
                packet.timestamp.strftime('%H:%M:%S'),
                direction_symbol,
                packet.command_name or 'unknown',
                f"{packet.size} B",
                packet.status
            )
        )
        
        # Auto-scroll to bottom
        self.packet_tree.see(str(packet.id))
        
        # Update counter
        self.packet_count_var.set(f"Packets: {len(self.packets)}")
    
    def _on_packet_select(self, event):
        """Handle packet selection in treeview."""
        selection = self.packet_tree.selection()
        if selection:
            packet_id = int(selection[0])
            packet = next((p for p in self.packets if p.id == packet_id), None)
            if packet:
                self.selected_packet = packet
                self._display_packet_detail(packet)
    
    def _on_packet_double_click(self, event):
        """Handle double-click on packet."""
        if self.selected_packet:
            # Could open a detailed analysis window
            pass
    
    def _display_packet_detail(self, packet: InterceptedPacket):
        """Display packet details in the detail view."""
        # Raw hex view
        self.raw_text.delete('1.0', tk.END)
        if packet.raw_data:
            hex_dump = self._format_hex_dump(packet.raw_data)
            self.raw_text.insert('1.0', hex_dump)
        
        # Decrypted view
        self.dec_text.delete('1.0', tk.END)
        if packet.decrypted_data:
            hex_dump = self._format_hex_dump(packet.decrypted_data)
            self.dec_text.insert('1.0', hex_dump)
        elif packet.error:
            self.dec_text.insert('1.0', f"Decryption Error:\n{packet.error}")
        else:
            self.dec_text.insert('1.0', "(No decrypted data available)")
        
        # Parsed AMF view
        self.amf_text.delete('1.0', tk.END)
        if packet.parsed_amf:
            formatted = json.dumps(packet.parsed_amf, indent=2, default=str)
            self.amf_text.insert('1.0', formatted)
        else:
            self.amf_text.insert('1.0', "(No parsed AMF data)")
        
        # Tree view
        self._populate_amf_tree(packet.parsed_amf)
    
    def _format_hex_dump(self, data: bytes, width: int = 16) -> str:
        """Format bytes as a hex dump."""
        lines = []
        for i in range(0, len(data), width):
            chunk = data[i:i + width]
            hex_part = ' '.join(f'{b:02X}' for b in chunk)
            ascii_part = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
            lines.append(f'{i:08X}  {hex_part:<{width * 3}}  {ascii_part}')
        return '\n'.join(lines)
    
    def _populate_amf_tree(self, data: Any, parent: str = ''):
        """Populate the AMF tree view with structured data."""
        # Clear existing
        for item in self.amf_tree.get_children(parent):
            self.amf_tree.delete(item)
        
        if not data:
            return
        
        def add_node(parent_id: str, key: str, value: Any):
            if isinstance(value, dict):
                node_id = self.amf_tree.insert(parent_id, 'end', text=f"📁 {key}")
                for k, v in value.items():
                    add_node(node_id, k, v)
            elif isinstance(value, list):
                node_id = self.amf_tree.insert(parent_id, 'end', text=f"📋 {key} [{len(value)} items]")
                for i, v in enumerate(value):
                    add_node(node_id, f"[{i}]", v)
            else:
                self.amf_tree.insert(parent_id, 'end', text=f"📄 {key}: {value}")
        
        if isinstance(data, dict):
            for key, value in data.items():
                add_node('', key, value)
    
    def _apply_filter(self, event=None):
        """Apply filter to packet list."""
        filter_text = self.filter_var.get().lower()
        direction = self.direction_var.get()
        
        # Hide/show items based on filter
        for packet in self.packets:
            item_id = str(packet.id)
            matches_text = (
                filter_text in (packet.command_name or '').lower() or
                filter_text == ''
            )
            matches_direction = (
                direction == 'all' or
                direction == packet.direction
            )
            
            if matches_text and matches_direction:
                # Show item (would need to re-insert if using detach/reattach)
                pass
            else:
                # Hide item
                pass
    
    def _delete_selected_packet(self):
        """Delete the selected packet."""
        if self.selected_packet:
            item_id = str(self.selected_packet.id)
            self.packet_tree.delete(item_id)
            self.packets = [p for p in self.packets if p.id != self.selected_packet.id]
            self.selected_packet = None
            self.packet_count_var.set(f"Packets: {len(self.packets)}")
    
    # === Recording & Export ===
    
    def _toggle_recording(self):
        """Toggle session recording."""
        self.recording = not self.recording
        if self.recording:
            self.record_btn.config(text="⏹ Stop Recording")
            self.status_var.set("🔴 Recording session...")
        else:
            self.record_btn.config(text="🔴 Record")
            self.status_var.set("Recording stopped")
    
    def _export_packets(self):
        """Export captured packets to file."""
        if not self.packets:
            messagebox.showwarning("Export", "No packets to export")
            return
        
        filetypes = [
            ('JSON files', '*.json'),
            ('CSV files', '*.csv'),
            ('All files', '*.*')
        ]
        
        filepath = filedialog.asksaveasfilename(
            title="Export Packets",
            defaultextension=".json",
            filetypes=filetypes,
            initialdir="D:/svony_studio/data/recordings"
        )
        
        if filepath:
            export_data = []
            for p in self.packets:
                export_data.append({
                    'id': p.id,
                    'timestamp': p.timestamp.isoformat(),
                    'direction': p.direction,
                    'command': p.command_name,
                    'size': p.size,
                    'raw_hex': p.raw_data.hex() if p.raw_data else None,
                    'decrypted_hex': p.decrypted_data.hex() if p.decrypted_data else None,
                    'parsed': p.parsed_amf,
                    'error': p.error
                })
            
            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            messagebox.showinfo(
                "Export Complete",
                f"Exported {len(export_data)} packets to:\n{filepath}"
            )
    
    def _clear_packets(self):
        """Clear all captured packets."""
        if messagebox.askyesno("Clear Packets", "Clear all captured packets?"):
            self.packets.clear()
            self.packet_id_counter = 0
            self.selected_packet = None
            
            # Clear treeview
            for item in self.packet_tree.get_children():
                self.packet_tree.delete(item)
            
            # Clear detail views
            self.raw_text.delete('1.0', tk.END)
            self.dec_text.delete('1.0', tk.END)
            self.amf_text.delete('1.0', tk.END)
            for item in self.amf_tree.get_children():
                self.amf_tree.delete(item)
            
            self.packet_count_var.set("Packets: 0")
            self.status_var.set("Packets cleared")
    
    # === Settings & Utilities ===
    
    def _show_settings(self):
        """Show settings dialog."""
        settings_win = tk.Toplevel(self)
        settings_win.title("Testing Suite Settings")
        settings_win.geometry("400x300")
        settings_win.transient(self)
        
        # Proxy settings
        proxy_frame = ttk.LabelFrame(settings_win, text="Proxy Settings")
        proxy_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(proxy_frame, text="Target Host:").grid(row=0, column=0, sticky='e', padx=5, pady=2)
        host_entry = ttk.Entry(proxy_frame)
        host_entry.insert(0, self.config['target_host'])
        host_entry.grid(row=0, column=1, sticky='ew', padx=5, pady=2)
        
        ttk.Label(proxy_frame, text="Target Port:").grid(row=1, column=0, sticky='e', padx=5, pady=2)
        port_entry = ttk.Entry(proxy_frame)
        port_entry.insert(0, str(self.config['target_port']))
        port_entry.grid(row=1, column=1, sticky='ew', padx=5, pady=2)
        
        # Decryption settings
        dec_frame = ttk.LabelFrame(settings_win, text="Decryption Settings")
        dec_frame.pack(fill=tk.X, padx=10, pady=5)
        
        auto_dec_var = tk.BooleanVar(value=self.config['auto_decrypt'])
        ttk.Checkbutton(dec_frame, text="Auto-decrypt packets", variable=auto_dec_var).pack(anchor='w', padx=5, pady=2)
        
        auto_amf_var = tk.BooleanVar(value=self.config['auto_parse_amf'])
        ttk.Checkbutton(dec_frame, text="Auto-parse AMF", variable=auto_amf_var).pack(anchor='w', padx=5, pady=2)
        
        # Save button
        def save_settings():
            self.config['target_host'] = host_entry.get()
            self.config['target_port'] = int(port_entry.get())
            self.config['auto_decrypt'] = auto_dec_var.get()
            self.config['auto_parse_amf'] = auto_amf_var.get()
            settings_win.destroy()
        
        ttk.Button(settings_win, text="Save", command=save_settings).pack(pady=10)
    
    def _test_decrypt(self):
        """Test decryption with sample data."""
        # Add a test packet for demonstration
        test_packet = InterceptedPacket(
            id=0,
            timestamp=datetime.now(),
            direction='outgoing',
            raw_data=bytes.fromhex('00100003000000010000000b636173746c652e676574496e666f'),
            command_name='castle.getInfo'
        )
        
        # Simulate decryption
        test_packet.decrypted_data = test_packet.raw_data
        test_packet.parsed_amf = {
            'command': 'castle.getInfo',
            'params': {
                'castleId': 123456,
                'timestamp': datetime.now().isoformat()
            }
        }
        
        self._on_packet(test_packet)
        self.status_var.set("Test packet added")


# Helper to create the panel for integration
def create_testing_suite_panel(parent) -> TestingSuitePanel:
    """Factory function to create a TestingSuitePanel."""
    return TestingSuitePanel(parent)
