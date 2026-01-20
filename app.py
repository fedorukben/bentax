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
        self._bind_shortcuts()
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

    def _bind_shortcuts(self) -> None:
        bindings = (
            ("a", self._handle_add_shortcut),
            ("e", self._handle_edit_shortcut),
            ("s", self._handle_save_shortcut),
            ("p", self._handle_print_shortcut),
        )
        for key, handler in bindings:
            for variant in (key.lower(), key.upper()):
                self.root.bind(f"<KeyPress-{variant}>", handler)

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
            elif doc_type == "T1M":
                self.t4_list.insert(tk.END, "T1-M: Moving Expenses Deduction")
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
            elif doc_type == "T1M":
                self.t4_list.insert(tk.END, "T1-M: Moving Expenses Deduction")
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

        def open_t1m() -> None:
            if any(record.get("doc_type") == "T1M" for record in self.t4_records):
                messagebox.showinfo(
                    "T1-M Already Exists", "Only one T1-M slip can be added."
                )
                return
            close_dialog()
            self._open_t1m_dialog()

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
            ("T1-M: Moving Expenses Deduction", open_t1m),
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
        if any(record.get("doc_type") == "T1M" for record in self.t4_records):
            slip_options = [
                (label, handler)
                for label, handler in slip_options
                if not label.startswith("T1-M:")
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

        def _coerce_float(value: object) -> float | None:
            value = value or 0.0
            if isinstance(value, str):
                value = value.replace(",", "")
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        def sum_t4_value(key: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type", "T4") != "T4":
                    continue
                value = _coerce_float(record.get(key, 0.0))
                if value is None:
                    continue
                total = total + value
            return total

        def sum_t4_box(box_number: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type", "T4") != "T4":
                    continue
                box_key = f"box_{box_number}"
                value = _coerce_float(record.get(box_key, 0.0))
                if value is None:
                    continue
                total = total + value
            return total

        def sum_t4aoas_value(key: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T4AOAS":
                    continue
                value = _coerce_float(record.get(key, 0.0))
                if value is None:
                    continue
                total = total + value
            return total

        def sum_rc62_box(box_number: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "RC62":
                    continue
                box_key = f"box_{box_number}"
                value = _coerce_float(record.get(box_key, 0.0))
                if value is None:
                    continue
                total = total + value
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
                    amount = _coerce_float(box.get("amount", 0.0))
                    if amount is None:
                        continue
                    total = total + amount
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
                    amount = _coerce_float(box.get("amount", 0.0))
                    if amount is None:
                        continue
                    total = total + amount
            return total

        def sum_t4e_value(key: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T4E":
                    continue
                value = _coerce_float(record.get(key, 0.0))
                if value is None:
                    continue
                total = total + value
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
                    amount = _coerce_float(box.get("amount", 0.0))
                    if amount is None:
                        continue
                    total = total + amount
            return total

        def sum_t4rsp_boxes() -> float:
            total = 0.0
            box_numbers = ["16", "18", "20", "22", "26", "28"]
            for record in self.t4_records:
                if record.get("doc_type") != "T4RSP":
                    continue
                boxes = record.get("boxes")
                if not isinstance(boxes, list):
                    continue
                for box in boxes:
                    if not isinstance(box, dict):
                        continue
                    box_number = str(box.get("box", "")).strip()
                    if box_number not in box_numbers:
                        continue
                    amount = _coerce_float(box.get("amount", 0.0))
                    if amount is None:
                        continue
                    total = total + amount
            return total

        def sum_t4fhsa_box(box_number: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T4FHSA":
                    continue
                boxes = record.get("boxes")
                if not isinstance(boxes, list):
                    continue
                for box in boxes:
                    if not isinstance(box, dict):
                        continue
                    if str(box.get("box", "")).strip() != box_number:
                        continue
                    amount = _coerce_float(box.get("amount", 0.0))
                    if amount is None:
                        continue
                    total = total + amount
            return total

        def sum_t5007_box(box_number: str) -> float:
            total = 0.0
            for record in self.t4_records:
                if record.get("doc_type") != "T5007":
                    continue
                boxes = record.get("boxes")
                if not isinstance(boxes, list):
                    continue
                for box in boxes:
                    if not isinstance(box, dict):
                        continue
                    if str(box.get("box", "")).strip() != box_number:
                        continue
                    amount = _coerce_float(box.get("amount", 0.0))
                    if amount is None:
                        continue
                    total = total + amount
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
                "",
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
            (
                "",
                "Line 12700 minus line 12701",
                "line_12700_minus_12701",
                "auto",
                "",
            ),
            (
                "",
                "Support payments received (See Guide P102)",
                None,
                "text",
                "",
            ),
            (
                "12799",
                "   Total",
                "line_12799",
                "manual",
                "",
            ),
            (
                "12800",
                "   Taxable amount",
                "line_12800",
                "conditional_manual",
                "",
            ),
            (
                "12900",
                "Registered retirement savings plan (RRSP) income",
                "line_12900",
                "auto",
                "",
            ),
            (
                "12905",
                "Taxable first home savings account (FHSA) income",
                "line_12905",
                "auto",
                "",
            ),
            (
                "12906",
                "Taxable FHSA income - other",
                "line_12906",
                "auto",
                "",
            ),
            (
                "13000",
                "Other income",
                "line_13000",
                "manual",
                "",
            ),
            (
                "13010",
                "Taxable scholarships, fellowships, bursaries, and artists' project grants",
                "line_13010",
                "auto",
                "",
            ),
            (
                "",
                "Add lines 1 to 13 and lines 16 to 22",
                "line_total_income",
                "auto",
                "",
            ),
            (
                "",
                "Net self-employment income",
                "line_net_self_employment",
                "manual",
                "",
            ),
            (
                "",
                "Line 23 plus line 29",
                "line_23_plus_29",
                "auto",
                "",
            ),
            (
                "14400",
                "Workers' compensation benefits",
                "line_14400",
                "auto",
                "",
            ),
            (
                "14500",
                "Social assistance payments",
                "line_14500",
                "auto",
                "",
            ),
            (
                "14600",
                "Net federal supplements paid",
                "line_14600",
                "auto",
                "",
            ),
            (
                "14700",
                "Add lines 31 to 33",
                "line_14700",
                "auto",
                "",
            ),
            (
                "15000",
                "Total income",
                "line_15000",
                "auto",
                "",
            ),
            (
                "20600",
                "Pension adjustment",
                "line_20600",
                "auto",
                "",
            ),
            (
                "20700",
                "Registered pension plan (RPP) deduction",
                "line_20700",
                "auto",
                "",
            ),
            (
                "20800",
                "RRSP deduction",
                "line_20800",
                "conditional_manual",
                "REQ: Schedule 7",
            ),
            (
                "20805",
                "FHSA deduction",
                "line_20805",
                "conditional_manual",
                "REQ: Schedule 15",
            ),
            (
                "20810",
                "Pooled registered pension plan employer contributions",
                "line_20810",
                "manual",
                "",
            ),
            (
                "21000",
                "Deduction for elected split-pension amount",
                "line_21000",
                "conditional_manual",
                "REQ: T1032",
            ),
            (
                "21200",
                "Annual union, professional, or like dues",
                "line_21200",
                "auto",
                "",
            ),
            (
                "21300",
                "Universal child care benefit (UCCB) repayment",
                "line_21300",
                "auto",
                "",
            ),
            (
                "21400",
                "Child care expenses",
                "line_21400",
                "conditional_manual",
                "REQ: T778",
            ),
            (
                "21500",
                "Disability supports deduction",
                "line_21500",
                "conditional_manual",
                "REQ: T929",
            ),
            (
                "",
                "Business investment loss",
                None,
                "text",
                "",
            ),
            (
                "21698",
                "   Gross Period 1",
                "line_21698",
                "manual",
                "",
            ),
            (
                "21699",
                "   Gross Period 2",
                "line_21699",
                "manual",
                "",
            ),
            (
                "21700",
                "   Allowable business investment loss deduction",
                "line_21700",
                "manual",
                "",
            ),
            (
                "21900",
                "Moving expenses",
                "line_21900",
                "conditional_manual",
                "REQ: T1-M",
            ),
            (
                "",
                "Support payments made",
                None,
                "text",
                "",
            ),
            (
                "21999",
                "   Total",
                "line_21999",
                "manual",
                "",
            ),
            (
                "22000",
                "   Allowable deduction",
                "line_22000",
                "conditional_manual",
                "",
            ),
            (
                "22100",
                "Carrying charges, interest expenses and other expenses",
                "line_22100",
                "manual",
                "",
            ),
            (
                "22200",
                "Deduction for CPP or QPP contributions on self-employment income and other earnings",
                "line_22200",
                "conditional_manual",
                "REQ: Schedule 8",
            ),
            (
                "22215",
                "Deduction for CPP or QPP enhanced contributions on employment income",
                "line_22215",
                "conditional_manual",
                "REQ: Schedule 8",
            ),
            (
                "22400",
                "Exploration and development expenses",
                "line_22400",
                "conditional_manual",
                "REQ: T1229",
            ),
            (
                "22900",
                "Other employment expenses",
                "line_22900",
                "manual",
                "",
            ),
            (
                "23100",
                "Clergy residence deduction",
                "line_23100",
                "conditional_manual",
                "REQ: T1223",
            ),
            (
                "23200",
                "Other deductions",
                "line_23200",
                "manual",
                "",
            ),
            (
                "23300",
                "Add lines 37 to 54",
                "line_23300",
                "auto",
                "",
            ),
            (
                "23400",
                "Net income before adjustments",
                "line_23400",
                "auto",
                "",
            ),
            (
                "23500",
                "Social benefit repayment",
                "line_23500",
                "conditional_manual",
                "",
            ),
            (
                "23600",
                "Net income",
                "line_23600",
                "auto",
                "",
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
        has_schedule7 = any(
            record.get("doc_type") == "SCHED7" for record in self.t4_records
        )
        has_schedule15 = any(
            record.get("doc_type") == "SCHED15" for record in self.t4_records
        )
        has_t778 = any(
            record.get("doc_type") == "T778" for record in self.t4_records
        )
        has_t929 = any(
            record.get("doc_type") == "T929" for record in self.t4_records
        )
        has_t1m = any(
            record.get("doc_type") == "T1M" for record in self.t4_records
        )
        has_schedule8 = any(
            record.get("doc_type") == "SCHED8" for record in self.t4_records
        )
        has_t1229 = any(
            record.get("doc_type") == "T1229" for record in self.t4_records
        )
        has_t1223 = any(
            record.get("doc_type") == "T1223" for record in self.t4_records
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

        def update_12700_minus_12701() -> None:
            try:
                amount_12700 = float(entries["line_12700"].get() or 0.0)
            except (TypeError, ValueError):
                amount_12700 = 0.0
            try:
                amount_12701 = float(entries["line_12701"].get() or 0.0)
            except (TypeError, ValueError):
                amount_12701 = 0.0
            result = amount_12700 - amount_12701
            set_auto_value("line_12700_minus_12701", result)

        def update_total_income() -> None:
            line_keys = [
                "line_10100", "line_10400", "line_11300", "line_11400", "line_11500",
                "line_11600", "line_11700", "line_11900", "line_12000", "line_12100",
                "line_12200", "line_12500", "line_12600", "line_12800", "line_12900",
                "line_12905", "line_12906", "line_13000", "line_13010"
            ]
            total = 0.0
            for key in line_keys:
                if key not in entries:
                    continue
                try:
                    value_str = entries[key].get() or "0"
                    # Remove commas and convert to float
                    value_str = value_str.replace(",", "")
                    value = float(value_str)
                    total += value
                except (TypeError, ValueError):
                    continue
            set_auto_value("line_total_income", total)

        def update_line_23_plus_29() -> None:
            try:
                value_str = entries["line_net_self_employment"].get() or "0"
                value_str = value_str.replace(",", "")
                net_self_employment = float(value_str)
            except (TypeError, ValueError):
                net_self_employment = 0.0
            try:
                value_str = entries["line_total_income"].get() or "0"
                value_str = value_str.replace(",", "")
                total_income = float(value_str)
            except (TypeError, ValueError):
                total_income = 0.0
            result = net_self_employment + total_income
            set_auto_value("line_23_plus_29", result)

        def update_line_14700() -> None:
            try:
                value_str = entries["line_14400"].get() or "0"
                value_str = value_str.replace(",", "")
                line_14400 = float(value_str)
            except (TypeError, ValueError):
                line_14400 = 0.0
            try:
                value_str = entries["line_14500"].get() or "0"
                value_str = value_str.replace(",", "")
                line_14500 = float(value_str)
            except (TypeError, ValueError):
                line_14500 = 0.0
            try:
                value_str = entries["line_14600"].get() or "0"
                value_str = value_str.replace(",", "")
                line_14600 = float(value_str)
            except (TypeError, ValueError):
                line_14600 = 0.0
            result = line_14400 + line_14500 + line_14600
            set_auto_value("line_14700", result)

        def update_line_15000() -> None:
            try:
                value_str = entries["line_14700"].get() or "0"
                value_str = value_str.replace(",", "")
                line_14700 = float(value_str)
            except (TypeError, ValueError):
                line_14700 = 0.0
            try:
                value_str = entries["line_23_plus_29"].get() or "0"
                value_str = value_str.replace(",", "")
                line_23_plus_29 = float(value_str)
            except (TypeError, ValueError):
                line_23_plus_29 = 0.0
            result = line_14700 + line_23_plus_29
            set_auto_value("line_15000", result)

        def get_t1m_line_29() -> float:
            for record in self.t4_records:
                if record.get("doc_type") == "T1M":
                    return float(record.get("line_29", 0.0) or 0.0)
            return 0.0

        def update_line_21900() -> None:
            if has_t1m:
                value = get_t1m_line_29()
                set_auto_value("line_21900", value)
            else:
                set_auto_value("line_21900", 0.0)

        def update_line_22000_state() -> None:
            try:
                amount_21999 = float(entries["line_21999"].get() or 0.0)
            except (TypeError, ValueError):
                amount_21999 = 0.0
            set_manual_zero_if_disabled("line_22000", amount_21999 != 0.0)

        def update_line_23300() -> None:
            line_keys = ["line_20700", "line_20800", "line_20805", "line_21000", "line_21200", "line_21300",
                        "line_21400", "line_21500", "line_21700", "line_21900", "line_22000", "line_22100",
                        "line_22200", "line_22215", "line_22400", "line_22900", "line_23100", "line_23200"]
            total = 0.0
            for key in line_keys:
                try:
                    value_str = entries[key].get() or "0"
                    value_str = value_str.replace(",", "")
                    total = total + float(value_str)
                except (TypeError, ValueError):
                    continue
            set_auto_value("line_23300", total)

        def update_line_23400() -> None:
            try:
                value_str = entries["line_15000"].get() or "0"
                value_str = value_str.replace(",", "")
                line_15000 = float(value_str)
            except (TypeError, ValueError):
                line_15000 = 0.0
            try:
                value_str = entries["line_23300"].get() or "0"
                value_str = value_str.replace(",", "")
                line_23300 = float(value_str)
            except (TypeError, ValueError):
                line_23300 = 0.0
            result = line_15000 - line_23300
            if result < 0:
                # Show negative in brackets (e.g., (100.00))
                entry = entries["line_23400"]
                entry.config(state="normal")
                entry.delete(0, tk.END)
                entry.insert(0, f"({abs(result):,.2f})")
                entry.config(state="readonly")
            else:
                set_auto_value("line_23400", result)

        def update_line_23500_state() -> None:
            try:
                value_str = entries["line_11900"].get() or "0"
                value_str = value_str.replace(",", "")
                line_11900 = float(value_str)
            except (TypeError, ValueError):
                line_11900 = 0.0
            try:
                value_str = entries["line_11300"].get() or "0"
                value_str = value_str.replace(",", "")
                line_11300 = float(value_str)
            except (TypeError, ValueError):
                line_11300 = 0.0
            try:
                value_str = entries["line_14600"].get() or "0"
                value_str = value_str.replace(",", "")
                line_14600 = float(value_str)
            except (TypeError, ValueError):
                line_14600 = 0.0
            try:
                value_str = entries["line_23400"].get() or "0"
                # Remove brackets if present
                value_str = value_str.replace("(", "").replace(")", "").replace(",", "")
                line_23400 = float(value_str)
            except (TypeError, ValueError):
                line_23400 = 0.0
            
            # Condition A: 11900 is nonzero and 23400 is more than 79000
            condition_a = line_11900 != 0.0 and line_23400 > 79000
            # Condition B: (11300 is nonzero or 14600 is nonzero) and 23400 is more than 90997
            condition_b = (line_11300 != 0.0 or line_14600 != 0.0) and line_23400 > 90997
            
            set_manual_zero_if_disabled("line_23500", condition_a or condition_b)

        def update_line_23600() -> None:
            try:
                value_str = entries["line_23400"].get() or "0"
                # Remove brackets if present
                value_str = value_str.replace("(", "").replace(")", "").replace(",", "")
                line_23400 = float(value_str)
            except (TypeError, ValueError):
                line_23400 = 0.0
            try:
                value_str = entries["line_23500"].get() or "0"
                value_str = value_str.replace(",", "")
                line_23500 = float(value_str)
            except (TypeError, ValueError):
                line_23500 = 0.0
            result = max(0.0, line_23400 - line_23500)
            set_auto_value("line_23600", result)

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
            manual_12799 = existing.get("line_12799", "")
            manual_12800 = existing.get("line_12800", "")
            manual_13000 = existing.get("line_13000", "")
            manual_net_self_employment = existing.get("line_net_self_employment", "")
            manual_20810 = existing.get("line_20810", "")
            manual_21000 = existing.get("line_21000", "")
            manual_21400 = existing.get("line_21400", "")
            manual_21500 = existing.get("line_21500", "")
            manual_21698 = existing.get("line_21698", "")
            manual_21699 = existing.get("line_21699", "")
            manual_21700 = existing.get("line_21700", "")
            manual_21900 = existing.get("line_21900", "")
            manual_21999 = existing.get("line_21999", "")
            manual_22000 = existing.get("line_22000", "")
            manual_22100 = existing.get("line_22100", "")
            manual_22200 = existing.get("line_22200", "")
            manual_22215 = existing.get("line_22215", "")
            manual_22400 = existing.get("line_22400", "")
            manual_22900 = existing.get("line_22900", "")
            manual_23100 = existing.get("line_23100", "")
            manual_23200 = existing.get("line_23200", "")
            manual_23500 = existing.get("line_23500", "")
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
            if manual_12799 != "":
                try:
                    entries["line_12799"].insert(0, f"{float(manual_12799):.2f}")
                except (TypeError, ValueError):
                    entries["line_12799"].insert(0, str(manual_12799))
            if manual_12800 != "":
                try:
                    entries["line_12800"].insert(0, f"{float(manual_12800):.2f}")
                except (TypeError, ValueError):
                    entries["line_12800"].insert(0, str(manual_12800))
            if manual_13000 != "":
                try:
                    entries["line_13000"].insert(0, f"{float(manual_13000):.2f}")
                except (TypeError, ValueError):
                    entries["line_13000"].insert(0, str(manual_13000))
            if manual_net_self_employment != "":
                try:
                    entries["line_net_self_employment"].insert(0, f"{float(manual_net_self_employment):.2f}")
                except (TypeError, ValueError):
                    entries["line_net_self_employment"].insert(0, str(manual_net_self_employment))
            if manual_20810 != "":
                try:
                    entries["line_20810"].insert(0, f"{float(manual_20810):.2f}")
                except (TypeError, ValueError):
                    entries["line_20810"].insert(0, str(manual_20810))
            if manual_21000 != "":
                try:
                    entries["line_21000"].insert(0, f"{float(manual_21000):.2f}")
                except (TypeError, ValueError):
                    entries["line_21000"].insert(0, str(manual_21000))
            if manual_21400 != "":
                try:
                    entries["line_21400"].insert(0, f"{float(manual_21400):.2f}")
                except (TypeError, ValueError):
                    entries["line_21400"].insert(0, str(manual_21400))
            if manual_21500 != "":
                try:
                    entries["line_21500"].insert(0, f"{float(manual_21500):.2f}")
                except (TypeError, ValueError):
                    entries["line_21500"].insert(0, str(manual_21500))
            if manual_21698 != "":
                try:
                    entries["line_21698"].insert(0, f"{float(manual_21698):.2f}")
                except (TypeError, ValueError):
                    entries["line_21698"].insert(0, str(manual_21698))
            if manual_21699 != "":
                try:
                    entries["line_21699"].insert(0, f"{float(manual_21699):.2f}")
                except (TypeError, ValueError):
                    entries["line_21699"].insert(0, str(manual_21699))
            if manual_21700 != "":
                try:
                    entries["line_21700"].insert(0, f"{float(manual_21700):.2f}")
                except (TypeError, ValueError):
                    entries["line_21700"].insert(0, str(manual_21700))
            if manual_21900 != "":
                try:
                    entries["line_21900"].insert(0, f"{float(manual_21900):.2f}")
                except (TypeError, ValueError):
                    entries["line_21900"].insert(0, str(manual_21900))
            if manual_21999 != "":
                try:
                    entries["line_21999"].insert(0, f"{float(manual_21999):.2f}")
                except (TypeError, ValueError):
                    entries["line_21999"].insert(0, str(manual_21999))
            if manual_22000 != "":
                try:
                    entries["line_22000"].insert(0, f"{float(manual_22000):.2f}")
                except (TypeError, ValueError):
                    entries["line_22000"].insert(0, str(manual_22000))
            if manual_22100 != "":
                try:
                    entries["line_22100"].insert(0, f"{float(manual_22100):.2f}")
                except (TypeError, ValueError):
                    entries["line_22100"].insert(0, str(manual_22100))
            if manual_22200 != "":
                try:
                    entries["line_22200"].insert(0, f"{float(manual_22200):.2f}")
                except (TypeError, ValueError):
                    entries["line_22200"].insert(0, str(manual_22200))
            if manual_22215 != "":
                try:
                    entries["line_22215"].insert(0, f"{float(manual_22215):.2f}")
                except (TypeError, ValueError):
                    entries["line_22215"].insert(0, str(manual_22215))
            if manual_22400 != "":
                try:
                    entries["line_22400"].insert(0, f"{float(manual_22400):.2f}")
                except (TypeError, ValueError):
                    entries["line_22400"].insert(0, str(manual_22400))
            if manual_22900 != "":
                try:
                    entries["line_22900"].insert(0, f"{float(manual_22900):.2f}")
                except (TypeError, ValueError):
                    entries["line_22900"].insert(0, str(manual_22900))
            if manual_23100 != "":
                try:
                    entries["line_23100"].insert(0, f"{float(manual_23100):.2f}")
                except (TypeError, ValueError):
                    entries["line_23100"].insert(0, str(manual_23100))
            if manual_23200 != "":
                try:
                    entries["line_23200"].insert(0, f"{float(manual_23200):.2f}")
                except (TypeError, ValueError):
                    entries["line_23200"].insert(0, str(manual_23200))
            if manual_23500 != "":
                try:
                    entries["line_23500"].insert(0, f"{float(manual_23500):.2f}")
                except (TypeError, ValueError):
                    entries["line_23500"].insert(0, str(manual_23500))
            if manual_24901 != "":
                try:
                    entries["line_24901"].insert(0, f"{float(manual_24901):.2f}")
                except (TypeError, ValueError):
                    entries["line_24901"].insert(0, str(manual_24901))
            if manual_25000 != "":
                try:
                    entries["line_25000"].insert(0, f"{float(manual_25000):.2f}")
                except (TypeError, ValueError):
                    entries["line_25000"].insert(0, str(manual_25000))
            if manual_25100 != "":
                try:
                    entries["line_25100"].insert(0, f"{float(manual_25100):.2f}")
                except (TypeError, ValueError):
                    entries["line_25100"].insert(0, str(manual_25100))
            if manual_25200 != "":
                try:
                    entries["line_25200"].insert(0, f"{float(manual_25200):.2f}")
                except (TypeError, ValueError):
                    entries["line_25200"].insert(0, str(manual_25200))
            if manual_25300 != "":
                try:
                    entries["line_25300"].insert(0, f"{float(manual_25300):.2f}")
                except (TypeError, ValueError):
                    entries["line_25300"].insert(0, str(manual_25300))
            if manual_25395 != "":
                try:
                    entries["line_25395"].insert(0, f"{float(manual_25395):.2f}")
                except (TypeError, ValueError):
                    entries["line_25395"].insert(0, str(manual_25395))
            if manual_25400 != "":
                try:
                    entries["line_25400"].insert(0, f"{float(manual_25400):.2f}")
                except (TypeError, ValueError):
                    entries["line_25400"].insert(0, str(manual_25400))
            if manual_25500 != "":
                try:
                    entries["line_25500"].insert(0, f"{float(manual_25500):.2f}")
                except (TypeError, ValueError):
                    entries["line_25500"].insert(0, str(manual_25500))
            if manual_25600 != "":
                try:
                    entries["line_25600"].insert(0, f"{float(manual_25600):.2f}")
                except (TypeError, ValueError):
                    entries["line_25600"].insert(0, str(manual_25600))
            if manual_25999 != "":
                try:
                    entries["line_25999"].insert(0, f"{float(manual_25999):.2f}")
                except (TypeError, ValueError):
                    entries["line_25999"].insert(0, str(manual_25999))
            if manual_30000 != "":
                try:
                    entries["line_30000"].insert(0, f"{float(manual_30000):.2f}")
                except (TypeError, ValueError):
                    entries["line_30000"].insert(0, str(manual_30000))
            if manual_30100 != "":
                try:
                    entries["line_30100"].insert(0, f"{float(manual_30100):.2f}")
                except (TypeError, ValueError):
                    entries["line_30100"].insert(0, str(manual_30100))
            if manual_30300 != "":
                try:
                    entries["line_30300"].insert(0, f"{float(manual_30300):.2f}")
                except (TypeError, ValueError):
                    entries["line_30300"].insert(0, str(manual_30300))
            if manual_30400 != "":
                try:
                    entries["line_30400"].insert(0, f"{float(manual_30400):.2f}")
                except (TypeError, ValueError):
                    entries["line_30400"].insert(0, str(manual_30400))
            if manual_30425 != "":
                try:
                    entries["line_30425"].insert(0, f"{float(manual_30425):.2f}")
                except (TypeError, ValueError):
                    entries["line_30425"].insert(0, str(manual_30425))
            if manual_30450 != "":
                try:
                    entries["line_30450"].insert(0, f"{float(manual_30450):.2f}")
                except (TypeError, ValueError):
                    entries["line_30450"].insert(0, str(manual_30450))
            if manual_30499 != "":
                try:
                    entries["line_30499"].insert(0, str(int(manual_30499)))
                except (TypeError, ValueError):
                    entries["line_30499"].insert(0, str(manual_30499))
        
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

        def update_12800_state() -> None:
            try:
                amount_12799 = float(entries["line_12799"].get() or 0.0)
            except (TypeError, ValueError):
                amount_12799 = 0.0
            set_manual_zero_if_disabled("line_12800", amount_12799 != 0.0)
        
        # Initialize auto values for all lines (runs regardless of edit mode)
        set_auto_value("line_10120", sum_t4_value("commissions"))
        set_auto_value("line_11300", sum_t4aoas_value("box_42"))
        set_auto_value("line_11400", sum_t4ap_box("20"))
        set_auto_value("line_11410", sum_t4ap_box("16"))
        set_auto_value("line_11900", sum_t4e_value("box_14"))
        set_auto_value("line_12100", sum_t5_box("13"))
        set_auto_value("line_12500", sum_t4a_box("131"))
        set_auto_value("line_12900", sum_t4rsp_boxes())
        set_auto_value("line_12905", sum_t4fhsa_box("22"))
        set_auto_value("line_12906", sum_t4fhsa_box("24") + sum_t4fhsa_box("28"))
        set_auto_value("line_13010", sum_t4a_box("105"))
        set_auto_value("line_14400", sum_t5007_box("10"))
        set_auto_value("line_14500", sum_t5007_box("11"))
        set_auto_value("line_14600", sum_t4aoas_value("box_21"))
        set_auto_value("line_15000", 0.0)  # Will be updated by update_line_15000()
        set_auto_value("line_20600", sum_t4_box("52") + sum_t4a_box("34"))
        set_auto_value("line_20700", sum_t4_box("20") + sum_t4a_box("32"))
        set_auto_value("line_21200", sum_t4_value("union_dues"))
        set_auto_value("line_21300", sum_rc62_box("12"))
        set_auto_value("line_31200", 0.0)  # Will be updated by update_line_31200()
        set_conditional_manual_state("line_11600", has_t1032)
        set_conditional_manual_state("line_11700", has_rc62)
        update_11701_state()
        update_12600_state()
        update_12800_state()
        set_conditional_manual_state("line_12700", has_schedule3)
        set_conditional_manual_state("line_12701", has_schedule3)
        set_conditional_manual_state("line_20800", has_schedule7)
        set_conditional_manual_state("line_20805", has_schedule15)
        set_conditional_manual_state("line_21400", has_t778)
        set_conditional_manual_state("line_21500", has_t929)
        set_conditional_manual_state("line_21000", has_t1032)
        set_conditional_manual_state("line_21900", has_t1m)
        set_conditional_manual_state("line_22000", True)  # Will be updated by update_line_22000_state()
        set_conditional_manual_state("line_22200", has_schedule8)
        set_conditional_manual_state("line_22215", has_schedule8)
        set_conditional_manual_state("line_22400", has_t1229)
        set_conditional_manual_state("line_23100", has_t1223)
        set_conditional_manual_state("line_23500", True)  # Will be updated by update_line_23500_state()
        set_conditional_manual_state("line_25000", True)  # Will be updated by update_line_25000_state()
        set_conditional_manual_state("line_25395", has_t2048)
        set_conditional_manual_state("line_25400", has_t657)
        set_conditional_manual_state("line_25500", has_t2222)
        set_conditional_manual_state("line_25999", has_schedule3)
        set_conditional_manual_state("line_30000", True)  # Will be updated by update_line_30000_state()
        set_conditional_manual_state("line_30300", has_schedule5)
        set_conditional_manual_state("line_30400", has_schedule5)
        set_conditional_manual_state("line_30425", has_schedule5)
        set_conditional_manual_state("line_30450", has_schedule5)
        set_conditional_manual_state("line_30800", has_schedule8)
        set_conditional_manual_state("line_31000", has_schedule8)
        set_conditional_manual_state("line_31217", has_schedule13)
        update_12700_minus_12701()
        update_total_income()
        update_line_23_plus_29()
        update_line_14700()
        update_line_15000()
        update_line_23_plus_29()
        update_line_21900()
        update_line_22000_state()
        update_line_23300()
        update_line_23400()
        update_line_23500_state()
        update_line_23600()
        update_line_24400()
        update_line_24900()
        update_line_25000_state()
        update_line_25700()
        update_line_59_minus_71()
        update_line_26000()
        update_line_30000_state()
        update_line_30500()
        update_line_82_to_88()
        update_line_31200()
        update_line_31260()
        update_line_91_to_101()
        
        # Additional trigger bindings for auto-calculations
        entries["line_14600"].bind("<FocusOut>", lambda _event: update_line_25000_state())
        entries["line_14700"].bind("<FocusOut>", lambda _event: update_line_25000_state())
        entries["line_24400"].bind("<FocusOut>", lambda _event: update_line_25700())
        entries["line_24900"].bind("<FocusOut>", lambda _event: update_line_25700())
        entries["line_25700"].bind("<FocusOut>", lambda _event: (update_line_59_minus_71(), update_line_26000()))
        entries["line_23600"].bind("<FocusOut>", lambda _event: (update_line_59_minus_71(), update_line_26000(), update_line_30000_state()))

        def validate_manual(key: str) -> bool:
            value = entries[key].get()
            if is_number(value):
                errors[key].config(text="")
                return True
            errors[key].config(text="Enter a number")
            return False

        def validate_manual_int(key: str) -> bool:
            entry = entries[key]
            error = errors[key]
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            try:
                int(raw)
                error.config(text="")
                return True
            except ValueError:
                error.config(text="Enter a whole number")
                return False

        def validate_manual_max(key: str, max_value: float) -> bool:
            entry = entries[key]
            error = errors[key]
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            try:
                value = float(raw.replace(",", ""))
                if value > max_value:
                    entry.config(state="normal")
                    entry.delete(0, tk.END)
                    entry.insert(0, f"{max_value:,.2f}")
                    entry.config(state="readonly" if key in ["line_31270", "line_31285", "line_31350"] else "normal")
                    error.config(text=f"Max: {max_value:,.2f}")
                    return False
                error.config(text="")
                return True
            except ValueError:
                error.config(text="Enter a number")
                return False

        def on_10105_focus_out(_event: tk.Event) -> None:
            if validate_manual("line_10105"):
                set_auto_value("line_10120", sum_t4_value("commissions"))

        def on_manual_change(event: tk.Event) -> None:
            widget_key = event.widget._t1_key  # type: ignore[attr-defined]
            validate_manual(widget_key)

        entries["line_10105"]._t1_key = "line_10105"  # type: ignore[attr-defined]
        entries["line_10105"].bind("<KeyRelease>", on_manual_change)
        entries["line_10105"].bind("<FocusOut>", on_10105_focus_out)

        entries["line_10130"]._t1_key = "line_10130"  # type: ignore[attr-defined]
        entries["line_10130"].bind("<KeyRelease>", on_manual_change)
        entries["line_10130"].bind("<FocusOut>", lambda _event: validate_manual("line_10130"))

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
        entries["line_12700"].bind("<FocusOut>", lambda _event: update_12700_minus_12701())

        entries["line_12701"]._t1_key = "line_12701"  # type: ignore[attr-defined]
        entries["line_12701"].bind("<KeyRelease>", on_manual_change)
        entries["line_12701"].bind("<FocusOut>", lambda _event: update_12700_minus_12701())

        entries["line_12799"]._t1_key = "line_12799"  # type: ignore[attr-defined]
        entries["line_12799"].bind("<KeyRelease>", on_manual_change)
        entries["line_12799"].bind("<FocusOut>", lambda _event: update_12800_state())

        entries["line_12800"]._t1_key = "line_12800"  # type: ignore[attr-defined]
        entries["line_12800"].bind("<KeyRelease>", on_manual_change)

        entries["line_13000"]._t1_key = "line_13000"  # type: ignore[attr-defined]
        entries["line_13000"].bind("<KeyRelease>", on_manual_change)
        entries["line_13000"].bind("<FocusOut>", lambda _event: update_total_income())

        entries["line_20800"]._t1_key = "line_20800"  # type: ignore[attr-defined]
        entries["line_20800"].bind("<KeyRelease>", on_manual_change)

        entries["line_20805"]._t1_key = "line_20805"  # type: ignore[attr-defined]
        entries["line_20805"].bind("<KeyRelease>", on_manual_change)

        entries["line_20810"]._t1_key = "line_20810"  # type: ignore[attr-defined]
        entries["line_20810"].bind("<KeyRelease>", on_manual_change)

        entries["line_21000"]._t1_key = "line_21000"  # type: ignore[attr-defined]
        entries["line_21000"].bind("<KeyRelease>", on_manual_change)

        entries["line_21400"]._t1_key = "line_21400"  # type: ignore[attr-defined]
        entries["line_21400"].bind("<KeyRelease>", on_manual_change)

        entries["line_21500"]._t1_key = "line_21500"  # type: ignore[attr-defined]
        entries["line_21500"].bind("<KeyRelease>", on_manual_change)

        entries["line_21698"]._t1_key = "line_21698"  # type: ignore[attr-defined]
        entries["line_21698"].bind("<KeyRelease>", on_manual_change)

        entries["line_21699"]._t1_key = "line_21699"  # type: ignore[attr-defined]
        entries["line_21699"].bind("<KeyRelease>", on_manual_change)

        entries["line_21700"]._t1_key = "line_21700"  # type: ignore[attr-defined]
        entries["line_21700"].bind("<KeyRelease>", on_manual_change)

        entries["line_21900"]._t1_key = "line_21900"  # type: ignore[attr-defined]
        entries["line_21900"].bind("<KeyRelease>", on_manual_change)

        entries["line_21999"]._t1_key = "line_21999"  # type: ignore[attr-defined]
        entries["line_21999"].bind("<KeyRelease>", on_manual_change)
        entries["line_21999"].bind("<FocusOut>", lambda _event: (update_line_22000_state(), update_line_23300()))

        entries["line_22000"]._t1_key = "line_22000"  # type: ignore[attr-defined]
        entries["line_22000"].bind("<KeyRelease>", on_manual_change)
        entries["line_22000"].bind("<FocusOut>", lambda _event: update_line_23300())

        entries["line_22100"]._t1_key = "line_22100"  # type: ignore[attr-defined]
        entries["line_22100"].bind("<KeyRelease>", on_manual_change)
        entries["line_22100"].bind("<FocusOut>", lambda _event: update_line_23300())

        entries["line_22200"]._t1_key = "line_22200"  # type: ignore[attr-defined]
        entries["line_22200"].bind("<KeyRelease>", on_manual_change)
        entries["line_22200"].bind("<FocusOut>", lambda _event: update_line_23300())

        entries["line_22215"]._t1_key = "line_22215"  # type: ignore[attr-defined]
        entries["line_22215"].bind("<KeyRelease>", on_manual_change)
        entries["line_22215"].bind("<FocusOut>", lambda _event: update_line_23300())

        entries["line_22400"]._t1_key = "line_22400"  # type: ignore[attr-defined]
        entries["line_22400"].bind("<KeyRelease>", on_manual_change)
        entries["line_22400"].bind("<FocusOut>", lambda _event: update_line_23300())

        entries["line_22900"]._t1_key = "line_22900"  # type: ignore[attr-defined]
        entries["line_22900"].bind("<KeyRelease>", on_manual_change)
        entries["line_22900"].bind("<FocusOut>", lambda _event: update_line_23300())

        entries["line_23100"]._t1_key = "line_23100"  # type: ignore[attr-defined]
        entries["line_23100"].bind("<KeyRelease>", on_manual_change)
        entries["line_23100"].bind("<FocusOut>", lambda _event: update_line_23300())

        entries["line_23200"]._t1_key = "line_23200"  # type: ignore[attr-defined]
        entries["line_23200"].bind("<KeyRelease>", on_manual_change)
        entries["line_23200"].bind("<FocusOut>", lambda _event: update_line_23300())

        entries["line_23500"]._t1_key = "line_23500"  # type: ignore[attr-defined]
        entries["line_23500"].bind("<KeyRelease>", on_manual_change)
        entries["line_23500"].bind("<FocusOut>", lambda _event: update_line_23600())

        entries["line_24901"]._t1_key = "line_24901"  # type: ignore[attr-defined]
        entries["line_24901"].bind("<KeyRelease>", on_manual_change)
        entries["line_24901"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25000"]._t1_key = "line_25000"  # type: ignore[attr-defined]
        entries["line_25000"].bind("<KeyRelease>", on_manual_change)
        entries["line_25000"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25100"]._t1_key = "line_25100"  # type: ignore[attr-defined]
        entries["line_25100"].bind("<KeyRelease>", on_manual_change)
        entries["line_25100"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25200"]._t1_key = "line_25200"  # type: ignore[attr-defined]
        entries["line_25200"].bind("<KeyRelease>", on_manual_change)
        entries["line_25200"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25300"]._t1_key = "line_25300"  # type: ignore[attr-defined]
        entries["line_25300"].bind("<KeyRelease>", on_manual_change)
        entries["line_25300"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25395"]._t1_key = "line_25395"  # type: ignore[attr-defined]
        entries["line_25395"].bind("<KeyRelease>", on_manual_change)
        entries["line_25395"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25400"]._t1_key = "line_25400"  # type: ignore[attr-defined]
        entries["line_25400"].bind("<KeyRelease>", on_manual_change)
        entries["line_25400"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25500"]._t1_key = "line_25500"  # type: ignore[attr-defined]
        entries["line_25500"].bind("<KeyRelease>", on_manual_change)
        entries["line_25500"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25600"]._t1_key = "line_25600"  # type: ignore[attr-defined]
        entries["line_25600"].bind("<KeyRelease>", on_manual_change)
        entries["line_25600"].bind("<FocusOut>", lambda _event: update_line_25700())

        entries["line_25999"]._t1_key = "line_25999"  # type: ignore[attr-defined]
        entries["line_25999"].bind("<KeyRelease>", on_manual_change)
        entries["line_25999"].bind("<FocusOut>", lambda _event: update_line_26000())

        entries["line_30000"]._t1_key = "line_30000"  # type: ignore[attr-defined]
        entries["line_30000"].bind("<KeyRelease>", on_manual_change)

        entries["line_30100"]._t1_key = "line_30100"  # type: ignore[attr-defined]
        entries["line_30100"].bind("<KeyRelease>", on_manual_change)

        entries["line_30300"]._t1_key = "line_30300"  # type: ignore[attr-defined]
        entries["line_30300"].bind("<KeyRelease>", on_manual_change)

        entries["line_30400"]._t1_key = "line_30400"  # type: ignore[attr-defined]
        entries["line_30400"].bind("<KeyRelease>", on_manual_change)

        entries["line_30425"]._t1_key = "line_30425"  # type: ignore[attr-defined]
        entries["line_30425"].bind("<KeyRelease>", on_manual_change)

        entries["line_30450"]._t1_key = "line_30450"  # type: ignore[attr-defined]
        entries["line_30450"].bind("<KeyRelease>", on_manual_change)

        entries["line_30499"]._t1_key = "line_30499"  # type: ignore[attr-defined]
        entries["line_30499"].bind("<KeyRelease>", lambda _event: validate_manual_int("line_30499"))
        entries["line_30499"].bind("<FocusOut>", lambda _event: update_line_30500())

        entries["line_net_self_employment"]._t1_key = "line_net_self_employment"  # type: ignore[attr-defined]
        entries["line_net_self_employment"].bind("<KeyRelease>", on_manual_change)
        entries["line_net_self_employment"].bind("<FocusOut>", lambda _event: update_line_23_plus_29())

        # Bindings for auto-calculation triggers
        for key in ["line_20700", "line_20800", "line_20805", "line_21000", "line_21200", "line_21300",
                   "line_21400", "line_21500", "line_21700", "line_21900"]:
            if key in entries:
                entries[key].bind("<FocusOut>", lambda _event, k=key: update_line_23300())

        entries["line_15000"].bind("<FocusOut>", lambda _event: update_line_23400())
        entries["line_23300"].bind("<FocusOut>", lambda _event: (update_line_23400(), update_line_23500_state(), update_line_23600()))
        entries["line_23400"].bind("<FocusOut>", lambda _event: (update_line_23500_state(), update_line_23600()))
        entries["line_11300"].bind("<FocusOut>", lambda _event: update_line_23500_state())
        entries["line_11900"].bind("<FocusOut>", lambda _event: update_line_23500_state())
        entries["line_14600"].bind("<FocusOut>", lambda _event: update_line_23500_state())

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
            if row_frames["line_20800"].winfo_ismapped() and has_schedule7:
                if not validate_manual("line_20800"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_20805"].winfo_ismapped() and has_schedule15:
                if not validate_manual("line_20805"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_20810"].winfo_ismapped():
                if not validate_manual("line_20810"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_21000"].winfo_ismapped() and has_t1032:
                if not validate_manual("line_21000"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_21400"].winfo_ismapped() and has_t778:
                if not validate_manual("line_21400"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_21500"].winfo_ismapped() and has_t929:
                if not validate_manual("line_21500"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_21698"].winfo_ismapped():
                if not validate_manual("line_21698"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_21699"].winfo_ismapped():
                if not validate_manual("line_21699"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_21700"].winfo_ismapped():
                if not validate_manual("line_21700"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_21900"].winfo_ismapped() and has_t1m:
                if not validate_manual("line_21900"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_21999"].winfo_ismapped():
                if not validate_manual("line_21999"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_22000"].winfo_ismapped():
                try:
                    amount_21999 = float(entries["line_21999"].get() or 0.0)
                except (TypeError, ValueError):
                    amount_21999 = 0.0
                if amount_21999 != 0.0:
                    if not validate_manual("line_22000"):
                        messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                        return
            if row_frames["line_22100"].winfo_ismapped():
                if not validate_manual("line_22100"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_22200"].winfo_ismapped() and has_schedule8:
                if not validate_manual("line_22200"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_22215"].winfo_ismapped() and has_schedule8:
                if not validate_manual("line_22215"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_22400"].winfo_ismapped() and has_t1229:
                if not validate_manual("line_22400"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_22900"].winfo_ismapped():
                if not validate_manual("line_22900"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_23100"].winfo_ismapped() and has_t1223:
                if not validate_manual("line_23100"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_23200"].winfo_ismapped():
                if not validate_manual("line_23200"):
                    messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                    return
            if row_frames["line_23500"].winfo_ismapped():
                # Check if manual entry is required
                try:
                    value_str = entries["line_11900"].get() or "0"
                    value_str = value_str.replace(",", "")
                    line_11900 = float(value_str)
                except (TypeError, ValueError):
                    line_11900 = 0.0
                try:
                    value_str = entries["line_11300"].get() or "0"
                    value_str = value_str.replace(",", "")
                    line_11300 = float(value_str)
                except (TypeError, ValueError):
                    line_11300 = 0.0
                try:
                    value_str = entries["line_14600"].get() or "0"
                    value_str = value_str.replace(",", "")
                    line_14600 = float(value_str)
                except (TypeError, ValueError):
                    line_14600 = 0.0
                try:
                    value_str = entries["line_23400"].get() or "0"
                    value_str = value_str.replace("(", "").replace(")", "").replace(",", "")
                    line_23400 = float(value_str)
                except (TypeError, ValueError):
                    line_23400 = 0.0
                condition_a = line_11900 != 0.0 and line_23400 > 79000
                condition_b = (line_11300 != 0.0 or line_14600 != 0.0) and line_23400 > 90997
                if condition_a or condition_b:
                    if not validate_manual("line_23500"):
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
                "line_12700_minus_12701": float(entries["line_12700_minus_12701"].get() or 0.0),
                "line_12799": float(entries["line_12799"].get() or 0.0),
                "line_12800": float(entries["line_12800"].get() or 0.0),
                "line_12900": sum_t4rsp_boxes(),
                "line_12905": sum_t4fhsa_box("22"),
                "line_12906": sum_t4fhsa_box("24") + sum_t4fhsa_box("28"),
                "line_13000": float(entries["line_13000"].get() or 0.0),
                "line_13010": sum_t4a_box("105"),
                "line_total_income": float((entries["line_total_income"].get() or "0").replace(",", "")),
                "line_net_self_employment": float(entries["line_net_self_employment"].get() or 0.0),
                "line_23_plus_29": float((entries["line_23_plus_29"].get() or "0").replace(",", "")),
                "line_14400": sum_t5007_box("10"),
                "line_14500": sum_t5007_box("11"),
                "line_14600": sum_t4aoas_value("box_21"),
                "line_14700": float((entries["line_14700"].get() or "0").replace(",", "")),
                "line_15000": float((entries["line_15000"].get() or "0").replace(",", "")),
                "line_20600": sum_t4_box("52") + sum_t4a_box("34"),
                "line_20700": sum_t4_box("20") + sum_t4a_box("32"),
                "line_20800": float(entries["line_20800"].get() or 0.0),
                "line_20805": float(entries["line_20805"].get() or 0.0),
                "line_20810": float(entries["line_20810"].get() or 0.0),
                "line_21000": float(entries["line_21000"].get() or 0.0),
                "line_21200": sum_t4_value("union_dues"),
                "line_21300": sum_rc62_box("12"),
                "line_21400": float(entries["line_21400"].get() or 0.0),
                "line_21500": float(entries["line_21500"].get() or 0.0),
                "line_21698": float(entries["line_21698"].get() or 0.0),
                "line_21699": float(entries["line_21699"].get() or 0.0),
                "line_21700": float(entries["line_21700"].get() or 0.0),
                "line_21900": float(entries["line_21900"].get() or 0.0),
                "line_21999": float(entries["line_21999"].get() or 0.0),
                "line_22000": float(entries["line_22000"].get() or 0.0),
                "line_22100": float(entries["line_22100"].get() or 0.0),
                "line_22200": float(entries["line_22200"].get() or 0.0),
                "line_22215": float(entries["line_22215"].get() or 0.0),
                "line_22400": float(entries["line_22400"].get() or 0.0),
                "line_22900": float(entries["line_22900"].get() or 0.0),
                "line_23100": float(entries["line_23100"].get() or 0.0),
                "line_23200": float(entries["line_23200"].get() or 0.0),
                "line_23300": float((entries["line_23300"].get() or "0").replace(",", "")),
                "line_23400": float((entries["line_23400"].get() or "0").replace("(", "").replace(")", "").replace(",", "")),
                "line_23500": float(entries["line_23500"].get() or 0.0),
                "line_23600": float((entries["line_23600"].get() or "0").replace(",", "")),
                "line_24400": sum_t4_box("43"),
                "line_24900": sum_t4_box("39") + sum_t4_box("41") + sum_t4_box("91") + sum_t4_box("92"),
                "line_24901": float(entries["line_24901"].get() or 0.0),
                "line_25000": float(entries["line_25000"].get() or 0.0),
                "line_25100": float(entries["line_25100"].get() or 0.0),
                "line_25200": float(entries["line_25200"].get() or 0.0),
                "line_25300": float(entries["line_25300"].get() or 0.0),
                "line_25395": float(entries["line_25395"].get() or 0.0),
                "line_25400": float(entries["line_25400"].get() or 0.0),
                "line_25500": float(entries["line_25500"].get() or 0.0),
                "line_25600": float(entries["line_25600"].get() or 0.0),
                "line_25700": float((entries["line_25700"].get() or "0").replace(",", "")),
                "line_59_minus_71": float((entries["line_59_minus_71"].get() or "0").replace("(", "").replace(")", "").replace(",", "")),
                "line_25999": float(entries["line_25999"].get() or 0.0),
                "line_26000": float((entries["line_26000"].get() or "0").replace(",", "")),
                "line_30000": float((entries["line_30000"].get() or "0").replace(",", "")),
                "line_30100": float((entries["line_30100"].get() or "0").replace(",", "")),
                "line_30300": float((entries["line_30300"].get() or "0").replace(",", "")),
                "line_30400": float((entries["line_30400"].get() or "0").replace(",", "")),
                "line_30425": float((entries["line_30425"].get() or "0").replace(",", "")),
                "line_30450": float((entries["line_30450"].get() or "0").replace(",", "")),
                "line_30499": int(entries["line_30499"].get() or 0),
                "line_30500": float((entries["line_30500"].get() or "0").replace(",", "")),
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

    def _open_t1m_dialog(self, index: int | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        is_edit = index is not None
        dialog.title("Edit T1-M" if is_edit else "Add T1-M")
        dialog.configure(bg="light gray")
        dialog.resizable(False, False)
        dialog.geometry("980x520")
        close_dialog = self._setup_dialog(dialog)

        header = tk.Label(
            dialog,
            text="T1-M: Moving Expenses Deduction",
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

        entries: dict[str, tk.Entry] = {}
        errors: dict[str, tk.Label] = {}
        row_frames: dict[str, tk.Frame] = {}

        # Field definitions: (line_no, label, key, kind, note, indent_spaces)
        line_defs = [
            ("1", "Distance in kilometres between your old home and your new work location or educational institution", "line_1", "manual_int", "", 0),
            ("2", "Distance in kilometres between your new home and your new work location or educational institution", "line_2", "manual_int", "", 0),
            ("3", "Line 1 minus line 2", "line_3", "auto", "", 0),
            ("", "Date of move", "date_of_move", "manual", "", 0),
            ("", "Date you started to work, run a business or study full time at a new location", "date_started", "manual", "", 0),
            ("4", "Transportation and storage costs for household items", "line_4", "manual", "", 0),
            ("", "Name of mover", "name_of_mover", "manual", "", 0),
            ("", "Travel expenses (from old home to new home)", None, "text", "", 0),
            ("", "Number of household members in the move", "num_household_members", "manual", "", 3),
            ("", "Method of travel", "method_of_travel", "manual", "", 3),
            ("", "Number of kilometres", "num_kilometres", "manual", "", 3),
            ("5", "Travel expenses", "line_5", "manual", "", 3),
            ("", "Number of nights", "num_nights_travel", "manual", "", 3),
            ("6", "Accommodation expenses", "line_6", "manual", "", 3),
            ("", "Number of days", "num_days_accommodation", "manual", "", 3),
            ("7", "Meal expenses", "line_7", "manual", "", 3),
            ("8", "Add lines 5 to 7", "line_8", "auto", "", 3),
            ("", "Temporary living expenses near new or old home (maximum 15 days)", None, "text", "", 0),
            ("", "Number of nights", "num_nights_temporary", "manual", "", 3),
            ("9", "Accommodation expenses", "line_9", "manual", "", 3),
            ("", "Number of days", "num_days_temporary", "manual", "", 3),
            ("10", "Meal expenses", "line_10", "manual", "", 3),
            ("11", "Line 9 plus line 10", "line_11", "auto", "", 3),
            ("12", "Cost of cancelling the lease for your old home", "line_12", "manual", "", 3),
            ("13", "Incidental costs related to the move", "line_13", "manual", "", 3),
            ("14", "Costs to maintain your old home when vacant", "line_14", "manual_max_5000", "", 3),
            ("15", "Add lines 12 to 14", "line_15", "auto", "", 3),
            ("", "Cost of selling old home", None, "text", "", 0),
            ("", "Selling price", "selling_price", "manual", "", 3),
            ("16", "Real estate commission", "line_16", "manual", "", 3),
            ("17", "Legal or notarial fees", "line_17", "manual", "", 3),
            ("18", "Advertising", "line_18", "manual", "", 3),
            ("19", "Other selling costs", "line_19", "manual", "", 3),
            ("20", "Add lines 16 to 19", "line_20", "auto", "", 3),
            ("", "Cost of buying the new home", None, "text", "", 0),
            ("", "Purchase price", "purchase_price", "manual", "", 3),
            ("21", "Legal or notarial fees", "line_21", "manual", "", 3),
            ("22", "Taxes paid for the registration or transfer of title, without GST/HST", "line_22", "manual", "", 3),
            ("23", "Line 21 plus line 22", "line_23", "auto", "", 3),
            ("24", "Total moving expenses", "line_24", "auto", "", 0),
            ("25", "Enter any reimbursement or allowance that is not included in your income and that you received for moving expenses included in the amount on line 24", "line_25", "manual", "", 0),
            ("26", "Moving expenses", "line_26", "auto", "", 0),
            ("28", "Net eligible income", "line_28", "manual", "", 0),
            ("29", "Allowable moving expenses", "line_29", "auto", "", 0),
            ("30", "Your unused moving expenses available to carry forward to a future year", "line_30", "auto", "", 0),
        ]

        class ToolTip:
            def __init__(self, widget: tk.Widget, text: str) -> None:
                self.widget = widget
                self.text = text
                self.tooltip_window: tk.Toplevel | None = None
                widget.bind("<Enter>", self.on_enter)
                widget.bind("<Leave>", self.on_leave)

            def on_enter(self, _event: tk.Event) -> None:
                x, y, _, _ = self.widget.bbox("insert") if hasattr(self.widget, "bbox") else (0, 0, 0, 0)
                x += self.widget.winfo_rootx() + 25
                y += self.widget.winfo_rooty() + 20
                self.tooltip_window = tk.Toplevel(self.widget)
                self.tooltip_window.wm_overrideredirect(True)
                self.tooltip_window.wm_geometry(f"+{x}+{y}")
                label = tk.Label(
                    self.tooltip_window,
                    text=self.text,
                    background="lightyellow",
                    foreground="black",
                    relief="solid",
                    borderwidth=1,
                    font=("MS Sans Serif", 8),
                    justify="left",
                    wraplength=300,
                )
                label.pack()

            def on_leave(self, _event: tk.Event) -> None:
                if self.tooltip_window:
                    self.tooltip_window.destroy()
                    self.tooltip_window = None

        def get_tooltip_text(line_no: str, key: str, kind: str, note: str) -> str:
            """Generate tooltip text explaining how each line works."""
            if kind == "text":
                return "Information line - no input required."
            
            if kind == "auto":
                if key == "line_10100":
                    return "Auto-calculated: Sum of employment income from all T4 slips."
                elif key == "line_10120":
                    return "Auto-calculated: Sum of commissions from all T4 slips."
                elif key == "line_11300":
                    return "Auto-calculated: Sum of box 14 from all T4A slips."
                elif key == "line_11400":
                    return "Auto-calculated: Sum of box 16 from all T4A slips."
                elif key == "line_11500":
                    return "Auto-calculated: Sum of box 20 from all T4A slips."
                elif key == "line_11600":
                    return "Auto-calculated: Sum of box 24 from all T4A slips."
                elif key == "line_11700":
                    return "Auto-calculated: Sum of box 28 from all T4A slips."
                elif key == "line_11900":
                    return "Auto-calculated: Sum of box 14 from all T4E slips."
                elif key == "line_12100":
                    return "Auto-calculated: Sum of box 13 from all T5 slips."
                elif key == "line_12500":
                    return "Auto-calculated: Sum of box 131 from all T4A slips."
                elif key == "line_12900":
                    return "Auto-calculated: Sum of boxes 16, 18, 20, 22, 26, and 28 from all T4RSP slips."
                elif key == "line_12905":
                    return "Auto-calculated: Sum of box 22 from all T4FHSA slips."
                elif key == "line_12906":
                    return "Auto-calculated: Sum of boxes 24 and 28 from all T4FHSA slips."
                elif key == "line_13010":
                    return "Auto-calculated: Sum of box 105 from all T4A slips."
                elif key == "line_14400":
                    return "Auto-calculated: Sum of box 10 from all T5007 slips."
                elif key == "line_14500":
                    return "Auto-calculated: Sum of box 11 from all T5007 slips."
                elif key == "line_14600":
                    return "Auto-calculated: Sum of box 21 from all T4A(OAS) slips."
                elif key == "line_14700":
                    return "Auto-calculated: Sum of lines 14400, 14500, and 14600."
                elif key == "line_15000":
                    return "Auto-calculated: Sum of line 14700 and line 'Line 23 plus line 29'."
                elif key == "line_20600":
                    return "Auto-calculated: Sum of box 52 from all T4 slips plus box 34 from all T4A slips."
                elif key == "line_20700":
                    return "Auto-calculated: Sum of box 20 from all T4 slips plus box 32 from all T4A slips."
                elif key == "line_21200":
                    return "Auto-calculated: Sum of union dues from all T4 slips."
                elif key == "line_21300":
                    return "Auto-calculated: Sum of box 12 from all RC62 slips."
                elif key == "line_23300":
                    return "Auto-calculated: Sum of lines 20700, 20800, 20805, 21000, 21200, 21300, 21400, 21500, 21700, 21900, 22000, 22100, 22200, 22215, 22400, 22900, 23100, 23200."
                elif key == "line_23400":
                    return "Auto-calculated: Line 15000 minus line 23300. Shows negative values in brackets."
                elif key == "line_23600":
                    return "Auto-calculated: Line 23400 minus line 23500, or zero if negative."
                elif key == "line_24400":
                    return "Auto-calculated: Sum of box 43 from all T4 slips."
                elif key == "line_24900":
                    return "Auto-calculated: Sum of boxes 39, 41, 91, and 92 from all T4 slips."
                elif key == "line_25700":
                    return "Auto-calculated: Sum of lines 24400, 24900, 24901, 25000, 25100, 25200, 25300, 25395, 25400, 25500, 25600."
                elif key == "line_59_minus_71":
                    return "Auto-calculated: Line 23600 minus line 25700. Shows negative values in brackets."
                elif key == "line_26000":
                    return "Auto-calculated: Line 23600 plus line 25999 minus line 25700, or zero if negative."
                elif key == "line_12700_minus_12701":
                    return "Auto-calculated: Line 12700 minus line 12701."
                elif key == "line_total_income":
                    return "Auto-calculated: Sum of lines 10100, 10400, 11300, 11400, 11500, 11600, 11700, 11900, 12000, 12100, 12200, 12500, 12600, 12800, 12900, 12905, 12906, 13000, 13010."
                elif key == "line_23_plus_29":
                    return "Auto-calculated: Sum of 'Net self-employment income' and 'Add lines 1 to 13 and lines 16 to 22'."
                elif key == "line_3":
                    return "Auto-calculated: Line 1 minus line 2."
                elif key == "line_8":
                    return "Auto-calculated: Sum of lines 5, 6, and 7."
                elif key == "line_11":
                    return "Auto-calculated: Sum of lines 9 and 10."
                elif key == "line_15":
                    return "Auto-calculated: Sum of lines 12, 13, and 14."
                elif key == "line_20":
                    return "Auto-calculated: Sum of lines 16, 17, 18, and 19."
                elif key == "line_23":
                    return "Auto-calculated: Sum of lines 21 and 22."
                elif key == "line_24":
                    return "Auto-calculated: Sum of lines 4, 8, 11, 15, 20, and 23."
                elif key == "line_26":
                    return "Auto-calculated: Line 24 minus line 25, or zero if negative."
                elif key == "line_29":
                    return "Auto-calculated: Whichever is less: line 26 or line 28."
                elif key == "line_30":
                    return "Auto-calculated: Line 26 minus line 28, or zero if negative."
                else:
                    return "Auto-calculated field."
            
            elif kind == "manual":
                return "Manual entry: Enter the amount directly."
            
            elif kind == "conditional_manual":
                if note:
                    if "T1-M" in note:
                        return f"Conditional manual entry: {note}. If T1-M exists, auto-fills with line 29 from T1-M. Otherwise, auto-fills with zero."
                    elif "Schedule" in note or "T" in note:
                        return f"Conditional manual entry: {note}. If the required document exists, manual entry is enabled. Otherwise, auto-fills with zero."
                    else:
                        return f"Conditional manual entry: {note}. Manual entry enabled based on conditions."
                elif key == "line_11701":
                    return "Conditional manual entry: Enabled if line 11700 is nonzero. Otherwise, auto-fills with zero."
                elif key == "line_12600":
                    return "Conditional manual entry: Enabled if line 12599 is nonzero. Otherwise, auto-fills with zero."
                elif key == "line_12800":
                    return "Conditional manual entry: Enabled if line 12799 is nonzero. Otherwise, auto-fills with zero."
                elif key == "line_22000":
                    return "Conditional manual entry: Enabled if line 21999 is nonzero. Otherwise, auto-fills with zero."
                elif key == "line_25000":
                    return "Conditional manual entry: If line 14600 is zero, auto-fills with line 14700. Otherwise, manual entry."
                elif key == "line_23500":
                    return "Conditional manual entry: Enabled if (line 11900 is nonzero and line 23400 > 79000) OR ((line 11300 is nonzero OR line 14600 is nonzero) and line 23400 > 90997). Otherwise, auto-fills with zero."
                elif key == "line_30000":
                    return "Conditional auto-fill: If line 23600 ≤ 173205, auto-fills with 15705. If line 23600 > 246752, auto-fills with 14156. Otherwise, manual entry."
                else:
                    return "Conditional manual entry: Manual entry enabled based on conditions."
            
            elif kind == "manual_max_5000":
                return "Manual entry: Maximum value is 5000. Values over 5000 will be automatically reduced to 5000."
            
            elif kind == "manual_int":
                return "Manual entry: Enter a whole number (integer)."
            
            return "Entry field."

        def is_number(value: str) -> bool:
            if not value.strip():
                return True
            try:
                float(value.replace(",", ""))
                return True
            except ValueError:
                return False

        def is_integer(value: str) -> bool:
            if not value.strip():
                return True
            try:
                int(value)
                return True
            except ValueError:
                return False

        def set_auto_value(key: str, value: float | int) -> None:
            entry = entries[key]
            entry.config(state="normal")
            entry.delete(0, tk.END)
            if isinstance(value, int):
                entry.insert(0, str(value))
            else:
                entry.insert(0, f"{value:,.2f}")
            entry.config(state="readonly")

        def update_line_3() -> None:
            try:
                line_1 = int(entries["line_1"].get() or 0)
            except (TypeError, ValueError):
                line_1 = 0
            try:
                line_2 = int(entries["line_2"].get() or 0)
            except (TypeError, ValueError):
                line_2 = 0
            result = line_1 - line_2
            set_auto_value("line_3", result)

        def update_line_8() -> None:
            try:
                value_str = entries["line_5"].get() or "0"
                value_str = value_str.replace(",", "")
                line_5 = float(value_str)
            except (TypeError, ValueError):
                line_5 = 0.0
            try:
                value_str = entries["line_6"].get() or "0"
                value_str = value_str.replace(",", "")
                line_6 = float(value_str)
            except (TypeError, ValueError):
                line_6 = 0.0
            try:
                value_str = entries["line_7"].get() or "0"
                value_str = value_str.replace(",", "")
                line_7 = float(value_str)
            except (TypeError, ValueError):
                line_7 = 0.0
            result = line_5 + line_6 + line_7
            set_auto_value("line_8", result)

        def update_line_11() -> None:
            try:
                value_str = entries["line_9"].get() or "0"
                value_str = value_str.replace(",", "")
                line_9 = float(value_str)
            except (TypeError, ValueError):
                line_9 = 0.0
            try:
                value_str = entries["line_10"].get() or "0"
                value_str = value_str.replace(",", "")
                line_10 = float(value_str)
            except (TypeError, ValueError):
                line_10 = 0.0
            result = line_9 + line_10
            set_auto_value("line_11", result)

        def update_line_15() -> None:
            try:
                value_str = entries["line_12"].get() or "0"
                value_str = value_str.replace(",", "")
                line_12 = float(value_str)
            except (TypeError, ValueError):
                line_12 = 0.0
            try:
                value_str = entries["line_13"].get() or "0"
                value_str = value_str.replace(",", "")
                line_13 = float(value_str)
            except (TypeError, ValueError):
                line_13 = 0.0
            try:
                value_str = entries["line_14"].get() or "0"
                value_str = value_str.replace(",", "")
                line_14 = float(value_str)
            except (TypeError, ValueError):
                line_14 = 0.0
            result = line_12 + line_13 + line_14
            set_auto_value("line_15", result)

        def update_line_20() -> None:
            try:
                value_str = entries["line_16"].get() or "0"
                value_str = value_str.replace(",", "")
                line_16 = float(value_str)
            except (TypeError, ValueError):
                line_16 = 0.0
            try:
                value_str = entries["line_17"].get() or "0"
                value_str = value_str.replace(",", "")
                line_17 = float(value_str)
            except (TypeError, ValueError):
                line_17 = 0.0
            try:
                value_str = entries["line_18"].get() or "0"
                value_str = value_str.replace(",", "")
                line_18 = float(value_str)
            except (TypeError, ValueError):
                line_18 = 0.0
            try:
                value_str = entries["line_19"].get() or "0"
                value_str = value_str.replace(",", "")
                line_19 = float(value_str)
            except (TypeError, ValueError):
                line_19 = 0.0
            result = line_16 + line_17 + line_18 + line_19
            set_auto_value("line_20", result)

        def update_line_23() -> None:
            try:
                value_str = entries["line_21"].get() or "0"
                value_str = value_str.replace(",", "")
                line_21 = float(value_str)
            except (TypeError, ValueError):
                line_21 = 0.0
            try:
                value_str = entries["line_22"].get() or "0"
                value_str = value_str.replace(",", "")
                line_22 = float(value_str)
            except (TypeError, ValueError):
                line_22 = 0.0
            result = line_21 + line_22
            set_auto_value("line_23", result)

        def update_line_24() -> None:
            try:
                value_str = entries["line_4"].get() or "0"
                value_str = value_str.replace(",", "")
                line_4 = float(value_str)
            except (TypeError, ValueError):
                line_4 = 0.0
            try:
                value_str = entries["line_8"].get() or "0"
                value_str = value_str.replace(",", "")
                line_8 = float(value_str)
            except (TypeError, ValueError):
                line_8 = 0.0
            try:
                value_str = entries["line_11"].get() or "0"
                value_str = value_str.replace(",", "")
                line_11 = float(value_str)
            except (TypeError, ValueError):
                line_11 = 0.0
            try:
                value_str = entries["line_15"].get() or "0"
                value_str = value_str.replace(",", "")
                line_15 = float(value_str)
            except (TypeError, ValueError):
                line_15 = 0.0
            try:
                value_str = entries["line_20"].get() or "0"
                value_str = value_str.replace(",", "")
                line_20 = float(value_str)
            except (TypeError, ValueError):
                line_20 = 0.0
            try:
                value_str = entries["line_23"].get() or "0"
                value_str = value_str.replace(",", "")
                line_23 = float(value_str)
            except (TypeError, ValueError):
                line_23 = 0.0
            result = line_4 + line_8 + line_11 + line_15 + line_20 + line_23
            set_auto_value("line_24", result)

        def update_line_26() -> None:
            try:
                value_str = entries["line_24"].get() or "0"
                value_str = value_str.replace(",", "")
                line_24 = float(value_str)
            except (TypeError, ValueError):
                line_24 = 0.0
            try:
                value_str = entries["line_25"].get() or "0"
                value_str = value_str.replace(",", "")
                line_25 = float(value_str)
            except (TypeError, ValueError):
                line_25 = 0.0
            result = max(0.0, line_24 - line_25)
            set_auto_value("line_26", result)

        def update_line_29() -> None:
            try:
                value_str = entries["line_26"].get() or "0"
                value_str = value_str.replace(",", "")
                line_26 = float(value_str)
            except (TypeError, ValueError):
                line_26 = 0.0
            try:
                value_str = entries["line_28"].get() or "0"
                value_str = value_str.replace(",", "")
                line_28 = float(value_str)
            except (TypeError, ValueError):
                line_28 = 0.0
            result = min(line_26, line_28)
            set_auto_value("line_29", result)

        def update_line_30() -> None:
            try:
                value_str = entries["line_26"].get() or "0"
                value_str = value_str.replace(",", "")
                line_26 = float(value_str)
            except (TypeError, ValueError):
                line_26 = 0.0
            try:
                value_str = entries["line_28"].get() or "0"
                value_str = value_str.replace(",", "")
                line_28 = float(value_str)
            except (TypeError, ValueError):
                line_28 = 0.0
            result = max(0.0, line_26 - line_28)
            set_auto_value("line_30", result)

        def validate_manual(key: str) -> bool:
            entry = entries[key]
            error = errors[key]
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            if is_number(raw):
                error.config(text="")
                return True
            error.config(text="Enter a number")
            return False

        def validate_manual_int(key: str) -> bool:
            entry = entries[key]
            error = errors[key]
            raw = entry.get().strip()
            if not raw:
                error.config(text="")
                return True
            if is_integer(raw):
                error.config(text="")
                return True
            error.config(text="Enter a whole number")
            return False

        def on_line_14_change(_event: tk.Event) -> None:
            raw = entries["line_14"].get().strip()
            if not raw:
                return
            try:
                value = float(raw.replace(",", ""))
                if value > 5000:
                    entries["line_14"].config(state="normal")
                    entries["line_14"].delete(0, tk.END)
                    entries["line_14"].insert(0, "5000.00")
                    entries["line_14"].config(state="normal")
                    errors["line_14"].config(text="Maximum 5000")
            except (TypeError, ValueError):
                pass

        row = 0
        for line_no, label, key, kind, note, indent_spaces in line_defs:
            row_frame = tk.Frame(lines_frame, bg="light gray")
            row_frame.grid(row=row, column=0, sticky="ew", padx=4, pady=2)
            if key:
                row_frames[key] = row_frame
            lines_frame.columnconfigure(0, weight=1)
            row_frame.columnconfigure(2, weight=1)

            indent_text = " " * indent_spaces
            if line_no:
                line_label_text = f"{indent_text}{line_no}: {label}"
            else:
                line_label_text = f"{indent_text}{label}"

            line_label = tk.Label(row_frame, text=line_label_text, bg="light gray", anchor="w", wraplength=500)
            line_label.grid(row=0, column=0, sticky="w", padx=(0, 8))

            if kind == "text":
                for widget in (row_frame, line_label):
                    bind_scroll(widget)
                row += 1
                continue

            if note:
                note_label = tk.Label(row_frame, text=note, bg="light gray", fg="gray", anchor="w")
                note_label.grid(row=0, column=1, sticky="w", padx=(0, 8))
            else:
                note_label = None

            if key:
                entry = tk.Entry(row_frame, width=20)
                if kind == "auto":
                    entry.config(state="readonly")
                elif kind == "manual_int":
                    pass
                entry.grid(row=0, column=2, sticky="e", padx=(0, 4))
                entries[key] = entry

                error = tk.Label(row_frame, text="", fg="red", bg="light gray", anchor="w", width=15)
                error.grid(row=0, column=3, sticky="w")
                errors[key] = error

                if kind == "manual_int":
                    entry.bind("<KeyRelease>", lambda _event, k=key: validate_manual_int(k))
                elif kind == "manual" or kind == "manual_max_5000":
                    self._bind_two_decimal_format(entry)
                    entry.bind("<KeyRelease>", lambda _event, k=key: validate_manual(k))
                    if kind == "manual_max_5000":
                        entry.bind("<FocusOut>", on_line_14_change)

            # Bind scrolling to all widgets
            widgets_to_bind = [row_frame, line_label]
            if note_label:
                widgets_to_bind.append(note_label)
            if key:
                widgets_to_bind.append(entry)
                widgets_to_bind.append(error)
            for widget in widgets_to_bind:
                bind_scroll(widget)

            row += 1

        # Load existing values
        if is_edit:
            existing = self.t4_records[index]
            for key in entries:
                value = existing.get(key, "")
                if value != "":
                    try:
                        if key == "line_1" or key == "line_2":
                            entries[key].insert(0, str(int(value)))
                        else:
                            entries[key].insert(0, f"{float(value):.2f}")
                    except (TypeError, ValueError):
                        entries[key].insert(0, str(value))

        # Bindings for auto-calculation triggers
        entries["line_1"].bind("<FocusOut>", lambda _event: update_line_3())
        entries["line_2"].bind("<FocusOut>", lambda _event: update_line_3())

        for key in ["line_5", "line_6", "line_7"]:
            entries[key].bind("<FocusOut>", lambda _event: update_line_8())

        for key in ["line_9", "line_10"]:
            entries[key].bind("<FocusOut>", lambda _event: update_line_11())

        for key in ["line_12", "line_13", "line_14"]:
            entries[key].bind("<FocusOut>", lambda _event: update_line_15())

        for key in ["line_16", "line_17", "line_18", "line_19"]:
            entries[key].bind("<FocusOut>", lambda _event: update_line_20())

        for key in ["line_21", "line_22"]:
            entries[key].bind("<FocusOut>", lambda _event: update_line_23())

        entries["line_4"].bind("<FocusOut>", lambda _event: update_line_24())
        entries["line_8"].bind("<FocusOut>", lambda _event: update_line_24())
        entries["line_11"].bind("<FocusOut>", lambda _event: update_line_24())
        entries["line_15"].bind("<FocusOut>", lambda _event: update_line_24())
        entries["line_20"].bind("<FocusOut>", lambda _event: update_line_24())
        entries["line_23"].bind("<FocusOut>", lambda _event: update_line_24())

        entries["line_24"].bind("<FocusOut>", lambda _event: update_line_26())
        entries["line_25"].bind("<FocusOut>", lambda _event: update_line_26())

        entries["line_26"].bind("<FocusOut>", lambda _event: update_line_29())
        entries["line_28"].bind("<FocusOut>", lambda _event: (update_line_29(), update_line_30()))

        # Initialize auto-calculated values
        update_line_3()
        update_line_8()
        update_line_11()
        update_line_15()
        update_line_20()
        update_line_23()
        update_line_24()
        update_line_26()
        update_line_29()
        update_line_30()

        btn_frame = tk.Frame(dialog, bg="light gray")
        btn_frame.pack(pady=10)

        def on_save() -> None:
            # Validate all manual entries
            for key, entry in entries.items():
                if entry.cget("state") == "readonly":
                    continue
                if key == "line_1" or key == "line_2":
                    if not validate_manual_int(key):
                        messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                        return
                else:
                    if not validate_manual(key):
                        messagebox.showerror("Invalid Amount", "Please correct invalid amounts.")
                        return

            record = {"doc_type": "T1M"}
            for key, entry in entries.items():
                if entry.cget("state") == "readonly":
                    # Get the value, handling comma formatting
                    raw = entry.get().strip()
                    if raw:
                        try:
                            value = float(raw.replace(",", ""))
                            record[key] = value
                        except (TypeError, ValueError):
                            pass
                elif key == "line_1" or key == "line_2":
                    raw = entry.get().strip()
                    if raw:
                        try:
                            record[key] = int(raw)
                        except (TypeError, ValueError):
                            record[key] = 0
                else:
                    raw = entry.get().strip()
                    if raw:
                        try:
                            record[key] = float(raw.replace(",", ""))
                        except (TypeError, ValueError):
                            pass

            if is_edit:
                self.t4_records[index] = record
            else:
                self.t4_records.append(record)
            self._refresh_list()
            close_dialog()

        save_btn = tk.Button(btn_frame, text="Save" if is_edit else "Add", width=10, command=on_save)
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
            dialog, text="Box 10: Total benefits paid", bg="light gray", anchor="w"
        )
        box10_label.grid(row=2, column=0, sticky="w", padx=8, pady=4)
        box10_entry = tk.Entry(dialog, width=28)
        box10_entry.grid(row=2, column=1, padx=8, pady=4)
        box10_error = tk.Label(dialog, text="", fg="red", bg="light gray", anchor="w")
        box10_error.grid(row=2, column=2, sticky="w", padx=(0, 8), pady=4)
        self._bind_two_decimal_format(box10_entry)

        box12_label = tk.Label(
            dialog,
            text="Box 12: Repayment of benefits for previous years",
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
        elif doc_type == "T1M":
            label = "T1-M"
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
                    (
                        "",
                        "Line 12700 minus line 12701",
                        record.get("line_12700_minus_12701", 0.0),
                    ),
                    (
                        "",
                        "Support payments received (See Guide P102)",
                        None,
                    ),
                    (
                        "12799",
                        "   Total",
                        record.get("line_12799", 0.0),
                    ),
                    (
                        "12800",
                        "   Taxable amount",
                        record.get("line_12800", 0.0),
                    ),
                    (
                        "12900",
                        "Registered retirement savings plan (RRSP) income",
                        record.get("line_12900", 0.0),
                    ),
                    (
                        "12905",
                        "Taxable first home savings account (FHSA) income",
                        record.get("line_12905", 0.0),
                    ),
                    (
                        "12906",
                        "Taxable FHSA income - other",
                        record.get("line_12906", 0.0),
                    ),
                    (
                        "13000",
                        "Other income",
                        record.get("line_13000", 0.0),
                    ),
                    (
                        "13010",
                        "Taxable scholarships, fellowships, bursaries, and artists' project grants",
                        record.get("line_13010", 0.0),
                    ),
                    (
                        "",
                        "Add lines 1 to 13 and lines 16 to 22",
                        record.get("line_total_income", 0.0),
                    ),
                    (
                        "",
                        "Net self-employment income",
                        record.get("line_net_self_employment", 0.0),
                    ),
                    (
                        "",
                        "Line 23 plus line 29",
                        record.get("line_23_plus_29", 0.0),
                    ),
                    (
                        "14400",
                        "Workers' compensation benefits",
                        record.get("line_14400", 0.0),
                    ),
                    (
                        "14500",
                        "Social assistance payments",
                        record.get("line_14500", 0.0),
                    ),
                    (
                        "14600",
                        "Net federal supplements paid",
                        record.get("line_14600", 0.0),
                    ),
                    (
                        "14700",
                        "Add lines 31 to 33",
                        record.get("line_14700", 0.0),
                    ),
                    (
                        "15000",
                        "Total income",
                        record.get("line_15000", 0.0),
                    ),
                    (
                        "20600",
                        "Pension adjustment",
                        record.get("line_20600", 0.0),
                    ),
                    (
                        "20700",
                        "Registered pension plan (RPP) deduction",
                        record.get("line_20700", 0.0),
                    ),
                    (
                        "20800",
                        "RRSP deduction",
                        record.get("line_20800", 0.0),
                    ),
                    (
                        "20805",
                        "FHSA deduction",
                        record.get("line_20805", 0.0),
                    ),
                    (
                        "20810",
                        "Pooled registered pension plan employer contributions",
                        record.get("line_20810", 0.0),
                    ),
                    (
                        "21000",
                        "Deduction for elected split-pension amount",
                        record.get("line_21000", 0.0),
                    ),
                    (
                        "21200",
                        "Annual union, professional, or like dues",
                        record.get("line_21200", 0.0),
                    ),
                    (
                        "21300",
                        "Universal child care benefit (UCCB) repayment",
                        record.get("line_21300", 0.0),
                    ),
                    (
                        "21400",
                        "Child care expenses",
                        record.get("line_21400", 0.0),
                    ),
                    (
                        "21500",
                        "Disability supports deduction",
                        record.get("line_21500", 0.0),
                    ),
                    (
                        "",
                        "Business investment loss",
                        None,
                    ),
                    (
                        "21698",
                        "   Gross Period 1",
                        record.get("line_21698", 0.0),
                    ),
                    (
                        "21699",
                        "   Gross Period 2",
                        record.get("line_21699", 0.0),
                    ),
                    (
                        "21700",
                        "   Allowable business investment loss deduction",
                        record.get("line_21700", 0.0),
                    ),
                    (
                        "21900",
                        "Moving expenses",
                        record.get("line_21900", 0.0),
                    ),
                    (
                        "",
                        "Support payments made",
                        None,
                    ),
                    (
                        "21999",
                        "   Total",
                        record.get("line_21999", 0.0),
                    ),
                    (
                        "22000",
                        "   Allowable deduction",
                        record.get("line_22000", 0.0),
                    ),
                    (
                        "22100",
                        "Carrying charges, interest expenses and other expenses",
                        record.get("line_22100", 0.0),
                    ),
                    (
                        "22200",
                        "Deduction for CPP or QPP contributions on self-employment income and other earnings",
                        record.get("line_22200", 0.0),
                    ),
                    (
                        "22215",
                        "Deduction for CPP or QPP enhanced contributions on employment income",
                        record.get("line_22215", 0.0),
                    ),
                    (
                        "22400",
                        "Exploration and development expenses",
                        record.get("line_22400", 0.0),
                    ),
                    (
                        "22900",
                        "Other employment expenses",
                        record.get("line_22900", 0.0),
                    ),
                    (
                        "23100",
                        "Clergy residence deduction",
                        record.get("line_23100", 0.0),
                    ),
                    (
                        "23200",
                        "Other deductions",
                        record.get("line_23200", 0.0),
                    ),
                    (
                        "23300",
                        "Add lines 37 to 54",
                        record.get("line_23300", 0.0),
                    ),
                    (
                        "23400",
                        "Net income before adjustments",
                        record.get("line_23400", 0.0),
                    ),
                    (
                        "23500",
                        "Social benefit repayment",
                        record.get("line_23500", 0.0),
                    ),
                    (
                        "23600",
                        "Net income",
                        record.get("line_23600", 0.0),
                    ),
                    (
                        "24400",
                        "Canadian Armed Forces personnel and police deduction",
                        record.get("line_24400", 0.0),
                    ),
                    (
                        "24900",
                        "Security options deductions",
                        record.get("line_24900", 0.0),
                    ),
                    (
                        "24901",
                        "Additional security options deduction",
                        record.get("line_24901", 0.0),
                    ),
                    (
                        "25000",
                        "Other payments deductions",
                        record.get("line_25000", 0.0),
                    ),
                    (
                        "25100",
                        "Limited partnership losses of other years",
                        record.get("line_25100", 0.0),
                    ),
                    (
                        "25200",
                        "Non-capital losses of other years",
                        record.get("line_25200", 0.0),
                    ),
                    (
                        "25300",
                        "Net capital losses of other years",
                        record.get("line_25300", 0.0),
                    ),
                    (
                        "25395",
                        "Capital gains deduction for qualifying business transfer",
                        record.get("line_25395", 0.0),
                    ),
                    (
                        "25400",
                        "Capital gains deduction",
                        record.get("line_25400", 0.0),
                    ),
                    (
                        "25500",
                        "Northern residents deductions",
                        record.get("line_25500", 0.0),
                    ),
                    (
                        "25600",
                        "Additional deductions",
                        record.get("line_25600", 0.0),
                    ),
                    (
                        "25700",
                        "Add lines 60 to 70",
                        record.get("line_25700", 0.0),
                    ),
                    (
                        "",
                        "Line 59 minus line 71",
                        record.get("line_59_minus_71", 0.0),
                    ),
                    (
                        "25999",
                        "Capital gains reduction add-back",
                        record.get("line_25999", 0.0),
                    ),
                    (
                        "26000",
                        "Taxable income",
                        record.get("line_26000", 0.0),
                    ),
                    (
                        "30000",
                        "Basic personal amount",
                        record.get("line_30000", 0.0),
                    ),
                    (
                        "30100",
                        "Age amount",
                        record.get("line_30100", 0.0),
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

