"""
BenTax Pro - 90s UI Edition
============================
A nostalgic trip back to Windows 95/98 era tax software.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from decimal import Decimal, InvalidOperation
from typing import Optional, Dict, List
import os

from slips import Slip, Box, SLIP_TEMPLATES, create_slip
from tax_file import TaxFile, sum_boxes
from calculator import TaxCalculator


# =============================================================================
# 90s COLOR SCHEME AND STYLING
# =============================================================================

COLORS = {
    # Classic Windows 95/98 colors
    "bg": "#C0C0C0",           # Silver gray background
    "button_face": "#C0C0C0",  # Button face
    "button_light": "#FFFFFF", # Button highlight
    "button_shadow": "#808080", # Button shadow
    "button_dark": "#404040",  # Button dark shadow
    "window_bg": "#FFFFFF",    # Window background
    "title_bar": "#000080",    # Navy blue title bar
    "title_text": "#FFFFFF",   # White title text
    "text": "#000000",         # Black text
    "input_bg": "#FFFFFF",     # Input background
    "selected": "#000080",     # Selected item
    "selected_text": "#FFFFFF",# Selected text
    "border": "#808080",       # Border color
    "teal": "#008080",         # Teal accent (very 90s)
    "green_positive": "#008000", # Money green
    "red_negative": "#800000",   # Money red
}

FONTS = {
    "default": ("MS Sans Serif", 8),
    "bold": ("MS Sans Serif", 8, "bold"),
    "title": ("MS Sans Serif", 10, "bold"),
    "mono": ("Courier New", 9),
    "large": ("MS Sans Serif", 12, "bold"),
}


class RetroButton(tk.Frame):
    """A button with that classic 3D beveled look."""
    
    def __init__(self, parent, text, command=None, width=10, **kwargs):
        super().__init__(parent, bg=COLORS["bg"])
        
        self.command = command
        self.pressed = False
        
        # Outer frame for 3D effect
        self.outer = tk.Frame(self, bg=COLORS["button_light"], padx=1, pady=1)
        self.outer.pack(fill="both", expand=True)
        
        self.inner = tk.Frame(self.outer, bg=COLORS["button_shadow"], padx=1, pady=1)
        self.inner.pack(fill="both", expand=True)
        
        self.button_frame = tk.Frame(self.inner, bg=COLORS["button_face"])
        self.button_frame.pack(fill="both", expand=True)
        
        self.label = tk.Label(
            self.button_frame,
            text=text,
            font=FONTS["default"],
            bg=COLORS["button_face"],
            fg=COLORS["text"],
            padx=8,
            pady=4,
            width=width
        )
        self.label.pack()
        
        # Bind events
        for widget in [self, self.outer, self.inner, self.button_frame, self.label]:
            widget.bind("<Button-1>", self._press)
            widget.bind("<ButtonRelease-1>", self._release)
            widget.bind("<Enter>", self._enter)
            widget.bind("<Leave>", self._leave)
    
    def _press(self, event):
        self.pressed = True
        self.outer.config(bg=COLORS["button_shadow"])
        self.inner.config(bg=COLORS["button_light"])
        self.label.config(padx=9, pady=5)
    
    def _release(self, event):
        if self.pressed:
            self.pressed = False
            self.outer.config(bg=COLORS["button_light"])
            self.inner.config(bg=COLORS["button_shadow"])
            self.label.config(padx=8, pady=4)
            if self.command:
                self.command()
    
    def _enter(self, event):
        pass
    
    def _leave(self, event):
        if self.pressed:
            self.pressed = False
            self.outer.config(bg=COLORS["button_light"])
            self.inner.config(bg=COLORS["button_shadow"])
            self.label.config(padx=8, pady=4)


class RetroEntry(tk.Frame):
    """Entry field with 3D sunken effect."""
    
    def __init__(self, parent, width=20, readonly=False, **kwargs):
        super().__init__(parent, bg=COLORS["button_shadow"], padx=1, pady=1)
        
        self.inner = tk.Frame(self, bg=COLORS["button_dark"], padx=1, pady=1)
        self.inner.pack(fill="both", expand=True)
        
        state = "readonly" if readonly else "normal"
        self.entry = tk.Entry(
            self.inner,
            font=FONTS["mono"],
            bg=COLORS["input_bg"] if not readonly else COLORS["bg"],
            fg=COLORS["text"],
            width=width,
            relief="flat",
            state=state,
            readonlybackground=COLORS["bg"]
        )
        self.entry.pack(fill="both", expand=True, padx=1, pady=1)
    
    def get(self) -> str:
        return self.entry.get()
    
    def set(self, value: str):
        state = self.entry.cget("state")
        self.entry.config(state="normal")
        self.entry.delete(0, tk.END)
        self.entry.insert(0, value)
        self.entry.config(state=state)
    
    def bind_change(self, callback):
        self.entry.bind("<FocusOut>", callback)
        self.entry.bind("<Return>", callback)


class RetroListbox(tk.Frame):
    """Listbox with classic 3D sunken effect."""
    
    def __init__(self, parent, width=30, height=10, **kwargs):
        super().__init__(parent, bg=COLORS["button_shadow"], padx=1, pady=1)
        
        self.inner = tk.Frame(self, bg=COLORS["button_dark"], padx=1, pady=1)
        self.inner.pack(fill="both", expand=True)
        
        self.listbox = tk.Listbox(
            self.inner,
            font=FONTS["default"],
            bg=COLORS["window_bg"],
            fg=COLORS["text"],
            width=width,
            height=height,
            relief="flat",
            selectbackground=COLORS["selected"],
            selectforeground=COLORS["selected_text"],
            activestyle="none"
        )
        
        self.scrollbar = tk.Scrollbar(
            self.inner,
            orient="vertical",
            command=self.listbox.yview
        )
        
        self.listbox.config(yscrollcommand=self.scrollbar.set)
        
        self.scrollbar.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True)
    
    def insert(self, index, item):
        self.listbox.insert(index, item)
    
    def delete(self, first, last=None):
        self.listbox.delete(first, last)
    
    def get_selection(self) -> Optional[int]:
        selection = self.listbox.curselection()
        return selection[0] if selection else None
    
    def bind_select(self, callback):
        self.listbox.bind("<<ListboxSelect>>", callback)
    
    def bind_double_click(self, callback):
        self.listbox.bind("<Double-Button-1>", callback)


class GroupBox(tk.LabelFrame):
    """Classic group box with etched border."""
    
    def __init__(self, parent, text="", **kwargs):
        super().__init__(
            parent,
            text=text,
            font=FONTS["default"],
            bg=COLORS["bg"],
            fg=COLORS["text"],
            relief="groove",
            bd=2,
            padx=5,
            pady=5,
            **kwargs
        )


# =============================================================================
# MAIN APPLICATION WINDOW
# =============================================================================

class TaxSoftwareApp:
    """Main application class."""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("BenTax Pro - Canadian Tax Software")
        self.root.geometry("1024x768")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(True, True)
        
        # Application state
        self.tax_file: Optional[TaxFile] = None
        self.calculator: Optional[TaxCalculator] = None
        self.current_slip: Optional[Slip] = None
        self.modified = False
        
        # Build the UI
        self._create_menu()
        self._create_toolbar()
        self._create_main_layout()
        self._create_status_bar()
        
        # Create new file by default
        self._new_file()
    
    # =========================================================================
    # MENU AND TOOLBAR
    # =========================================================================
    
    def _create_menu(self):
        """Create the classic menu bar."""
        self.menubar = tk.Menu(self.root, bg=COLORS["bg"], fg=COLORS["text"])
        self.root.config(menu=self.menubar)
        
        # File menu
        file_menu = tk.Menu(self.menubar, tearoff=0, bg=COLORS["bg"])
        file_menu.add_command(label="New Tax Return", command=self._new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="Open...", command=self._open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="Save", command=self._save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="Save As...", command=self._save_file_as)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._exit)
        self.menubar.add_cascade(label="File", menu=file_menu)
        
        # Slips menu
        slips_menu = tk.Menu(self.menubar, tearoff=0, bg=COLORS["bg"])
        for slip_type, (desc, _) in SLIP_TEMPLATES.items():
            if slip_type != "T1":
                slips_menu.add_command(
                    label=f"Add {slip_type}...",
                    command=lambda st=slip_type: self._add_slip(st)
                )
        slips_menu.add_separator()
        slips_menu.add_command(label="Remove Selected Slip", command=self._remove_slip)
        self.menubar.add_cascade(label="Slips", menu=slips_menu)
        
        # Calculate menu
        calc_menu = tk.Menu(self.menubar, tearoff=0, bg=COLORS["bg"])
        calc_menu.add_command(label="Calculate Return", command=self._calculate, accelerator="F5")
        calc_menu.add_command(label="View Summary", command=self._show_summary)
        self.menubar.add_cascade(label="Calculate", menu=calc_menu)
        
        # Help menu
        help_menu = tk.Menu(self.menubar, tearoff=0, bg=COLORS["bg"])
        help_menu.add_command(label="About BenTax Pro", command=self._show_about)
        self.menubar.add_cascade(label="Help", menu=help_menu)
        
        # Keyboard shortcuts
        self.root.bind("<Control-n>", lambda e: self._new_file())
        self.root.bind("<Control-o>", lambda e: self._open_file())
        self.root.bind("<Control-s>", lambda e: self._save_file())
        self.root.bind("<F5>", lambda e: self._calculate())
    
    def _create_toolbar(self):
        """Create the toolbar with quick access buttons."""
        toolbar = tk.Frame(self.root, bg=COLORS["bg"], bd=1, relief="raised")
        toolbar.pack(side="top", fill="x")
        
        # Toolbar buttons
        buttons = [
            ("📄 New", self._new_file),
            ("📂 Open", self._open_file),
            ("💾 Save", self._save_file),
            ("|", None),
            ("➕ Add Slip", self._add_slip_dialog),
            ("➖ Remove", self._remove_slip),
            ("|", None),
            ("🔢 Calculate", self._calculate),
            ("📊 Summary", self._show_summary),
        ]
        
        for text, command in buttons:
            if text == "|":
                sep = tk.Frame(toolbar, width=2, height=24, bg=COLORS["button_shadow"])
                sep.pack(side="left", padx=4, pady=2)
            else:
                btn = RetroButton(toolbar, text=text, command=command, width=10)
                btn.pack(side="left", padx=2, pady=2)
    
    # =========================================================================
    # MAIN LAYOUT
    # =========================================================================
    
    def _create_main_layout(self):
        """Create the main application layout."""
        # Main container
        main_frame = tk.Frame(self.root, bg=COLORS["bg"])
        main_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Left panel - slip navigator
        left_panel = GroupBox(main_frame, text="Tax Slips")
        left_panel.pack(side="left", fill="y", padx=(0, 5))
        
        self.slip_list = RetroListbox(left_panel, width=25, height=20)
        self.slip_list.pack(fill="both", expand=True, pady=5)
        self.slip_list.bind_select(self._on_slip_select)
        self.slip_list.bind_double_click(self._on_slip_double_click)
        
        # Button frame for slip actions
        btn_frame = tk.Frame(left_panel, bg=COLORS["bg"])
        btn_frame.pack(fill="x", pady=5)
        
        RetroButton(btn_frame, text="Add...", command=self._add_slip_dialog, width=8).pack(side="left", padx=2)
        RetroButton(btn_frame, text="Remove", command=self._remove_slip, width=8).pack(side="left", padx=2)
        RetroButton(btn_frame, text="Edit", command=self._edit_slip, width=8).pack(side="left", padx=2)
        RetroButton(btn_frame, text="Save Slip", command=self._save_current_slip, width=10).pack(side="left", padx=2)
        
        # Right panel - slip editor
        self.right_panel = GroupBox(main_frame, text="Slip Details")
        self.right_panel.pack(side="right", fill="both", expand=True)
        
        # Create scrollable frame for slip editor
        self.editor_canvas = tk.Canvas(
            self.right_panel,
            bg=COLORS["bg"],
            highlightthickness=0
        )
        self.editor_scrollbar = tk.Scrollbar(
            self.right_panel,
            orient="vertical",
            command=self.editor_canvas.yview
        )
        self.editor_frame = tk.Frame(self.editor_canvas, bg=COLORS["bg"])
        
        self.editor_scrollbar.pack(side="right", fill="y")
        self.editor_canvas.pack(side="left", fill="both", expand=True)
        
        self.editor_canvas_window = self.editor_canvas.create_window(
            (0, 0),
            window=self.editor_frame,
            anchor="nw"
        )
        
        self.editor_frame.bind("<Configure>", self._on_editor_configure)
        self.editor_canvas.bind("<Configure>", self._on_canvas_configure)
        self.editor_canvas.configure(yscrollcommand=self.editor_scrollbar.set)
        
        # Mousewheel scrolling
        self.editor_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        
        # Entry widgets dictionary
        self.box_entries: Dict[str, RetroEntry] = {}
    
    def _on_editor_configure(self, event):
        self.editor_canvas.configure(scrollregion=self.editor_canvas.bbox("all"))
    
    def _on_canvas_configure(self, event):
        self.editor_canvas.itemconfig(self.editor_canvas_window, width=event.width)
    
    def _on_mousewheel(self, event):
        self.editor_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def _create_status_bar(self):
        """Create the status bar."""
        status_frame = tk.Frame(self.root, bg=COLORS["bg"], bd=1, relief="sunken")
        status_frame.pack(side="bottom", fill="x")
        
        self.status_label = tk.Label(
            status_frame,
            text="Ready",
            font=FONTS["default"],
            bg=COLORS["bg"],
            fg=COLORS["text"],
            anchor="w"
        )
        self.status_label.pack(side="left", padx=5)
        
        self.file_label = tk.Label(
            status_frame,
            text="No file loaded",
            font=FONTS["default"],
            bg=COLORS["bg"],
            fg=COLORS["text"],
            anchor="e"
        )
        self.file_label.pack(side="right", padx=5)
    
    def _set_status(self, message: str):
        """Update the status bar message."""
        self.status_label.config(text=message)
    
    # =========================================================================
    # FILE OPERATIONS
    # =========================================================================
    
    def _new_file(self):
        """Create a new tax file."""
        if self.modified:
            if not messagebox.askyesno("Save Changes?", 
                                       "Do you want to save changes to the current file?"):
                return
            self._save_file()
        
        self.tax_file = TaxFile(tax_year=2024)
        self.calculator = TaxCalculator(self.tax_file)
        self.modified = False
        self._refresh_slip_list()
        self._clear_editor()
        self.file_label.config(text="New Return")
        self._set_status("Created new tax return for 2024")
    
    def _open_file(self):
        """Open an existing tax file."""
        filepath = filedialog.askopenfilename(
            title="Open Tax Return",
            filetypes=[("Tax Files", "*.tax"), ("JSON Files", "*.json"), ("All Files", "*.*")],
            defaultextension=".tax"
        )
        
        if filepath:
            try:
                self.tax_file = TaxFile.load(filepath)
                self.calculator = TaxCalculator(self.tax_file)
                self.modified = False
                self._refresh_slip_list()
                self._clear_editor()
                self.file_label.config(text=os.path.basename(filepath))
                self._set_status(f"Opened {filepath}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open file:\n{e}")
    
    def _save_file(self):
        """Save the current tax file."""
        if not self.tax_file:
            return
        
        if not self._commit_all_entries():
            return
        
        if not self.tax_file.filename:
            self._save_file_as()
        else:
            try:
                self.tax_file.save(self.tax_file.filename)
                self.modified = False
                self._set_status(f"Saved {self.tax_file.filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file:\n{e}")
    
    def _save_file_as(self):
        """Save the tax file with a new name."""
        if not self.tax_file:
            return
        
        if not self._commit_all_entries():
            return
        
        filepath = filedialog.asksaveasfilename(
            title="Save Tax Return As",
            filetypes=[("Tax Files", "*.tax"), ("JSON Files", "*.json")],
            defaultextension=".tax"
        )
        
        if filepath:
            try:
                self.tax_file.save(filepath)
                self.modified = False
                self.file_label.config(text=os.path.basename(filepath))
                self._set_status(f"Saved {filepath}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file:\n{e}")
    
    def _exit(self):
        """Exit the application."""
        if self.modified:
            result = messagebox.askyesnocancel(
                "Save Changes?",
                "Do you want to save changes before exiting?"
            )
            if result is None:  # Cancel
                return
            if result:  # Yes
                self._save_file()
        self.root.destroy()
    
    # =========================================================================
    # SLIP MANAGEMENT
    # =========================================================================
    
    def _refresh_slip_list(self):
        """Refresh the slip list display."""
        self.slip_list.delete(0, tk.END)
        
        if not self.tax_file:
            return
        
        # Add T1 first
        self.slip_list.insert(tk.END, "📋 T1 - Income Tax Return")
        
        # Add other slips by type
        for slip_type in ["T4", "T4A", "T5", "T2202", "RRSP"]:
            slips = self.tax_file.get_slips(slip_type)
            for i, slip in enumerate(slips):
                issuer = slip.issuer or "Unknown"
                self.slip_list.insert(tk.END, f"  📄 {slip_type} - {issuer}")
    
    def _on_slip_select(self, event):
        """Handle slip selection."""
        selection = self.slip_list.get_selection()
        if selection is None:
            return
        
        slip = self._get_slip_by_index(selection)
        if slip:
            self.current_slip = slip
    
    def _on_slip_double_click(self, event):
        """Handle double-click on a slip."""
        self._edit_slip()
    
    def _edit_slip(self):
        """Edit the selected slip."""
        selection = self.slip_list.get_selection()
        if selection is None:
            return
        
        if not self._commit_all_entries():
            return
        
        slip = self._get_slip_by_index(selection)
        if slip:
            self.current_slip = slip
            self._load_slip_into_editor(slip)
    
    def _get_slip_by_index(self, index: int) -> Optional[Slip]:
        """Get a slip by its list index."""
        if not self.tax_file:
            return None
        
        if index == 0:
            return self.tax_file.t1
        
        current_idx = 1
        for slip_type in ["T4", "T4A", "T5", "T2202", "RRSP"]:
            slips = self.tax_file.get_slips(slip_type)
            for slip in slips:
                if current_idx == index:
                    return slip
                current_idx += 1
        
        return None
    
    def _add_slip_dialog(self):
        """Show dialog to add a new slip."""
        if not self.tax_file:
            return
        
        # Create a simple dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Tax Slip")
        dialog.geometry("320x240")
        dialog.configure(bg=COLORS["bg"])
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(
            dialog,
            text="Select slip type:",
            font=FONTS["bold"],
            bg=COLORS["bg"]
        ).pack(pady=10)
        
        grid_frame = tk.Frame(dialog, bg=COLORS["bg"])
        grid_frame.pack(padx=10, pady=5)
        
        slip_types = ["T4", "T4A", "T5", "T2202", "RRSP"]
        columns = 3
        
        def add_slip_type(slip_type: str):
            issuer = simpledialog.askstring(
                "Issuer",
                f"Enter the issuer name for this {slip_type}:",
                parent=dialog
            )
            if issuer:
                self._add_slip(slip_type, issuer)
                dialog.destroy()
        
        for idx, slip_type in enumerate(slip_types):
            row = idx // columns
            col = idx % columns
            btn = RetroButton(
                grid_frame,
                text=slip_type,
                command=lambda st=slip_type: add_slip_type(st),
                width=8
            )
            btn.grid(row=row, column=col, padx=5, pady=5)
        
        btn_frame = tk.Frame(dialog, bg=COLORS["bg"])
        btn_frame.pack(pady=10)
        RetroButton(btn_frame, text="Cancel", command=dialog.destroy, width=8).pack(side="left", padx=5)
    
    def _add_slip(self, slip_type: str, issuer: str = ""):
        """Add a new slip."""
        if not self.tax_file:
            return
        
        if not issuer:
            issuer = simpledialog.askstring(
                "Issuer",
                f"Enter the issuer name for this {slip_type}:"
            )
            if not issuer:
                return
        
        try:
            slip = self.tax_file.add_slip(slip_type, issuer=issuer)
            self.modified = True
            self._refresh_slip_list()
            self._set_status(f"Added {slip_type} from {issuer}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to add slip:\n{e}")
    
    def _remove_slip(self):
        """Remove the selected slip."""
        selection = self.slip_list.get_selection()
        if selection is None or selection == 0:  # Can't remove T1
            messagebox.showinfo("Cannot Remove", "Please select a slip to remove (not the T1).")
            return
        
        if not messagebox.askyesno("Confirm", "Are you sure you want to remove this slip?"):
            return
        
        # Find and remove the slip
        current_idx = 1
        for slip_type in ["T4", "T4A", "T5", "T2202", "RRSP"]:
            slips = self.tax_file.get_slips(slip_type)
            for i, slip in enumerate(slips):
                if current_idx == selection:
                    self.tax_file.remove_slip(slip_type, i)
                    self.modified = True
                    self._refresh_slip_list()
                    self._clear_editor()
                    self._set_status(f"Removed {slip_type}")
                    return
                current_idx += 1
    
    # =========================================================================
    # SLIP EDITOR
    # =========================================================================
    
    def _clear_editor(self):
        """Clear the slip editor."""
        for widget in self.editor_frame.winfo_children():
            widget.destroy()
        self.box_entries.clear()
        self.current_slip = None
        self.right_panel.config(text="Slip Details")
    
    def _load_slip_into_editor(self, slip: Slip):
        """Load a slip into the editor."""
        self._clear_editor()
        self.right_panel.config(text=f"{slip.slip_type} - {slip.description}")
        
        # Header info
        header_frame = tk.Frame(self.editor_frame, bg=COLORS["bg"])
        header_frame.pack(fill="x", padx=10, pady=10)
        
        if slip.slip_type != "T1":
            tk.Label(
                header_frame,
                text=f"Issuer: {slip.issuer}",
                font=FONTS["bold"],
                bg=COLORS["bg"]
            ).pack(anchor="w")
        
        tk.Label(
            header_frame,
            text=f"Tax Year: {slip.year}",
            font=FONTS["default"],
            bg=COLORS["bg"]
        ).pack(anchor="w")
        
        # Separator
        tk.Frame(self.editor_frame, height=2, bg=COLORS["border"]).pack(fill="x", padx=10, pady=5)
        
        # Create box entries
        boxes_frame = tk.Frame(self.editor_frame, bg=COLORS["bg"])
        boxes_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Sort boxes by number for display
        sorted_boxes = sorted(slip.boxes.items(), key=lambda x: self._sort_key(x[0]))
        
        for i, (box_num, box) in enumerate(sorted_boxes):
            row_frame = tk.Frame(boxes_frame, bg=COLORS["bg"])
            row_frame.pack(fill="x", pady=2)
            
            # Box number
            num_label = tk.Label(
                row_frame,
                text=f"Box {box_num}:",
                font=FONTS["bold"],
                bg=COLORS["bg"],
                width=12,
                anchor="w"
            )
            num_label.pack(side="left")
            
            # Box name
            name_label = tk.Label(
                row_frame,
                text=box.name[:40],
                font=FONTS["default"],
                bg=COLORS["bg"],
                width=40,
                anchor="w"
            )
            name_label.pack(side="left", padx=5)
            
            # Value entry
            entry = RetroEntry(row_frame, width=15, readonly=box.readonly)
            entry.pack(side="right", padx=5)
            entry.set(f"{box.value:.2f}")
            
            if not box.readonly:
                entry.bind_change(lambda e, bn=box_num: self._on_box_change(bn))
            
            self.box_entries[box_num] = entry
            
            # Source indicator
            if box.source:
                source_indicator = tk.Label(
                    row_frame,
                    text="[auto]",
                    font=FONTS["default"],
                    bg=COLORS["bg"],
                    fg=COLORS["teal"]
                )
                source_indicator.pack(side="right")
    
    def _sort_key(self, box_num: str):
        """Sort key for box numbers."""
        try:
            return (0, int(box_num))
        except ValueError:
            return (1, box_num)
    
    def _on_box_change(self, box_num: str):
        """Handle when a box value changes."""
        self._commit_entry(box_num)

    def _commit_entry(self, box_num: str, show_warning: bool = True) -> bool:
        """Commit a single entry to the current slip."""
        if not self.current_slip:
            return True
        
        entry = self.box_entries.get(box_num)
        if not entry:
            return True
        
        box = self.current_slip.boxes.get(box_num)
        if not box or box.readonly:
            return True
        
        try:
            raw_value = entry.get().strip()
            value = Decimal("0.00") if raw_value == "" else Decimal(raw_value.replace(",", "").replace("$", ""))
            self.current_slip.set_box(box_num, value)
            self.modified = True
            entry.set(f"{value:.2f}")
            return True
        except InvalidOperation:
            # Reset to previous value
            entry.set(f"{self.current_slip.get_box(box_num):.2f}")
            if show_warning:
                messagebox.showwarning("Invalid Input", "Please enter a valid number.")
            return False

    def _commit_all_entries(self) -> bool:
        """Commit all editable entries to the current slip."""
        if not self.current_slip:
            return True
        
        for box_num in list(self.box_entries.keys()):
            if not self._commit_entry(box_num, show_warning=True):
                return False
        
        return True

    def _save_current_slip(self):
        """Commit the current slip's entries to memory."""
        if not self.current_slip:
            selection = self.slip_list.get_selection()
            if selection is None:
                messagebox.showinfo("No Slip Selected", "Please select a slip to save.")
                return
            slip = self._get_slip_by_index(selection)
            if not slip:
                messagebox.showinfo("No Slip Selected", "Please select a slip to save.")
                return
            self.current_slip = slip
        
        if not self._commit_all_entries():
            return
        
        slip_type = self.current_slip.slip_type
        issuer = self.current_slip.issuer or ""
        suffix = f" - {issuer}" if issuer and slip_type != "T1" else ""
        self._set_status(f"Saved {slip_type}{suffix} in memory")
    
    # =========================================================================
    # CALCULATIONS
    # =========================================================================
    
    def _calculate(self):
        """Calculate the tax return."""
        if not self.tax_file or not self.calculator:
            return
        
        if not self._commit_all_entries():
            return
        
        self._set_status("Calculating...")
        self.root.update()
        
        try:
            self.calculator.auto_populate_all()
            self.modified = True
            
            # Refresh display if viewing T1
            if self.current_slip and self.current_slip.slip_type == "T1":
                self._load_slip_into_editor(self.current_slip)
            
            self._set_status("Calculation complete!")
            self._show_summary()
        except Exception as e:
            messagebox.showerror("Calculation Error", f"An error occurred:\n{e}")
            self._set_status("Calculation failed")
    
    def _show_summary(self):
        """Show a summary of the tax return."""
        if not self.tax_file or not self.calculator:
            return
        
        summary = self.calculator.get_summary()
        
        # Create summary dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Tax Return Summary")
        dialog.geometry("400x350")
        dialog.configure(bg=COLORS["bg"])
        dialog.transient(self.root)
        
        # Title
        title_frame = tk.Frame(dialog, bg=COLORS["title_bar"])
        title_frame.pack(fill="x")
        tk.Label(
            title_frame,
            text="📊 Tax Return Summary - 2024",
            font=FONTS["large"],
            bg=COLORS["title_bar"],
            fg=COLORS["title_text"],
            pady=10
        ).pack()
        
        # Summary content
        content_frame = tk.Frame(dialog, bg=COLORS["bg"], padx=20, pady=20)
        content_frame.pack(fill="both", expand=True)
        
        for label, value in summary.items():
            row = tk.Frame(content_frame, bg=COLORS["bg"])
            row.pack(fill="x", pady=3)
            
            tk.Label(
                row,
                text=label + ":",
                font=FONTS["default"],
                bg=COLORS["bg"],
                anchor="w",
                width=20
            ).pack(side="left")
            
            # Color code the refund/owing
            color = COLORS["text"]
            if label == "Refund/Owing":
                color = COLORS["green_positive"] if value >= 0 else COLORS["red_negative"]
            
            tk.Label(
                row,
                text=f"${value:,.2f}",
                font=FONTS["mono"],
                bg=COLORS["bg"],
                fg=color,
                anchor="e",
                width=15
            ).pack(side="right")
        
        # Result message
        result_frame = tk.Frame(dialog, bg=COLORS["bg"], pady=10)
        result_frame.pack(fill="x")
        
        refund_owing = summary.get("Refund/Owing", Decimal("0"))
        if refund_owing >= 0:
            msg = f"🎉 You have a refund of ${refund_owing:,.2f}!"
            color = COLORS["green_positive"]
        else:
            msg = f"💰 You owe ${abs(refund_owing):,.2f}"
            color = COLORS["red_negative"]
        
        tk.Label(
            result_frame,
            text=msg,
            font=FONTS["large"],
            bg=COLORS["bg"],
            fg=color
        ).pack()
        
        # Close button
        RetroButton(dialog, text="OK", command=dialog.destroy, width=10).pack(pady=10)
    
    def _show_about(self):
        """Show the about dialog."""
        dialog = tk.Toplevel(self.root)
        dialog.title("About BenTax Pro")
        dialog.geometry("400x300")
        dialog.configure(bg=COLORS["bg"])
        dialog.transient(self.root)
        dialog.resizable(False, False)
        
        # Logo area
        logo_frame = tk.Frame(dialog, bg=COLORS["title_bar"], height=60)
        logo_frame.pack(fill="x")
        logo_frame.pack_propagate(False)
        
        tk.Label(
            logo_frame,
            text="💼 BenTax Pro",
            font=("MS Sans Serif", 16, "bold"),
            bg=COLORS["title_bar"],
            fg=COLORS["title_text"]
        ).pack(expand=True)
        
        # Info
        info_frame = tk.Frame(dialog, bg=COLORS["bg"], padx=20, pady=20)
        info_frame.pack(fill="both", expand=True)
        
        info_text = """
BenTax Pro
Version 1.0

The premier tax preparation software
with that classic 90s feel!

Features:
• T1 Personal Income Tax Return
• Support for T4, T4A, T5 slips
• RRSP contribution tracking
• Auto-calculation of all fields
• Federal & Provincial tax calculation

© 1998-2024 BenTax Software Inc.
"Making Taxes Tolerable Since '98"
        """
        
        tk.Label(
            info_frame,
            text=info_text,
            font=FONTS["default"],
            bg=COLORS["bg"],
            justify="center"
        ).pack()
        
        RetroButton(dialog, text="OK", command=dialog.destroy, width=10).pack(pady=10)


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    root = tk.Tk()
    
    # Try to set Windows 95 style if on Windows
    try:
        root.tk.call('tk', 'scaling', 1.0)
    except:
        pass
    
    app = TaxSoftwareApp(root)
    root.protocol("WM_DELETE_WINDOW", app._exit)
    root.mainloop()


if __name__ == "__main__":
    main()
