import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas as rl_canvas
except ImportError:  # pragma: no cover
    rl_canvas = None
    letter = None


class TaxApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("BenTax")
        self.root.configure(bg="light gray")
        self.root.withdraw()
        self.t4_records: list[dict] = []
        self.dialog_open = False
        self.taxpayer_info = {
            "first_name": "",
            "last_name": "",
            "sin": "",
            "tax_year": "",
        }
        self.taxpayer_errors: dict[str, tk.Label] = {}
        self.last_file_path = self._load_last_file_path()

        self._build_menu()
        self._build_header()
        self._build_body()
        self._validate_taxpayer_info()
        self._refresh_list()
        self.root.bind("<KeyPress-a>", self._handle_add_shortcut)
        self.root.bind("<KeyPress-A>", self._handle_add_shortcut)
        self.root.bind("<KeyPress-e>", self._handle_edit_shortcut)
        self.root.bind("<KeyPress-E>", self._handle_edit_shortcut)
        self.root.bind("<KeyPress-s>", self._handle_save_shortcut)
        self.root.bind("<KeyPress-S>", self._handle_save_shortcut)
        self.root.bind("<KeyPress-p>", self._handle_print_shortcut)
        self.root.bind("<KeyPress-P>", self._handle_print_shortcut)
        self._show_welcome_dialog()

    def _build_menu(self) -> None:
        menu_bar = tk.Menu(self.root, bg="light gray", fg="black", tearoff=0)
        file_menu = tk.Menu(menu_bar, tearoff=0, bg="light gray", fg="black")
        file_menu.add_command(label="Open File", command=self.open_file)
        file_menu.add_command(label="Save File", command=self.save_file)
        file_menu.add_command(label="Print File", command=self.print_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menu_bar.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menu_bar)

    def _load_last_file_path(self) -> str:
        config_path = self._get_config_path()
        if not os.path.exists(config_path):
            return ""
        try:
            with open(config_path, "r", encoding="utf-8") as file_handle:
                payload = json.load(file_handle)
        except (OSError, json.JSONDecodeError):
            return ""
        if not isinstance(payload, dict):
            return ""
        return str(payload.get("last_file_path", ""))

    def _save_last_file_path(self, file_path: str) -> None:
        config_path = self._get_config_path()
        payload = {"last_file_path": file_path}
        try:
            with open(config_path, "w", encoding="utf-8") as file_handle:
                json.dump(payload, file_handle, indent=2)
        except OSError:
            pass

    def _get_config_path(self) -> str:
        return os.path.join(os.path.dirname(__file__), ".bentax_config.json")

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg="light gray", bd=2, relief="ridge")
        header.pack(fill="x", padx=8, pady=8)

        title = tk.Label(
            header,
            text="BenTax",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 12, "bold"),
        )
        title.pack(side="left", padx=8, pady=6)

        open_btn = tk.Button(
            header,
            text="Open File",
            width=12,
            relief="raised",
            command=self.open_file,
        )
        open_btn.pack(side="right", padx=6, pady=6)

        print_btn = tk.Button(
            header,
            text="Print File",
            width=12,
            relief="raised",
            command=self.print_file,
        )
        print_btn.pack(side="right", padx=6, pady=6)

        save_btn = tk.Button(
            header,
            text="Save File",
            width=12,
            relief="raised",
            command=self.save_file,
        )
        save_btn.pack(side="right", padx=6, pady=6)

    def _build_body(self) -> None:
        body = tk.Frame(self.root, bg="light gray")
        body.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        left_panel = tk.Frame(body, bg="light gray", bd=2, relief="ridge")
        left_panel.pack(side="left", fill="y", padx=(0, 8), pady=8)

        add_btn = tk.Button(
            left_panel,
            text="Add Slip",
            width=16,
            height=2,
            relief="raised",
            command=self.open_add_document_dialog,
        )
        add_btn.pack(padx=10, pady=10)

        edit_btn = tk.Button(
            left_panel,
            text="Edit Slip",
            width=16,
            height=2,
            relief="raised",
            command=self.open_edit_document_dialog,
        )
        edit_btn.pack(padx=10, pady=(0, 10))

        delete_btn = tk.Button(
            left_panel,
            text="Delete Slip",
            width=16,
            height=2,
            relief="raised",
            command=self.delete_selected_document,
        )
        delete_btn.pack(padx=10, pady=(0, 10))

        right_panel = tk.Frame(body, bg="light gray", bd=2, relief="ridge")
        right_panel.pack(side="right", fill="both", expand=True, pady=8)

        info_panel = tk.Frame(right_panel, bg="light gray")
        info_panel.pack(fill="x", padx=8, pady=(8, 4))

        info_title = tk.Label(
            info_panel,
            text="Taxpayer Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        info_title.grid(row=0, column=0, columnspan=8, sticky="w", pady=(0, 6))

        self.first_name_entry = tk.Entry(info_panel, width=16)
        self.last_name_entry = tk.Entry(info_panel, width=16)
        self.sin_entry = tk.Entry(info_panel, width=12)
        self.tax_year_entry = tk.Entry(info_panel, width=6)

        def add_info_column(col: int, label_text: str, entry: tk.Entry, key: str) -> None:
            label = tk.Label(info_panel, text=label_text, bg="light gray", anchor="w")
            label.grid(row=1, column=col, sticky="w", padx=(0, 6), pady=(0, 2))
            entry.grid(row=2, column=col, sticky="w", padx=(0, 6))
            error_label = tk.Label(info_panel, text="", fg="red", bg="light gray", anchor="w")
            error_label.grid(row=3, column=col, sticky="w", padx=(0, 6), pady=(2, 0))
            self.taxpayer_errors[key] = error_label

        add_info_column(0, "First name", self.first_name_entry, "first_name")
        add_info_column(1, "Last name", self.last_name_entry, "last_name")
        add_info_column(2, "SIN", self.sin_entry, "sin")
        add_info_column(3, "Tax year", self.tax_year_entry, "tax_year")

        self.first_name_entry.bind("<KeyRelease>", self._validate_taxpayer_info)
        self.last_name_entry.bind("<KeyRelease>", self._validate_taxpayer_info)
        self.sin_entry.bind("<KeyRelease>", self._validate_taxpayer_info)
        self.tax_year_entry.bind("<KeyRelease>", self._validate_taxpayer_info)
        self._bind_autocapitalize(self.first_name_entry)
        self._bind_autocapitalize(self.last_name_entry)

        list_label = tk.Label(
            right_panel,
            text="Slips",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        list_label.pack(anchor="w", padx=8, pady=(8, 4))

        self.t4_list = tk.Listbox(
            right_panel,
            height=14,
            bg="white",
            fg="black",
            relief="sunken",
            bd=2,
        )
        self.t4_list.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.t4_list.bind("<Double-Button-1>", self.open_edit_document_dialog)

    def _validate_taxpayer_info(self, _event: tk.Event | None = None) -> None:
        first_name = self.first_name_entry.get().strip()
        last_name = self.last_name_entry.get().strip()
        sin = self.sin_entry.get().strip()
        tax_year = self.tax_year_entry.get().strip()

        self.taxpayer_info = {
            "first_name": first_name,
            "last_name": last_name,
            "sin": sin,
            "tax_year": tax_year,
        }

        self.taxpayer_errors["first_name"].config(
            text="" if first_name else "Required"
        )
        self.taxpayer_errors["last_name"].config(
            text="" if last_name else "Required"
        )
        self.taxpayer_errors["sin"].config(
            text="" if (sin.isdigit() and len(sin) == 9) else "9 digits"
        )
        self.taxpayer_errors["tax_year"].config(
            text="" if (tax_year.isdigit() and len(tax_year) == 4) else "4 digits"
        )

    def _bind_autocapitalize(self, entry: tk.Entry) -> None:
        def on_focus_out(_event: tk.Event) -> None:
            current = entry.get()
            if not current:
                return
            uppercased = current.upper()
            if uppercased != current:
                entry.delete(0, tk.END)
                entry.insert(0, uppercased)

        entry.bind("<FocusOut>", on_focus_out, add="+")

    def _bind_two_decimal_format(self, entry: tk.Entry) -> None:
        def on_focus_out(_event: tk.Event) -> None:
            raw = entry.get().strip()
            if not raw:
                return
            try:
                value = float(raw.replace(",", ""))
            except ValueError:
                return
            entry.delete(0, tk.END)
            entry.insert(0, f"{value:.2f}")

        entry.bind("<FocusOut>", on_focus_out, add="+")

    def _reset_session(self) -> None:
        self.t4_records = []
        self.taxpayer_info = {
            "first_name": "",
            "last_name": "",
            "sin": "",
            "tax_year": "",
        }
        self.first_name_entry.delete(0, tk.END)
        self.last_name_entry.delete(0, tk.END)
        self.sin_entry.delete(0, tk.END)
        self.tax_year_entry.delete(0, tk.END)
        self._validate_taxpayer_info()
        self._refresh_list()

    def _show_welcome_dialog(self) -> None:
        if self.dialog_open:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Welcome to BenTax")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        self.dialog_open = True

        def close_dialog() -> None:
            if self.dialog_open:
                self.dialog_open = False
            dialog.destroy()
            self.root.deiconify()

        label = tk.Label(
            dialog,
            text="Welcome to BenTax",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 11, "bold"),
        )
        label.pack(padx=12, pady=(12, 6))

        sublabel = tk.Label(
            dialog,
            text="Would you like to load a file or start a new file?",
            bg="light gray",
            fg="black",
        )
        sublabel.pack(padx=12, pady=(0, 10))

        if self.last_file_path:
            last_label = tk.Label(
                dialog,
                text=f"Last file: {self.last_file_path}",
                bg="light gray",
                fg="black",
                wraplength=360,
                justify="left",
            )
            last_label.pack(padx=12, pady=(0, 8))

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.pack(pady=(0, 12))

        def on_load() -> None:
            close_dialog()
            self.open_file()

        def on_load_last() -> None:
            close_dialog()
            self._open_last_file()

        def on_new() -> None:
            close_dialog()
            self._reset_session()

        dialog.protocol("WM_DELETE_WINDOW", on_new)

        if self.last_file_path:
            load_last_btn = tk.Button(
                btn_frame, text="Load Last File", width=14, command=on_load_last
            )
            load_last_btn.pack(side="left", padx=6)

        load_btn = tk.Button(btn_frame, text="Load File", width=14, command=on_load)
        load_btn.pack(side="left", padx=6)
        new_btn = tk.Button(btn_frame, text="Start New File", width=14, command=on_new)
        new_btn.pack(side="left", padx=6)

    def _refresh_list(self) -> None:
        self.t4_list.delete(0, tk.END)
        if not self.t4_records:
            self.t4_list.insert(tk.END, "No slips added.")
            return
        for record in self.t4_records:
            doc_type = record.get("doc_type", "T4")
            if doc_type == "T4A":
                payer = record.get("payer_name", "Unknown Payer")
                self.t4_list.insert(tk.END, f"T4A - {payer}")
            elif doc_type == "T5":
                payer = record.get("payer_name", "Unknown Payer")
                self.t4_list.insert(tk.END, f"T5 - {payer}")
            elif doc_type == "T4AP":
                self.t4_list.insert(tk.END, "T4A(P)")
            elif doc_type == "T2202":
                institution = record.get("institution_name", "Unknown Institution")
                self.t4_list.insert(tk.END, f"T2202 - {institution}")
            elif doc_type == "T1":
                self.t4_list.insert(tk.END, "T1 - Tax Return")
            elif doc_type == "CHARITY":
                charity = record.get("charity_name", "Unknown Charity")
                self.t4_list.insert(tk.END, f"Charitable Donation - {charity}")
            elif doc_type == "T4AOAS":
                payer = record.get("payer_name", "Unknown Payer")
                self.t4_list.insert(tk.END, f"T4A(OAS) - {payer}")
            elif doc_type == "T1032":
                self.t4_list.insert(tk.END, "T1032")
            elif doc_type == "RC62":
                self.t4_list.insert(tk.END, "RC62")
            elif doc_type == "T4E":
                payer = record.get("payer_name", "Unknown Payer")
                self.t4_list.insert(tk.END, f"T4E - {payer}")
            elif doc_type == "SCHED3":
                self.t4_list.insert(tk.END, "Schedule 3")
            elif doc_type == "T3":
                payer = record.get("payer_name", "Unknown Payer")
                self.t4_list.insert(tk.END, f"T3 - {payer}")
            elif doc_type == "T5013":
                payer = record.get("payer_name", "Unknown Payer")
                self.t4_list.insert(tk.END, f"T5013 - {payer}")
            elif doc_type == "FW12100":
                self.t4_list.insert(tk.END, "Federal Worksheet - Line 12100")
            else:
                employer = record.get("employer_name", "Unknown Employer")
                income = record.get("employment_income", 0.0)
                self.t4_list.insert(
                    tk.END, f"T4 - {employer} - Employment Income: ${income:,.2f}"
                )

    def _handle_add_shortcut(self, _event: tk.Event) -> None:
        if self.dialog_open:
            return
        focused = self.root.focus_get()
        if isinstance(focused, tk.Entry) or isinstance(focused, tk.Text):
            return
        self.open_add_document_dialog()

    def _handle_edit_shortcut(self, _event: tk.Event) -> None:
        if self.dialog_open:
            return
        focused = self.root.focus_get()
        if isinstance(focused, tk.Entry) or isinstance(focused, tk.Text):
            return
        self.open_edit_document_dialog()

    def _handle_save_shortcut(self, _event: tk.Event) -> None:
        if self.dialog_open:
            return
        focused = self.root.focus_get()
        if isinstance(focused, tk.Entry) or isinstance(focused, tk.Text):
            return
        self.save_file()

    def _handle_print_shortcut(self, _event: tk.Event) -> None:
        if self.dialog_open:
            return
        focused = self.root.focus_get()
        if isinstance(focused, tk.Entry) or isinstance(focused, tk.Text):
            return
        self.print_file()

    def _setup_dialog(self, dialog: tk.Toplevel) -> callable:
        self.dialog_open = True

        def close_dialog() -> None:
            if self.dialog_open:
                self.dialog_open = False
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        dialog.bind("<Escape>", lambda _event: close_dialog())
        return close_dialog

    def open_add_document_dialog(self) -> None:
        if self.dialog_open:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Slip")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        label = tk.Label(dialog, text="Select slip type:", bg="light gray")
        label.grid(row=0, column=0, columnspan=2, padx=8, pady=(10, 6), sticky="w")

        select_frame = tk.Frame(dialog, bg="light gray")
        select_frame.grid(row=1, column=0, columnspan=2, padx=8, pady=(0, 10), sticky="w")

        def open_t4() -> None:
            close_dialog()
            self._open_t4_dialog()

        def open_t4a() -> None:
            close_dialog()
            self._open_t4a_dialog()

        def open_t5() -> None:
            close_dialog()
            self._open_t5_dialog()

        def open_t4ap() -> None:
            close_dialog()
            self._open_t4ap_dialog()

        def open_t2202() -> None:
            close_dialog()
            self._open_t2202_dialog()

        def open_t1() -> None:
            if any(record.get("doc_type") == "T1" for record in self.t4_records):
                messagebox.showinfo(
                    "T1 Already Exists", "Only one T1 slip can be added."
                )
                return
            close_dialog()
            self._open_t1_dialog()

        def open_charity() -> None:
            close_dialog()
            self._open_charity_dialog()

        def open_t4a_oas() -> None:
            close_dialog()
            self._open_t4a_oas_dialog()

        def open_t1032() -> None:
            close_dialog()
            self._open_t1032_dialog()

        def open_rc62() -> None:
            close_dialog()
            self._open_rc62_dialog()

        def open_t4e() -> None:
            close_dialog()
            self._open_t4e_dialog()

        def open_schedule3() -> None:
            close_dialog()
            self._open_schedule3_dialog()

        def open_t3() -> None:
            close_dialog()
            self._open_t3_dialog()

        def open_t5013() -> None:
            close_dialog()
            self._open_t5013_dialog()

        search_entry = tk.Entry(select_frame, width=70)
        search_entry.grid(row=0, column=0, sticky="w")
        search_entry.focus_set()

        listbox = tk.Listbox(select_frame, height=6, width=70)
        listbox.grid(row=1, column=0, sticky="w", pady=(6, 0))

        slip_options = [
            ("T1: Income Tax and Benefit Return", open_t1),
            ("RC62: Universal Child Care Benefit Statement", open_rc62),
            ("Schedule 3", open_schedule3),
            ("T3", open_t3),
            ("T1032", open_t1032),
            ("T2202: Tuition and Enrolment Certificate", open_t2202),
            ("Charitable Donation", open_charity),
            ("T4: Statement of Remuneration Paid", open_t4),
            (
                "T4A: Statement of Pension, Retirement, Annuity, and Other Income",
                open_t4a,
            ),
            ("T4A(OAS): Statement of Old Age Security", open_t4a_oas),
            ("T4A(P): Statement of Canada Pension Plan Benefits", open_t4ap),
            ("T4E: Statement of Employment Insurance and Other Benefits", open_t4e),
            ("T5013", open_t5013),
            ("T5: Statement of Investment Income", open_t5),
        ]
        if any(record.get("doc_type") == "T1" for record in self.t4_records):
            slip_options = [
                (label, handler)
                for label, handler in slip_options
                if not label.startswith("T1:")
            ]

        def refresh_list(query: str = "") -> None:
            listbox.delete(0, tk.END)
            normalized = query.strip().upper()
            for label_text, _handler in slip_options:
                if not normalized or normalized in label_text.upper():
                    listbox.insert(tk.END, label_text)

        def on_search_change(_event: tk.Event) -> None:
            refresh_list(search_entry.get())

        def open_selected() -> None:
            selection = listbox.curselection()
            if not selection:
                return
            chosen = listbox.get(selection[0])
            for label_text, handler in slip_options:
                if label_text == chosen:
                    handler()
                    return

        def on_listbox_select(_event: tk.Event) -> None:
            open_selected()

        def on_enter_key(_event: tk.Event) -> None:
            if listbox.size() == 1:
                listbox.selection_clear(0, tk.END)
                listbox.selection_set(0)
            open_selected()

        def on_down_key(_event: tk.Event) -> str:
            if listbox.size() == 0:
                return "break"
            selection = listbox.curselection()
            if selection:
                next_index = min(selection[0] + 1, listbox.size() - 1)
            else:
                next_index = 0
            listbox.selection_clear(0, tk.END)
            listbox.selection_set(next_index)
            listbox.activate(next_index)
            listbox.see(next_index)
            return "break"

        def on_up_key(_event: tk.Event) -> str:
            if listbox.size() == 0:
                return "break"
            selection = listbox.curselection()
            if selection:
                next_index = max(selection[0] - 1, 0)
            else:
                next_index = 0
            listbox.selection_clear(0, tk.END)
            listbox.selection_set(next_index)
            listbox.activate(next_index)
            listbox.see(next_index)
            return "break"

        search_entry.bind("<KeyRelease>", on_search_change)
        search_entry.bind("<Return>", on_enter_key)
        search_entry.bind("<Down>", on_down_key)
        search_entry.bind("<Up>", on_up_key)
        listbox.bind("<Double-Button-1>", on_listbox_select)
        listbox.bind("<Return>", on_enter_key)
        listbox.bind("<Down>", on_down_key)
        listbox.bind("<Up>", on_up_key)
        refresh_list()

        cancel_btn = tk.Button(dialog, text="Cancel", width=10, command=close_dialog)
        cancel_btn.grid(row=2, column=0, columnspan=2, pady=(0, 10))

    def _open_t4_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T4" if is_edit else "Add T4")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header_text = "T4 Information"
        header = tk.Label(
            dialog,
            text=header_text,
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        fields = [
            ("Employer's name", "employer_name"),
            ("Employment income (box 14)", "employment_income"),
            ("Commissions (box 42)", "commissions"),
            ("Income tax deducted (box 22)", "income_tax_deducted"),
            ("Employee's CPP contributions (box 16)", "cpp_contributions"),
            ("EI insurable earnings (box 24)", "ei_insurable_earnings"),
            ("Employee's EI premiums (box 18)", "ei_premiums"),
            ("CPP/QPP pensionable earnings (box 26)", "cpp_qpp_pensionable"),
            ("Union dues (box 44)", "union_dues"),
        ]

        entries: dict[str, tk.Entry] = {}
        error_labels: dict[str, tk.Label] = {}
        numeric_keys = {
            "employment_income",
            "commissions",
            "income_tax_deducted",
            "cpp_contributions",
            "ei_insurable_earnings",
            "ei_premiums",
            "cpp_qpp_pensionable",
            "union_dues",
        }
        for row, (label_text, key) in enumerate(fields, start=1):
            label = tk.Label(dialog, text=label_text, bg="light gray", anchor="w")
            label.grid(row=row, column=0, sticky="w", padx=8, pady=4)
            entry = tk.Entry(dialog, width=28)
            entry.grid(row=row, column=1, padx=8, pady=4)
            if key in numeric_keys:
                error_label = tk.Label(
                    dialog, text="", fg="red", bg="light gray", anchor="w"
                )
                error_label.grid(row=row, column=2, sticky="w", padx=(0, 8), pady=4)
                error_labels[key] = error_label
                self._bind_two_decimal_format(entry)
            else:
                self._bind_autocapitalize(entry)
            if is_edit:
                existing_value = self.t4_records[index].get(key, "")
                if isinstance(existing_value, (int, float)):
                    entry.insert(0, f"{existing_value:.2f}")
                else:
                    entry.insert(0, str(existing_value))
            entries[key] = entry

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=len(fields) + 1, column=0, columnspan=2, pady=10)

        def is_number(value: str) -> bool:
            if not value.strip():
                return True
            try:
                float(value)
                return True
            except ValueError:
                return False

        def validate_field(key: str) -> None:
            if key not in numeric_keys:
                return
            value = entries[key].get()
            if is_number(value):
                error_labels[key].config(text="")
            else:
                error_labels[key].config(text="Enter a number")

        last_income_value = (
            entries["employment_income"].get().strip()
            if "employment_income" in entries
            else ""
        )
        auto_fill_enabled = {
            "cpp_qpp_pensionable": True,
            "ei_insurable_earnings": True,
        }

        def on_income_change(_event: tk.Event) -> None:
            nonlocal last_income_value
            current = entries["employment_income"].get()
            validate_field("employment_income")
            for target_key in ("cpp_qpp_pensionable", "ei_insurable_earnings"):
                target_entry = entries[target_key]
                target_value = target_entry.get()
                if (
                    auto_fill_enabled.get(target_key, False)
                    and (not target_value or target_value == last_income_value)
                ):
                    target_entry.delete(0, tk.END)
                    target_entry.insert(0, current)
                    validate_field(target_key)
            last_income_value = current

        def on_numeric_change(event: tk.Event) -> None:
            widget_key = event.widget._t4_key  # type: ignore[attr-defined]
            if widget_key in auto_fill_enabled:
                auto_fill_enabled[widget_key] = False
            validate_field(widget_key)

        for key in numeric_keys:
            entry = entries[key]
            entry._t4_key = key  # type: ignore[attr-defined]
            entry.bind("<KeyRelease>", on_numeric_change)

        entries["employment_income"].bind("<KeyRelease>", on_income_change)

        def on_save() -> None:
            employer_name = entries["employer_name"].get().strip()
            if not employer_name:
                messagebox.showerror("Missing Data", "Employer's name is required.")
                return

            def parse_amount(key: str) -> float:
                raw = entries[key].get().strip()
                if not raw:
                    return 0.0
                try:
                    return float(raw)
                except ValueError as exc:
                    raise ValueError(f"Invalid amount for {key.replace('_', ' ')}.") from exc

            for key in numeric_keys:
                validate_field(key)
                if error_labels[key].cget("text"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return

            try:
                record = {
                    "doc_type": "T4",
                    "employer_name": employer_name,
                    "employment_income": parse_amount("employment_income"),
                    "commissions": parse_amount("commissions"),
                    "income_tax_deducted": parse_amount("income_tax_deducted"),
                    "cpp_contributions": parse_amount("cpp_contributions"),
                    "ei_insurable_earnings": parse_amount("ei_insurable_earnings"),
                    "ei_premiums": parse_amount("ei_premiums"),
                    "cpp_qpp_pensionable": parse_amount("cpp_qpp_pensionable"),
                    "union_dues": parse_amount("union_dues"),
                }
            except ValueError as err:
                messagebox.showerror("Invalid Amount", str(err))
                return

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t4a_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T4A" if is_edit else "Add T4A")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T4A Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        payer_label = tk.Label(dialog, text="Payer's name", bg="light gray", anchor="w")
        payer_label.grid(row=1, column=0, sticky="w", padx=8, pady=6)
        payer_entry = tk.Entry(dialog, width=28)
        payer_entry.grid(row=1, column=1, padx=8, pady=6)
        self._bind_autocapitalize(payer_entry)

        if is_edit:
            payer_entry.insert(0, str(self.t4_records[index].get("payer_name", "")))

        boxes_container = tk.Frame(dialog, bg="light gray")
        boxes_container.grid(row=2, column=0, columnspan=3, sticky="w", padx=8)
        boxes_container.grid_columnconfigure(0, weight=1)

        box_rows: list[dict[str, tk.Widget]] = []
        header_labels_added = False
        box_name_map = {
            "40": "RESP accumulated income payments",
            "42": "RESP educational assistance payments",
            "105": "Scholarships, fellowships, bursaries, artists' project grants",
        }

        def validate_amount(entry: tk.Entry, error: tk.Label) -> bool:
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            try:
                float(raw)
                error.config(text="")
                return True
            except ValueError:
                error.config(text="Enter a number")
                return False

        def add_box_row(box_value: str = "", amount_value: str = "") -> None:
            nonlocal header_labels_added
            if not header_labels_added:
                header_frame = tk.Frame(boxes_container, bg="light gray")
                header_frame.grid(row=0, column=0, sticky="w", pady=(0, 2))
                header_box = tk.Label(
                    header_frame,
                    text="Box",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_box.grid(row=0, column=0, sticky="w", padx=(0, 6))
                header_value = tk.Label(
                    header_frame,
                    text="Value",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_value.grid(row=0, column=1, sticky="w")
                header_labels_added = True

            row_frame = tk.Frame(boxes_container, bg="light gray")
            row_frame.grid(row=len(box_rows) + 1, column=0, sticky="w", pady=2)

            name_label = tk.Label(row_frame, text="", bg="light gray", anchor="w")
            name_label.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 2))

            box_entry = tk.Entry(row_frame, width=8)
            box_entry.grid(row=1, column=0, sticky="w", padx=(0, 6))
            amount_entry = tk.Entry(row_frame, width=28)
            amount_entry.grid(row=1, column=1, sticky="w", padx=(0, 6))
            error_label = tk.Label(row_frame, text="", fg="red", bg="light gray", anchor="w")
            error_label.grid(row=1, column=2, sticky="w")
            self._bind_two_decimal_format(amount_entry)

            if box_value:
                box_entry.insert(0, box_value)
                name_label.config(text=box_name_map.get(box_value, ""))
            if amount_value:
                amount_entry.insert(0, amount_value)

            def update_box_name() -> None:
                number = box_entry.get().strip()
                name_label.config(text=box_name_map.get(number, ""))

            def on_box_change(_event: tk.Event) -> None:
                update_box_name()

            def on_amount_change(_event: tk.Event) -> None:
                validate_amount(amount_entry, error_label)

            box_entry.bind("<FocusOut>", on_box_change)
            amount_entry.bind("<KeyRelease>", on_amount_change)

            box_rows.append(
                {"box_entry": box_entry, "amount_entry": amount_entry, "error": error_label}
            )
            add_btn.grid(row=len(box_rows) + 1, column=0, sticky="ew", pady=(4, 0))

        add_btn = tk.Button(boxes_container, text="+", width=36, command=add_box_row)
        add_btn.grid(row=0, column=0, sticky="ew", pady=(4, 0))

        if is_edit:
            existing_boxes = self.t4_records[index].get("boxes")
            if isinstance(existing_boxes, list):
                for box in existing_boxes:
                    if not isinstance(box, dict):
                        continue
                    box_value = str(box.get("box", "")).strip()
                    amount_value = box.get("amount", "")
                    amount_str = (
                        f"{amount_value:.2f}"
                        if isinstance(amount_value, (int, float))
                        else str(amount_value)
                    )
                    if box_value or amount_str:
                        add_box_row(box_value, amount_str)
            else:
                existing_amount = self.t4_records[index].get("box_105")
                if existing_amount is not None:
                    amount_str = (
                        f"{existing_amount:g}"
                        if isinstance(existing_amount, (int, float))
                        else str(existing_amount)
                    )
                    add_box_row("105", amount_str)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            payer_name = payer_entry.get().strip()
            if not payer_name:
                messagebox.showerror("Missing Data", "Payer's name is required.")
                return

            boxes = []
            for row in box_rows:
                box_entry = row["box_entry"]
                amount_entry = row["amount_entry"]
                error_label = row["error"]
                box_value = box_entry.get().strip()
                amount_value = amount_entry.get().strip()
                if not box_value and not amount_value:
                    error_label.config(text="")
                    continue
                if not box_value:
                    messagebox.showerror("Missing Data", "Box number is required.")
                    box_entry.focus_set()
                    return
                if not amount_value:
                    error_label.config(text="Enter a number")
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                if not validate_amount(amount_entry, error_label):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                boxes.append({"box": box_value, "amount": float(amount_value)})

            record = {"doc_type": "T4A", "payer_name": payer_name, "boxes": boxes}

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t5_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T5" if is_edit else "Add T5")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T5 Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        payer_label = tk.Label(dialog, text="Payer's name", bg="light gray", anchor="w")
        payer_label.grid(row=1, column=0, sticky="w", padx=8, pady=6)
        payer_entry = tk.Entry(dialog, width=28)
        payer_entry.grid(row=1, column=1, padx=8, pady=6)
        self._bind_autocapitalize(payer_entry)

        if is_edit:
            payer_entry.insert(0, str(self.t4_records[index].get("payer_name", "")))

        boxes_container = tk.Frame(dialog, bg="light gray")
        boxes_container.grid(row=2, column=0, columnspan=3, sticky="w", padx=8)
        boxes_container.grid_columnconfigure(0, weight=1)

        box_rows: list[dict[str, tk.Widget]] = []
        header_labels_added = False
        box_name_map = {
            "10": "Actual amount of dividends other than eligible dividends",
            "11": "Taxable amount of dividends other than eligible dividends",
            "12": "Dividend tax credit for dividends other than eligible dividends",
            "13": "Interest from Canadian sources",
            "18": "Capital gains dividends",
            "24": "Actual amount of eligible dividends",
            "25": "Taxable amount of eligible dividends",
            "26": "Dividend tax credit for eligible dividends",
        }

        def validate_amount(entry: tk.Entry, error: tk.Label) -> bool:
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            try:
                float(raw)
                error.config(text="")
                return True
            except ValueError:
                error.config(text="Enter a number")
                return False

        def add_box_row(box_value: str = "", amount_value: str = "") -> None:
            nonlocal header_labels_added
            if not header_labels_added:
                header_frame = tk.Frame(boxes_container, bg="light gray")
                header_frame.grid(row=0, column=0, sticky="w", pady=(0, 2))
                header_box = tk.Label(
                    header_frame,
                    text="Box",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_box.grid(row=0, column=0, sticky="w", padx=(0, 6))
                header_value = tk.Label(
                    header_frame,
                    text="Value",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_value.grid(row=0, column=1, sticky="w")
                header_labels_added = True

            row_frame = tk.Frame(boxes_container, bg="light gray")
            row_frame.grid(row=len(box_rows) + 1, column=0, sticky="w", pady=2)

            name_label = tk.Label(row_frame, text="", bg="light gray", anchor="w")
            name_label.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 2))

            box_entry = tk.Entry(row_frame, width=8)
            box_entry.grid(row=1, column=0, sticky="w", padx=(0, 6))
            amount_entry = tk.Entry(row_frame, width=28)
            amount_entry.grid(row=1, column=1, sticky="w", padx=(0, 6))
            error_label = tk.Label(row_frame, text="", fg="red", bg="light gray", anchor="w")
            error_label.grid(row=1, column=2, sticky="w")
            self._bind_two_decimal_format(amount_entry)

            if box_value:
                box_entry.insert(0, box_value)
                name_label.config(text=box_name_map.get(box_value, ""))
            if amount_value:
                amount_entry.insert(0, amount_value)

            def update_box_name() -> None:
                number = box_entry.get().strip()
                name_label.config(text=box_name_map.get(number, ""))

            def on_box_change(_event: tk.Event) -> None:
                update_box_name()

            def on_amount_change(_event: tk.Event) -> None:
                validate_amount(amount_entry, error_label)

            box_entry.bind("<FocusOut>", on_box_change)
            amount_entry.bind("<KeyRelease>", on_amount_change)

            box_rows.append(
                {"box_entry": box_entry, "amount_entry": amount_entry, "error": error_label}
            )
            add_btn.grid(row=len(box_rows) + 1, column=0, sticky="ew", pady=(4, 0))

        add_btn = tk.Button(boxes_container, text="+", width=36, command=add_box_row)
        add_btn.grid(row=0, column=0, sticky="ew", pady=(4, 0))

        if is_edit:
            existing_boxes = self.t4_records[index].get("boxes")
            if isinstance(existing_boxes, list):
                for box in existing_boxes:
                    if not isinstance(box, dict):
                        continue
                    box_value = str(box.get("box", "")).strip()
                    amount_value = box.get("amount", "")
                    amount_str = (
                        f"{amount_value:.2f}"
                        if isinstance(amount_value, (int, float))
                        else str(amount_value)
                    )
                    if box_value or amount_str:
                        add_box_row(box_value, amount_str)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            payer_name = payer_entry.get().strip()
            if not payer_name:
                messagebox.showerror("Missing Data", "Payer's name is required.")
                return

            boxes = []
            for row in box_rows:
                box_entry = row["box_entry"]
                amount_entry = row["amount_entry"]
                error_label = row["error"]
                box_value = box_entry.get().strip()
                amount_value = amount_entry.get().strip()
                if not box_value and not amount_value:
                    error_label.config(text="")
                    continue
                if not box_value:
                    messagebox.showerror("Missing Data", "Box number is required.")
                    box_entry.focus_set()
                    return
                if not amount_value:
                    error_label.config(text="Enter a number")
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                if not validate_amount(amount_entry, error_label):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                boxes.append({"box": box_value, "amount": float(amount_value)})

            record = {"doc_type": "T5", "payer_name": payer_name, "boxes": boxes}

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t4ap_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T4A(P)" if is_edit else "Add T4A(P)")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T4A(P) Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        boxes_container = tk.Frame(dialog, bg="light gray")
        boxes_container.grid(row=1, column=0, columnspan=3, sticky="w", padx=8)
        boxes_container.grid_columnconfigure(0, weight=1)

        box_rows: list[dict[str, tk.Widget]] = []
        header_labels_added = False
        box_name_map = {
            "14": "Retirement benefit",
            "15": "Survivor benefit",
            "16": "Disability benefit",
            "17": "Child benefit",
            "18": "Death benefit",
            "19": "Post-retirement benefit",
            "20": "Taxable CPP benefits",
        }

        def validate_amount(entry: tk.Entry, error: tk.Label) -> bool:
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            try:
                float(raw)
                error.config(text="")
                return True
            except ValueError:
                error.config(text="Enter a number")
                return False

        def add_box_row(box_value: str = "", amount_value: str = "") -> None:
            nonlocal header_labels_added
            if not header_labels_added:
                header_frame = tk.Frame(boxes_container, bg="light gray")
                header_frame.grid(row=0, column=0, sticky="w", pady=(0, 2))
                header_box = tk.Label(
                    header_frame,
                    text="Box",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_box.grid(row=0, column=0, sticky="w", padx=(0, 6))
                header_value = tk.Label(
                    header_frame,
                    text="Value",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_value.grid(row=0, column=1, sticky="w")
                header_labels_added = True

            row_frame = tk.Frame(boxes_container, bg="light gray")
            row_frame.grid(row=len(box_rows) + 1, column=0, sticky="w", pady=2)

            name_label = tk.Label(row_frame, text="", bg="light gray", anchor="w")
            name_label.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 2))

            box_entry = tk.Entry(row_frame, width=8)
            box_entry.grid(row=1, column=0, sticky="w", padx=(0, 6))
            amount_entry = tk.Entry(row_frame, width=28)
            amount_entry.grid(row=1, column=1, sticky="w", padx=(0, 6))
            error_label = tk.Label(row_frame, text="", fg="red", bg="light gray", anchor="w")
            error_label.grid(row=1, column=2, sticky="w")
            self._bind_two_decimal_format(amount_entry)

            if box_value:
                box_entry.insert(0, box_value)
                name_label.config(text=box_name_map.get(box_value, ""))
            if amount_value:
                amount_entry.insert(0, amount_value)

            def update_box_name() -> None:
                number = box_entry.get().strip()
                name_label.config(text=box_name_map.get(number, ""))

            def on_box_change(_event: tk.Event) -> None:
                update_box_name()

            def on_amount_change(_event: tk.Event) -> None:
                validate_amount(amount_entry, error_label)

            box_entry.bind("<FocusOut>", on_box_change)
            amount_entry.bind("<KeyRelease>", on_amount_change)

            box_rows.append(
                {"box_entry": box_entry, "amount_entry": amount_entry, "error": error_label}
            )
            add_btn.grid(row=len(box_rows) + 1, column=0, sticky="ew", pady=(4, 0))

        add_btn = tk.Button(boxes_container, text="+", width=36, command=add_box_row)
        add_btn.grid(row=0, column=0, sticky="ew", pady=(4, 0))

        if is_edit:
            existing_boxes = self.t4_records[index].get("boxes")
            if isinstance(existing_boxes, list):
                for box in existing_boxes:
                    if not isinstance(box, dict):
                        continue
                    box_value = str(box.get("box", "")).strip()
                    amount_value = box.get("amount", "")
                    amount_str = (
                        f"{amount_value:.2f}"
                        if isinstance(amount_value, (int, float))
                        else str(amount_value)
                    )
                    if box_value or amount_str:
                        add_box_row(box_value, amount_str)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=2, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            boxes = []
            for row in box_rows:
                box_entry = row["box_entry"]
                amount_entry = row["amount_entry"]
                error_label = row["error"]
                box_value = box_entry.get().strip()
                amount_value = amount_entry.get().strip()
                if not box_value and not amount_value:
                    error_label.config(text="")
                    continue
                if not box_value:
                    messagebox.showerror("Missing Data", "Box number is required.")
                    box_entry.focus_set()
                    return
                if not amount_value:
                    error_label.config(text="Enter a number")
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                if not validate_amount(amount_entry, error_label):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                boxes.append({"box": box_value, "amount": float(amount_value)})

            record = {"doc_type": "T4AP", "boxes": boxes}

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t4a_oas_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T4A(OAS)" if is_edit else "Add T4A(OAS)")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T4A(OAS) Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        payer_label = tk.Label(dialog, text="Payer's name", bg="light gray", anchor="w")
        payer_label.grid(row=1, column=0, sticky="w", padx=8, pady=6)
        payer_entry = tk.Entry(dialog, width=28)
        payer_entry.grid(row=1, column=1, padx=8, pady=6)
        self._bind_autocapitalize(payer_entry)

        amount_label = tk.Label(
            dialog,
            text="Old age security pension (box 42)",
            bg="light gray",
            anchor="w",
        )
        amount_label.grid(row=2, column=0, sticky="w", padx=8, pady=4)
        amount_entry = tk.Entry(dialog, width=28)
        amount_entry.grid(row=2, column=1, padx=8, pady=4)
        error_label = tk.Label(dialog, text="", fg="red", bg="light gray", anchor="w")
        error_label.grid(row=2, column=2, sticky="w", padx=(0, 8), pady=4)
        self._bind_two_decimal_format(amount_entry)

        if is_edit:
            existing = self.t4_records[index]
            payer_entry.insert(0, str(existing.get("payer_name", "")))
            value = existing.get("box_42", "")
            if isinstance(value, (int, float)):
                amount_entry.insert(0, f"{value:.2f}")
            elif value:
                amount_entry.insert(0, str(value))

        def validate_amount() -> bool:
            raw = amount_entry.get().strip()
            if not raw:
                error_label.config(text="")
                return True
            try:
                float(raw.replace(",", ""))
                error_label.config(text="")
                return True
            except ValueError:
                error_label.config(text="Enter a number")
                return False

        def on_amount_change(_event: tk.Event) -> None:
            validate_amount()

        amount_entry.bind("<KeyRelease>", on_amount_change)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            payer_name = payer_entry.get().strip()
            if not payer_name:
                messagebox.showerror("Missing Data", "Payer's name is required.")
                return
            if not validate_amount():
                messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                return

            record = {
                "doc_type": "T4AOAS",
                "payer_name": payer_name,
                "box_42": float(amount_entry.get().replace(",", "") or 0.0),
            }

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t2202_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T2202" if is_edit else "Add T2202")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T2202 Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        fields = [
            ("Name of educational institution", "institution_name", False),
            ("Number of months part-time (box 24)", "months_part_time", True),
            ("Number of months full-time (box 25)", "months_full_time", True),
            (
                "Eligible tuition fees, part-time and full-time (box 26)",
                "eligible_tuition_fees",
                True,
            ),
        ]

        entries: dict[str, tk.Entry] = {}
        error_labels: dict[str, tk.Label] = {}

        for row, (label_text, key, is_numeric) in enumerate(fields, start=1):
            label = tk.Label(dialog, text=label_text, bg="light gray", anchor="w")
            label.grid(row=row, column=0, sticky="w", padx=8, pady=4)
            entry = tk.Entry(dialog, width=28)
            entry.grid(row=row, column=1, padx=8, pady=4)
            if is_numeric:
                error_label = tk.Label(
                    dialog, text="", fg="red", bg="light gray", anchor="w"
                )
                error_label.grid(row=row, column=2, sticky="w", padx=(0, 8), pady=4)
                error_labels[key] = error_label
                if key == "eligible_tuition_fees":
                    self._bind_two_decimal_format(entry)
            else:
                self._bind_autocapitalize(entry)
            entries[key] = entry

        if is_edit:
            existing = self.t4_records[index]
            entries["institution_name"].insert(
                0, str(existing.get("institution_name", ""))
            )
            for key in ("months_part_time", "months_full_time", "eligible_tuition_fees"):
                value = existing.get(key, "")
                if isinstance(value, (int, float)):
                    if key == "eligible_tuition_fees":
                        entries[key].insert(0, f"{value:.2f}")
                    else:
                        entries[key].insert(0, f"{int(value)}")
                elif value:
                    entries[key].insert(0, str(value))

        def is_number(value: str) -> bool:
            if not value.strip():
                return True
            try:
                float(value)
                return True
            except ValueError:
                return False

        def validate_field(key: str) -> None:
            value = entries[key].get()
            if is_number(value):
                error_labels[key].config(text="")
            else:
                error_labels[key].config(text="Enter a number")

        def on_numeric_change(event: tk.Event) -> None:
            widget_key = event.widget._t2202_key  # type: ignore[attr-defined]
            validate_field(widget_key)

        for key in ("months_part_time", "months_full_time", "eligible_tuition_fees"):
            entry = entries[key]
            entry._t2202_key = key  # type: ignore[attr-defined]
            entry.bind("<KeyRelease>", on_numeric_change)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=len(fields) + 1, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            institution_name = entries["institution_name"].get().strip()
            if not institution_name:
                messagebox.showerror(
                    "Missing Data", "Name of educational institution is required."
                )
                return

            for key in ("months_part_time", "months_full_time", "eligible_tuition_fees"):
                validate_field(key)
                if error_labels[key].cget("text"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return

            record = {
                "doc_type": "T2202",
                "institution_name": institution_name,
                "months_part_time": float(entries["months_part_time"].get() or 0.0),
                "months_full_time": float(entries["months_full_time"].get() or 0.0),
                "eligible_tuition_fees": float(
                    entries["eligible_tuition_fees"].get() or 0.0
                ),
            }

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t1_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T1" if is_edit else "Add T1")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        dialog.geometry("980x520")
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T1 Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.pack(anchor="w", padx=8, pady=(8, 6))

        scroll_container = tk.Frame(dialog, bg="light gray")
        scroll_container.pack(fill="both", expand=True, padx=8, pady=(0, 6))

        canvas = tk.Canvas(
            scroll_container, bg="light gray", highlightthickness=0, height=240
        )
        scrollbar = tk.Scrollbar(
            scroll_container, orient="vertical", command=canvas.yview
        )
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        lines_frame = tk.Frame(canvas, bg="light gray")
        canvas.create_window((0, 0), window=lines_frame, anchor="nw")

        def on_frame_configure(_event: tk.Event) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        def on_canvas_configure(event: tk.Event) -> None:
            canvas.itemconfigure("all", width=event.width)

        lines_frame.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_configure)

        def on_mousewheel(event: tk.Event) -> str:
            if event.delta:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        def on_mousewheel_linux(event: tk.Event) -> str:
            direction = -1 if event.num == 4 else 1
            canvas.yview_scroll(direction, "units")
            return "break"

        def bind_scroll(widget: tk.Widget) -> None:
            widget.bind("<MouseWheel>", on_mousewheel)
            widget.bind("<Button-4>", on_mousewheel_linux)
            widget.bind("<Button-5>", on_mousewheel_linux)

        for widget in (canvas, lines_frame):
            bind_scroll(widget)

        def sum_t4_value(key: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type", "T4") != "T4":
                    continue
                try:
                    total = total + float(record.get(key, 0.0) or 0.0)
                except (TypeError, ValueError):
                    continue
            return total

        def sum_t4aoas_value(key: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T4AOAS":
                    continue
                try:
                    total = total + float(record.get(key, 0.0) or 0.0)
                except (TypeError, ValueError):
                    continue
            return total

        def sum_t4ap_box(box_number: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T4AP":
                    continue
                boxes = record.get("boxes")
                if not isinstance(boxes, list):
                    continue
                for box in boxes:
                    if not isinstance(box, dict):
                        continue
                    if str(box.get("box", "")).strip() != box_number:
                        continue
                    try:
                        total = total + float(box.get("amount", 0.0) or 0.0)
                    except (TypeError, ValueError):
                        continue
            return total

        def sum_t4a_box(box_number: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T4A":
                    continue
                boxes = record.get("boxes")
                if not isinstance(boxes, list):
                    continue
                for box in boxes:
                    if not isinstance(box, dict):
                        continue
                    if str(box.get("box", "")).strip() != box_number:
                        continue
                    try:
                        total = total + float(box.get("amount", 0.0) or 0.0)
                    except (TypeError, ValueError):
                        continue
            return total

        def sum_t4e_value(key: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T4E":
                    continue
                try:
                    total = total + float(record.get(key, 0.0) or 0.0)
                except (TypeError, ValueError):
                    continue
            return total

        def sum_t5_box(box_number: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T5":
                    continue
                boxes = record.get("boxes")
                if not isinstance(boxes, list):
                    continue
                for box in boxes:
                    if not isinstance(box, dict):
                        continue
                    if str(box.get("box", "")).strip() != box_number:
                        continue
                    try:
                        total = total + float(box.get("amount", 0.0) or 0.0)
                    except (TypeError, ValueError):
                        continue
            return total

        line_defs = [
            ("10100", "Employment income", "line_10100", "auto", ""),
            (
                "10105",
                "Tax-exempt income for emergency services volunteers",
                "line_10105",
                "manual",
                "",
            ),
            ("10120", "Commissions included on line 10100", "line_10120", "auto", ""),
            ("10130", "Wage-loss replacement contributions", "line_10130", "manual", ""),
            ("10400", "Other employment income", "line_10400", "manual", ""),
            ("11300", "Old age security (OAS) pension", "line_11300", "auto", ""),
            ("11400", "CPP or QPP benefits", "line_11400", "auto", ""),
            (
                "11410",
                "Disability benefits included on line 11400",
                "line_11410",
                "auto",
                "",
            ),
            ("11500", "Other pensions and superannuation", "line_11500", "manual", ""),
            (
                "11600",
                "Elected split-pension amount",
                "line_11600",
                "conditional_manual",
                "REQ: T1032",
            ),
            (
                "11700",
                "Universal child care benefit (UCCB)",
                "line_11700",
                "conditional_manual",
                "REQ: RC62",
            ),
            (
                "11701",
                "UCCB amount designated to a dependant",
                "line_11701",
                "conditional_manual",
                "",
            ),
            (
                "11900",
                "Employment insurance (EI) and other benefits",
                "line_11900",
                "auto",
                "",
            ),
            (
                "11905",
                "EI maternity and parental benefits, and PPIP benefits",
                "line_11905",
                "manual",
                "",
            ),
            (
                "",
                "Taxable amount of dividends from taxable Canadian corporations",
                None,
                "text",
                "",
            ),
            (
                "12000",
                "   Amount of dividends (eligible and other than eligible)",
                "line_12000",
                "manual",
                "",
            ),
            (
                "12010",
                "   Amount of dividends (other than eligible)",
                "line_12010",
                "manual",
                "",
            ),
            ("12100", "Interest and other investment income", "line_12100", "auto", ""),
            (
                "12200",
                "Net partnership income (limited or non-active partners only)",
                "line_12200",
                "manual",
                "",
            ),
            ("12500", "Registered disability savings plan (RDSP) income", "line_12500", "auto", ""),
            (
                "",
                "Rental income",
                None,
                "text",
                "",
            ),
            (
                "12599",
                "   Gross",
                "line_12599",
                "manual",
                "",
            ),
            (
                "12600",
                "   Net",
                "line_12600",
                "conditional_manual",
                "",
            ),
            (
                "12700",
                "Taxable capital gains",
                "line_12700",
                "conditional_manual",
                "REQ: Schedule 3",
            ),
            (
                "12701",
                "Capital gains reduction",
                "line_12701",
                "conditional_manual",
                "REQ: Schedule 3",
            ),
        ]

        entries: dict[str, tk.Entry] = {}
        errors: dict[str, tk.Label] = {}
        row_frames: dict[str, tk.Frame] = {}
        has_t1032 = any(record.get("doc_type") == "T1032" for record in self.t4_records)
        has_rc62 = any(record.get("doc_type") == "RC62" for record in self.t4_records)
        has_schedule3 = any(
            record.get("doc_type") == "SCHED3" for record in self.t4_records
        )

        def is_number(value: str) -> bool:
            if not value.strip():
                return True
            try:
                float(value)
                return True
            except ValueError:
                return False

        def set_auto_value(key: str, value: float) -> None:
            entry = entries[key]
            entry.config(state="normal")
            entry.delete(0, tk.END)
            entry.insert(0, f"{value:,.2f}")
            entry.config(state="readonly")

        def set_conditional_manual_state(key: str, enabled: bool) -> None:
            entry = entries[key]
            entry.config(state="normal")
            if enabled:
                if not entry.get().strip():
                    entry.insert(0, "0.00")
                entry.config(bg="white")
                entry.config(state="normal")
            else:
                entry.delete(0, tk.END)
                entry.insert(0, "0.00")
                entry.config(state="readonly")
                entry.config(readonlybackground="#d9d9d9")

        def set_manual_zero_if_disabled(key: str, enabled: bool) -> None:
            if enabled:
                entries[key].config(state="normal")
                return
            entries[key].config(state="normal")
            entries[key].delete(0, tk.END)
            entries[key].insert(0, "0.00")
            entries[key].config(state="readonly")
            entries[key].config(readonlybackground="#d9d9d9")

        for row_index, (line_no, label_text, key, kind, req_text) in enumerate(line_defs):
            row_frame = tk.Frame(lines_frame, bg="light gray")
            row_frame.grid(row=row_index, column=0, sticky="w", pady=2)
            if key:
                row_frames[key] = row_frame

            line_label = tk.Label(
                row_frame, text=line_no, width=6, anchor="w", bg="light gray"
            )
            line_label.grid(row=0, column=0, sticky="w")
            desc_label = tk.Label(
                row_frame, text=label_text, bg="light gray", anchor="w", width=52
            )
            desc_label.grid(row=0, column=1, sticky="w", padx=(4, 8))

            if kind == "text":
                for widget in (row_frame, line_label, desc_label):
                    bind_scroll(widget)
                continue

            entry = tk.Entry(row_frame, width=16, justify="right")
            entry.grid(row=0, column=2, sticky="w")
            entries[key] = entry

            req_label = tk.Label(row_frame, text=req_text, bg="light gray", anchor="w")
            req_label.grid(row=0, column=3, sticky="w", padx=(10, 0))

            if kind == "auto":
                entry.config(state="readonly")
            else:
                error_label = tk.Label(row_frame, text="", fg="red", bg="light gray", anchor="w")
                error_label.grid(row=0, column=4, sticky="w", padx=(6, 0))
                errors[key] = error_label
                self._bind_two_decimal_format(entry)

            for widget in (row_frame, line_label, desc_label, entry, req_label):
                bind_scroll(widget)
            if kind != "auto":
                bind_scroll(error_label)

        set_auto_value("line_10100", sum_t4_value("employment_income"))

        if is_edit:
            existing = self.t4_records[index]
            manual_10105 = existing.get("line_10105", "")
            manual_10130 = existing.get("line_10130", "")
            manual_10400 = existing.get("line_10400", "")
            manual_11500 = existing.get("line_11500", "")
            manual_11600 = existing.get("line_11600", "")
            manual_11700 = existing.get("line_11700", "")
            manual_11701 = existing.get("line_11701", "")
            manual_11905 = existing.get("line_11905", "")
            manual_12000 = existing.get("line_12000", "")
            manual_12010 = existing.get("line_12010", "")
            manual_12200 = existing.get("line_12200", "")
            manual_12599 = existing.get("line_12599", "")
            manual_12600 = existing.get("line_12600", "")
            manual_12700 = existing.get("line_12700", "")
            manual_12701 = existing.get("line_12701", "")
            if manual_10105 != "":
                try:
                    entries["line_10105"].insert(0, f"{float(manual_10105):.2f}")
                except (TypeError, ValueError):
                    entries["line_10105"].insert(0, str(manual_10105))
            if manual_10130 != "":
                try:
                    entries["line_10130"].insert(0, f"{float(manual_10130):.2f}")
                except (TypeError, ValueError):
                    entries["line_10130"].insert(0, str(manual_10130))
            if manual_10400 != "":
                try:
                    entries["line_10400"].insert(0, f"{float(manual_10400):.2f}")
                except (TypeError, ValueError):
                    entries["line_10400"].insert(0, str(manual_10400))
            if manual_11500 != "":
                try:
                    entries["line_11500"].insert(0, f"{float(manual_11500):.2f}")
                except (TypeError, ValueError):
                    entries["line_11500"].insert(0, str(manual_11500))
            if manual_11600 != "":
                try:
                    entries["line_11600"].insert(0, f"{float(manual_11600):.2f}")
                except (TypeError, ValueError):
                    entries["line_11600"].insert(0, str(manual_11600))
            if manual_11700 != "":
                try:
                    entries["line_11700"].insert(0, f"{float(manual_11700):.2f}")
                except (TypeError, ValueError):
                    entries["line_11700"].insert(0, str(manual_11700))
            if manual_11701 != "":
                try:
                    entries["line_11701"].insert(0, f"{float(manual_11701):.2f}")
                except (TypeError, ValueError):
                    entries["line_11701"].insert(0, str(manual_11701))
            if manual_11905 != "":
                try:
                    entries["line_11905"].insert(0, f"{float(manual_11905):.2f}")
                except (TypeError, ValueError):
                    entries["line_11905"].insert(0, str(manual_11905))
            if manual_12000 != "":
                try:
                    entries["line_12000"].insert(0, f"{float(manual_12000):.2f}")
                except (TypeError, ValueError):
                    entries["line_12000"].insert(0, str(manual_12000))
            if manual_12010 != "":
                try:
                    entries["line_12010"].insert(0, f"{float(manual_12010):.2f}")
                except (TypeError, ValueError):
                    entries["line_12010"].insert(0, str(manual_12010))
            if manual_12200 != "":
                try:
                    entries["line_12200"].insert(0, f"{float(manual_12200):.2f}")
                except (TypeError, ValueError):
                    entries["line_12200"].insert(0, str(manual_12200))
            if manual_12599 != "":
                try:
                    entries["line_12599"].insert(0, f"{float(manual_12599):.2f}")
                except (TypeError, ValueError):
                    entries["line_12599"].insert(0, str(manual_12599))
            if manual_12600 != "":
                try:
                    entries["line_12600"].insert(0, f"{float(manual_12600):.2f}")
                except (TypeError, ValueError):
                    entries["line_12600"].insert(0, str(manual_12600))
            if manual_12700 != "":
                try:
                    entries["line_12700"].insert(0, f"{float(manual_12700):.2f}")
                except (TypeError, ValueError):
                    entries["line_12700"].insert(0, str(manual_12700))
            if manual_12701 != "":
                try:
                    entries["line_12701"].insert(0, f"{float(manual_12701):.2f}")
                except (TypeError, ValueError):
                    entries["line_12701"].insert(0, str(manual_12701))
            set_auto_value("line_10120", sum_t4_value("commissions"))
            set_auto_value("line_11300", sum_t4aoas_value("box_42"))
            set_auto_value("line_11400", sum_t4ap_box("20"))
            set_auto_value("line_11410", sum_t4ap_box("16"))
            set_auto_value("line_11900", sum_t4e_value("box_14"))
            set_auto_value("line_12100", sum_t5_box("13"))
            set_auto_value("line_12500", sum_t4a_box("131"))
            set_conditional_manual_state("line_11600", has_t1032)
            set_conditional_manual_state("line_11700", has_rc62)
            set_manual_zero_if_disabled("line_11701", float(entries["line_11700"].get() or 0) != 0)
            set_manual_zero_if_disabled("line_12600", float(entries["line_12599"].get() or 0) != 0)
            set_conditional_manual_state("line_12700", has_schedule3)
            set_conditional_manual_state("line_12701", has_schedule3)
        else:
            row_frames["line_10120"].grid_remove()
            row_frames["line_10130"].grid_remove()
            row_frames["line_10400"].grid_remove()
            row_frames["line_11300"].grid_remove()
            row_frames["line_11400"].grid_remove()
            row_frames["line_11410"].grid_remove()
            row_frames["line_11500"].grid_remove()
            row_frames["line_11600"].grid_remove()
            row_frames["line_11700"].grid_remove()
            row_frames["line_11701"].grid_remove()
            row_frames["line_11900"].grid_remove()
            row_frames["line_11905"].grid_remove()
            row_frames["line_12000"].grid_remove()
            row_frames["line_12010"].grid_remove()
            row_frames["line_12100"].grid_remove()
            row_frames["line_12200"].grid_remove()
            row_frames["line_12500"].grid_remove()
            row_frames["line_12599"].grid_remove()
            row_frames["line_12600"].grid_remove()
            row_frames["line_12700"].grid_remove()
            row_frames["line_12701"].grid_remove()

        def validate_manual(key: str) -> bool:
            value = entries[key].get()
            if is_number(value):
                errors[key].config(text="")
                return True
            errors[key].config(text="Enter a number")
            return False

        def update_11701_state() -> None:
            try:
                amount_11700 = float(entries["line_11700"].get() or 0.0)
            except (TypeError, ValueError):
                amount_11700 = 0.0
            set_manual_zero_if_disabled("line_11701", amount_11700 != 0.0)

        def update_12600_state() -> None:
            try:
                amount_12599 = float(entries["line_12599"].get() or 0.0)
            except (TypeError, ValueError):
                amount_12599 = 0.0
            set_manual_zero_if_disabled("line_12600", amount_12599 != 0.0)

        def show_followup_lines() -> None:
            row_frames["line_10120"].grid()
            row_frames["line_10130"].grid()
            set_auto_value("line_10120", sum_t4_value("commissions"))

        def on_10105_focus_out(_event: tk.Event) -> None:
            if validate_manual("line_10105"):
                show_followup_lines()

        def show_followup_lines_2() -> None:
            row_frames["line_10400"].grid()
            row_frames["line_11300"].grid()
            row_frames["line_11400"].grid()
            row_frames["line_11410"].grid()
            row_frames["line_11500"].grid()
            row_frames["line_11600"].grid()
            row_frames["line_11700"].grid()
            row_frames["line_11701"].grid()
            row_frames["line_11900"].grid()
            row_frames["line_11905"].grid()
            row_frames["line_12000"].grid()
            row_frames["line_12010"].grid()
            row_frames["line_12100"].grid()
            row_frames["line_12200"].grid()
            row_frames["line_12500"].grid()
            row_frames["line_12599"].grid()
            row_frames["line_12600"].grid()
            row_frames["line_12700"].grid()
            row_frames["line_12701"].grid()
            set_auto_value("line_11300", sum_t4aoas_value("box_42"))
            set_auto_value("line_11400", sum_t4ap_box("20"))
            set_auto_value("line_11410", sum_t4ap_box("16"))
            set_auto_value("line_11900", sum_t4e_value("box_14"))
            set_auto_value("line_12100", sum_t5_box("13"))
            set_auto_value("line_12500", sum_t4a_box("131"))
            set_conditional_manual_state("line_11600", has_t1032)
            set_conditional_manual_state("line_11700", has_rc62)
            update_11701_state()
            update_12600_state()
            set_conditional_manual_state("line_12700", has_schedule3)
            set_conditional_manual_state("line_12701", has_schedule3)

        def on_manual_change(event: tk.Event) -> None:
            widget_key = event.widget._t1_key  # type: ignore[attr-defined]
            validate_manual(widget_key)

        entries["line_10105"]._t1_key = "line_10105"  # type: ignore[attr-defined]
        entries["line_10105"].bind("<KeyRelease>", on_manual_change)
        entries["line_10105"].bind("<FocusOut>", on_10105_focus_out)

        entries["line_10130"]._t1_key = "line_10130"  # type: ignore[attr-defined]
        entries["line_10130"].bind("<KeyRelease>", on_manual_change)
        entries["line_10130"].bind(
            "<FocusOut>",
            lambda _event: validate_manual("line_10130") and show_followup_lines_2(),
        )

        entries["line_10400"]._t1_key = "line_10400"  # type: ignore[attr-defined]
        entries["line_10400"].bind("<KeyRelease>", on_manual_change)

        entries["line_11500"]._t1_key = "line_11500"  # type: ignore[attr-defined]
        entries["line_11500"].bind("<KeyRelease>", on_manual_change)

        entries["line_11600"]._t1_key = "line_11600"  # type: ignore[attr-defined]
        entries["line_11600"].bind("<KeyRelease>", on_manual_change)

        entries["line_11700"]._t1_key = "line_11700"  # type: ignore[attr-defined]
        entries["line_11700"].bind("<KeyRelease>", on_manual_change)
        entries["line_11700"].bind("<FocusOut>", lambda _event: update_11701_state())

        entries["line_11701"]._t1_key = "line_11701"  # type: ignore[attr-defined]
        entries["line_11701"].bind("<KeyRelease>", on_manual_change)

        entries["line_11905"]._t1_key = "line_11905"  # type: ignore[attr-defined]
        entries["line_11905"].bind("<KeyRelease>", on_manual_change)

        entries["line_12000"]._t1_key = "line_12000"  # type: ignore[attr-defined]
        entries["line_12000"].bind("<KeyRelease>", on_manual_change)

        entries["line_12010"]._t1_key = "line_12010"  # type: ignore[attr-defined]
        entries["line_12010"].bind("<KeyRelease>", on_manual_change)

        entries["line_12200"]._t1_key = "line_12200"  # type: ignore[attr-defined]
        entries["line_12200"].bind("<KeyRelease>", on_manual_change)

        entries["line_12599"]._t1_key = "line_12599"  # type: ignore[attr-defined]
        entries["line_12599"].bind("<KeyRelease>", on_manual_change)
        entries["line_12599"].bind("<FocusOut>", lambda _event: update_12600_state())

        entries["line_12600"]._t1_key = "line_12600"  # type: ignore[attr-defined]
        entries["line_12600"].bind("<KeyRelease>", on_manual_change)

        entries["line_12700"]._t1_key = "line_12700"  # type: ignore[attr-defined]
        entries["line_12700"].bind("<KeyRelease>", on_manual_change)

        entries["line_12701"]._t1_key = "line_12701"  # type: ignore[attr-defined]
        entries["line_12701"].bind("<KeyRelease>", on_manual_change)
        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.pack(pady=10)

        def on_save() -> None:
            if not is_edit and any(
                record.get("doc_type") == "T1" for record in self.t4_records
            ):
                messagebox.showinfo(
                    "T1 Already Exists", "Only one T1 slip can be added."
                )
                return
            if not validate_manual("line_10105"):
                messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                return
            if row_frames["line_10130"].winfo_ismapped():
                if not validate_manual("line_10130"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_10400"].winfo_ismapped():
                if not validate_manual("line_10400"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_11500"].winfo_ismapped():
                if not validate_manual("line_11500"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_11600"].winfo_ismapped() and has_t1032:
                if not validate_manual("line_11600"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_11700"].winfo_ismapped() and has_rc62:
                if not validate_manual("line_11700"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_11701"].winfo_ismapped():
                if not validate_manual("line_11701"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_11905"].winfo_ismapped():
                if not validate_manual("line_11905"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_12000"].winfo_ismapped():
                if not validate_manual("line_12000"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_12010"].winfo_ismapped():
                if not validate_manual("line_12010"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_12200"].winfo_ismapped():
                if not validate_manual("line_12200"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_12599"].winfo_ismapped():
                if not validate_manual("line_12599"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_12600"].winfo_ismapped():
                if not validate_manual("line_12600"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_12700"].winfo_ismapped() and has_schedule3:
                if not validate_manual("line_12700"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_12701"].winfo_ismapped() and has_schedule3:
                if not validate_manual("line_12701"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return

            record = {
                "doc_type": "T1",
                "line_10100": sum_t4_value("employment_income"),
                "line_10105": float(entries["line_10105"].get() or 0.0),
                "line_10120": sum_t4_value("commissions"),
                "line_10130": float(entries["line_10130"].get() or 0.0),
                "line_10400": float(entries["line_10400"].get() or 0.0),
                "line_11300": sum_t4aoas_value("box_42"),
                "line_11400": sum_t4ap_box("20"),
                "line_11410": sum_t4ap_box("16"),
                "line_11500": float(entries["line_11500"].get() or 0.0),
                "line_11600": float(entries["line_11600"].get() or 0.0),
                "line_11700": float(entries["line_11700"].get() or 0.0),
                "line_11701": float(entries["line_11701"].get() or 0.0),
                "line_11900": sum_t4e_value("box_14"),
                "line_11905": float(entries["line_11905"].get() or 0.0),
                "line_12000": float(entries["line_12000"].get() or 0.0),
                "line_12010": float(entries["line_12010"].get() or 0.0),
                "line_12100": sum_t5_box("13"),
                "line_12200": float(entries["line_12200"].get() or 0.0),
                "line_12500": sum_t4a_box("131"),
                "line_12599": float(entries["line_12599"].get() or 0.0),
                "line_12600": float(entries["line_12600"].get() or 0.0),
                "line_12700": float(entries["line_12700"].get() or 0.0),
                "line_12701": float(entries["line_12701"].get() or 0.0),
            }

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_charity_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title(
            "Edit Charitable Donation" if is_edit else "Add Charitable Donation"
        )
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="Charitable Donation",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        charity_label = tk.Label(
            dialog, text="Charity name", bg="light gray", anchor="w"
        )
        charity_label.grid(row=1, column=0, sticky="w", padx=8, pady=4)
        charity_entry = tk.Entry(dialog, width=28)
        charity_entry.grid(row=1, column=1, padx=8, pady=4)
        self._bind_autocapitalize(charity_entry)

        amount_label = tk.Label(dialog, text="Amount", bg="light gray", anchor="w")
        amount_label.grid(row=2, column=0, sticky="w", padx=8, pady=4)
        amount_entry = tk.Entry(dialog, width=28)
        amount_entry.grid(row=2, column=1, padx=8, pady=4)
        error_label = tk.Label(dialog, text="", fg="red", bg="light gray", anchor="w")
        error_label.grid(row=2, column=2, sticky="w", padx=(0, 8), pady=4)
        self._bind_two_decimal_format(amount_entry)

        if is_edit:
            existing = self.t4_records[index]
            charity_entry.insert(0, str(existing.get("charity_name", "")))
            value = existing.get("amount", "")
            if isinstance(value, (int, float)):
                amount_entry.insert(0, f"{value:.2f}")
            elif value:
                amount_entry.insert(0, str(value))

        def validate_amount() -> bool:
            raw = amount_entry.get().strip()
            if not raw:
                error_label.config(text="")
                return True
            try:
                float(raw.replace(",", ""))
                error_label.config(text="")
                return True
            except ValueError:
                error_label.config(text="Enter a number")
                return False

        def on_amount_change(_event: tk.Event) -> None:
            validate_amount()

        amount_entry.bind("<KeyRelease>", on_amount_change)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            charity_name = charity_entry.get().strip()
            if not charity_name:
                messagebox.showerror("Missing Data", "Charity name is required.")
                return
            if not validate_amount():
                messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                return

            record = {
                "doc_type": "CHARITY",
                "charity_name": charity_name,
                "amount": float(amount_entry.get().replace(",", "") or 0.0),
            }

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t1032_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Add T1032" if index is None else "Edit T1032")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T1032",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(8, 6))

        info = tk.Label(
            dialog,
            text="This slip enables T1 line 11600.",
            bg="light gray",
            anchor="w",
        )
        info.grid(row=1, column=0, columnspan=2, sticky="w", padx=8, pady=4)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=2, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            record = {"doc_type": "T1032"}
            if index is not None:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if index is not None else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_rc62_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Add RC62" if index is None else "Edit RC62")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="RC62",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(8, 6))

        info = tk.Label(
            dialog,
            text="Universal Child Care Benefit Statement",
            bg="light gray",
            anchor="w",
        )
        info.grid(row=1, column=0, columnspan=2, sticky="w", padx=8, pady=4)

        box10_label = tk.Label(
            dialog, text="Box 10 - Total benefit paid", bg="light gray", anchor="w"
        )
        box10_label.grid(row=2, column=0, sticky="w", padx=8, pady=4)
        box10_entry = tk.Entry(dialog, width=28)
        box10_entry.grid(row=2, column=1, padx=8, pady=4)
        box10_error = tk.Label(dialog, text="", fg="red", bg="light gray", anchor="w")
        box10_error.grid(row=2, column=2, sticky="w", padx=(0, 8), pady=4)
        self._bind_two_decimal_format(box10_entry)

        box12_label = tk.Label(
            dialog,
            text="Box 12 - Repayment of previous-year benefits",
            bg="light gray",
            anchor="w",
        )
        box12_label.grid(row=3, column=0, sticky="w", padx=8, pady=4)
        box12_entry = tk.Entry(dialog, width=28)
        box12_entry.grid(row=3, column=1, padx=8, pady=4)
        box12_error = tk.Label(dialog, text="", fg="red", bg="light gray", anchor="w")
        box12_error.grid(row=3, column=2, sticky="w", padx=(0, 8), pady=4)
        self._bind_two_decimal_format(box12_entry)

        if index is not None:
            existing = self.t4_records[index]
            value = existing.get("box_10", "")
            if isinstance(value, (int, float)):
                box10_entry.insert(0, f"{value:.2f}")
            elif value:
                box10_entry.insert(0, str(value))
            value = existing.get("box_12", "")
            if isinstance(value, (int, float)):
                box12_entry.insert(0, f"{value:.2f}")
            elif value:
                box12_entry.insert(0, str(value))

        def validate_amount(entry: tk.Entry, error_label: tk.Label) -> bool:
            raw = entry.get().strip()
            if not raw:
                error_label.config(text="")
                return True
            try:
                float(raw.replace(",", ""))
                error_label.config(text="")
                return True
            except ValueError:
                error_label.config(text="Enter a number")
                return False

        def on_amount_change(_event: tk.Event) -> None:
            validate_amount(box10_entry, box10_error)
            validate_amount(box12_entry, box12_error)

        box10_entry.bind("<KeyRelease>", on_amount_change)
        box12_entry.bind("<KeyRelease>", on_amount_change)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            if not validate_amount(box10_entry, box10_error):
                messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                return
            if not validate_amount(box12_entry, box12_error):
                messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                return

            record = {
                "doc_type": "RC62",
                "box_10": float(box10_entry.get().replace(",", "") or 0.0),
                "box_12": float(box12_entry.get().replace(",", "") or 0.0),
            }
            if index is not None:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if index is not None else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t4e_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T4E" if is_edit else "Add T4E")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T4E Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        payer_label = tk.Label(dialog, text="Payer's name", bg="light gray", anchor="w")
        payer_label.grid(row=1, column=0, sticky="w", padx=8, pady=6)
        payer_entry = tk.Entry(dialog, width=28)
        payer_entry.grid(row=1, column=1, padx=8, pady=6)
        self._bind_autocapitalize(payer_entry)

        amount_label = tk.Label(
            dialog,
            text="Employment insurance and other benefits (box 14)",
            bg="light gray",
            anchor="w",
        )
        amount_label.grid(row=2, column=0, sticky="w", padx=8, pady=4)
        amount_entry = tk.Entry(dialog, width=28)
        amount_entry.grid(row=2, column=1, padx=8, pady=4)
        error_label = tk.Label(dialog, text="", fg="red", bg="light gray", anchor="w")
        error_label.grid(row=2, column=2, sticky="w", padx=(0, 8), pady=4)
        self._bind_two_decimal_format(amount_entry)

        if is_edit:
            existing = self.t4_records[index]
            payer_entry.insert(0, str(existing.get("payer_name", "")))
            value = existing.get("box_14", "")
            if isinstance(value, (int, float)):
                amount_entry.insert(0, f"{value:.2f}")
            elif value:
                amount_entry.insert(0, str(value))

        def validate_amount() -> bool:
            raw = amount_entry.get().strip()
            if not raw:
                error_label.config(text="")
                return True
            try:
                float(raw.replace(",", ""))
                error_label.config(text="")
                return True
            except ValueError:
                error_label.config(text="Enter a number")
                return False

        def on_amount_change(_event: tk.Event) -> None:
            validate_amount()

        amount_entry.bind("<KeyRelease>", on_amount_change)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            payer_name = payer_entry.get().strip()
            if not payer_name:
                messagebox.showerror("Missing Data", "Payer's name is required.")
                return
            if not validate_amount():
                messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                return

            record = {
                "doc_type": "T4E",
                "payer_name": payer_name,
                "box_14": float(amount_entry.get().replace(",", "") or 0.0),
            }

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_schedule3_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Schedule 3" if index is None else "Edit Schedule 3")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="Schedule 3",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(8, 6))

        info = tk.Label(
            dialog,
            text="This slip enables T1 lines 12700 and 12701.",
            bg="light gray",
            anchor="w",
        )
        info.grid(row=1, column=0, columnspan=2, sticky="w", padx=8, pady=4)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=2, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            record = {"doc_type": "SCHED3"}
            if index is not None:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if index is not None else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t3_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T3" if is_edit else "Add T3")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T3 Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        payer_label = tk.Label(dialog, text="Payer's name", bg="light gray", anchor="w")
        payer_label.grid(row=1, column=0, sticky="w", padx=8, pady=6)
        payer_entry = tk.Entry(dialog, width=28)
        payer_entry.grid(row=1, column=1, padx=8, pady=6)
        self._bind_autocapitalize(payer_entry)

        boxes_container = tk.Frame(dialog, bg="light gray")
        boxes_container.grid(row=2, column=0, columnspan=3, sticky="w", padx=8)
        boxes_container.grid_columnconfigure(0, weight=1)

        box_rows: list[dict[str, tk.Widget]] = []
        header_labels_added = False
        box_name_map = {
            "25": "Capital gains",
        }

        def validate_amount(entry: tk.Entry, error: tk.Label) -> bool:
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            try:
                float(raw.replace(",", ""))
                error.config(text="")
                return True
            except ValueError:
                error.config(text="Enter a number")
                return False

        def add_box_row(box_value: str = "", amount_value: str = "") -> None:
            nonlocal header_labels_added
            if not header_labels_added:
                header_frame = tk.Frame(boxes_container, bg="light gray")
                header_frame.grid(row=0, column=0, sticky="w", pady=(0, 2))
                header_box = tk.Label(
                    header_frame,
                    text="Box",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_box.grid(row=0, column=0, sticky="w", padx=(0, 6))
                header_value = tk.Label(
                    header_frame,
                    text="Value",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_value.grid(row=0, column=1, sticky="w")
                header_labels_added = True

            row_frame = tk.Frame(boxes_container, bg="light gray")
            row_frame.grid(row=len(box_rows) + 1, column=0, sticky="w", pady=2)

            name_label = tk.Label(row_frame, text="", bg="light gray", anchor="w")
            name_label.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 2))

            box_entry = tk.Entry(row_frame, width=8)
            box_entry.grid(row=1, column=0, sticky="w", padx=(0, 6))
            amount_entry = tk.Entry(row_frame, width=28)
            amount_entry.grid(row=1, column=1, sticky="w", padx=(0, 6))
            error_label = tk.Label(row_frame, text="", fg="red", bg="light gray", anchor="w")
            error_label.grid(row=1, column=2, sticky="w")
            self._bind_two_decimal_format(amount_entry)

            if box_value:
                box_entry.insert(0, box_value)
                name_label.config(text=box_name_map.get(box_value, ""))
            if amount_value:
                amount_entry.insert(0, amount_value)

            def update_box_name() -> None:
                number = box_entry.get().strip()
                name_label.config(text=box_name_map.get(number, ""))

            def on_box_change(_event: tk.Event) -> None:
                update_box_name()

            def on_amount_change(_event: tk.Event) -> None:
                validate_amount(amount_entry, error_label)

            box_entry.bind("<FocusOut>", on_box_change)
            amount_entry.bind("<KeyRelease>", on_amount_change)

            box_rows.append(
                {"box_entry": box_entry, "amount_entry": amount_entry, "error": error_label}
            )
            add_btn.grid(row=len(box_rows) + 1, column=0, sticky="ew", pady=(4, 0))

        add_btn = tk.Button(boxes_container, text="+", width=36, command=add_box_row)
        add_btn.grid(row=0, column=0, sticky="ew", pady=(4, 0))

        if is_edit:
            existing = self.t4_records[index]
            payer_entry.insert(0, str(existing.get("payer_name", "")))
            existing_boxes = existing.get("boxes")
            if isinstance(existing_boxes, list):
                for box in existing_boxes:
                    if not isinstance(box, dict):
                        continue
                    box_value = str(box.get("box", "")).strip()
                    amount_value = box.get("amount", "")
                    amount_str = (
                        f"{amount_value:.2f}"
                        if isinstance(amount_value, (int, float))
                        else str(amount_value)
                    )
                    if box_value or amount_str:
                        add_box_row(box_value, amount_str)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            payer_name = payer_entry.get().strip()
            if not payer_name:
                messagebox.showerror("Missing Data", "Payer's name is required.")
                return

            boxes = []
            for row in box_rows:
                box_entry = row["box_entry"]
                amount_entry = row["amount_entry"]
                error_label = row["error"]
                box_value = box_entry.get().strip()
                amount_value = amount_entry.get().strip()
                if not box_value and not amount_value:
                    error_label.config(text="")
                    continue
                if not box_value:
                    messagebox.showerror("Missing Data", "Box number is required.")
                    box_entry.focus_set()
                    return
                if not amount_value:
                    error_label.config(text="Enter a number")
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                if not validate_amount(amount_entry, error_label):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                boxes.append({"box": box_value, "amount": float(amount_value)})

            record = {"doc_type": "T3", "payer_name": payer_name, "boxes": boxes}

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _open_t5013_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T5013" if is_edit else "Add T5013")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T5013 Information",
            bg="light gray",
            fg="black",
            font=("MS Sans Serif", 10, "bold"),
        )
        header.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 6))

        payer_label = tk.Label(dialog, text="Payer's name", bg="light gray", anchor="w")
        payer_label.grid(row=1, column=0, sticky="w", padx=8, pady=6)
        payer_entry = tk.Entry(dialog, width=28)
        payer_entry.grid(row=1, column=1, padx=8, pady=6)
        self._bind_autocapitalize(payer_entry)

        boxes_container = tk.Frame(dialog, bg="light gray")
        boxes_container.grid(row=2, column=0, columnspan=3, sticky="w", padx=8)
        boxes_container.grid_columnconfigure(0, weight=1)

        box_rows: list[dict[str, tk.Widget]] = []
        header_labels_added = False
        box_name_map = {
            "128": "Foreign business income",
            "135": "Foreign business tax paid",
            "146": "Other foreign income",
        }

        def validate_amount(entry: tk.Entry, error: tk.Label) -> bool:
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            try:
                float(raw.replace(",", ""))
                error.config(text="")
                return True
            except ValueError:
                error.config(text="Enter a number")
                return False

        def add_box_row(box_value: str = "", amount_value: str = "") -> None:
            nonlocal header_labels_added
            if not header_labels_added:
                header_frame = tk.Frame(boxes_container, bg="light gray")
                header_frame.grid(row=0, column=0, sticky="w", pady=(0, 2))
                header_box = tk.Label(
                    header_frame,
                    text="Box",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_box.grid(row=0, column=0, sticky="w", padx=(0, 6))
                header_value = tk.Label(
                    header_frame,
                    text="Value",
                    bg="light gray",
                    fg="black",
                    font=("MS Sans Serif", 8, "bold"),
                )
                header_value.grid(row=0, column=1, sticky="w")
                header_labels_added = True

            row_frame = tk.Frame(boxes_container, bg="light gray")
            row_frame.grid(row=len(box_rows) + 1, column=0, sticky="w", pady=2)

            name_label = tk.Label(row_frame, text="", bg="light gray", anchor="w")
            name_label.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 2))

            box_entry = tk.Entry(row_frame, width=8)
            box_entry.grid(row=1, column=0, sticky="w", padx=(0, 6))
            amount_entry = tk.Entry(row_frame, width=28)
            amount_entry.grid(row=1, column=1, sticky="w", padx=(0, 6))
            error_label = tk.Label(row_frame, text="", fg="red", bg="light gray", anchor="w")
            error_label.grid(row=1, column=2, sticky="w")
            self._bind_two_decimal_format(amount_entry)

            if box_value:
                box_entry.insert(0, box_value)
                name_label.config(text=box_name_map.get(box_value, ""))
            if amount_value:
                amount_entry.insert(0, amount_value)

            def update_box_name() -> None:
                number = box_entry.get().strip()
                name_label.config(text=box_name_map.get(number, ""))

            def on_box_change(_event: tk.Event) -> None:
                update_box_name()

            def on_amount_change(_event: tk.Event) -> None:
                validate_amount(amount_entry, error_label)

            box_entry.bind("<FocusOut>", on_box_change)
            amount_entry.bind("<KeyRelease>", on_amount_change)

            box_rows.append(
                {"box_entry": box_entry, "amount_entry": amount_entry, "error": error_label}
            )
            add_btn.grid(row=len(box_rows) + 1, column=0, sticky="ew", pady=(4, 0))

        add_btn = tk.Button(boxes_container, text="+", width=36, command=add_box_row)
        add_btn.grid(row=0, column=0, sticky="ew", pady=(4, 0))

        if is_edit:
            existing = self.t4_records[index]
            payer_entry.insert(0, str(existing.get("payer_name", "")))
            existing_boxes = existing.get("boxes")
            if isinstance(existing_boxes, list):
                for box in existing_boxes:
                    if not isinstance(box, dict):
                        continue
                    box_value = str(box.get("box", "")).strip()
                    amount_value = box.get("amount", "")
                    amount_str = (
                        f"{amount_value:.2f}"
                        if isinstance(amount_value, (int, float))
                        else str(amount_value)
                    )
                    if box_value or amount_str:
                        add_box_row(box_value, amount_str)

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)

        def on_save() -> None:
            payer_name = payer_entry.get().strip()
            if not payer_name:
                messagebox.showerror("Missing Data", "Payer's name is required.")
                return

            boxes = []
            for row in box_rows:
                box_entry = row["box_entry"]
                amount_entry = row["amount_entry"]
                error_label = row["error"]
                box_value = box_entry.get().strip()
                amount_value = amount_entry.get().strip()
                if not box_value and not amount_value:
                    error_label.config(text="")
                    continue
                if not box_value:
                    messagebox.showerror("Missing Data", "Box number is required.")
                    box_entry.focus_set()
                    return
                if not amount_value:
                    error_label.config(text="Enter a number")
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                if not validate_amount(amount_entry, error_label):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    amount_entry.focus_set()
                    return
                boxes.append({"box": box_value, "amount": float(amount_value)})

            record = {"doc_type": "T5013", "payer_name": payer_name, "boxes": boxes}

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(
            btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save
        )
        save_btn.pack(side="left", padx=6)
        cancel_btn = tk.Button(btn_frame, text="Cancel", width=10, command=close_dialog)
        cancel_btn.pack(side="left", padx=6)

    def _get_selected_index(self) -> int | None:
        selection = self.t4_list.curselection()
        if not selection:
            return None
        index = selection[0]
        if index >= len(self.t4_records):
            return None
        return index

    def open_edit_document_dialog(self, _event: tk.Event | None = None) -> None:
        index = self._get_selected_index()
        if index is None:
            messagebox.showinfo("Select a Slip", "Please select a slip to edit.")
            return
        doc_type = self.t4_records[index].get("doc_type", "T4")
        if doc_type == "T4A":
            self._open_t4a_dialog(index)
        elif doc_type == "T5":
            self._open_t5_dialog(index)
        elif doc_type == "T4AP":
            self._open_t4ap_dialog(index)
        elif doc_type == "T2202":
            self._open_t2202_dialog(index)
        elif doc_type == "T1":
            self._open_t1_dialog(index)
        elif doc_type == "CHARITY":
            self._open_charity_dialog(index)
        elif doc_type == "T4AOAS":
            self._open_t4a_oas_dialog(index)
        elif doc_type == "T1032":
            self._open_t1032_dialog(index)
        elif doc_type == "RC62":
            self._open_rc62_dialog(index)
        elif doc_type == "T4E":
            self._open_t4e_dialog(index)
        elif doc_type == "SCHED3":
            self._open_schedule3_dialog(index)
        elif doc_type == "T3":
            self._open_t3_dialog(index)
        elif doc_type == "T5013":
            self._open_t5013_dialog(index)
        else:
            self._open_t4_dialog(index)

    def delete_selected_document(self) -> None:
        index = self._get_selected_index()
        if index is None:
            messagebox.showinfo("Select a Slip", "Please select a slip to delete.")
            return
        record = self.t4_records[index]
        doc_type = record.get("doc_type", "T4")
        employer = record.get("employer_name", "this employer")
        payer = record.get("payer_name", "this payer")
        if doc_type == "T4":
            label = employer
        elif doc_type == "T5":
            label = payer
        elif doc_type == "T4AP":
            label = "T4A(P)"
        elif doc_type == "T2202":
            label = record.get("institution_name", "this institution")
        elif doc_type == "T1":
            label = "T1"
        elif doc_type == "CHARITY":
            label = record.get("charity_name", "this charity")
        elif doc_type == "T4AOAS":
            label = payer
        elif doc_type == "T1032":
            label = "T1032"
        elif doc_type == "RC62":
            label = "RC62"
        elif doc_type == "T4E":
            label = payer
        elif doc_type == "SCHED3":
            label = "Schedule 3"
        elif doc_type == "T3":
            label = payer
        elif doc_type == "T5013":
            label = payer
        else:
            label = payer
        confirm = messagebox.askyesno(
            "Delete Slip", f"Delete {doc_type} for {label}?"
        )
        if not confirm:
            return
        del self.t4_records[index]
        self._refresh_list()

    def save_file(self) -> None:
        if not self.t4_records:
            messagebox.showinfo("Nothing to Save", "No slips to save.")
            return
        self._validate_taxpayer_info()

        last_name = self.taxpayer_info.get("last_name", "").strip().upper()
        tax_year = self.taxpayer_info.get("tax_year", "").strip()
        initial_name = ""
        if last_name and tax_year:
            initial_name = f"{last_name}-{tax_year}.json"

        file_path = filedialog.asksaveasfilename(
            title="Save File",
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json")],
            initialfile=initial_name or None,
        )
        if not file_path:
            return

        payload = {"t4_records": self.t4_records, "taxpayer": self.taxpayer_info}
        try:
            with open(file_path, "w", encoding="utf-8") as file_handle:
                json.dump(payload, file_handle, indent=2)
        except OSError as err:
            messagebox.showerror("Save Failed", f"Could not save file:\n{err}")

    def print_file(self) -> None:
        if not self.t4_records:
            messagebox.showinfo("Nothing to Print", "No slips to print.")
            return
        self._validate_taxpayer_info()

        last_name = self.taxpayer_info.get("last_name", "").strip().upper()
        tax_year = self.taxpayer_info.get("tax_year", "").strip()
        initial_name = ""
        if last_name and tax_year:
            initial_name = f"{last_name}-{tax_year}.pdf"

        file_path = filedialog.asksaveasfilename(
            title="Print to PDF",
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            initialfile=initial_name or None,
        )
        if not file_path:
            return

        try:
            self._write_pdf(file_path)
        except Exception as err:
            messagebox.showerror("Print Failed", f"Could not write PDF:\n{err}")
            return

        messagebox.showinfo("Print Complete", "PDF saved successfully.")

    def open_file(self) -> None:
        initial_dir = ""
        if self.last_file_path:
            initial_dir = os.path.dirname(self.last_file_path)
        file_path = filedialog.askopenfilename(
            title="Open File",
            filetypes=[("JSON Files", "*.json")],
            initialdir=initial_dir or None,
        )
        if not file_path:
            return
        self._open_file_path(file_path)

    def _open_last_file(self) -> None:
        if not self.last_file_path or not os.path.exists(self.last_file_path):
            messagebox.showerror(
                "Open Failed", "Last file not found. Please choose another file."
            )
            return
        self._open_file_path(self.last_file_path)

    def _open_file_path(self, file_path: str) -> None:
        try:
            with open(file_path, "r", encoding="utf-8") as file_handle:
                payload = json.load(file_handle)
        except (OSError, json.JSONDecodeError) as err:
            messagebox.showerror("Open Failed", f"Could not open file:\n{err}")
            return

        if not isinstance(payload, dict) or "t4_records" not in payload:
            messagebox.showerror("Open Failed", "Invalid file format.")
            return

        taxpayer = payload.get("taxpayer", {})
        records = payload.get("t4_records", [])
        if not isinstance(records, list):
            messagebox.showerror("Open Failed", "Invalid file format.")
            return

        normalized_records = []
        for record in records:
            if not isinstance(record, dict):
                continue
            if "doc_type" not in record:
                record = {**record, "doc_type": "T4"}
            normalized_records.append(record)
        self.t4_records = normalized_records
        if isinstance(taxpayer, dict):
            self.taxpayer_info = {
                "first_name": str(taxpayer.get("first_name", "")),
                "last_name": str(taxpayer.get("last_name", "")),
                "sin": str(taxpayer.get("sin", "")),
                "tax_year": str(taxpayer.get("tax_year", "")),
            }
            self.first_name_entry.delete(0, tk.END)
            self.first_name_entry.insert(0, self.taxpayer_info["first_name"])
            self.last_name_entry.delete(0, tk.END)
            self.last_name_entry.insert(0, self.taxpayer_info["last_name"])
            self.sin_entry.delete(0, tk.END)
            self.sin_entry.insert(0, self.taxpayer_info["sin"])
            self.tax_year_entry.delete(0, tk.END)
            self.tax_year_entry.insert(0, self.taxpayer_info["tax_year"])
            self._validate_taxpayer_info()
        self._refresh_list()
        self.last_file_path = file_path
        self._save_last_file_path(file_path)

    def _write_pdf(self, file_path: str) -> None:
        lines = self._build_pdf_lines()
        if rl_canvas is None or letter is None:
            raise RuntimeError(
                "PDF export requires the 'reportlab' package. Install with: pip install reportlab"
            )

        pdf = rl_canvas.Canvas(file_path, pagesize=letter)
        width, height = letter
        left_margin = 72
        top_margin = height - 72
        line_height = 14
        y = top_margin

        for line in lines:
            if y < 72:
                pdf.showPage()
                y = top_margin
            pdf.drawString(left_margin, y, line)
            y -= line_height

        pdf.save()

    def _build_pdf_lines(self) -> list[str]:
        lines = ["BenTax - Slip Summary", ""]
        first = self.taxpayer_info.get("first_name", "").strip()
        last = self.taxpayer_info.get("last_name", "").strip()
        sin = self.taxpayer_info.get("sin", "").strip()
        tax_year = self.taxpayer_info.get("tax_year", "").strip()
        if first or last or sin or tax_year:
            lines.append("Taxpayer Information")
            if first or last:
                lines.append(f"  Name: {first} {last}".strip())
            if sin:
                lines.append(f"  SIN: {sin}")
            if tax_year:
                lines.append(f"  Tax Year: {tax_year}")
            lines.append("")
        for record in self.t4_records:
            doc_type = record.get("doc_type", "T4")
            if doc_type == "T4A":
                payer = record.get("payer_name", "Unknown Payer")
                lines.append(f"T4A: {payer}")
                boxes = record.get("boxes")
                if isinstance(boxes, list) and boxes:
                    for box in boxes:
                        if not isinstance(box, dict):
                            continue
                        box_number = str(box.get("box", "")).strip()
                        amount = box.get("amount", 0.0)
                        if not box_number:
                            continue
                        try:
                            amount_value = float(amount)
                        except (TypeError, ValueError):
                            amount_value = 0.0
                        lines.append(f"  Box {box_number}: ${amount_value:,.2f}")
                else:
                    box_105 = record.get("box_105")
                    if box_105 is not None:
                        lines.append(
                            "  Scholarships, fellowships, bursaries, artists' project grants (box 105): "
                            f"${box_105:,.2f}"
                        )
            elif doc_type == "T5":
                payer = record.get("payer_name", "Unknown Payer")
                lines.append(f"T5: {payer}")
                boxes = record.get("boxes")
                if isinstance(boxes, list) and boxes:
                    for box in boxes:
                        if not isinstance(box, dict):
                            continue
                        box_number = str(box.get("box", "")).strip()
                        amount = box.get("amount", 0.0)
                        if not box_number:
                            continue
                        try:
                            amount_value = float(amount)
                        except (TypeError, ValueError):
                            amount_value = 0.0
                        lines.append(f"  Box {box_number}: ${amount_value:,.2f}")
            elif doc_type == "T4AP":
                lines.append("T4A(P)")
                boxes = record.get("boxes")
                if isinstance(boxes, list) and boxes:
                    for box in boxes:
                        if not isinstance(box, dict):
                            continue
                        box_number = str(box.get("box", "")).strip()
                        amount = box.get("amount", 0.0)
                        if not box_number:
                            continue
                        try:
                            amount_value = float(amount)
                        except (TypeError, ValueError):
                            amount_value = 0.0
                        lines.append(f"  Box {box_number}: ${amount_value:,.2f}")
            elif doc_type == "T2202":
                institution = record.get("institution_name", "Unknown Institution")
                lines.append(f"T2202: {institution}")
                lines.append(
                    "  Number of months part-time (box 24): "
                    f"{record.get('months_part_time', 0.0):g}"
                )
                lines.append(
                    "  Number of months full-time (box 25): "
                    f"{record.get('months_full_time', 0.0):g}"
                )
                lines.append(
                    "  Eligible tuition fees, part-time and full-time (box 26): "
                    f"${record.get('eligible_tuition_fees', 0.0):,.2f}"
                )
            elif doc_type == "T1":
                lines.append("T1: Tax Return")
                t1_lines = [
                    (
                        "10100",
                        "Employment income",
                        record.get("line_10100", 0.0),
                    ),
                    (
                        "10105",
                        "Tax-exempt income for emergency services volunteers",
                        record.get("line_10105", 0.0),
                    ),
                    (
                        "10120",
                        "Commissions included on line 10100",
                        record.get("line_10120", 0.0),
                    ),
                    (
                        "10130",
                        "Wage-loss replacement contributions",
                        record.get("line_10130", 0.0),
                    ),
                    (
                        "10400",
                        "Other employment income",
                        record.get("line_10400", 0.0),
                    ),
                    (
                        "11300",
                        "Old age security (OAS) pension",
                        record.get("line_11300", 0.0),
                    ),
                    (
                        "11400",
                        "CPP or QPP benefits",
                        record.get("line_11400", 0.0),
                    ),
                    (
                        "11410",
                        "Disability benefits included on line 11400",
                        record.get("line_11410", 0.0),
                    ),
                    (
                        "11500",
                        "Other pensions and superannuation",
                        record.get("line_11500", 0.0),
                    ),
                    (
                        "11600",
                        "Elected split-pension amount",
                        record.get("line_11600", 0.0),
                    ),
                    (
                        "11700",
                        "Universal child care benefit",
                        record.get("line_11700", 0.0),
                    ),
                    (
                        "11701",
                        "UCCB amount designated to a dependant",
                        record.get("line_11701", 0.0),
                    ),
                    (
                        "11900",
                        "Employment insurance (EI) and other benefits",
                        record.get("line_11900", 0.0),
                    ),
                    (
                        "11905",
                        "EI maternity and parental benefits, and PPIP benefits",
                        record.get("line_11905", 0.0),
                    ),
                    (
                        "12000",
                        "Amount of dividends (eligible and other than eligible)",
                        record.get("line_12000", 0.0),
                    ),
                    (
                        "12010",
                        "Amount of dividends (other than eligible)",
                        record.get("line_12010", 0.0),
                    ),
                    (
                        "12100",
                        "Interest and other investment income",
                        record.get("line_12100", 0.0),
                    ),
                    (
                        "12200",
                        "Net partnership income (limited or non-active partners only)",
                        record.get("line_12200", 0.0),
                    ),
                    (
                        "12500",
                        "Registered disability savings plan (RDSP) income",
                        record.get("line_12500", 0.0),
                    ),
                    (
                        "12599",
                        "Gross rental income",
                        record.get("line_12599", 0.0),
                    ),
                    (
                        "12600",
                        "Net rental income",
                        record.get("line_12600", 0.0),
                    ),
                    (
                        "12700",
                        "Taxable capital gains",
                        record.get("line_12700", 0.0),
                    ),
                    (
                        "12701",
                        "Capital gains reduction",
                        record.get("line_12701", 0.0),
                    ),
                ]

                for line_no, label, value in t1_lines:
                    try:
                        amount = float(value)
                    except (TypeError, ValueError):
                        continue
                    if abs(amount) < 0.005:
                        continue
                    lines.append(f"  {line_no} {label}: ${amount:,.2f}")
            elif doc_type == "T4AOAS":
                payer = record.get("payer_name", "Unknown Payer")
                amount = record.get("box_42", 0.0)
                lines.append(f"T4A(OAS): {payer}")
                lines.append(
                    f"  Old age security pension (box 42): ${amount:,.2f}"
                )
            elif doc_type == "T1032":
                lines.append("T1032")
            elif doc_type == "RC62":
                box10 = record.get("box_10", 0.0)
                box12 = record.get("box_12", 0.0)
                lines.append("RC62")
                lines.append(f"  Box 10 - Total benefit paid: ${box10:,.2f}")
                lines.append(
                    f"  Box 12 - Repayment of previous-year benefits: ${box12:,.2f}"
                )
            elif doc_type == "T4E":
                payer = record.get("payer_name", "Unknown Payer")
                amount = record.get("box_14", 0.0)
                lines.append(f"T4E: {payer}")
                lines.append(
                    f"  Employment insurance and other benefits (box 14): ${amount:,.2f}"
                )
            elif doc_type == "T3":
                payer = record.get("payer_name", "Unknown Payer")
                lines.append(f"T3: {payer}")
                boxes = record.get("boxes")
                if isinstance(boxes, list) and boxes:
                    for box in boxes:
                        if not isinstance(box, dict):
                            continue
                        box_number = str(box.get("box", "")).strip()
                        amount = box.get("amount", 0.0)
                        if not box_number:
                            continue
                        try:
                            amount_value = float(amount)
                        except (TypeError, ValueError):
                            amount_value = 0.0
                        lines.append(f"  Box {box_number}: ${amount_value:,.2f}")
            elif doc_type == "T5013":
                payer = record.get("payer_name", "Unknown Payer")
                lines.append(f"T5013: {payer}")
                boxes = record.get("boxes")
                if isinstance(boxes, list) and boxes:
                    for box in boxes:
                        if not isinstance(box, dict):
                            continue
                        box_number = str(box.get("box", "")).strip()
                        amount = box.get("amount", 0.0)
                        if not box_number:
                            continue
                        try:
                            amount_value = float(amount)
                        except (TypeError, ValueError):
                            amount_value = 0.0
                        lines.append(f"  Box {box_number}: ${amount_value:,.2f}")
            elif doc_type == "CHARITY":
                charity = record.get("charity_name", "Unknown Charity")
                amount = record.get("amount", 0.0)
                lines.append(f"Charitable Donation: {charity}")
                lines.append(f"  Amount: ${amount:,.2f}")
            else:
                employer = record.get("employer_name", "Unknown Employer")
                lines.append(f"T4: {employer}")
                lines.append(
                    f"  Employment income (box 14): ${record.get('employment_income', 0.0):,.2f}"
                )
                lines.append(
                    f"  Commissions (box 42): ${record.get('commissions', 0.0):,.2f}"
                )
                lines.append(
                    f"  Income tax deducted (box 22): ${record.get('income_tax_deducted', 0.0):,.2f}"
                )
                lines.append(
                    f"  Employee's CPP contributions (box 16): ${record.get('cpp_contributions', 0.0):,.2f}"
                )
                lines.append(
                    f"  EI insurable earnings (box 24): ${record.get('ei_insurable_earnings', 0.0):,.2f}"
                )
                lines.append(
                    f"  Employee's EI premiums (box 18): ${record.get('ei_premiums', 0.0):,.2f}"
                )
                lines.append(
                    f"  CPP/QPP pensionable earnings (box 26): ${record.get('cpp_qpp_pensionable', 0.0):,.2f}"
                )
                lines.append(
                    f"  Union dues (box 44): ${record.get('union_dues', 0.0):,.2f}"
                )
            lines.append("")
        return lines

    def _build_pdf_pages(self, lines: list[str]) -> list[bytes]:
        leading = 14
        max_lines = 45
        pages = []
        for start in range(0, len(lines), max_lines):
            chunk = lines[start : start + max_lines]
            escaped = [self._escape_pdf_text(line) for line in chunk]
            text_lines = ["BT", "/F1 12 Tf", "72 740 Td", f"{leading} TL"]
            for line in escaped:
                text_lines.append(f"({line}) Tj")
                text_lines.append("T*")
            text_lines.append("ET")
            content = "\n".join(text_lines) + "\n"
            pages.append(content.encode("ascii"))
        if not pages:
            pages.append(b"")
        return pages

    def _wrap_pdf_pages(self, content_streams: list[bytes]) -> bytes:
        objects: list[bytes] = []
        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")

        pages_kids = []
        contents_refs = []
        base_index = 3
        for i in range(len(content_streams)):
            page_obj_num = base_index + i
            contents_obj_num = base_index + len(content_streams) + i
            pages_kids.append(f"{page_obj_num} 0 R".encode("ascii"))
            contents_refs.append(contents_obj_num)

        kids_bytes = b" ".join(pages_kids)
        objects.append(
            b"<< /Type /Pages /Kids ["
            + kids_bytes
            + b"] /Count "
            + str(len(content_streams)).encode("ascii")
            + b" >>"
        )

        for contents_obj_num in contents_refs:
            objects.append(
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                b"/Contents "
                + str(contents_obj_num).encode("ascii")
                + b" 0 R /Resources << /Font << /F1 5 0 R >> >> >>"
            )

        for content_stream in content_streams:
            stream = b"<< /Length " + str(len(content_stream)).encode("ascii") + b" >>\n"
            stream += b"stream\n" + content_stream + b"endstream"
            objects.append(stream)

        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

        xref_positions = []
        pdf = b"%PDF-1.4\n"
        for index, obj in enumerate(objects, start=1):
            xref_positions.append(len(pdf))
            pdf += f"{index} 0 obj\n".encode("ascii") + obj + b"\nendobj\n"

        xref_offset = len(pdf)
        pdf += b"xref\n0 " + str(len(objects) + 1).encode("ascii") + b"\n"
        pdf += b"0000000000 65535 f \n"
        for position in xref_positions:
            pdf += f"{position:010d} 00000 n \n".encode("ascii")

        pdf += (
            b"trailer\n"
            b"<< /Size "
            + str(len(objects) + 1).encode("ascii")
            + b" /Root 1 0 R >>\n"
            b"startxref\n"
            + str(xref_offset).encode("ascii")
            + b"\n%%EOF\n"
        )
        return pdf

    def _escape_pdf_text(self, text: str) -> str:
        safe = text.encode("ascii", "replace").decode("ascii")
        return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def main() -> None:
    root = tk.Tk()
    root.geometry("720x420")
    TaxApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

