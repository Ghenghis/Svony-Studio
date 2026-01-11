"""
Svony Studio - SOL Editor Dialog
Edit Flash Local Shared Objects (SOL files)
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, filedialog
from typing import Dict, Any, Optional
from pathlib import Path
import json


class SOLEditorDialog(ctk.CTkToplevel):
    """Dialog for editing SOL file contents"""
    
    COLORS = {
        "bg_dark": "#0a0a0a",
        "bg_medium": "#1a1a1a",
        "bg_light": "#2a2a2a",
        "accent_green": "#00ff00",
        "text_primary": "#e0e0e0",
        "text_secondary": "#808080",
    }
    
    def __init__(self, parent, sol_data: Dict[str, Any], sol_path: Optional[str] = None):
        super().__init__(parent)
        
        self.sol_data = sol_data.copy()
        self.sol_path = sol_path
        self.modified = False
        
        self.title("SOL Editor")
        self.geometry("600x500")
        self.configure(fg_color=self.COLORS["bg_dark"])
        
        self._create_ui()
        self._load_data()
    
    def _create_ui(self):
        """Create the editor UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_medium"])
        header.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(header, text="⬢ SOL EDITOR", 
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(side="left", padx=10)
        
        if self.sol_path:
            ctk.CTkLabel(header, text=Path(self.sol_path).name,
                        text_color=self.COLORS["text_secondary"]).pack(side="right", padx=10)
        
        # Main content - property list
        self.content_frame = ctk.CTkScrollableFrame(self, fg_color=self.COLORS["bg_medium"])
        self.content_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(btn_frame, text="Save", fg_color=self.COLORS["accent_green"],
                      text_color="black", command=self._save).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Export JSON", fg_color=self.COLORS["bg_light"],
                      command=self._export_json).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Cancel", fg_color=self.COLORS["bg_light"],
                      command=self.destroy).pack(side="right", padx=5)
    
    def _load_data(self):
        """Load SOL data into editor"""
        self.entries = {}
        
        for key, value in self.sol_data.items():
            row = ctk.CTkFrame(self.content_frame, fg_color=self.COLORS["bg_light"])
            row.pack(fill="x", pady=2)
            
            # Key label
            ctk.CTkLabel(row, text=key, width=150,
                        text_color=self.COLORS["accent_green"]).pack(side="left", padx=5)
            
            # Value entry
            entry = ctk.CTkEntry(row, fg_color=self.COLORS["bg_medium"], width=350)
            entry.insert(0, self._format_value(value))
            entry.pack(side="left", padx=5, pady=5, fill="x", expand=True)
            
            # Type label
            type_label = ctk.CTkLabel(row, text=type(value).__name__, width=60,
                                      text_color=self.COLORS["text_secondary"])
            type_label.pack(side="right", padx=5)
            
            self.entries[key] = (entry, type(value))
    
    def _format_value(self, value: Any) -> str:
        """Format value for display"""
        if isinstance(value, (dict, list)):
            return json.dumps(value)
        return str(value)
    
    def _parse_value(self, text: str, value_type: type) -> Any:
        """Parse text back to original type"""
        if value_type == str:
            return text
        elif value_type == int:
            return int(text)
        elif value_type == float:
            return float(text)
        elif value_type == bool:
            return text.lower() in ('true', '1', 'yes')
        elif value_type in (dict, list):
            return json.loads(text)
        return text
    
    def _save(self):
        """Save changes"""
        try:
            for key, (entry, value_type) in self.entries.items():
                text = entry.get()
                self.sol_data[key] = self._parse_value(text, value_type)
            
            self.modified = True
            messagebox.showinfo("Saved", "Changes saved successfully")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {e}")
    
    def _export_json(self):
        """Export data as JSON"""
        filepath = filedialog.asksaveasfilename(
            title="Export SOL Data",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )
        if filepath:
            with open(filepath, "w") as f:
                json.dump(self.sol_data, f, indent=2, default=str)
            messagebox.showinfo("Exported", f"Data exported to {filepath}")
    
    def get_data(self) -> Dict[str, Any]:
        """Get modified data"""
        return self.sol_data if self.modified else None
