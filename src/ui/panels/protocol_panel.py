"""
Svony Studio - Protocol Analyzer Panel
Panel for analyzing and monitoring Evony game protocol traffic

PHASE 0 FIX: Removed _simulate_packets(), wired to real ProtocolAnalyzer
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Dict, List, Optional, Callable
from datetime import datetime
import json
import threading
import logging

# Import the real protocol analyzer
from src.core.protocol_analyzer import ProtocolAnalyzer, ProtocolMessage, MessageDirection

logger = logging.getLogger(__name__)


from src.theme.ui_colors import get_colors


class ProtocolAnalyzerPanel(ctk.CTkFrame):
    """Panel for protocol analysis and traffic monitoring"""
    
    # Default connection settings for Evony
    DEFAULT_HOST = "game.evony.com"
    DEFAULT_PORT = 443
    DEFAULT_LISTEN_PORT = 8443
    
    def __init__(self, parent, protocol_handler=None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.protocol_handler = protocol_handler
        self.packets: List[Dict] = []
        self.filtered_packets: List[Dict] = []
        self.capturing = False
        
        # Initialize the REAL protocol analyzer
        self.analyzer = ProtocolAnalyzer()
        
        # Polling for new packets
        self._poll_job = None
        self._last_packet_count = 0
        
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="📡 PROTOCOL ANALYZER",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_blue"]).pack(side="left", padx=10, pady=5)
        
        # Capture status
        self.capture_status = ctk.CTkLabel(header, text="● STOPPED",
                                            text_color=self.COLORS["cmd_error"])
        self.capture_status.pack(side="right", padx=10)

        # Connection settings frame
        conn_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        conn_frame.pack(fill="x", padx=5, pady=2)
        
        ctk.CTkLabel(conn_frame, text="Target:").pack(side="left", padx=5)
        self.host_entry = ctk.CTkEntry(conn_frame, width=150, 
                                        placeholder_text=self.DEFAULT_HOST)
        self.host_entry.pack(side="left", padx=2)
        self.host_entry.insert(0, self.DEFAULT_HOST)
        
        ctk.CTkLabel(conn_frame, text="Port:").pack(side="left", padx=5)
        self.port_entry = ctk.CTkEntry(conn_frame, width=60)
        self.port_entry.pack(side="left", padx=2)
        self.port_entry.insert(0, str(self.DEFAULT_PORT))
        
        ctk.CTkLabel(conn_frame, text="Listen:").pack(side="left", padx=5)
        self.listen_entry = ctk.CTkEntry(conn_frame, width=60)
        self.listen_entry.pack(side="left", padx=2)
        self.listen_entry.insert(0, str(self.DEFAULT_LISTEN_PORT))
        
        # SSL checkbox
        self.use_ssl_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(conn_frame, text="SSL", variable=self.use_ssl_var,
                        width=50).pack(side="left", padx=10)
        
        # Control bar
        control_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        control_frame.pack(fill="x", padx=5, pady=2)
        
        self.start_btn = ctk.CTkButton(control_frame, text="▶ Start Capture", width=110,
                                        fg_color=self.COLORS["accent_green"],
                                        text_color="black",
                                        command=self._toggle_capture)
        self.start_btn.pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(control_frame, text="🗑 Clear", width=70,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._clear_packets).pack(side="left", padx=2, pady=5)
        
        ctk.CTkButton(control_frame, text="💾 Export", width=70,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._export_session).pack(side="left", padx=2, pady=5)
        
        ctk.CTkButton(control_frame, text="📂 Load", width=70,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._load_session).pack(side="left", padx=2, pady=5)
        
        # Stats label
        self.stats_label = ctk.CTkLabel(control_frame, text="Packets: 0 | Bytes: 0",
                                         text_color=self.COLORS["text_secondary"])
        self.stats_label.pack(side="right", padx=10)
        
        # Filter frame
        filter_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        filter_frame.pack(fill="x", padx=5, pady=2)
        
        ctk.CTkLabel(filter_frame, text="Filter:").pack(side="left", padx=5)
        
        self.filter_var = ctk.StringVar()
        self.filter_var.trace_add("write", lambda *args: self._apply_filter())
        filter_entry = ctk.CTkEntry(filter_frame, textvariable=self.filter_var,
                                     width=200, placeholder_text="Filter by command...")
        filter_entry.pack(side="left", padx=5, pady=5)
        
        # Type filter
        self.type_filter = ctk.CTkComboBox(filter_frame, width=100,
                                           values=["All", "Request", "Response", "Event"],
                                           command=lambda _: self._apply_filter())
        self.type_filter.pack(side="left", padx=5)
        self.type_filter.set("All")
        
        # Quick filter buttons
        ref_frame = ctk.CTkFrame(filter_frame, fg_color="transparent")
        ref_frame.pack(side="left", padx=10)
        
        quick_filters = [
            ("Login", "login"),
            ("March", "march"),
            ("Build", "build"),
            ("Research", "research"),
            ("Chat", "chat"),
            ("Alliance", "alliance"),
        ]
        
        for name, filter_val in quick_filters:
            ctk.CTkButton(ref_frame, text=name, width=70,
                          fg_color=self.COLORS["bg_light"],
                          command=lambda f=filter_val: self._quick_filter(f)
                          ).pack(side="left", padx=2, pady=10)

        # Packet list
        list_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        list_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Treeview for packets
        columns = ("time", "dir", "type", "command", "size")
        self.packet_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=12)
        
        self.packet_tree.heading("time", text="Time")
        self.packet_tree.heading("dir", text="Dir")
        self.packet_tree.heading("type", text="Type")
        self.packet_tree.heading("command", text="Command")
        self.packet_tree.heading("size", text="Size")
        
        self.packet_tree.column("time", width=80, anchor="center")
        self.packet_tree.column("dir", width=40, anchor="center")
        self.packet_tree.column("type", width=80, anchor="center")
        self.packet_tree.column("command", width=200, anchor="w")
        self.packet_tree.column("size", width=60, anchor="e")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.packet_tree.yview)
        self.packet_tree.configure(yscrollcommand=scrollbar.set)
        
        self.packet_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind selection
        self.packet_tree.bind("<<TreeviewSelect>>", self._on_packet_select)
        
        # Detail view
        detail_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=150)
        detail_frame.pack(fill="x", padx=5, pady=5)
        detail_frame.pack_propagate(False)
        
        ctk.CTkLabel(detail_frame, text="Packet Detail",
                     text_color=self.COLORS["accent_orange"]).pack(anchor="w", padx=5, pady=2)
        
        self.detail_text = ctk.CTkTextbox(detail_frame, height=120,
                                          fg_color=self.COLORS["bg_medium"],
                                          text_color=self.COLORS["text_primary"])
        self.detail_text.pack(fill="both", expand=True, padx=5, pady=2)
    
    # ========== REAL CAPTURE METHODS (NO SIMULATION) ==========
    
    def _toggle_capture(self):
        """Toggle packet capture - WIRED TO REAL ANALYZER"""
        if self.capturing:
            self._stop_capture()
        else:
            self._start_capture()
    
    def _start_capture(self):
        """Start capturing packets using REAL ProtocolAnalyzer proxy"""
        try:
            # Get connection settings
            target_host = self.host_entry.get() or self.DEFAULT_HOST
            target_port = int(self.port_entry.get() or self.DEFAULT_PORT)
            listen_port = int(self.listen_entry.get() or self.DEFAULT_LISTEN_PORT)
            use_ssl = self.use_ssl_var.get()
            
            # Start the real proxy capture
            success = self.analyzer.start_proxy(
                listen_port=listen_port,
                target_host=target_host,
                target_port=target_port,
                use_ssl=use_ssl
            )
            
            if success:
                self.capturing = True
                self.capture_status.configure(text="● CAPTURING", 
                                              text_color=self.COLORS["cmd_request"])
                self.start_btn.configure(text="⏹ Stop Capture", 
                                         fg_color=self.COLORS["cmd_error"])
                
                # Start polling for new packets
                self._start_packet_polling()
                
                logger.info(f"Capture started: localhost:{listen_port} -> {target_host}:{target_port}")
            else:
                messagebox.showerror("Capture Error", 
                                     "Failed to start capture. Check if port is available.")
                
        except ValueError as e:
            messagebox.showerror("Invalid Settings", f"Invalid port number: {e}")
        except Exception as e:
            messagebox.showerror("Capture Error", f"Failed to start capture: {e}")
            logger.error(f"Capture start failed: {e}")
    
    def _stop_capture(self):
        """Stop capturing packets"""
        self.analyzer.stop_proxy()
        self.capturing = False
        self.capture_status.configure(text="● STOPPED", 
                                       text_color=self.COLORS["cmd_error"])
        self.start_btn.configure(text="▶ Start Capture", 
                                 fg_color=self.COLORS["accent_green"])
        
        # Stop polling
        self._stop_packet_polling()
        logger.info("Capture stopped")

    
    def _start_packet_polling(self):
        """Start polling for new packets from analyzer"""
        self._poll_packets()
    
    def _stop_packet_polling(self):
        """Stop the packet polling"""
        if self._poll_job:
            self.after_cancel(self._poll_job)
            self._poll_job = None
    
    def _poll_packets(self):
        """Poll analyzer for new captured packets"""
        if not self.capturing:
            return
        
        # Check for new packets
        current_count = len(self.analyzer.captured_messages)
        
        if current_count > self._last_packet_count:
            # Process new packets
            new_packets = self.analyzer.captured_messages[self._last_packet_count:]
            for msg in new_packets:
                self._add_protocol_message(msg)
            self._last_packet_count = current_count
            
            # Update stats
            session = self.analyzer._active_session
            if session:
                self.stats_label.configure(
                    text=f"Packets: {len(session.messages)} | Bytes: {session.total_bytes}"
                )
        
        # Schedule next poll (100ms interval for responsive updates)
        self._poll_job = self.after(100, self._poll_packets)
    
    def _add_protocol_message(self, msg: ProtocolMessage):
        """Convert ProtocolMessage to display format and add to list"""
        packet = {
            "time": msg.timestamp.strftime("%H:%M:%S"),
            "direction": "→" if msg.direction == MessageDirection.CLIENT_TO_SERVER else "←",
            "type": msg.message_type.value.capitalize(),
            "command": self._extract_command_name(msg),
            "size": msg.size,
            "raw_data": msg.raw_data,
            "decoded_data": msg.decoded_data,
            "command_id": msg.command_id,
        }
        self.packets.append(packet)
        self._apply_filter()
    
    def _extract_command_name(self, msg: ProtocolMessage) -> str:
        """Extract human-readable command name from message"""
        if msg.command_id is not None:
            known = self.analyzer.KNOWN_COMMANDS.get(msg.command_id)
            if known:
                return known.name
            return f"CMD_0x{msg.command_id:02X}"
        
        if msg.decoded_data and isinstance(msg.decoded_data, dict):
            for key in ["cmd", "command", "action", "type"]:
                if key in msg.decoded_data:
                    return str(msg.decoded_data[key])
        
        return msg.message_type.value
    
    def add_packet(self, packet: Dict):
        """Add a packet to the list (legacy compatibility)"""
        self.packets.append(packet)
        self._apply_filter()
    
    def _apply_filter(self):
        """Apply current filters to packet list"""
        search = self.filter_var.get().lower()
        type_filter = self.type_filter.get()
        
        self.filtered_packets = []
        for pkt in self.packets:
            if search and search not in pkt.get("command", "").lower():
                continue
            if type_filter != "All":
                pkt_type = pkt.get("type", "").lower()
                if type_filter.lower() not in pkt_type:
                    continue
            self.filtered_packets.append(pkt)
        
        self._refresh_table()
    
    def _quick_filter(self, filter_text: str):
        """Apply a quick filter"""
        self.filter_var.set(filter_text)
    
    def _refresh_table(self):
        """Refresh the packet table"""
        self.packet_tree.delete(*self.packet_tree.get_children())
        
        for pkt in self.filtered_packets:
            values = (
                pkt.get("time", "-"),
                pkt.get("direction", "-"),
                pkt.get("type", "-"),
                pkt.get("command", "-"),
                f"{pkt.get('size', 0)} B",
            )
            self.packet_tree.insert("", "end", values=values)

    
    def _on_packet_select(self, event):
        """Handle packet selection - show details"""
        selection = self.packet_tree.selection()
        if not selection:
            return
        
        # Get selected index
        item = selection[0]
        idx = self.packet_tree.index(item)
        
        if idx < len(self.filtered_packets):
            pkt = self.filtered_packets[idx]
            self._show_packet_detail(pkt)
    
    def _show_packet_detail(self, packet: Dict):
        """Display packet details in the detail view"""
        self.detail_text.delete("1.0", "end")
        
        lines = [
            f"Time: {packet.get('time', '-')}",
            f"Direction: {packet.get('direction', '-')}",
            f"Type: {packet.get('type', '-')}",
            f"Command: {packet.get('command', '-')}",
            f"Size: {packet.get('size', 0)} bytes",
            "",
        ]
        
        # Show decoded data if available
        decoded = packet.get("decoded_data")
        if decoded:
            lines.append("Decoded Data:")
            lines.append("-" * 40)
            try:
                if isinstance(decoded, (dict, list)):
                    lines.append(json.dumps(decoded, indent=2, default=str))
                else:
                    lines.append(str(decoded))
            except Exception:
                lines.append(str(decoded))
        
        # Show raw hex for first 256 bytes
        raw = packet.get("raw_data")
        if raw:
            lines.append("")
            lines.append("Raw Data (first 256 bytes):")
            lines.append("-" * 40)
            hex_str = raw[:256].hex()
            # Format as 16 bytes per line
            for i in range(0, len(hex_str), 32):
                lines.append(hex_str[i:i+32])
        
        self.detail_text.insert("1.0", "\n".join(lines))
    
    def _clear_packets(self):
        """Clear all captured packets"""
        self.packets.clear()
        self.filtered_packets.clear()
        self.analyzer.captured_messages.clear()
        self._last_packet_count = 0
        self._refresh_table()
        self.detail_text.delete("1.0", "end")
        self.stats_label.configure(text="Packets: 0 | Bytes: 0")
    
    def _export_session(self):
        """Export current session to file"""
        if not self.analyzer._active_session:
            messagebox.showwarning("No Session", "No active capture session to export.")
            return
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Export Capture Session"
        )
        
        if filepath:
            success = self.analyzer.save_session(
                self.analyzer._active_session.id, filepath
            )
            if success:
                messagebox.showinfo("Export Complete", f"Session exported to:\n{filepath}")
            else:
                messagebox.showerror("Export Failed", "Failed to export session.")
    
    def _load_session(self):
        """Load a previously saved session"""
        filepath = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Load Capture Session"
        )
        
        if filepath:
            session = self.analyzer.load_session(filepath)
            if session:
                # Clear current and load session packets
                self._clear_packets()
                for msg in session.messages:
                    self._add_protocol_message(msg)
                
                self.stats_label.configure(
                    text=f"Packets: {len(session.messages)} | Bytes: {session.total_bytes}"
                )
                messagebox.showinfo("Load Complete", 
                                     f"Loaded session {session.id} with {len(session.messages)} packets")
            else:
                messagebox.showerror("Load Failed", "Failed to load session file.")
    
    def destroy(self):
        """Cleanup on destroy"""
        self._stop_packet_polling()
        if self.capturing:
            self.analyzer.stop_proxy()
        super().destroy()
