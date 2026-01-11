"""
Svony Studio - Code Editor Widget
Syntax-highlighted code editor with line numbers
"""
import customtkinter as ctk
import tkinter as tk
from typing import Optional, Dict, List
import re


class CodeEditor(ctk.CTkFrame):
    """Code editor with syntax highlighting and line numbers"""
    
    COLORS = {
        "bg_dark": "#0a0a0a",
        "bg_medium": "#1a1a1a",
        "bg_light": "#2a2a2a",
        "accent_green": "#00ff00",
        "text_primary": "#e0e0e0",
        "text_secondary": "#808080",
    }
    
    # Syntax highlighting colors
    SYNTAX_COLORS = {
        "keyword": "#ff79c6",
        "string": "#f1fa8c",
        "comment": "#6272a4",
        "number": "#bd93f9",
        "function": "#50fa7b",
        "class": "#8be9fd",
        "operator": "#ff79c6",
    }
    
    # ActionScript keywords
    AS_KEYWORDS = [
        "package", "class", "interface", "extends", "implements",
        "public", "private", "protected", "internal", "static",
        "function", "var", "const", "return", "if", "else", "for",
        "while", "do", "switch", "case", "break", "continue",
        "try", "catch", "finally", "throw", "new", "this", "super",
        "import", "true", "false", "null", "void", "override"
    ]
    
    def __init__(self, parent, show_line_numbers: bool = True, 
                 syntax_highlighting: bool = True, **kwargs):
        super().__init__(parent, fg_color=self.COLORS["bg_light"], **kwargs)
        
        self.show_line_numbers = show_line_numbers
        self.syntax_highlighting = syntax_highlighting
        self._modified = False
        
        self._create_ui()
        self._setup_syntax()
    
    def _create_ui(self):
        """Create editor UI"""
        # Line numbers
        if self.show_line_numbers:
            self.line_nums = tk.Text(self, width=4, bg=self.COLORS["bg_medium"],
                                      fg=self.COLORS["text_secondary"],
                                      state="disabled", font=("Consolas", 11),
                                      padx=5, pady=5)
            self.line_nums.pack(side="left", fill="y")
        
        # Main text editor
        self.text = tk.Text(self, bg=self.COLORS["bg_dark"],
                             fg=self.COLORS["text_primary"],
                             insertbackground=self.COLORS["accent_green"],
                             font=("Consolas", 11), wrap="none",
                             padx=5, pady=5, undo=True)
        self.text.pack(side="left", fill="both", expand=True)
        
        # Scrollbars
        v_scroll = tk.Scrollbar(self, orient="vertical", command=self._scroll_y)
        v_scroll.pack(side="right", fill="y")
        self.text.config(yscrollcommand=v_scroll.set)
        
        h_scroll = tk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        h_scroll.pack(side="bottom", fill="x")
        self.text.config(xscrollcommand=h_scroll.set)
        
        # Bindings
        self.text.bind("<KeyRelease>", self._on_key)
        self.text.bind("<Return>", self._auto_indent)
    
    def _scroll_y(self, *args):
        """Sync scrolling between text and line numbers"""
        self.text.yview(*args)
        if self.show_line_numbers:
            self.line_nums.yview(*args)
    
    def _setup_syntax(self):
        """Setup syntax highlighting tags"""
        for tag, color in self.SYNTAX_COLORS.items():
            self.text.tag_config(tag, foreground=color)
    
    def _on_key(self, event=None):
        """Handle key release"""
        self._modified = True
        self._update_line_numbers()
        if self.syntax_highlighting:
            self._highlight_syntax()
    
    def _update_line_numbers(self):
        """Update line number display"""
        if not self.show_line_numbers:
            return
        
        self.line_nums.config(state="normal")
        self.line_nums.delete("1.0", tk.END)
        
        line_count = int(self.text.index("end-1c").split(".")[0])
        line_nums = "\n".join(str(i) for i in range(1, line_count + 1))
        self.line_nums.insert("1.0", line_nums)
        self.line_nums.config(state="disabled")
    
    def _highlight_syntax(self):
        """Apply syntax highlighting"""
        content = self.text.get("1.0", tk.END)
        
        # Remove existing tags
        for tag in self.SYNTAX_COLORS:
            self.text.tag_remove(tag, "1.0", tk.END)
        
        # Keywords
        for keyword in self.AS_KEYWORDS:
            pattern = rf'\b{keyword}\b'
            self._highlight_pattern(pattern, "keyword")
        
        # Strings
        self._highlight_pattern(r'"[^"]*"', "string")
        self._highlight_pattern(r"'[^']*'", "string")
        
        # Comments
        self._highlight_pattern(r'//.*$', "comment")
        self._highlight_pattern(r'/\*.*?\*/', "comment")
        
        # Numbers
        self._highlight_pattern(r'\b\d+\.?\d*\b', "number")
        
        # Function names
        self._highlight_pattern(r'\bfunction\s+(\w+)', "function")
    
    def _highlight_pattern(self, pattern: str, tag: str):
        """Highlight all matches of pattern"""
        content = self.text.get("1.0", tk.END)
        
        for match in re.finditer(pattern, content, re.MULTILINE):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.text.tag_add(tag, start, end)
    
    def _auto_indent(self, event):
        """Auto-indent on Enter"""
        line = self.text.get("insert linestart", "insert")
        indent = len(line) - len(line.lstrip())
        
        # Increase indent after { or :
        if line.rstrip().endswith(("{", ":")):
            indent += 4
        
        self.text.insert("insert", "\n" + " " * indent)
        return "break"
    
    def get(self, start: str = "1.0", end: str = tk.END) -> str:
        """Get text content"""
        return self.text.get(start, end)
    
    def set(self, content: str):
        """Set text content"""
        self.text.delete("1.0", tk.END)
        self.text.insert("1.0", content)
        self._update_line_numbers()
        if self.syntax_highlighting:
            self._highlight_syntax()
        self._modified = False
    
    def insert(self, index: str, content: str):
        """Insert text at index"""
        self.text.insert(index, content)
        self._on_key()
    
    def delete(self, start: str, end: str):
        """Delete text"""
        self.text.delete(start, end)
        self._on_key()
    
    def is_modified(self) -> bool:
        """Check if content was modified"""
        return self._modified
    
    def clear_modified(self):
        """Clear modified flag"""
        self._modified = False
    
    def focus(self):
        """Focus the editor"""
        self.text.focus_set()

    # ========== CODE EDITOR V2.0 ENHANCEMENTS ==========

    def goto_line(self, line_number: int):
        """Go to a specific line number"""
        self.text.see(f"{line_number}.0")
        self.text.mark_set("insert", f"{line_number}.0")
        self.text.focus_set()

    def get_current_line(self) -> int:
        """Get current line number"""
        return int(self.text.index("insert").split(".")[0])

    def get_line_count(self) -> int:
        """Get total line count"""
        return int(self.text.index("end-1c").split(".")[0])

    def find_text(self, search_term: str, case_sensitive: bool = False,
                  whole_word: bool = False) -> List[str]:
        """
        Find all occurrences of text.

        Returns:
            List of positions in "line.column" format
        """
        positions = []
        content = self.get()

        flags = 0 if case_sensitive else re.IGNORECASE
        pattern = search_term
        if whole_word:
            pattern = rf'\b{re.escape(search_term)}\b'
        else:
            pattern = re.escape(search_term)

        for match in re.finditer(pattern, content, flags):
            # Convert character offset to line.column
            pos = self._offset_to_position(match.start())
            positions.append(pos)

        return positions

    def _offset_to_position(self, offset: int) -> str:
        """Convert character offset to line.column position"""
        content = self.get()[:offset]
        lines = content.split('\n')
        line = len(lines)
        col = len(lines[-1]) if lines else 0
        return f"{line}.{col}"

    def replace_text(self, search_term: str, replace_term: str,
                     all_occurrences: bool = False) -> int:
        """
        Replace text occurrences.

        Returns:
            Number of replacements made
        """
        content = self.get()
        if all_occurrences:
            new_content, count = re.subn(
                re.escape(search_term), replace_term, content
            )
        else:
            new_content = content.replace(search_term, replace_term, 1)
            count = 1 if new_content != content else 0

        if count > 0:
            self.set(new_content)

        return count

    def highlight_line(self, line_number: int, color: str = "#3a3a00"):
        """Highlight a specific line"""
        tag_name = f"highlight_{line_number}"
        self.text.tag_config(tag_name, background=color)
        self.text.tag_add(tag_name, f"{line_number}.0", f"{line_number}.end")

    def clear_highlights(self):
        """Clear all line highlights"""
        for tag in self.text.tag_names():
            if tag.startswith("highlight_"):
                self.text.tag_delete(tag)

    def add_bookmark(self, line_number: Optional[int] = None):
        """Add a bookmark at the current or specified line"""
        if line_number is None:
            line_number = self.get_current_line()

        if not hasattr(self, '_bookmarks'):
            self._bookmarks = set()

        self._bookmarks.add(line_number)
        self.highlight_line(line_number, "#002244")

    def remove_bookmark(self, line_number: Optional[int] = None):
        """Remove a bookmark"""
        if line_number is None:
            line_number = self.get_current_line()

        if hasattr(self, '_bookmarks') and line_number in self._bookmarks:
            self._bookmarks.remove(line_number)
            tag_name = f"highlight_{line_number}"
            self.text.tag_delete(tag_name)

    def get_bookmarks(self) -> List[int]:
        """Get all bookmarked lines"""
        return sorted(getattr(self, '_bookmarks', set()))

    def goto_next_bookmark(self):
        """Go to next bookmark"""
        bookmarks = self.get_bookmarks()
        if not bookmarks:
            return

        current = self.get_current_line()
        for bm in bookmarks:
            if bm > current:
                self.goto_line(bm)
                return

        # Wrap around
        self.goto_line(bookmarks[0])

    def fold_region(self, start_line: int, end_line: int):
        """Fold (hide) a region of code"""
        if not hasattr(self, '_folded_regions'):
            self._folded_regions = []

        # Create elision tag
        tag_name = f"fold_{start_line}_{end_line}"
        self.text.tag_config(tag_name, elide=True)
        self.text.tag_add(tag_name, f"{start_line + 1}.0", f"{end_line}.end")

        self._folded_regions.append((start_line, end_line, tag_name))

    def unfold_region(self, start_line: int):
        """Unfold a region starting at line"""
        if not hasattr(self, '_folded_regions'):
            return

        for region in self._folded_regions[:]:
            if region[0] == start_line:
                self.text.tag_delete(region[2])
                self._folded_regions.remove(region)
                break

    def unfold_all(self):
        """Unfold all regions"""
        if hasattr(self, '_folded_regions'):
            for region in self._folded_regions:
                self.text.tag_delete(region[2])
            self._folded_regions = []

    def set_read_only(self, read_only: bool = True):
        """Set editor to read-only mode"""
        state = "disabled" if read_only else "normal"
        self.text.config(state=state)

    def get_selection(self) -> Optional[str]:
        """Get selected text"""
        try:
            return self.text.get("sel.first", "sel.last")
        except tk.TclError:
            return None

    def select_line(self, line_number: Optional[int] = None):
        """Select an entire line"""
        if line_number is None:
            line_number = self.get_current_line()

        self.text.tag_remove("sel", "1.0", tk.END)
        self.text.tag_add("sel", f"{line_number}.0", f"{line_number}.end")

    def duplicate_line(self):
        """Duplicate the current line"""
        line = self.get_current_line()
        content = self.text.get(f"{line}.0", f"{line}.end")
        self.text.insert(f"{line}.end", f"\n{content}")
        self._on_key()

    def delete_line(self):
        """Delete the current line"""
        line = self.get_current_line()
        self.text.delete(f"{line}.0", f"{line + 1}.0")
        self._on_key()

    def move_line_up(self):
        """Move current line up"""
        line = self.get_current_line()
        if line <= 1:
            return

        content = self.text.get(f"{line}.0", f"{line}.end")
        self.text.delete(f"{line}.0", f"{line + 1}.0")
        self.text.insert(f"{line - 1}.0", content + "\n")
        self.goto_line(line - 1)
        self._on_key()

    def move_line_down(self):
        """Move current line down"""
        line = self.get_current_line()
        max_line = self.get_line_count()
        if line >= max_line:
            return

        content = self.text.get(f"{line}.0", f"{line}.end")
        self.text.delete(f"{line}.0", f"{line + 1}.0")
        self.text.insert(f"{line + 1}.0", content + "\n")
        self.goto_line(line + 1)
        self._on_key()

    def comment_line(self, comment_prefix: str = "//"):
        """Toggle comment on current line"""
        line = self.get_current_line()
        content = self.text.get(f"{line}.0", f"{line}.end")

        if content.lstrip().startswith(comment_prefix):
            # Uncomment
            idx = content.index(comment_prefix)
            new_content = content[:idx] + content[idx + len(comment_prefix):]
        else:
            # Comment
            new_content = comment_prefix + content

        self.text.delete(f"{line}.0", f"{line}.end")
        self.text.insert(f"{line}.0", new_content)
        self._on_key()

    def indent_selection(self, spaces: int = 4):
        """Indent selected lines"""
        try:
            start = int(self.text.index("sel.first").split(".")[0])
            end = int(self.text.index("sel.last").split(".")[0])

            for line in range(start, end + 1):
                self.text.insert(f"{line}.0", " " * spaces)

            self._on_key()
        except tk.TclError:
            pass

    def unindent_selection(self, spaces: int = 4):
        """Unindent selected lines"""
        try:
            start = int(self.text.index("sel.first").split(".")[0])
            end = int(self.text.index("sel.last").split(".")[0])

            for line in range(start, end + 1):
                content = self.text.get(f"{line}.0", f"{line}.end")
                if content.startswith(" " * spaces):
                    self.text.delete(f"{line}.0", f"{line}.{spaces}")

            self._on_key()
        except tk.TclError:
            pass

    def set_language(self, language: str):
        """Set syntax highlighting language"""
        self._current_language = language

        # Update keywords based on language
        if language == "actionscript":
            self.AS_KEYWORDS = [
                "package", "class", "interface", "extends", "implements",
                "public", "private", "protected", "internal", "static",
                "function", "var", "const", "return", "if", "else", "for",
                "while", "do", "switch", "case", "break", "continue",
                "try", "catch", "finally", "throw", "new", "this", "super",
                "import", "true", "false", "null", "void", "override"
            ]
        elif language == "python":
            self.AS_KEYWORDS = [
                "def", "class", "import", "from", "as", "if", "elif", "else",
                "for", "while", "try", "except", "finally", "with", "return",
                "yield", "raise", "pass", "break", "continue", "and", "or",
                "not", "in", "is", "True", "False", "None", "lambda", "global",
                "nonlocal", "async", "await"
            ]
        elif language == "pcode":
            self.AS_KEYWORDS = [
                "pushstring", "pushint", "pushuint", "pushdouble", "pushtrue",
                "pushfalse", "pushnull", "pushundefined", "getlocal", "setlocal",
                "getproperty", "setproperty", "callproperty", "callpropvoid",
                "returnvalue", "returnvoid", "jump", "iftrue", "iffalse",
                "ifeq", "ifne", "iflt", "ifle", "ifgt", "ifge", "newclass",
                "newfunction", "newarray", "newobject", "coerce", "convert"
            ]

        if self.syntax_highlighting:
            self._highlight_syntax()

    def bind_shortcuts(self):
        """Bind common keyboard shortcuts"""
        self.text.bind("<Control-g>", lambda e: self._show_goto_dialog())
        self.text.bind("<Control-f>", lambda e: self._show_find_dialog())
        self.text.bind("<Control-h>", lambda e: self._show_replace_dialog())
        self.text.bind("<Control-d>", lambda e: self.duplicate_line())
        self.text.bind("<Control-slash>", lambda e: self.comment_line())
        self.text.bind("<Alt-Up>", lambda e: self.move_line_up())
        self.text.bind("<Alt-Down>", lambda e: self.move_line_down())
        self.text.bind("<Control-bracketleft>", lambda e: self.unindent_selection())
        self.text.bind("<Control-bracketright>", lambda e: self.indent_selection())

    def _show_goto_dialog(self):
        """Show go to line dialog"""
        # Simple implementation - can be enhanced with proper dialog
        pass

    def _show_find_dialog(self):
        """Show find dialog"""
        pass

    def _show_replace_dialog(self):
        """Show find and replace dialog"""
        pass
