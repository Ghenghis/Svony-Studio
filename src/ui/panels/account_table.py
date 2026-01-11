"""
Svony Studio - Account Table Panel
Enhanced account table with columns for Email/Server/Node/Status and filtering
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Callable
from datetime import datetime

from src.theme.ui_colors import get_colors


class AccountTablePanel(ctk.CTkFrame):
    """Enhanced account table with filtering and sorting"""
    
    COLUMNS = [
        ("email", "Email", 180),
        ("server", "Server", 100),
        ("node", "Node", 80),
        ("status", "Status", 80),
        ("last_login", "Last Login", 120),
        ("alliance", "Alliance", 100),
    ]
    
    def __init__(self, parent, on_select: Optional[Callable] = None,
                 on_launch: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.on_select = on_select
        self.on_launch = on_launch
        self.accounts: List[Dict] = []
        self.filtered_accounts: List[Dict] = []
        
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header with title
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="⬢ ACCOUNT MANAGEMENT",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(side="left", padx=10, pady=5)
        
        # Filter controls
        filter_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        filter_frame.pack(fill="x", padx=5, pady=5)
        
        # Search entry
        ctk.CTkLabel(filter_frame, text="Search:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=5)
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *args: self._apply_filters())
        self.search_entry = ctk.CTkEntry(filter_frame, textvariable=self.search_var,
                                          width=150, fg_color=self.COLORS["bg_dark"])
        self.search_entry.pack(side="left", padx=5, pady=5)
        
        # Status filter
        ctk.CTkLabel(filter_frame, text="Status:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=(15, 5))
        self.status_var = ctk.StringVar(value="All")
        self.status_filter = ctk.CTkOptionMenu(
            filter_frame, values=["All", "Online", "Offline", "Running", "Scripting"],
            variable=self.status_var, command=lambda v: self._apply_filters(),
            fg_color=self.COLORS["bg_dark"], width=100
        )
        self.status_filter.pack(side="left", padx=5)
        
        # Server filter
        ctk.CTkLabel(filter_frame, text="Server:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=(15, 5))
        self.server_var = ctk.StringVar(value="All")
        self.server_filter = ctk.CTkOptionMenu(
            filter_frame, values=["All"],
            variable=self.server_var, command=lambda v: self._apply_filters(),
            fg_color=self.COLORS["bg_dark"], width=100
        )
        self.server_filter.pack(side="left", padx=5)
        
        # Refresh button
        ctk.CTkButton(filter_frame, text="↻ Refresh", width=80,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._refresh).pack(side="right", padx=5, pady=5)
        
        # Table
        table_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        table_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Style the treeview
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Account.Treeview",
                        background=self.COLORS["bg_dark"],
                        foreground=self.COLORS["text_primary"],
                        fieldbackground=self.COLORS["bg_dark"],
                        rowheight=25)
        style.configure("Account.Treeview.Heading",
                        background=self.COLORS["bg_medium"],
                        foreground=self.COLORS["accent_green"],
                        font=("Segoe UI", 10, "bold"))
        style.map("Account.Treeview",
                  background=[("selected", self.COLORS["accent_green"])],
                  foreground=[("selected", "black")])
        
        # Create treeview
        columns = [col[0] for col in self.COLUMNS]
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                  style="Account.Treeview")
        
        for col_id, col_name, col_width in self.COLUMNS:
            self.tree.heading(col_id, text=col_name, command=lambda c=col_id: self._sort_by(c))
            self.tree.column(col_id, width=col_width, minwidth=50)
        
        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", self._on_double_click)
        
        # Action buttons
        btn_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        btn_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(btn_frame, text="Edit", width=70,
                      fg_color=self.COLORS["bg_light"],
                      command=self._edit_selected).pack(side="left", padx=2)
        ctk.CTkButton(btn_frame, text="Export", width=70,
                      fg_color=self.COLORS["bg_light"],
                      command=self._export_selected).pack(side="left", padx=2)
        ctk.CTkButton(btn_frame, text="Delete", width=70,
                      fg_color="#cc3333",
                      command=self._delete_selected).pack(side="left", padx=2)
        
        ctk.CTkButton(btn_frame, text="⬢ Launch Bot", width=100,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._launch_selected).pack(side="right", padx=2)
        ctk.CTkButton(btn_frame, text="Launch All", width=80,
                      fg_color=self.COLORS["accent_orange"], text_color="black",
                      command=self._launch_all).pack(side="right", padx=2)
        
        # Status bar
        self.status_label = ctk.CTkLabel(self, text="0 accounts loaded",
                                          text_color=self.COLORS["text_secondary"])
        self.status_label.pack(anchor="w", padx=10, pady=2)
    
    def set_accounts(self, accounts: List[Dict]):
        """Set the account list"""
        self.accounts = accounts
        self._update_server_filter()
        self._apply_filters()
    
    def _update_server_filter(self):
        """Update server filter options based on accounts"""
        servers = set(acc.get("server", "Unknown") for acc in self.accounts)
        self.server_filter.configure(values=["All"] + sorted(servers))
    
    def _apply_filters(self):
        """Apply all active filters"""
        search = self.search_var.get().lower()
        status = self.status_var.get()
        server = self.server_var.get()
        
        self.filtered_accounts = []
        for acc in self.accounts:
            # Search filter
            if search:
                searchable = f"{acc.get('email', '')} {acc.get('username', '')} {acc.get('server', '')}".lower()
                if search not in searchable:
                    continue
            
            # Status filter
            if status != "All":
                acc_status = acc.get("status", "Offline")
                if acc_status.lower() != status.lower():
                    continue
            
            # Server filter
            if server != "All":
                if acc.get("server", "") != server:
                    continue
            
            self.filtered_accounts.append(acc)
        
        self._populate_table()
    
    def _populate_table(self):
        """Populate the table with filtered accounts"""
        self.tree.delete(*self.tree.get_children())
        
        for acc in self.filtered_accounts:
            values = (
                acc.get("email", acc.get("username", "Unknown")),
                acc.get("server", "-"),
                acc.get("node", "-"),
                acc.get("status", "Offline"),
                acc.get("last_login", "-"),
                acc.get("alliance", "-"),
            )
            item = self.tree.insert("", "end", values=values)
            
            # Color status
            status = acc.get("status", "Offline").lower()
            if status == "running":
                self.tree.item(item, tags=("running",))
            elif status == "scripting":
                self.tree.item(item, tags=("scripting",))
        
        self.status_label.configure(
            text=f"{len(self.filtered_accounts)} of {len(self.accounts)} accounts shown"
        )
    
    def _sort_by(self, column: str):
        """Sort table by column"""
        reverse = getattr(self, f"_sort_{column}_reverse", False)
        self.filtered_accounts.sort(key=lambda x: x.get(column, ""), reverse=reverse)
        setattr(self, f"_sort_{column}_reverse", not reverse)
        self._populate_table()
    
    def _on_select(self, event):
        """Handle row selection"""
        selection = self.tree.selection()
        if selection and self.on_select:
            idx = self.tree.index(selection[0])
            if idx < len(self.filtered_accounts):
                self.on_select(self.filtered_accounts[idx])
    
    def _on_double_click(self, event):
        """Handle double-click to launch"""
        self._launch_selected()
    
    def get_selected(self) -> Optional[Dict]:
        """Get currently selected account"""
        selection = self.tree.selection()
        if selection:
            idx = self.tree.index(selection[0])
            if idx < len(self.filtered_accounts):
                return self.filtered_accounts[idx]
        return None
    
    def _edit_selected(self):
        """Edit selected account"""
        account = self.get_selected()
        if account:
            from src.ui.dialogs.sol_editor import SOLEditorDialog
            SOLEditorDialog(self.winfo_toplevel(), account)
    
    def _export_selected(self):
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
    
    def _delete_selected(self):
        """Delete selected account (with confirmation)"""
        account = self.get_selected()
        if account:
            from tkinter import messagebox
            if messagebox.askyesno("Confirm Delete", 
                                   f"Delete account {account.get('email', 'Unknown')}?"):
                self.accounts.remove(account)
                self._apply_filters()
    
    def _launch_selected(self):
        """Launch bot with selected account"""
        account = self.get_selected()
        if account and self.on_launch:
            self.on_launch(account)
    
    def _launch_all(self):
        """Launch bots for all filtered accounts"""
        if self.on_launch:
            for acc in self.filtered_accounts:
                self.on_launch(acc)
    
    def _refresh(self):
        """Refresh account list"""
        self._apply_filters()
