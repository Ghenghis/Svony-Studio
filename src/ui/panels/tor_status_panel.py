"""
Svony Studio - Tor Network Status Panel
Panel for monitoring Tor network connections and circuit status

PHASE 0 FIX: Wired to real TorManager for actual Tor control
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from typing import Dict, List, Optional, Callable
from datetime import datetime
import threading
import logging

# Import the REAL Tor manager
from src.core.tor_manager import TorManager, TorConfig, TorStatus

from src.theme.ui_colors import get_colors

logger = logging.getLogger(__name__)


class TorStatusPanel(ctk.CTkFrame):
    """Panel for Tor network status and circuit monitoring - WIRED TO REAL TOR"""
    
    def __init__(self, parent, on_new_identity: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.on_new_identity = on_new_identity
        
        # Initialize the REAL TorManager
        self.tor_manager = TorManager()
        self._connected = False
        self._start_time: Optional[datetime] = None
        
        self._create_ui()
        self._start_status_monitor()
    
    @property
    def connected(self) -> bool:
        """Check actual connection status from TorManager"""
        return self.tor_manager.is_ready

    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="🧅 TOR NETWORK STATUS",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_purple"]).pack(side="left", padx=10, pady=5)
        
        # Connection status indicator
        self.status_indicator = ctk.CTkLabel(header, text="● DISCONNECTED",
                                              text_color=self.COLORS["status_disconnected"])
        self.status_indicator.pack(side="right", padx=10)
        
        # Main content
        content = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Connection info section
        info_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_dark"])
        info_frame.pack(fill="x", padx=5, pady=5)
        
        self.info_labels = {}
        info_items = [
            ("status", "Status", "Disconnected"),
            ("ip", "Exit IP", "-"),
            ("country", "Exit Country", "-"),
            ("circuit", "Circuit ID", "-"),
            ("bandwidth", "Bandwidth", "0 KB/s"),
            ("uptime", "Uptime", "0:00:00"),
        ]
        
        for key, label, default in info_items:
            row = ctk.CTkFrame(info_frame, fg_color=self.COLORS["bg_dark"])
            row.pack(fill="x", padx=10, pady=2)
            ctk.CTkLabel(row, text=f"{label}:", width=100,
                        text_color=self.COLORS["text_secondary"]).pack(side="left")
            self.info_labels[key] = ctk.CTkLabel(row, text=default,
                                                  text_color=self.COLORS["accent_purple"])
            self.info_labels[key].pack(side="left", padx=5)
        
        # Circuit list
        circuit_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_dark"])
        circuit_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        ctk.CTkLabel(circuit_frame, text="Active Circuits",
                     text_color=self.COLORS["accent_purple"],
                     font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        self.circuit_list = tk.Listbox(circuit_frame, 
                                        bg=self.COLORS["bg_medium"],
                                        fg=self.COLORS["text_primary"],
                                        selectbackground=self.COLORS["accent_purple"],
                                        font=("Consolas", 9),
                                        height=6)
        self.circuit_list.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Control buttons
        btn_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        btn_frame.pack(fill="x", padx=5, pady=5)
        
        self.connect_btn = ctk.CTkButton(btn_frame, text="Connect", width=80,
                                          fg_color=self.COLORS["accent_green"],
                                          text_color="black",
                                          command=self._toggle_connection)
        self.connect_btn.pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(btn_frame, text="New Identity", width=100,
                      fg_color=self.COLORS["accent_purple"],
                      command=self._new_identity).pack(side="left", padx=5)
        
        ctk.CTkButton(btn_frame, text="Test Circuit", width=90,
                      fg_color=self.COLORS["bg_light"],
                      command=self._test_circuit).pack(side="left", padx=5)
        
        # Tor control port settings
        settings_frame = ctk.CTkFrame(btn_frame, fg_color="transparent")
        settings_frame.pack(side="right", padx=5)
        
        ctk.CTkLabel(settings_frame, text="Control Port:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left")
        self.port_entry = ctk.CTkEntry(settings_frame, width=60,
                                        fg_color=self.COLORS["bg_light"])
        self.port_entry.insert(0, str(self.tor_manager.config.control_port))
        self.port_entry.pack(side="left", padx=5)

    
    def _start_status_monitor(self):
        """Start background status monitoring"""
        self._update_status()
    
    def _update_status(self):
        """Update Tor status from real TorManager"""
        if self.tor_manager.is_ready:
            # Get real health data
            health = self.tor_manager.get_health()
            
            # Update uptime
            if self._start_time:
                delta = datetime.now() - self._start_time
                hours, remainder = divmod(int(delta.total_seconds()), 3600)
                minutes, seconds = divmod(remainder, 60)
                self.info_labels["uptime"].configure(text=f"{hours}:{minutes:02d}:{seconds:02d}")
            
            # Update exit IP
            current_ip = self.tor_manager.current_ip
            if current_ip:
                self.info_labels["ip"].configure(text=current_ip)
            
            # Update circuits
            circuits = self.tor_manager.get_circuits()
            if circuits:
                self.circuit_list.delete(0, tk.END)
                for circ in circuits[:6]:  # Show max 6 circuits
                    path_str = " → ".join(circ.path[:3]) if circ.path else "Building..."
                    self.circuit_list.insert(tk.END, f"[{circ.id}] {path_str}")
        
        # Schedule next update (every 5 seconds)
        self.after(5000, self._update_status)
    
    def _toggle_connection(self):
        """Toggle Tor connection using REAL TorManager"""
        if self.tor_manager.is_ready:
            self._disconnect()
        else:
            self._connect()
    
    def _connect(self):
        """Connect to Tor network using REAL TorManager"""
        self.status_indicator.configure(text="● CONNECTING...",
                                         text_color=self.COLORS["status_connecting"])
        self.connect_btn.configure(text="Connecting...", state="disabled")
        self.info_labels["status"].configure(text="Starting Tor...")
        
        def do_connect():
            try:
                # Update control port from UI
                port = int(self.port_entry.get())
                self.tor_manager.config.control_port = port
                
                # Start the REAL Tor process
                success = self.tor_manager.start(wait_for_ready=True, timeout=60)
                
                # Update UI from main thread
                self.after(0, lambda: self._on_connected(success))
                
            except Exception as e:
                logger.error(f"Tor connection failed: {e}")
                self.after(0, lambda: self._on_connected(False, str(e)))
        
        threading.Thread(target=do_connect, daemon=True).start()
    
    def _on_connected(self, success: bool, error: str = ""):
        """Handle connection result"""
        if success:
            self._connected = True
            self._start_time = datetime.now()
            
            self.status_indicator.configure(text="● CONNECTED",
                                             text_color=self.COLORS["status_connected"])
            self.connect_btn.configure(text="Disconnect", state="normal",
                                        fg_color=self.COLORS["status_disconnected"])
            
            # Get real identity info
            identity = self.tor_manager.get_identity()
            self.info_labels["status"].configure(text="Connected via Tor")
            self.info_labels["ip"].configure(text=identity.exit_ip if identity else "Fetching...")
            
            # Get country (would need GeoIP lookup)
            self.info_labels["country"].configure(text="Unknown")
            
            # Start health monitoring
            self.tor_manager.start_monitoring()
            
            logger.info(f"Tor connected. Exit IP: {self.tor_manager.current_ip}")
        else:
            self._connected = False
            self.status_indicator.configure(text="● FAILED",
                                             text_color=self.COLORS["status_disconnected"])
            self.connect_btn.configure(text="Connect", state="normal",
                                        fg_color=self.COLORS["accent_green"])
            self.info_labels["status"].configure(text=f"Error: {error or 'Connection failed'}")
            logger.error(f"Tor connection failed: {error}")

    
    def _disconnect(self):
        """Disconnect from Tor using REAL TorManager"""
        self.info_labels["status"].configure(text="Disconnecting...")
        
        def do_disconnect():
            self.tor_manager.stop()
            self.after(0, self._on_disconnected)
        
        threading.Thread(target=do_disconnect, daemon=True).start()
    
    def _on_disconnected(self):
        """Handle disconnect completion"""
        self._connected = False
        self._start_time = None
        
        self.status_indicator.configure(text="● DISCONNECTED",
                                         text_color=self.COLORS["status_disconnected"])
        self.connect_btn.configure(text="Connect", fg_color=self.COLORS["accent_green"])
        
        self.info_labels["status"].configure(text="Disconnected")
        self.info_labels["ip"].configure(text="-")
        self.info_labels["country"].configure(text="-")
        self.info_labels["circuit"].configure(text="-")
        self.info_labels["bandwidth"].configure(text="0 KB/s")
        self.info_labels["uptime"].configure(text="0:00:00")
        self.circuit_list.delete(0, tk.END)
        
        logger.info("Tor disconnected")
    
    def _new_identity(self):
        """
        Request new Tor identity - SENDS REAL NEWNYM TO TOR CONTROL PORT
        This is the critical fix for tor_new_identity_control
        """
        if not self.tor_manager.is_ready:
            messagebox.showwarning("Not Connected", 
                "Please connect to Tor first before requesting a new identity.")
            return
        
        self.info_labels["status"].configure(text="Requesting new identity...")
        logger.info("Requesting new Tor identity...")
        
        def do_rotate():
            # This calls the REAL rotate_circuit() which sends NEWNYM signal
            success = self.tor_manager.rotate_circuit()
            self.after(0, lambda: self._on_new_identity(success))
        
        threading.Thread(target=do_rotate, daemon=True).start()
    
    def _on_new_identity(self, success: bool):
        """Handle new identity result"""
        if success:
            identity = self.tor_manager.get_identity()
            self.info_labels["ip"].configure(text=identity.exit_ip if identity else "Unknown")
            self.info_labels["status"].configure(text="New identity active")
            
            # Refresh circuit list
            circuits = self.tor_manager.get_circuits()
            self.circuit_list.delete(0, tk.END)
            for circ in circuits[:6]:
                path_str = " → ".join(circ.path[:3]) if circ.path else "Building..."
                self.circuit_list.insert(tk.END, f"[{circ.id}] {path_str}")
            
            logger.info(f"New identity obtained. Exit IP: {identity.exit_ip if identity else 'unknown'}")
            
            # Notify callback
            if self.on_new_identity:
                self.on_new_identity()
        else:
            self.info_labels["status"].configure(text="Identity change failed")
            messagebox.showerror("Error", "Failed to get new identity. Check Tor logs.")
            logger.error("Failed to rotate Tor circuit")
    
    def _test_circuit(self):
        """Test current circuit with real request"""
        if not self.tor_manager.is_ready:
            messagebox.showwarning("Not Connected", "Please connect to Tor first.")
            return
        
        self.info_labels["status"].configure(text="Testing circuit...")
        
        def do_test():
            import time
            start = time.time()
            
            # Try to get exit IP (this uses the Tor circuit)
            ip = self.tor_manager._get_exit_ip()
            
            elapsed = int((time.time() - start) * 1000)  # ms
            
            if ip:
                self.after(0, lambda: self.info_labels["status"].configure(
                    text=f"Circuit OK - Latency: {elapsed}ms"))
            else:
                self.after(0, lambda: self.info_labels["status"].configure(
                    text="Circuit test failed"))
        
        threading.Thread(target=do_test, daemon=True).start()
    
    def is_connected(self) -> bool:
        """Check if connected to Tor"""
        return self.tor_manager.is_ready
    
    def get_exit_ip(self) -> Optional[str]:
        """Get current exit IP"""
        return self.tor_manager.current_ip
    
    def destroy(self):
        """Clean up on destroy"""
        if self.tor_manager.is_ready:
            self.tor_manager.stop()
        super().destroy()
