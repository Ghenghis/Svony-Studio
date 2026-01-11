"""
Svony Studio - SOL Manager Panel
Panel for managing Flash Local Shared Objects
"""
import customtkinter as ctk
import tkinter as tk
from typing import Dict, List, Optional, Callable
from pathlib import Path

from src.theme.ui_colors import get_colors


class SOLManagerPanel(ctk.CTkFrame):
    """Panel for managing SOL files and accounts"""
    
    def __init__(self, parent, sol_manager=None, on_account_select: Optional[Callable] = None,
                 on_launch: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.sol_manager = sol_manager
        self.on_account_select = on_account_select
        self.on_launch = on_launch
        self.accounts: List[Dict] = []
        
        self._create_ui()
    
    def _create_ui(self):
        """Create panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        header.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(header, text="⬢ SOL MANAGER", 
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(side="left", padx=10)
        
        ctk.CTkButton(header, text="Scan", width=60, fg_color=self.COLORS["bg_light"],
                      command=self.scan).pack(side="right", padx=5)
        
        # Account list
        self.listbox = tk.Listbox(self, bg=self.COLORS["bg_light"], fg=self.COLORS["text_primary"],
                                   selectbackground=self.COLORS["accent_green"],
                                   selectforeground="black", height=10)
        self.listbox.pack(fill="both", expand=True, padx=5, pady=5)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        
        # Details frame
        self.details = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        self.details.pack(fill="x", padx=5, pady=5)
        
        self.detail_labels = {}
        for field in ["username", "server", "sol_size"]:
            row = ctk.CTkFrame(self.details, fg_color=self.COLORS["bg_light"])
            row.pack(fill="x", padx=5, pady=2)
            ctk.CTkLabel(row, text=f"{field}:", width=80,
                        text_color=self.COLORS["accent_green"]).pack(side="left")
            self.detail_labels[field] = ctk.CTkLabel(row, text="-",
                                                      text_color=self.COLORS["text_primary"])
            self.detail_labels[field].pack(side="left", padx=5)
        
        # Action buttons
        btn_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        btn_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(btn_frame, text="Edit", width=60, fg_color=self.COLORS["bg_light"],
                      command=self._edit).pack(side="left", padx=2)
        ctk.CTkButton(btn_frame, text="Export", width=60, fg_color=self.COLORS["bg_light"],
                      command=self._export).pack(side="left", padx=2)
        ctk.CTkButton(btn_frame, text="Launch", width=70, fg_color=self.COLORS["accent_green"],
                      text_color="black", command=self._launch).pack(side="right", padx=2)
    
    def scan(self):
        """Scan for SOL files"""
        if self.sol_manager:
            self.accounts = self.sol_manager.scan_all()
            self._populate_list()
    
    def set_accounts(self, accounts: List[Dict]):
        """Set accounts from external source"""
        self.accounts = accounts
        self._populate_list()
    
    def _populate_list(self):
        """Populate the account list"""
        self.listbox.delete(0, tk.END)
        for account in self.accounts:
            name = account.get("username") or account.get("name") or account.get("folder_name", "Unknown")
            server = account.get("server", "")
            display = f"⬢ {name}" + (f" [{server}]" if server else "")
            self.listbox.insert(tk.END, display)
    
    def _on_select(self, event):
        """Handle account selection"""
        selection = self.listbox.curselection()
        if not selection:
            return
        
        idx = selection[0]
        account = self.accounts[idx]
        
        # Update details
        self.detail_labels["username"].configure(text=account.get("username", "-"))
        self.detail_labels["server"].configure(text=account.get("server", "-"))
        self.detail_labels["sol_size"].configure(text=f"{account.get('sol_size', 0)} bytes")
        
        if self.on_account_select:
            self.on_account_select(account)
    
    def get_selected(self) -> Optional[Dict]:
        """Get selected account"""
        selection = self.listbox.curselection()
        if selection:
            return self.accounts[selection[0]]
        return None
    
    def _edit(self):
        """Edit selected account"""
        account = self.get_selected()
        if account:
            from .dialogs.sol_editor import SOLEditorDialog
            dialog = SOLEditorDialog(self.winfo_toplevel(), account)
    
    def _export(self):
        """Export selected account"""
        account = self.get_selected()
        if account:
            from tkinter import filedialog
            import json
            filepath = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[("JSON files", "*.json")]
            )
            if filepath:
                with open(filepath, "w") as f:
                    json.dump(account, f, indent=2, default=str)
    
    def _launch(self):
        """Launch bot with selected account"""
        account = self.get_selected()
        if account and self.on_launch:
            self.on_launch(account)
