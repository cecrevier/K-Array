"""Desktop interface for KA-DSP Manager on macOS and Windows."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from queue import Empty, SimpleQueue
from tempfile import NamedTemporaryFile
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from ka_studio import APP_NAME
from ka_studio.editor import Equalizer, PANEL, GRAPH, TEXT, MUTED, LINE, ACCENT
from ka_studio.eqs import PROJECT_SUFFIX, Preset
from ka_studio.library import preset_path
from ka_studio.rs485 import address_for, list_ports, open_client, validate_slot_name

BG = "#111923"
ASSETS = Path(__file__).resolve().parent / "assets"
EQS_LAYOUTS = {"Auto layout": None, "KA10 / KA40 · 2 outputs": False, "KA10-10 · 4 outputs": True}
PAIR_LAYOUT = "Two EQS files · 4 channels"
EQS_FILETYPES = (("EQS presets", ("*.eqs", "*.EQS")),)
PROJECT_FILETYPES = (("Four-channel project", "*.kadsp"),)


class WriteDialog(simpledialog.Dialog):
    def __init__(self, parent, *, target, name, new_name, filename, eqs_edited, name_conflict):
        self.target = target
        self.current_name = name
        self.new_name = new_name
        self.filename = filename
        self.name_conflict = name_conflict
        self.include_eqs = tk.BooleanVar(parent, value=bool(filename and (eqs_edited or not new_name)))
        self.include_name = tk.BooleanVar(parent, value=bool(new_name))
        super().__init__(parent, "Write preset")

    def body(self, parent):
        self.configure(background=BG)
        parent.configure(background=BG)
        current = self.current_name or "Unnamed preset"
        ttk.Label(parent, text=self.target, font=("TkDefaultFont", 13, "bold")).pack(anchor="w", pady=(4, 6))
        ttk.Label(parent, text=f"Current preset  ·  {current}").pack(anchor="w", pady=(0, 7))
        if self.filename:
            ttk.Checkbutton(parent, text="Write DSP settings from the open EQS",
                            variable=self.include_eqs).pack(anchor="w")
            ttk.Label(parent, text=self.filename, wraplength=330).pack(anchor="w", padx=20, pady=(0, 5))
        if self.new_name:
            ttk.Checkbutton(parent, text=f"Write staged name  ·  {self.new_name}",
                            variable=self.include_name).pack(anchor="w")
        if self.name_conflict:
            ttk.Label(parent, text="The slot name changed on the amplifier. Stage the name again to write it.",
                      wraplength=330).pack(anchor="w", pady=(7, 0))
        if self.filename:
            ttk.Label(parent, text="Mute the audio input before writing DSP settings.",
                      wraplength=330).pack(anchor="w", pady=(7, 3))

    def buttonbox(self):
        buttons = ttk.Frame(self, padding=(8, 6))
        ttk.Button(buttons, text="Cancel", command=self.cancel).pack(side="right", padx=4)
        ttk.Button(buttons, text="Write", command=self.ok, style="Write.TButton").pack(side="right")
        buttons.pack(fill="x")
        self.bind("<Return>", self.ok)
        self.bind("<Escape>", self.cancel)

    def validate(self):
        include_eqs, include_name = self.include_eqs.get(), self.include_name.get()
        if not (include_eqs or include_name):
            messagebox.showerror("Write preset", "Select at least one change to write.", parent=self)
            return False
        self.result = include_eqs, include_name
        return True


class Studio:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title(APP_NAME)
        self.app_icon = tk.PhotoImage(master=root, file=str(ASSETS / "app-icon.png"))
        root.iconphoto(True, self.app_icon)
        root.geometry("1190x845")
        root.minsize(930, 710)
        root.configure(bg=BG)
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.pending = None
        self.progress = SimpleQueue()
        self.closed = False
        self.device = None
        self.bank = ()
        self.name_drafts: dict[int, tuple[str, str]] = {}
        self.synced_target = None
        self.path = None
        self.library_entry: tuple[int, str] | None = None
        self.busy = False
        self.dialog_open = False
        self.port = tk.StringVar()
        self.unit = tk.StringVar(value="01")
        self.poll_live = tk.BooleanVar()
        self.hardware_status = tk.StringVar(value="Select the port for your RS-485 adapter.")
        self.action_status = tk.StringVar()
        self.write_target = tk.StringVar(value="Read first")
        self.filename = tk.StringVar(value="Open an EQS file to see its response.")
        self.open_layout = tk.StringVar(value="Auto layout")
        self._style()
        self._layout()
        self._refresh_ports()
        self._buttons()
        for value in (self.port, self.unit):
            value.trace_add("write", self._target_changed)
        root.after(2000, self._poll)
        root.protocol("WM_DELETE_WINDOW", self._close)

    def _style(self) -> None:
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, font=("TkDefaultFont", 10))
        s.configure("Panel.TFrame", background=PANEL)
        s.configure("Panel.TLabel", background=PANEL)
        s.configure("Muted.TLabel", foreground=MUTED)
        s.configure("PanelMuted.TLabel", background=PANEL, foreground=MUTED)
        s.configure("TButton", background=LINE, borderwidth=0, padding=(10, 7))
        s.configure("Accent.TButton", background=ACCENT, foreground=BG)
        s.map("TButton", background=[("active", "#34526a"), ("disabled", PANEL)],
              foreground=[("disabled", MUTED)])
        s.map("Accent.TButton", background=[("active", "#8bf0e3"), ("disabled", PANEL)],
              foreground=[("disabled", MUTED)])
        for style, background, active, foreground in (
            ("Read.TButton", "#2a4056", "#38536d", "#e8f3ff"),
            ("Write.TButton", "#1c6056", "#24796c", "#e3fff7"),
        ):
            s.configure(style, background=background, foreground=foreground)
            s.map(style, background=[("disabled", PANEL), ("active", active)],
                  foreground=[("disabled", MUTED)])
        s.configure("TEntry", fieldbackground=GRAPH, insertcolor=TEXT, foreground=TEXT)
        s.configure("TCombobox", fieldbackground=GRAPH, background=LINE, foreground=TEXT)
        s.map("TCombobox", fieldbackground=[("readonly", GRAPH)], foreground=[("readonly", TEXT)])
        s.configure("Treeview", background=GRAPH, fieldbackground=GRAPH, foreground=TEXT, rowheight=24)
        s.configure("Treeview.Heading", background=PANEL, foreground=MUTED)
        s.map("Treeview", background=[("selected", "#28505c")], foreground=[("selected", TEXT)])
        s.configure("Filters.Treeview", rowheight=25)
        s.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=GRAPH)
        self.root.option_add("*TCombobox*Listbox.background", GRAPH)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)

    def _layout(self) -> None:
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(2, weight=1)
        header = ttk.Frame(self.root, padding=(21, 14, 21, 6))
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Label(header, text=APP_NAME, font=("TkDefaultFont", 24, "bold"), padding=(0, 5)).pack(side="left")
        self.brand_logo = tk.PhotoImage(master=self.root, file=str(ASSETS / "k-array-wordmark.png"))
        ttk.Label(header, image=self.brand_logo).pack(side="left", padx=(17, 0))
        ttk.Label(header, text="RS-485  ·  19,200 baud", style="Muted.TLabel").pack(side="right")
        connection = ttk.Frame(self.root, padding=(21, 6, 21, 12))
        connection.grid(row=1, column=0, columnspan=2, sticky="ew")
        ttk.Label(connection, text="COM port" if os.name == "nt" else "USB serial port").pack(side="left")
        self.port_box = ttk.Combobox(connection, textvariable=self.port, width=26)
        self.port_box.pack(side="left", padx=(8, 5))
        self.port_button = ttk.Button(connection, text="Refresh", command=self._refresh_ports)
        self.port_button.pack(side="left")
        ttk.Label(connection, text="ID").pack(side="left", padx=(18, 5))
        self.unit_entry = ttk.Entry(connection, textvariable=self.unit, width=5)
        self.unit_entry.pack(side="left")
        self.read_button = ttk.Button(connection, text="Read", command=self._read, width=7,
                                      style="Read.TButton")
        self.read_button.pack(side="left", padx=(8, 5))
        self.write_button = ttk.Button(connection, text="Write", command=self._write, width=7,
                                       style="Write.TButton")
        self.write_button.pack(side="left")
        self.live_button = ttk.Checkbutton(connection, text="Monitor status", variable=self.poll_live)
        self.live_button.pack(side="right")
        ttk.Label(connection, textvariable=self.write_target, style="Muted.TLabel").pack(side="left", padx=10)
        sidebar = ttk.Frame(self.root, padding=12, style="Panel.TFrame")
        sidebar.grid(row=2, column=0, padx=(21, 9), sticky="nsew")
        sidebar.rowconfigure(1, weight=1)
        sidebar.columnconfigure(0, weight=1)
        ttk.Label(sidebar, text="Preset bank", style="Panel.TLabel",
                  font=("TkDefaultFont", 13, "bold")).grid(row=0, column=0, sticky="w", pady=(1, 8))
        self.slots = ttk.Treeview(sidebar, columns=("slot", "name", "active"), height=12,
                                  show="headings", selectmode="browse")
        for col, title, width in (("slot", "Slot", 45), ("name", "Name", 110), ("active", "Status", 65)):
            self.slots.heading(col, text=title)
            self.slots.column(col, width=width, anchor="w", stretch=False)
        self.slots.tag_configure("pending", foreground="#ffc482")
        scroll = ttk.Scrollbar(sidebar, orient="vertical", command=self.slots.yview)
        self.slots.configure(yscrollcommand=scroll.set)
        self.slots.grid(row=1, column=0, sticky="nsew")
        scroll.grid(row=1, column=1, sticky="ns")
        self.slots.bind("<<TreeviewSelect>>", self._select_bank)
        self.slots.bind("<Double-Button-1>", self._open_bank_eqs)
        slot_actions = ttk.Frame(sidebar, style="Panel.TFrame")
        slot_actions.grid(row=2, column=0, columnspan=2, sticky="ew", pady=8)
        self.recall_button = ttk.Button(slot_actions, text="Recall", command=self._recall)
        self.recall_button.pack(side="left", expand=True, fill="x", padx=(0, 3))
        self.rename_button = ttk.Button(slot_actions, text="Edit name…", command=self._rename)
        self.rename_button.pack(side="left", expand=True, fill="x", padx=(3, 0))
        self.export_button = ttk.Button(sidebar, text="Export inventory", command=self._export)
        self.export_button.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 0))

        editor = ttk.Frame(self.root, padding=12, style="Panel.TFrame")
        editor.grid(row=2, column=1, sticky="nsew", padx=(9, 21))
        editor.rowconfigure(2, weight=1)
        editor.columnconfigure(0, weight=1)
        files = ttk.Frame(editor, style="Panel.TFrame")
        files.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        ttk.Label(files, text="EQS editor", style="Panel.TLabel",
                  font=("TkDefaultFont", 13, "bold")).pack(side="left")
        self.save_button = ttk.Button(files, text="Save as…", command=self._save_file)
        self.save_button.pack(side="right")
        self.open_button = ttk.Button(files, text="Open EQS…", command=self._open_file)
        self.open_button.pack(side="right", padx=5)
        self.format_box = ttk.Combobox(files, textvariable=self.open_layout, values=(*EQS_LAYOUTS, PAIR_LAYOUT),
                                       state="readonly", width=23)
        self.format_box.pack(side="right")
        self.export_pairs = ttk.Menubutton(files, text="Export EQS")
        exports = tk.Menu(self.export_pairs, tearoff=False)
        exports.add_command(label="Channels 1 & 2…", command=lambda: self._export_pair(0))
        exports.add_command(label="Channels 3 & 4…", command=lambda: self._export_pair(1))
        self.export_pairs.configure(menu=exports)
        ttk.Label(editor, textvariable=self.filename, style="PanelMuted.TLabel").grid(
            row=1, column=0, sticky="w", pady=(0, 8))
        self.editor = Equalizer(editor, self._sync_file)
        self.editor.grid(row=2, column=0, sticky="nsew")
        footer = ttk.Frame(self.root, padding=(21, 10, 21, 9))
        footer.grid(row=3, column=0, columnspan=2, sticky="ew")
        ttk.Label(footer, textvariable=self.hardware_status).pack(anchor="w")
        ttk.Label(footer, textvariable=self.action_status, style="Muted.TLabel").pack(anchor="w")
        self.bar = ttk.Progressbar(footer, maximum=65, mode="determinate")
        self.bar.pack(fill="x", pady=(4, 0))

    def _refresh_ports(self) -> None:
        try:
            ports = list_ports()
        except (ImportError, OSError) as error:
            self.action_status.set(str(error))
            return
        self.port_box.configure(values=ports)
        if not self.port.get() and len(ports) == 1:
            self.port.set(ports[0])

    def _target(self) -> tuple[str, int]:
        port = self.port.get().strip()
        if not port:
            raise ValueError("Select a serial port.")
        try:
            unit = int(self.unit.get().strip())
        except ValueError as error:
            raise ValueError("Enter a numeric ID from 00 to 98.") from error
        address_for(unit)
        return port.upper() if os.name == "nt" and port.upper().startswith("COM") else port, unit

    def _target_changed(self, *_args) -> None:
        self.name_drafts.clear()
        self._clear_bank()

    def _clear_bank(self) -> None:
        self.device = None
        self.bank = ()
        self.synced_target = None
        self.slots.delete(*self.slots.get_children())
        if self.library_entry is not None:
            self.library_entry = None
            if not self.editor.dirty:
                self.path = None
                self.editor.load(None)
            else:
                self._sync_file()
        self.hardware_status.set("Read the amplifier to refresh the preset bank.")
        self._buttons()

    def _buttons(self) -> None:
        slot = self._slot()
        writable = bool(self.device and self.device.can_write and slot)
        ready = bool(writable and (self._eqs_to_write() is not None or self._staged_name(slot)))
        if slot is None:
            self.write_target.set("Select a slot" if self.bank else "Read first")
        elif not writable:
            self.write_target.set("Read-only")
        elif ready:
            self.write_target.set(f"Target  ·  Slot {slot:02}")
        else:
            self.write_target.set(f"Slot {slot:02}  ·  No edits")
        for widget, enabled in (
            (self.port_box, True), (self.unit_entry, True), (self.port_button, True),
            (self.read_button, True), (self.recall_button, writable), (self.rename_button, writable),
            (self.write_button, ready),
            (self.export_button, bool(self.bank)), (self.open_button, True),
            (self.save_button, self.editor.preset is not None),
            (self.export_pairs, bool(self.editor.preset and self.editor.preset.is_project)),
        ):
            widget.configure(state="normal" if enabled and not self.busy else "disabled")
        self.format_box.configure(state="disabled" if self.busy else "readonly")
        self.editor.set_enabled(not self.busy)

    def _run(self, operation, message, background=False, success="Amplifier response verified.") -> None:
        if self.busy:
            return
        try:
            target = self._target()
        except ValueError as error:
            if not background:
                messagebox.showerror("Serial connection", str(error))
            return
        self.busy = True
        self._buttons()
        self.bar.configure(value=0)
        if not background:
            self.action_status.set(message)
        def work():
            with open_client(*target) as client:
                return operation(client)
        self.pending = self.worker.submit(work)
        self.root.after(40, partial(self._finish, target, background, success))

    def _finish(self, target, background, success) -> None:
        while True:
            try:
                count = self.progress.get_nowait()
                self.bar.configure(value=count)
                self.action_status.set(f"Uploading EQS · {count}/65 packets")
            except Empty:
                break
        if not self.pending.done():
            self.root.after(40, partial(self._finish, target, background, success))
            return
        try:
            device, bank = self.pending.result()
        except Exception as error:
            self._clear_bank()
            self.action_status.set(str(error))
            if not background:
                messagebox.showerror(APP_NAME, str(error))
        else:
            changed = (device, bank) != (self.device, self.bank)
            self.device, self.bank, self.synced_target = device, bank, target
            self.name_drafts = {slot: draft for slot, draft in self.name_drafts.items()
                                if draft[1] != bank[slot - 1]}
            if changed:
                self._show_bank()
            if not background:
                self.action_status.set(success)
        finally:
            self.busy = False
            self._select_bank()

    @staticmethod
    def _snapshot(client):
        return client.read_device(), client.read_bank()

    def _read(self) -> None:
        self._run(self._snapshot, "Reading preset bank…",
                  success="Preset bank read.")

    def _poll(self) -> None:
        if not self.closed:
            if (self.poll_live.get() and self.synced_target and not self.busy
                    and not self.editor.is_editing and not self.dialog_open):
                self._run(self._snapshot, "", background=True)
            self.root.after(2000, self._poll)

    def _show_bank(self) -> None:
        selected = self.slots.selection()
        view = self.slots.yview()
        self.slots.delete(*self.slots.get_children())
        active = self.device.active_slot
        for slot, name in enumerate(self.bank, 1):
            draft = self.name_drafts.get(slot)
            status = "Active" if slot == active else ""
            if draft:
                status = "Pending" if draft[0] == name else "Conflict"
            self.slots.insert("", "end", iid=str(slot),
                              values=(f"{slot:02}", draft[1] if draft else name, status),
                              tags=("pending",) if draft else ())
        if selected and self.slots.exists(selected[0]):
            self.slots.selection_set(selected[0])
            if view:
                self.slots.yview_moveto(view[0])
        elif active:
            self.slots.selection_set(str(active))
            self.slots.see(str(active))
        selected_name = self.bank[active - 1] if active else self.device.selected
        scope = "Read/write" if self.device.can_write else "Read-only"
        self.hardware_status.set(f"{self.device.model}  ·  {self.device.version}  ·  Mode {self.device.mode}  ·  "
                                 f"{scope}  ·  {selected_name}  ·  Protection {self.device.protection}")

    def _slot(self) -> int | None:
        selection = self.slots.selection()
        return int(selection[0]) if selection else None

    def _select_bank(self, _event=None) -> None:
        slot = self._slot()
        if slot is not None and (self.path is None or self.library_entry is not None):
            self._load_bank_eqs(slot)
        self._buttons()

    def _open_bank_eqs(self, event) -> None:
        slot = self._slot()
        if slot is not None and self.slots.identify_row(event.y) == str(slot):
            self._load_bank_eqs(slot)

    def _load_bank_eqs(self, slot: int) -> None:
        if self.busy or self.dialog_open:
            return
        entry = slot, self.bank[slot - 1].strip()
        previous = self.library_entry
        if entry == previous or (previous and previous[0] == slot and self.editor.dirty):
            return
        if self.editor.dirty:
            self.dialog_open = True
            try:
                discard = self._discard()
            finally:
                self.dialog_open = False
            if not discard:
                if previous:
                    iid = str(previous[0])
                    self.slots.selection_set(iid)
                    self.slots.focus(iid)
                return
        path = preset_path(entry[1])
        try:
            preset = Preset.load(path) if path is not None else None
        except (OSError, ValueError) as error:
            self.action_status.set(f"Could not open library EQS: {error}")
            path, preset = None, None
        self.library_entry = entry
        self.path = path
        self.editor.load(preset)

    def _eqs_to_write(self) -> Preset | None:
        preset = self.editor.preset
        if preset and not preset.four_outputs and (self.library_entry is None or self.editor.dirty):
            return preset
        return None

    def _staged_name(self, slot: int) -> str | None:
        draft = self.name_drafts.get(slot)
        return draft[1] if draft and draft[0] == self.bank[slot - 1] else None

    def _recall(self) -> None:
        slot = self._slot()
        if slot:
            self._run(lambda client: (client.recall(slot), client.read_bank()), f"Recalling slot {slot:02}…")

    def _rename(self) -> None:
        slot = self._slot()
        if not slot:
            return
        original = self.bank[slot - 1]
        previous = self.name_drafts.get(slot, (original, original))[1]
        self.dialog_open = True
        try:
            name = simpledialog.askstring("Edit slot name", "Enter 1 to 5 characters, then use Write to send the name.",
                                          initialvalue=previous, parent=self.root)
        finally:
            self.dialog_open = False
        if name is None:
            return
        name = name.strip()
        if name == original:
            self.name_drafts.pop(slot, None)
            self.action_status.set(f"Slot {slot:02} has no staged name change.")
        else:
            try:
                validate_slot_name(name)
            except ValueError as error:
                messagebox.showerror("Edit slot name", str(error), parent=self.root)
                return
            self.name_drafts[slot] = original, name
            self.action_status.set(f"Name staged for slot {slot:02}. Use Write to send it.")
        self._show_bank()
        self._buttons()

    def _write(self) -> None:
        slot, file, bank = self._slot(), self._eqs_to_write(), self.bank
        if self.busy or not self.device or not self.device.can_write or not slot:
            return
        new_name = self._staged_name(slot)
        if file is None and new_name is None:
            return
        self.dialog_open = True
        try:
            choices = WriteDialog(
                self.root, target=f"Amplifier {self.synced_target[1]:02}  ·  Slot {slot:02}",
                name=bank[slot - 1], new_name=new_name, filename=self.path.name if file else None,
                eqs_edited=self.editor.dirty, name_conflict=slot in self.name_drafts and new_name is None,
            ).result
        finally:
            self.dialog_open = False
        if choices is None:
            return
        include_eqs, include_name = choices
        name = new_name if include_name else ""

        def operation(client):
            if include_eqs:
                return client.upload(slot, file, bank, self.progress.put, name), client.read_bank()
            names = client.rename(slot, name, bank)
            return client.read_device(), names

        self._run(operation, f"Writing slot {slot:02}…", success=f"Write verified for slot {slot:02}.")

    def _export(self) -> None:
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json",
            filetypes=(("JSON inventory", "*.json"),), initialfile="ka-inventory.json")
        if not path:
            return
        try:
            Path(path).write_text(json.dumps(
                {"device": self.device.__dict__, "preset_names": self.bank},
                ensure_ascii=False, indent=2
            ) + "\n", encoding="utf-8")
        except OSError as error:
            messagebox.showerror("Export", str(error), parent=self.root)

    def _open_file(self) -> None:
        if self.editor.dirty and not self._discard():
            return
        mode = self.open_layout.get()
        title = "Choose EQS for channels 1 & 2" if mode == PAIR_LAYOUT else "Open EQS or project"
        selected = filedialog.askopenfilename(parent=self.root, title=title,
            filetypes=(("EQS and four-channel projects", ("*.eqs", "*.EQS", "*.kadsp")),
                       *EQS_FILETYPES, *PROJECT_FILETYPES))
        if not selected:
            return
        path = Path(selected)
        try:
            if path.suffix.lower() == PROJECT_SUFFIX:
                preset = Preset.load_project(path)
            elif mode == PAIR_LAYOUT:
                first = Preset.load(path)
                if first.four_outputs:
                    raise ValueError("Channels 1 & 2 require a two-channel EQS file.")
                other = filedialog.askopenfilename(parent=self.root, title="Choose EQS for channels 3 & 4",
                                                    filetypes=EQS_FILETYPES)
                if not other:
                    return
                preset = Preset.from_pair(first, Preset.load(Path(other)))
                path = path.with_name(f"{path.stem}-four-channel{PROJECT_SUFFIX}")
            else:
                preset = Preset.load(path, four_outputs=EQS_LAYOUTS[mode])
        except (OSError, ValueError) as error:
            messagebox.showerror("Open EQS or project", str(error), parent=self.root)
            return
        self.library_entry = None
        self.path = path
        self.editor.load(preset)

    def _save_file(self) -> None:
        preset = self.editor.preset
        stem = self.path.stem
        if preset.has_shared_outputs and not stem.casefold().startswith("ka10-10-"):
            stem = f"KA10-10-{stem}"
        extension = PROJECT_SUFFIX if preset.is_project else ".EQS"
        filetypes = PROJECT_FILETYPES if preset.is_project else EQS_FILETYPES
        selected = filedialog.asksaveasfilename(parent=self.root, defaultextension=extension,
                                                filetypes=filetypes, initialfile=f"{stem}-edited{extension}")
        if not selected:
            return
        path = Path(selected)
        if path.suffix.lower() != extension.lower():
            messagebox.showerror("Save as", f"Use the {extension} extension for this file.", parent=self.root)
            return
        data = preset.project_bytes() if preset.is_project else preset.to_bytes()
        if not self._write_file(path, data):
            return
        self.library_entry = None
        self.path = path
        self.editor.mark_saved()
        self._sync_file()

    def _export_pair(self, pair: int) -> None:
        preset = self.editor.preset
        if not (preset and preset.is_project):
            return
        channels = ("1-2", "3-4")[pair]
        selected = filedialog.asksaveasfilename(parent=self.root, title=f"Export channels {channels} as EQS",
            defaultextension=".EQS", filetypes=EQS_FILETYPES, initialfile=f"CH{channels}-{self.path.stem}.EQS")
        if not selected:
            return
        path = Path(selected)
        if path.suffix.lower() != ".eqs":
            messagebox.showerror("Export EQS", "Use the .EQS extension.", parent=self.root)
            return
        if self._write_file(path, preset.export_pair(pair).to_bytes()):
            self.action_status.set(f"Channels {channels} exported to {path.name}.")

    def _write_file(self, path: Path, content: bytes) -> bool:
        temporary = None
        try:
            with NamedTemporaryFile(dir=path.parent, delete=False) as destination:
                temporary = Path(destination.name)
                destination.write(content)
            temporary.replace(path)
        except OSError as error:
            messagebox.showerror("Save file", str(error), parent=self.root)
            return False
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return True

    def _sync_file(self) -> None:
        preset = self.editor.preset
        if preset and preset.is_project:
            if not self.export_pairs.winfo_manager():
                self.export_pairs.pack(side="right", before=self.format_box, padx=(0, 5))
        else:
            self.export_pairs.pack_forget()
        if self.path:
            source = "Library EQS  ·  " if self.library_entry is not None else ""
            layout = ""
            if preset and preset.four_outputs:
                layout = "  ·  4 independent channels" if preset.is_project else "  ·  4 outputs · Offline"
            edited = "  ·  Edited" if self.editor.dirty else ""
            self.filename.set(source + self.path.name + layout + edited)
        elif self.library_entry is not None:
            self.filename.set(f"No library EQS for slot {self.library_entry[0]:02}. Use Open EQS…")
        else:
            self.filename.set("Open an EQS file to see its response.")
        self._buttons()

    def _discard(self) -> bool:
        return messagebox.askokcancel("Unsaved changes",
            "Close this file without saving the changes?", parent=self.root)

    def _close(self) -> None:
        if self.busy:
            self.action_status.set("Wait for the serial operation to finish before closing.")
            return
        if self.name_drafts:
            pending = "the EQS edits and staged slot names" if self.editor.dirty else "the staged slot names"
            if not messagebox.askokcancel("Unsaved changes", f"Close and discard {pending}?", parent=self.root):
                return
        elif self.editor.dirty and not self._discard():
            return
        self.closed = True
        self.worker.shutdown(wait=False)
        self.root.destroy()


def main() -> None:
    if tk.TkVersion < 8.6:
        raise RuntimeError("KA-DSP Manager requires Tk 8.6 or later. Install Python from python.org.")
    root = tk.Tk()
    Studio(root)
    root.mainloop()
