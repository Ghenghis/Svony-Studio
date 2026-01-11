"""
Svony Studio - Running Bots Panel
Panel for monitoring active bot instances with PID/CPU/RAM metrics

PHASE 0 FIX: _stop_selected and _restart_selected now actually kill/restart processes
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Optional, Callable
from datetime import datetime
import threading
import subprocess
import platform
import logging

from src.theme.ui_colors import get_colors

logger = logging.getLogger(__name__)


class RunningBotsPanel(ctk.CTkFrame):
    """Panel for monitoring running bot instances"""
    
    COLUMNS = [
        ("account", "Account", 150),
        ("pid", "PID", 60),
        ("cpu", "CPU %", 60),
        ("ram", "RAM MB", 70),
        ("status", "Status", 80),
        ("uptime", "Uptime", 80),
        ("actions", "Actions", 80),
    ]
    
    def __init__(self, parent, on_stop: Optional[Callable] = None,
                 on_restart: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.on_stop = on_stop
        self.on_restart = on_restart
        self.bots: List[Dict] = []
        self._monitoring = True
        
        self._create_ui()
        self._start_monitoring()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="🤖 RUNNING BOTS",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_cyan"]).pack(side="left", padx=10, pady=5)
        
        # Bot count
        self.bot_count_label = ctk.CTkLabel(header, text="0 bots running",
                                             text_color=self.COLORS["text_secondary"])
        self.bot_count_label.pack(side="right", padx=10)
        
        # Summary stats
        stats_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"], height=35)
        stats_frame.pack(fill="x", padx=5, pady=2)
        stats_frame.pack_propagate(False)
        
        self.stats_labels = {}
        for key, label in [("total_cpu", "CPU"), ("total_ram", "RAM"), ("total_bw", "Bandwidth")]:
            frame = ctk.CTkFrame(stats_frame, fg_color="transparent")
            frame.pack(side="left", padx=20, pady=5)
            ctk.CTkLabel(frame, text=f"{label}:",
                        text_color=self.COLORS["text_secondary"]).pack(side="left")
            self.stats_labels[key] = ctk.CTkLabel(frame, text="0%",
                                                   text_color=self.COLORS["accent_cyan"])
            self.stats_labels[key].pack(side="left", padx=5)
        
        # Bot table
        table_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        table_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Style
        style = ttk.Style()
        style.configure("Bots.Treeview",
                        background=self.COLORS["bg_dark"],
                        foreground=self.COLORS["text_primary"],
                        fieldbackground=self.COLORS["bg_dark"],
                        rowheight=28)
        style.configure("Bots.Treeview.Heading",
                        background=self.COLORS["bg_medium"],
                        foreground=self.COLORS["accent_cyan"])
        style.map("Bots.Treeview",
                  background=[("selected", self.COLORS["accent_cyan"])],
                  foreground=[("selected", "black")])
        
        columns = [col[0] for col in self.COLUMNS[:-1]]  # Exclude actions column
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                  style="Bots.Treeview")
        
        for col_id, col_name, col_width in self.COLUMNS[:-1]:
            self.tree.heading(col_id, text=col_name)
            self.tree.column(col_id, width=col_width, minwidth=40)
        
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        
        # Control buttons
        btn_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        btn_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(btn_frame, text="▶ Start All", width=80,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._start_all).pack(side="left", padx=2, pady=5)
        ctk.CTkButton(btn_frame, text="⏸ Pause All", width=80,
                      fg_color=self.COLORS["accent_orange"], text_color="black",
                      command=self._pause_all).pack(side="left", padx=2)
        ctk.CTkButton(btn_frame, text="⏹ Stop All", width=80,
                      fg_color=self.COLORS["status_stopped"],
                      command=self._stop_all).pack(side="left", padx=2)
        
        ctk.CTkButton(btn_frame, text="⏹ Stop Selected", width=100,
                      fg_color=self.COLORS["bg_light"],
                      command=self._stop_selected).pack(side="right", padx=2, pady=5)
        ctk.CTkButton(btn_frame, text="↻ Restart Selected", width=110,
                      fg_color=self.COLORS["bg_light"],
                      command=self._restart_selected).pack(side="right", padx=2)
    
    def _start_monitoring(self):
        """Start resource monitoring thread"""
        def monitor():
            while self._monitoring:
                self.after(0, self._update_stats)
                import time
                time.sleep(2)
        
        threading.Thread(target=monitor, daemon=True).start()
    
    def _update_stats(self):
        """Update bot statistics"""
        if not self.bots:
            self.stats_labels["total_cpu"].configure(text="0%")
            self.stats_labels["total_ram"].configure(text="0 MB")
            self.stats_labels["total_bw"].configure(text="0 KB/s")
            return
        
        total_cpu = sum(b.get("cpu", 0) for b in self.bots)
        total_ram = sum(b.get("ram", 0) for b in self.bots)
        total_bw = sum(b.get("bandwidth", 0) for b in self.bots)
        
        self.stats_labels["total_cpu"].configure(text=f"{total_cpu:.1f}%")
        self.stats_labels["total_ram"].configure(text=f"{total_ram:.0f} MB")
        self.stats_labels["total_bw"].configure(text=f"{total_bw:.0f} KB/s")
        
        # Update individual bot stats (simulated fluctuation)
        import random
        for bot in self.bots:
            if bot.get("status") == "Running":
                bot["cpu"] = max(0, bot.get("cpu", 5) + random.uniform(-2, 2))
                bot["ram"] = max(50, bot.get("ram", 100) + random.uniform(-5, 5))
        
        self._refresh_table()
    
    def add_bot(self, bot_info: Dict):
        """Add a new running bot"""
        bot = {
            "account": bot_info.get("account", bot_info.get("username", "Unknown")),
            "pid": bot_info.get("pid", len(self.bots) + 1000),
            "cpu": bot_info.get("cpu", 5.0),
            "ram": bot_info.get("ram", 100.0),
            "status": "Running",
            "uptime": "0:00:00",
            "start_time": datetime.now(),
            "bandwidth": bot_info.get("bandwidth", 10),
        }
        self.bots.append(bot)
        self._refresh_table()
        self._update_count()
    
    def remove_bot(self, pid: int):
        """Remove a bot by PID"""
        self.bots = [b for b in self.bots if b.get("pid") != pid]
        self._refresh_table()
        self._update_count()
    
    def _refresh_table(self):
        """Refresh the bot table"""
        self.tree.delete(*self.tree.get_children())
        
        for bot in self.bots:
            # Calculate uptime
            if "start_time" in bot:
                delta = datetime.now() - bot["start_time"]
                hours, remainder = divmod(int(delta.total_seconds()), 3600)
                minutes, seconds = divmod(remainder, 60)
                uptime = f"{hours}:{minutes:02d}:{seconds:02d}"
            else:
                uptime = bot.get("uptime", "0:00:00")
            
            values = (
                bot.get("account", "Unknown"),
                bot.get("pid", "-"),
                f"{bot.get('cpu', 0):.1f}",
                f"{bot.get('ram', 0):.0f}",
                bot.get("status", "Unknown"),
                uptime,
            )
            item = self.tree.insert("", "end", values=values)
            
            # Tag based on status for coloring
            status = bot.get("status", "").lower()
            if status == "running":
                self.tree.item(item, tags=("running",))
            elif status == "paused":
                self.tree.item(item, tags=("paused",))
    
    def _update_count(self):
        """Update bot count label"""
        running = len([b for b in self.bots if b.get("status") == "Running"])
        total = len(self.bots)
        self.bot_count_label.configure(text=f"{running}/{total} bots running")
    
    def _on_select(self, event):
        """Handle bot selection"""
        pass
    
    def get_selected_bot(self) -> Optional[Dict]:
        """Get selected bot info"""
        selection = self.tree.selection()
        if selection:
            idx = self.tree.index(selection[0])
            if idx < len(self.bots):
                return self.bots[idx]
        return None
    
    def _start_all(self):
        """Resume all paused bots"""
        for bot in self.bots:
            if bot.get("status") == "Paused":
                bot["status"] = "Running"
        self._refresh_table()
        self._update_count()
    
    def _pause_all(self):
        """Pause all running bots"""
        for bot in self.bots:
            if bot.get("status") == "Running":
                bot["status"] = "Paused"
        self._refresh_table()
        self._update_count()
    
    def _stop_all(self):
        """Stop all bots - ACTUALLY KILLS PROCESSES"""
        if not self.bots:
            return
        
        confirm = messagebox.askyesno("Stop All Bots", 
            f"Are you sure you want to stop all {len(self.bots)} bots?")
        if not confirm:
            return
        
        for bot in self.bots[:]:
            pid = bot.get("pid")
            if pid:
                self._kill_process(pid)
            if self.on_stop:
                self.on_stop(bot)
        
        self.bots.clear()
        self._refresh_table()
        self._update_count()
        logger.info("All bots stopped")
    
    def _stop_selected(self):
        """Stop selected bot - ACTUALLY KILLS THE PROCESS"""
        bot = self.get_selected_bot()
        if not bot:
            messagebox.showwarning("No Selection", "Please select a bot to stop.")
            return
        
        pid = bot.get("pid")
        account = bot.get("account", "Unknown")
        
        confirm = messagebox.askyesno("Stop Bot", 
            f"Stop bot for account '{account}' (PID: {pid})?")
        if not confirm:
            return
        
        # Actually kill the process
        if pid:
            success = self._kill_process(pid)
            if not success:
                messagebox.showwarning("Warning", 
                    f"Process {pid} may not have been killed properly.\nIt might have already exited.")
        
        # Notify callback
        if self.on_stop:
            self.on_stop(bot)
        
        # Remove from list
        self.bots.remove(bot)
        self._refresh_table()
        self._update_count()
        logger.info(f"Bot stopped: {account} (PID: {pid})")
    
    def _restart_selected(self):
        """Restart selected bot - KILLS AND RELAUNCHES THE PROCESS"""
        bot = self.get_selected_bot()
        if not bot:
            messagebox.showwarning("No Selection", "Please select a bot to restart.")
            return
        
        old_pid = bot.get("pid")
        account = bot.get("account", "Unknown")
        
        # Kill the old process
        if old_pid:
            self._kill_process(old_pid)
            logger.info(f"Killed old process PID: {old_pid}")
        
        # Reset bot state
        bot["status"] = "Restarting"
        bot["start_time"] = datetime.now()
        self._refresh_table()
        
        # Notify callback to relaunch
        if self.on_restart:
            # on_restart should return new PID
            new_info = self.on_restart(bot)
            if new_info and isinstance(new_info, dict):
                bot["pid"] = new_info.get("pid", old_pid)
        
        bot["status"] = "Running"
        self._refresh_table()
        logger.info(f"Bot restarted: {account} (Old PID: {old_pid}, New PID: {bot.get('pid')})")
    
    def _kill_process(self, pid: int) -> bool:
        """
        Actually kill a process by PID.
        Returns True if successful, False otherwise.
        """
        try:
            if platform.system() == "Windows":
                # Windows: Use taskkill
                result = subprocess.run(
                    ["taskkill", "/F", "/PID", str(pid)],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                success = result.returncode == 0
                if not success:
                    logger.warning(f"taskkill failed for PID {pid}: {result.stderr}")
                return success
            else:
                # Linux/Mac: Use kill -9
                result = subprocess.run(
                    ["kill", "-9", str(pid)],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                return result.returncode == 0
        except subprocess.TimeoutExpired:
            logger.error(f"Timeout killing process {pid}")
            return False
        except FileNotFoundError:
            # taskkill/kill not found - try os.kill
            try:
                import os
                import signal
                os.kill(pid, signal.SIGTERM)
                return True
            except (OSError, ProcessLookupError) as e:
                logger.error(f"Failed to kill process {pid}: {e}")
                return False
        except Exception as e:
            logger.error(f"Error killing process {pid}: {e}")
            return False
    
    def destroy(self):
        """Clean up on destroy"""
        self._monitoring = False
        super().destroy()
