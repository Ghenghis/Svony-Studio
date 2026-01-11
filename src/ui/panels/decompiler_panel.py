"""
Svony Studio - ActionScript Decompiler Panel
View and edit decompiled ActionScript code with syntax highlighting
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict, List, Optional, Callable, Any
from pathlib import Path
import threading
import re

from src.theme.ui_colors import get_colors, get_syntax_colors


class DecompilerPanel(ctk.CTkFrame):
    """ActionScript decompiler view with syntax highlighting and editing"""
    
    AS3_KEYWORDS = [
        "package", "import", "class", "interface", "extends", "implements",
        "public", "private", "protected", "internal", "static", "final",
        "override", "native", "dynamic", "function", "var", "const",
        "if", "else", "for", "while", "do", "switch", "case", "default",
        "break", "continue", "return", "throw", "try", "catch", "finally",
        "new", "delete", "typeof", "instanceof", "in", "as", "is",
        "null", "undefined", "true", "false", "this", "super",
        "void", "int", "uint", "Number", "String", "Boolean", "Object",
        "Array", "Vector", "Dictionary", "XML", "XMLList", "RegExp",
    ]
    
    def __init__(self, parent, ffdec=None, on_save: Optional[Callable] = None):
        self.COLORS = get_colors()
        self.SYNTAX_COLORS = get_syntax_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.ffdec = ffdec
        self.on_save = on_save
        self.current_class: Optional[str] = None
        self.current_swf: Optional[str] = None
        self.modified = False
        
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="📜 ACTIONSCRIPT DECOMPILER",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_blue"]).pack(side="left", padx=10, pady=5)
        
        self.class_label = ctk.CTkLabel(header, text="No class loaded",
                                         text_color=self.COLORS["text_secondary"])
        self.class_label.pack(side="left", padx=20)
        
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=2)
        toolbar.pack_propagate(False)
        
        ctk.CTkButton(toolbar, text="💾 Save", width=70,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._save_script).pack(side="left", padx=5, pady=5)
        ctk.CTkButton(toolbar, text="↩ Undo", width=60,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._undo).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="↪ Redo", width=60,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._redo).pack(side="left", padx=2)
        
        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=10, pady=5)
        
        ctk.CTkButton(toolbar, text="🔍 Find", width=60,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._show_find).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Replace", width=70,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._show_replace).pack(side="left", padx=2)
        
        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=10, pady=5)
        
        # View mode selector
        ctk.CTkLabel(toolbar, text="View:", text_color=self.COLORS["text_secondary"]).pack(side="left", padx=5)
        self.view_mode = ctk.CTkOptionMenu(toolbar, values=["ActionScript", "P-code", "Hex"],
                                            fg_color=self.COLORS["bg_dark"], width=100,
                                            command=self._change_view_mode)
        self.view_mode.pack(side="left", padx=5)
        
        # Export button
        ctk.CTkButton(toolbar, text="Export", width=60,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._export_script).pack(side="right", padx=5)
        
        # Main editor area with line numbers
        editor_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        editor_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Line numbers
        self.line_numbers = tk.Text(editor_frame, width=5, bg=self.COLORS["bg_medium"],
                                     fg=self.COLORS["text_secondary"], font=("Consolas", 11),
                                     state="disabled", padx=5, pady=5, relief="flat",
                                     selectbackground=self.COLORS["bg_medium"])
        self.line_numbers.pack(side="left", fill="y")
        
        # Code editor
        self.editor = tk.Text(editor_frame, bg=self.COLORS["bg_dark"],
                               fg=self.COLORS["text_primary"], font=("Consolas", 11),
                               insertbackground=self.COLORS["accent_green"],
                               selectbackground=self.COLORS["accent_blue"],
                               padx=10, pady=5, relief="flat", wrap="none",
                               undo=True)
        
        # Scrollbars
        vsb = ttk.Scrollbar(editor_frame, orient="vertical", command=self._sync_scroll_y)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.editor.xview)
        self.editor.configure(yscrollcommand=self._on_scroll_y, xscrollcommand=hsb.set)
        
        self.editor.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        hsb.pack(fill="x", padx=5)
        
        # Configure syntax highlighting tags
        self.editor.tag_configure("keyword", foreground=self.SYNTAX_COLORS["keyword"])
        self.editor.tag_configure("string", foreground=self.SYNTAX_COLORS["string"])
        self.editor.tag_configure("comment", foreground=self.SYNTAX_COLORS["comment"])
        self.editor.tag_configure("number", foreground=self.SYNTAX_COLORS["number"])
        self.editor.tag_configure("function", foreground=self.SYNTAX_COLORS["function"])
        self.editor.tag_configure("class_name", foreground=self.SYNTAX_COLORS["class_name"])
        
        # Bindings
        self.editor.bind("<KeyRelease>", self._on_key_release)
        self.editor.bind("<Control-s>", lambda e: self._save_script())
        self.editor.bind("<Control-f>", lambda e: self._show_find())
        self.editor.bind("<Control-h>", lambda e: self._show_replace())
        self.editor.bind("<Control-z>", lambda e: self._undo())
        self.editor.bind("<Control-y>", lambda e: self._redo())
        
        # Status bar
        status_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=25)
        status_frame.pack(fill="x", padx=5, pady=2)
        status_frame.pack_propagate(False)
        
        self.status_label = ctk.CTkLabel(status_frame, text="Ready",
                                          text_color=self.COLORS["text_secondary"])
        self.status_label.pack(side="left", padx=10)
        
        self.position_label = ctk.CTkLabel(status_frame, text="Line 1, Col 1",
                                            text_color=self.COLORS["text_secondary"])
        self.position_label.pack(side="right", padx=10)
    
    def load_class(self, swf_path: str, class_name: str):
        """Load and decompile a class"""
        self.current_swf = swf_path
        self.current_class = class_name
        self.class_label.configure(text=class_name)
        self.status_label.configure(text="Decompiling...")
        
        def do_decompile():
            try:
                code = self._decompile_class(swf_path, class_name)
                self.after(0, lambda: self._set_code(code))
            except Exception as e:
                self.after(0, lambda: self.status_label.configure(text=f"Error: {str(e)[:50]}"))
        
        threading.Thread(target=do_decompile, daemon=True).start()
    
    def _decompile_class(self, swf_path: str, class_name: str) -> str:
        """Decompile a class using FFDec"""
        if not self.ffdec:
            return f"// Could not decompile {class_name}\n// FFDec wrapper not initialized"
        
        if not self.ffdec.is_available:
            ffdec_path = getattr(self.ffdec, 'ffdec_path', 'unknown')
            return f"// Could not decompile {class_name}\n// FFDec not available at: {ffdec_path}"
        
        import tempfile
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                # Export scripts from SWF
                success = self.ffdec.export_scripts(swf_path, tmpdir)
                if not success:
                    return f"// Could not decompile {class_name}\n// FFDec export failed"
                
                # Try exact path first (package.ClassName -> package/ClassName.as)
                class_file = Path(tmpdir) / f"{class_name.replace('.', '/')}.as"
                if class_file.exists():
                    return class_file.read_text(encoding='utf-8')
                
                # Search for the class file recursively
                for as_file in Path(tmpdir).rglob("*.as"):
                    # Match by full class name or just the class portion
                    if class_name in as_file.stem or as_file.stem == class_name.split('.')[-1]:
                        return as_file.read_text(encoding='utf-8')
                
                # List what files were actually exported for debugging
                exported = list(Path(tmpdir).rglob("*.as"))[:10]
                file_list = "\n// ".join(str(f.relative_to(tmpdir)) for f in exported)
                return f"// Could not find {class_name} in exported files\n// Found {len(exported)} files:\n// {file_list}"
                
        except Exception as e:
            return f"// Could not decompile {class_name}\n// Error: {str(e)}"
    
    def _set_code(self, code: str):
        """Set the editor content"""
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", code)
        self._update_line_numbers()
        self._highlight_syntax()
        self.modified = False
        self.status_label.configure(text=f"Loaded: {len(code.splitlines())} lines")
    
    def get_code(self) -> str:
        """Get current editor content"""
        return self.editor.get("1.0", "end-1c")
    
    def _on_key_release(self, event):
        """Handle key release for updates"""
        self._update_line_numbers()
        self._update_position()
        if event.keysym not in ("Up", "Down", "Left", "Right", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            self.modified = True
            self._highlight_line()
    
    def _update_line_numbers(self):
        """Update line number display"""
        self.line_numbers.configure(state="normal")
        self.line_numbers.delete("1.0", "end")
        
        content = self.editor.get("1.0", "end-1c")
        line_count = content.count("\n") + 1
        
        numbers = "\n".join(str(i) for i in range(1, line_count + 1))
        self.line_numbers.insert("1.0", numbers)
        self.line_numbers.configure(state="disabled")
    
    def _update_position(self):
        """Update cursor position display"""
        pos = self.editor.index("insert")
        line, col = pos.split(".")
        self.position_label.configure(text=f"Line {line}, Col {int(col) + 1}")
    
    def _sync_scroll_y(self, *args):
        """Sync vertical scroll between editor and line numbers"""
        self.editor.yview(*args)
        self.line_numbers.yview(*args)
    
    def _on_scroll_y(self, first, last):
        """Handle scroll event"""
        self.line_numbers.yview_moveto(first)
        return True
    
    def _highlight_syntax(self):
        """Apply syntax highlighting to entire document"""
        content = self.editor.get("1.0", "end")
        
        for tag in ["keyword", "string", "comment", "number", "function", "class_name"]:
            self.editor.tag_remove(tag, "1.0", "end")
        
        # Keywords
        for keyword in self.AS3_KEYWORDS:
            pattern = rf"\b{keyword}\b"
            self._highlight_pattern(pattern, "keyword")
        
        # Strings
        self._highlight_pattern(r'"[^"\\]*(\\.[^"\\]*)*"', "string")
        self._highlight_pattern(r"'[^'\\]*(\\.[^'\\]*)*'", "string")
        
        # Comments
        self._highlight_pattern(r"//.*$", "comment")
        self._highlight_pattern(r"/\*[\s\S]*?\*/", "comment")
        
        # Numbers
        self._highlight_pattern(r"\b\d+\.?\d*\b", "number")
        self._highlight_pattern(r"\b0x[0-9a-fA-F]+\b", "number")
        
        # Functions
        self._highlight_pattern(r"\b\w+(?=\s*\()", "function")
    
    def _highlight_line(self):
        """Highlight current line only (for performance)"""
        line = self.editor.index("insert").split(".")[0]
        line_start = f"{line}.0"
        line_end = f"{line}.end"
        
        for tag in ["keyword", "string", "comment", "number", "function"]:
            self.editor.tag_remove(tag, line_start, line_end)
        
        line_content = self.editor.get(line_start, line_end)
        
        for keyword in self.AS3_KEYWORDS:
            start = 0
            while True:
                idx = line_content.find(keyword, start)
                if idx == -1:
                    break
                if (idx == 0 or not line_content[idx-1].isalnum()) and \
                   (idx + len(keyword) >= len(line_content) or not line_content[idx + len(keyword)].isalnum()):
                    self.editor.tag_add("keyword", f"{line}.{idx}", f"{line}.{idx + len(keyword)}")
                start = idx + 1
    
    def _highlight_pattern(self, pattern: str, tag: str):
        """Highlight a regex pattern"""
        content = self.editor.get("1.0", "end")
        for match in re.finditer(pattern, content, re.MULTILINE):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.editor.tag_add(tag, start, end)
    
    def _save_script(self):
        """Save the current script"""
        if not self.current_swf or not self.current_class:
            messagebox.showwarning("Save", "No class loaded")
            return
        
        filepath = filedialog.asksaveasfilename(
            title="Save ActionScript",
            defaultextension=".as",
            initialfile=f"{self.current_class.split('.')[-1]}.as",
            filetypes=[("ActionScript", "*.as"), ("All files", "*.*")]
        )
        
        if filepath:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(self.get_code())
            self.modified = False
            self.status_label.configure(text=f"Saved: {Path(filepath).name}")
            if self.on_save:
                self.on_save(filepath)
    
    def _export_script(self):
        """Export to file"""
        self._save_script()
    
    def _undo(self):
        try:
            self.editor.edit_undo()
        except:
            pass
    
    def _redo(self):
        try:
            self.editor.edit_redo()
        except:
            pass
    
    def _show_find(self):
        """Show find dialog"""
        FindReplaceDialog(self, self.editor, replace=False)
    
    def _show_replace(self):
        """Show find/replace dialog"""
        FindReplaceDialog(self, self.editor, replace=True)
    
    def _change_view_mode(self, mode: str):
        """Change between AS/P-code/Hex view"""
        if not self.current_swf or not self.current_class:
            return
        
        self.status_label.configure(text=f"Loading {mode} view...")
        
        def do_load():
            try:
                if mode == "P-code":
                    code = self._get_pcode()
                elif mode == "Hex":
                    code = self._get_hex()
                else:
                    code = self._decompile_class(self.current_swf, self.current_class)
                self.after(0, lambda: self._set_code(code))
            except Exception as e:
                self.after(0, lambda: self.status_label.configure(text=f"Error: {str(e)[:50]}"))
        
        threading.Thread(target=do_load, daemon=True).start()
    
    def _get_pcode(self) -> str:
        """Get P-code view"""
        if self.ffdec:
            import tempfile
            with tempfile.TemporaryDirectory() as tmpdir:
                self.ffdec.export_pcode(self.current_swf, tmpdir)
                for pcode_file in Path(tmpdir).rglob("*.pcode"):
                    if self.current_class in str(pcode_file):
                        return pcode_file.read_text(encoding='utf-8')
        return "// P-code not available"
    
    def _get_hex(self) -> str:
        """Get hex view"""
        return "// Hex view not implemented yet"
    
    def set_ffdec(self, ffdec):
        self.ffdec = ffdec


class FindReplaceDialog(ctk.CTkToplevel):
    """Find/Replace dialog"""
    
    COLORS = {"bg_dark": "#0a0a0a", "bg_medium": "#1a1a1a", "accent_green": "#00ff00"}
    
    def __init__(self, parent, editor: tk.Text, replace: bool = False):
        super().__init__(parent)
        self.editor = editor
        self.replace_mode = replace
        
        self.title("Find & Replace" if replace else "Find")
        self.geometry("400x150" if replace else "400x100")
        self.configure(fg_color=self.COLORS["bg_medium"])
        self.transient(parent)
        
        # Find entry
        ctk.CTkLabel(self, text="Find:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.find_entry = ctk.CTkEntry(self, width=250, fg_color=self.COLORS["bg_dark"])
        self.find_entry.grid(row=0, column=1, padx=10, pady=10)
        self.find_entry.bind("<Return>", lambda e: self._find_next())
        
        if replace:
            ctk.CTkLabel(self, text="Replace:").grid(row=1, column=0, padx=10, pady=5, sticky="e")
            self.replace_entry = ctk.CTkEntry(self, width=250, fg_color=self.COLORS["bg_dark"])
            self.replace_entry.grid(row=1, column=1, padx=10, pady=5)
        
        # Buttons
        btn_row = 2 if replace else 1
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=btn_row, column=0, columnspan=2, pady=10)
        
        ctk.CTkButton(btn_frame, text="Find Next", command=self._find_next,
                      fg_color=self.COLORS["accent_green"], text_color="black").pack(side="left", padx=5)
        if replace:
            ctk.CTkButton(btn_frame, text="Replace", command=self._replace).pack(side="left", padx=5)
            ctk.CTkButton(btn_frame, text="Replace All", command=self._replace_all).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Close", command=self.destroy).pack(side="left", padx=5)
        
        self.find_entry.focus()
    
    def _find_next(self):
        pattern = self.find_entry.get()
        if not pattern:
            return
        
        self.editor.tag_remove("find_highlight", "1.0", "end")
        
        start = self.editor.index("insert+1c")
        pos = self.editor.search(pattern, start, stopindex="end")
        
        if not pos:
            pos = self.editor.search(pattern, "1.0", stopindex=start)
        
        if pos:
            end = f"{pos}+{len(pattern)}c"
            self.editor.tag_add("find_highlight", pos, end)
            self.editor.tag_configure("find_highlight", background="#ff9900")
            self.editor.mark_set("insert", end)
            self.editor.see(pos)
    
    def _replace(self):
        if not hasattr(self, 'replace_entry'):
            return
        pattern = self.find_entry.get()
        replacement = self.replace_entry.get()
        
        try:
            sel_start = self.editor.index("sel.first")
            sel_end = self.editor.index("sel.last")
            selected = self.editor.get(sel_start, sel_end)
            if selected == pattern:
                self.editor.delete(sel_start, sel_end)
                self.editor.insert(sel_start, replacement)
        except:
            pass
        self._find_next()
    
    def _replace_all(self):
        if not hasattr(self, 'replace_entry'):
            return
        pattern = self.find_entry.get()
        replacement = self.replace_entry.get()
        
        content = self.editor.get("1.0", "end-1c")
        new_content = content.replace(pattern, replacement)
        count = content.count(pattern)
        
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", new_content)
