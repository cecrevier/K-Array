"""Interactive editor for recognized DSP sections in an EQS file."""

from __future__ import annotations

from dataclasses import dataclass, replace
import math
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from ka_studio.eqs import (
    Filter, Preset, KINDS, FREQUENCY_KINDS, GAIN_KINDS, WIDTH_KINDS,
    PEAK, HIGH_PASS, LOW_PASS, LOW_SHELF, HIGH_SHELF, NOTCH, GAIN, NEUTRAL,
    BUTTERWORTH, BESSEL, LINKWITZ_RILEY, bandwidth_for_q, crossover,
    identify_filter, q_for_bandwidth, SAMPLE_RATE,
)

PANEL, GRAPH = "#182431", "#101923"
TEXT, MUTED, LINE, ACCENT = "#eef6ff", "#a6b7c8", "#2a4053", "#53e1ce"
MIN_HZ, MAX_HZ = 20, 20_000
MIN_DB, MAX_DB = -48, 18
FREQUENCIES = [MIN_HZ * 1000 ** (step / 299) for step in range(300)]
UNRECOGNIZED = "Original filter"
CHANNELS = ("Channel 1", "Channel 2", "Channel 3", "Channel 4")
PAIR_VIEWS = ("Channels 1 & 2", "Channels 3 & 4")
CHANNEL_COLORS = (ACCENT, "#ffc482", "#c5a5fa", "#83b8ff")
REFERENCE_COLORS = ("#659595", "#a18b75", "#8d7ca8", "#6384a5")
TABLE_COLUMNS = ("channel", "band", "kind", "frequency", "gain", "octaves", "q", "remove")
REMOVE_COLUMN = f"#{len(TABLE_COLUMNS)}"
DEFAULT_HZ = {HIGH_PASS: 40., LOW_PASS: 5000., LOW_SHELF: 100., HIGH_SHELF: 6000.}


def clamp(value: float, lower: float, upper: float) -> float:
    return min(upper, max(lower, value))


def format_number(number: float, digits: int) -> str:
    return f"{number:.{digits}f}".rstrip("0").rstrip(".")


@dataclass
class Drag:
    preset: Preset
    settings: Filter
    x: int
    y: int


class FilterDialog(simpledialog.Dialog):
    def __init__(self, parent, title, fields):
        self.fields = fields
        super().__init__(parent, title)

    def body(self, parent):
        self.entries = []
        for row, (label, value) in enumerate(self.fields):
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=4)
            field = ttk.Entry(parent, width=12)
            field.insert(0, str(value))
            field.grid(row=row, column=1, padx=8, pady=4)
            self.entries.append(field)
        return self.entries[0]

    def validate(self):
        try:
            self.result = tuple(float(field.get().strip().replace(",", ".")) for field in self.entries)
            if not all(math.isfinite(value) for value in self.result):
                raise ValueError
        except ValueError:
            messagebox.showerror("Filter", "Enter a number in each field.", parent=self)
            return False
        return True


class SectionDialog(simpledialog.Dialog):
    def __init__(self, parent, title, shape: Filter, replacing_original: bool = False):
        self.original = shape
        self.replacing_original = replacing_original
        self.kind = tk.StringVar(parent, value=shape.kind)
        self.frequency = tk.StringVar(parent, value=format_number(shape.frequency, 2))
        self.gain = tk.StringVar(parent, value=format_number(shape.gain, 3))
        self.q = tk.StringVar(parent, value=format_number(shape.q, 5))
        self.initial = self._values()
        super().__init__(parent, title)

    def body(self, parent):
        ttk.Label(parent, text="Type").grid(row=0, column=0, sticky="w", padx=8, pady=4)
        kind_box = ttk.Combobox(parent, values=KINDS, textvariable=self.kind, state="readonly", width=18)
        kind_box.grid(row=0, column=1, padx=8, pady=4, sticky="ew")
        self.fields = []
        for row, (label, value, kinds) in enumerate((
            ("Frequency (Hz)", self.frequency, FREQUENCY_KINDS),
            ("Gain (dB)", self.gain, GAIN_KINDS),
            ("Q", self.q, WIDTH_KINDS),
        ), 1):
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=4)
            field = ttk.Entry(parent, textvariable=value, width=12)
            field.grid(row=row, column=1, padx=8, pady=4, sticky="ew")
            self.fields.append((field, kinds))
        kind_box.bind("<<ComboboxSelected>>", self._update_fields)
        self._update_fields()
        if self.replacing_original:
            ttk.Label(parent, text="Applying changes will replace the original filter coefficients.",
                      wraplength=300).grid(row=4, column=0, columnspan=2, sticky="w", padx=8, pady=4)
        return self.fields[1][0] if self.kind.get() == GAIN else kind_box

    def _update_fields(self, _event=None):
        for field, kinds in self.fields:
            field.configure(state="normal" if self.kind.get() in kinds else "disabled")

    def _values(self):
        return self.kind.get(), self.frequency.get(), self.gain.get(), self.q.get()

    def validate(self):
        kind, hz, db, q = self._values()
        try:
            def edited(text, initial, original):
                return original if text == initial else float(text.strip().replace(",", "."))

            frequency = edited(hz, self.initial[1], self.original.frequency) if kind in FREQUENCY_KINDS else 1000.
            gain = edited(db, self.initial[2], self.original.gain) if kind in GAIN_KINDS else 0.
            width = edited(q, self.initial[3], self.original.q) if kind in WIDTH_KINDS else .70710678
            scale = self.original.scale if kind == self.original.kind else 1.
            result = Filter(kind, frequency, gain, width, scale)
            result.coefficients()
            self.result = result
        except (ValueError, OverflowError) as error:
            messagebox.showerror("Filter", str(error), parent=self)
            return False
        return True


class Equalizer(ttk.Frame):
    def __init__(self, parent, on_change) -> None:
        super().__init__(parent, style="Panel.TFrame")
        self.on_change = on_change
        self.preset: Preset | None = None
        self.reference: Preset | None = None
        self.sections: list[list[Filter | None]] = []
        self.undo_stack: list[Preset] = []
        self.redo_stack: list[Preset] = []
        self.selected = 0
        self.path = 0
        self.enabled = True
        self.drag: Drag | None = None
        self.nodes: dict[tuple[int, int], tuple[float, float]] = {}
        self.inline_entry = None
        self.inline_cell = None
        self.modal_open = False
        self.chart_visible = True
        self.view = tk.StringVar(value="Both channels")
        self.both = tk.BooleanVar()
        self.info = tk.StringVar()
        self.target_label = tk.StringVar()
        self.levels = [tk.StringVar() for _ in CHANNELS]
        self._layout()
        self._controls()
        self._set_message()

    @property
    def visible_paths(self) -> tuple[int, ...]:
        choice = self.view.get()
        count = len(self.preset.paths) if self.preset else 2
        if choice in CHANNELS[:count]:
            return (CHANNELS.index(choice),)
        if count == 4 and choice in PAIR_VIEWS:
            first = PAIR_VIEWS.index(choice) * 2
            return first, first + 1
        return tuple(range(count))

    @property
    def dirty(self) -> bool:
        return self.preset != self.reference

    @property
    def is_editing(self) -> bool:
        return self.drag is not None or self.inline_entry is not None or self.modal_open

    def _layout(self) -> None:
        self.columnconfigure(0, weight=1)
        toolbar = ttk.Frame(self, style="Panel.TFrame")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.view_box = ttk.Combobox(toolbar, textvariable=self.view, values=(*CHANNELS[:2], "Both channels"),
                                     state="readonly", width=13)
        self.view_box.pack(side="left", padx=(0, 7))
        self.view_box.bind("<<ComboboxSelected>>", self._view_changed)
        self.copy_menu = ttk.Menubutton(toolbar, text="Copy channel")
        self.copy_actions = tk.Menu(self.copy_menu, tearoff=False)
        self.copy_menu.configure(menu=self.copy_actions)
        self._configure_copy_menu(independent=False)
        self.copy_menu.pack(side="left", padx=(0, 7))
        self.redo_button = ttk.Button(toolbar, text="Redo", command=self._redo)
        self.redo_button.pack(side="right")
        self.undo_button = ttk.Button(toolbar, text="Undo", command=self._undo)
        self.undo_button.pack(side="right", padx=5)

        levels = ttk.Frame(self, style="Panel.TFrame")
        levels.grid(row=1, column=0, sticky="ew", pady=(3, 1))
        levels.columnconfigure(4, weight=1)
        self.level_labels = []
        for path, label in enumerate(self.levels):
            widget = ttk.Label(levels, textvariable=label, foreground=CHANNEL_COLORS[path],
                               style="Panel.TLabel")
            widget.grid(row=0, column=path, sticky="w", padx=(0, 15))
            self.level_labels.append(widget)
        self.level_labels[2].grid_remove()
        self.level_labels[3].grid_remove()
        self.link_box = ttk.Checkbutton(levels, text="Edit both channels",
                                        variable=self.both, command=self._controls)
        self.link_box.grid(row=0, column=4, sticky="e")

        chart_and_table = ttk.Panedwindow(self, orient="vertical")
        self.split = chart_and_table
        chart_and_table.grid(row=2, column=0, sticky="nsew", pady=(5, 0))
        self.rowconfigure(2, weight=1)
        chart = ttk.Frame(chart_and_table, style="Panel.TFrame")
        self.chart = chart
        chart.columnconfigure(0, weight=1)
        chart.rowconfigure(0, weight=1)
        filters = ttk.Frame(chart_and_table, style="Panel.TFrame")
        filters.columnconfigure(0, weight=1)
        filters.rowconfigure(1, weight=1)
        chart_and_table.add(chart, weight=2)
        chart_and_table.add(filters, weight=3)
        filter_actions = ttk.Frame(filters, style="Panel.TFrame")
        filter_actions.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(3, 5))
        ttk.Label(filter_actions, textvariable=self.target_label, style="PanelMuted.TLabel").pack(
            side="left", padx=(0, 7))

        self.add_menu = ttk.Menubutton(filter_actions, text="Add filter")
        menu = tk.Menu(self.add_menu, tearoff=False)
        for kind in KINDS:
            if kind not in (NEUTRAL, GAIN):
                menu.add_command(label=kind, command=lambda value=kind: self._add(value))
        menu.add_separator()
        for kind in (HIGH_PASS, LOW_PASS):
            families = tk.Menu(menu, tearoff=False)
            for family in (BUTTERWORTH, BESSEL, LINKWITZ_RILEY):
                families.add_command(label=family,
                                     command=lambda k=kind, f=family: self._add_crossover(k, f))
            menu.add_cascade(label=f"{kind} crossover", menu=families)
        menu.add_separator()
        menu.add_command(label="Tilt EQ…", command=lambda: self._add_tone(tilt=True))
        menu.add_command(label="Baxandall-style tone…", command=lambda: self._add_tone(tilt=False))
        self.add_menu.configure(menu=menu)
        self.add_menu.pack(side="left", padx=(0, 5))
        self.gain_button = ttk.Button(filter_actions, text="Adjust gain", command=self._select_gain)
        self.gain_button.pack(side="right")
        self.table_size_button = ttk.Button(filter_actions, text="Expand table",
                                           command=self._toggle_table)
        self.table_size_button.pack(side="right", padx=5)

        self.graph = tk.Canvas(chart, background=GRAPH, highlightthickness=0, height=250, takefocus=True)
        self.graph.grid(row=0, column=0, sticky="nsew")
        self.graph.bind("<Configure>", lambda _event: self._draw())
        self.graph.bind("<ButtonPress-1>", self._press)
        self.graph.bind("<Double-Button-1>", self._double_click)
        self.graph.bind("<B1-Motion>", self._move)
        self.graph.bind("<ButtonRelease-1>", self._release)
        self.graph.bind("<Motion>", self._hover)
        self.graph.bind("<Leave>", lambda _event: self.graph.delete("cursor"))
        self.graph.bind("<Delete>", self._neutralize)
        self.graph.bind("<BackSpace>", self._neutralize)

        ttk.Label(self, textvariable=self.info, style="PanelMuted.TLabel").grid(
            row=3, column=0, sticky="ew", pady=(5, 2))

        self.table = ttk.Treeview(filters, columns=TABLE_COLUMNS, show="headings", selectmode="browse",
                                  height=10, style="Filters.Treeview")
        for name, heading, width, anchor in (
            ("channel", "Channel", 75, "w"), ("band", "Point", 54, "center"),
            ("kind", "Filter type", 144, "w"), ("frequency", "Frequency (Hz)", 110, "e"),
            ("gain", "Gain (dB)", 81, "e"), ("octaves", "Bandwidth (oct)", 106, "e"),
            ("q", "Q", 68, "e"),
        ):
            self.table.heading(name, text=heading, anchor=anchor)
            self.table.column(name, width=width, minwidth=min(width, 48), anchor=anchor)
        self.table.heading("remove", text="")
        self.table.column("remove", width=34, minwidth=34, anchor="center", stretch=False)
        for path, color in enumerate(CHANNEL_COLORS):
            self.table.tag_configure(f"channel-{path}", foreground=color)
        self.table.tag_configure("free", foreground=MUTED)
        scroller = ttk.Scrollbar(filters, orient="vertical", command=self._scroll_table)
        self.table.configure(yscrollcommand=scroller.set)
        self.table.grid(row=1, column=0, sticky="nsew")
        scroller.grid(row=1, column=1, sticky="ns")
        self.table.bind("<<TreeviewSelect>>", self._table_select)
        self.table.bind("<ButtonPress-1>", self._table_press)
        self.table.bind("<Double-Button-1>", self._table_edit)
        self.table.bind("<Motion>", self._table_hover)
        self.table.bind("<Return>", lambda _event: self._edit_selected())
        self.table.bind("<Delete>", self._neutralize)
        self.table.bind("<BackSpace>", self._neutralize)
        self.table.bind("<Configure>", self._position_cell)

    def load(self, preset: Preset | None) -> None:
        self._close_cell()
        self.reference = preset
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.drag = None
        self.selected = 0
        outputs = len(preset.paths) if preset else 2
        current_outputs = len(self.preset.paths) if self.preset else 2
        independent = bool(preset and preset.is_project)
        if (outputs, independent) != (current_outputs, bool(self.preset and self.preset.is_project)):
            four_outputs = outputs == 4
            overview = "All channels" if four_outputs else "Both channels"
            modes = (*CHANNELS, *PAIR_VIEWS, overview) if four_outputs else (*CHANNELS[:2], overview)
            self.view_box.configure(values=modes)
            self.view.set(overview)
            self.path = 0
            self.both.set(False)
            self.link_box.configure(text="Link selected pair" if four_outputs else "Edit both channels")
            self._configure_copy_menu(independent)
            if four_outputs:
                self.level_labels[2].grid()
            else:
                self.level_labels[2].grid_remove()
            if independent:
                self.level_labels[3].grid()
            else:
                self.level_labels[3].grid_remove()
        self._restore(preset)

    def _configure_copy_menu(self, independent: bool) -> None:
        self.copy_actions.delete(0, "end")
        for child in self.copy_actions.winfo_children():
            child.destroy()
        if not independent:
            for source, target in ((0, 1), (1, 0)):
                self.copy_actions.add_command(label=f"{CHANNELS[source]} to {CHANNELS[target]}",
                                              command=lambda a=source, b=target: self._copy(a, b))
            return
        for source, channel in enumerate(CHANNELS):
            targets = tk.Menu(self.copy_actions, tearoff=False)
            self.copy_actions.add_cascade(label=f"From {channel}", menu=targets)
            for target, name in enumerate(CHANNELS):
                if source != target:
                    targets.add_command(label=f"To {name}",
                                        command=lambda a=source, b=target: self._copy(a, b))

    def mark_saved(self) -> None:
        self.reference = self.preset
        self._set_message()
        self._draw()

    def set_enabled(self, enabled: bool) -> None:
        if self.enabled != enabled:
            self.enabled = enabled
            if not enabled:
                self._close_cell()
                if self.drag:
                    self._release(None)
            self._controls()

    def _restore(self, preset: Preset | None) -> None:
        self.preset = preset
        self.sections = ([[identify_filter(preset.section(offset)) for offset in path] for path in preset.paths]
                         if preset is not None else [])
        self._refresh_rows()
        self._select(self.selected)
        self.on_change()

    @property
    def selected_shape(self) -> Filter | None:
        return self.sections[self.path][self.selected] if self.preset else None

    def _controls(self) -> None:
        ready = bool(self.enabled and self.preset)
        four_outputs = bool(self.preset and self.preset.four_outputs)
        shared = bool(self.preset and self.preset.has_shared_outputs and self.path in (2, 3))
        for widget, active, mode in (
            (self.view_box, ready, "readonly"), (self.copy_menu, ready, "normal"),
            (self.add_menu, ready, "normal"), (self.gain_button, ready, "normal"),
            (self.link_box, ready and not shared, "normal"),
            (self.undo_button, ready and self.undo_stack, "normal"),
            (self.redo_button, ready and self.redo_stack, "normal"),
        ):
            widget.configure(state=mode if active else "disabled")
        target = "Channels 3 & 4 · Shared EQ" if shared else CHANNELS[self.path]
        if self.both.get() and not shared:
            target = f"Editing {PAIR_VIEWS[self.path // 2].lower()}" if four_outputs else "Editing both channels"
        self.target_label.set(target if self.preset else "Preset filters")
        for path, label in enumerate(self.levels):
            shapes = self.sections[path] if path < len(self.sections) else ()
            gains = [shape.gain for shape in shapes if shape and shape.kind == GAIN]
            gain = f"{sum(gains):+.2f} dB" if gains else "—"
            if self.preset and self.preset.is_project:
                label.set(f"Ch {path + 1} · {gain}")
            else:
                channel = ("Ch 1", "Ch 2", "Ch 3/4", "Ch 4")[path] if four_outputs else CHANNELS[path]
                label.set(f"{channel} · DSP gain {gain}")

    def _set_message(self, message: str = "") -> None:
        if not message:
            message = "Open an EQS file to edit its filters."
            if self.preset:
                message = "Drag a point, double-click a value to edit it, or click × to remove a filter."
                if self.dirty:
                    message += " Thin curves show the saved response."
        self.info.set(message)

    def _view_changed(self, _event=None) -> None:
        self._close_cell()
        if self.path not in self.visible_paths:
            self.path = self.visible_paths[0]
        self._refresh_rows()
        self._select(self.selected)

    def _toggle_table(self) -> None:
        self._close_cell()
        if self.chart_visible:
            self.split.forget(self.chart)
            self.table_size_button.configure(text="Show graph")
        else:
            self.split.insert(0, self.chart, weight=2)
            self.table_size_button.configure(text="Expand table")
        self.chart_visible = not self.chart_visible

    def _select(self, band: int, path: int | None = None) -> None:
        if path is not None:
            self.path = path
        self.selected = min(band, len(self.sections[self.path]) - 1) if self.preset else 0
        iid = f"{self.path}-{self.selected}"
        if self.table.exists(iid):
            if self.table.selection() != (iid,):
                self.table.selection_set(iid)
            self.table.focus(iid)
            self.table.see(iid)
        self._controls()
        self._set_message()
        self._draw()

    def _refresh_rows(self) -> None:
        ordered = []
        if self.preset:
            for path in self.visible_paths:
                for band, shape in enumerate(self.sections[path]):
                    iid = f"{path}-{band}"
                    ordered.append(iid)
                    if shape:
                        kind = "Empty" if shape.kind == NEUTRAL else shape.kind
                        hz = format_number(shape.frequency, 2) if shape.kind in FREQUENCY_KINDS else "—"
                        db = format_number(shape.gain, 2) if shape.kind in GAIN_KINDS else "—"
                        octaves = q = "—"
                        if shape.kind in WIDTH_KINDS:
                            octaves = format_number(bandwidth_for_q(shape.frequency, shape.q), 4)
                            q = format_number(shape.q, 4)
                    else:
                        kind, hz, db, octaves, q = UNRECOGNIZED, "—", "—", "—", "—"
                    empty = shape is not None and shape.kind == NEUTRAL
                    values = (CHANNELS[path], band + 1, kind, hz, db, octaves, q, "" if empty else "×")
                    tags = ("free",) if empty else (f"channel-{path}",)
                    if self.table.exists(iid):
                        self.table.item(iid, values=values, tags=tags)
                    else:
                        self.table.insert("", "end", iid=iid, values=values, tags=tags)
        expected = set(ordered)
        for iid in self.table.get_children():
            if iid not in expected:
                self.table.delete(iid)
        if self.table.get_children() != tuple(ordered):
            self.table.set_children("", *ordered)

    def _table_select(self, _event) -> None:
        selected = self.table.selection()
        if selected and self.enabled:
            path, band = map(int, selected[0].split("-"))
            if (path, band) != (self.path, self.selected):
                self._select(band, path)

    def _remove_cell(self, event) -> str:
        if self.table.identify_column(event.x) != REMOVE_COLUMN:
            return ""
        return self.table.identify_row(event.y)

    def _table_press(self, event) -> str | None:
        iid = self._remove_cell(event)
        if iid:
            if self.enabled and self.table.set(iid, "remove"):
                path, band = map(int, iid.split("-"))
                self._select(band, path)
                self._neutralize()
            return "break"
        return None

    def _table_hover(self, event) -> None:
        iid = self._remove_cell(event)
        clickable = self.enabled and iid and self.table.set(iid, "remove")
        self.table.configure(cursor="hand2" if clickable else "")

    def _scroll_table(self, *args):
        self._close_cell()
        self.table.yview(*args)

    def _close_cell(self) -> None:
        field, self.inline_entry = self.inline_entry, None
        self.inline_cell = None
        if field is not None:
            field.destroy()

    def _position_cell(self, _event=None) -> None:
        if self.inline_entry is not None:
            bounds = self.table.bbox(*self.inline_cell)
            if bounds:
                x, y, width, height = bounds
                self.inline_entry.place(x=x, y=y, width=width, height=height)
            else:
                self._close_cell()

    def _table_edit(self, event) -> str | None:
        iid = self.table.identify_row(event.y)
        column = self.table.identify_column(event.x)
        if column == REMOVE_COLUMN:
            return "break"
        if not (self.enabled and self.preset and iid and column):
            return None
        self._close_cell()
        path, band = map(int, iid.split("-"))
        self._select(band, path)
        name = TABLE_COLUMNS[int(column[1:]) - 1]
        shape = self.selected_shape
        if not shape or name not in ("frequency", "gain", "octaves", "q"):
            self._edit_selected()
            return "break"
        allowed = {"frequency": FREQUENCY_KINDS, "gain": GAIN_KINDS, "octaves": WIDTH_KINDS, "q": WIDTH_KINDS}
        if shape.kind not in allowed[name]:
            self._set_message("This setting does not apply to this filter. Double-click its type to change it.")
            return "break"
        if not self.table.bbox(iid, column):
            return "break"
        field = self.inline_entry = ttk.Entry(self.table)
        self.inline_cell = (iid, column)
        current_value = self.table.set(iid, name)
        field.insert(0, current_value)
        self._position_cell()
        field.selection_range(0, "end")
        field.focus_set()
        self._set_message("Press Enter to apply or Esc to cancel.")

        def commit(_event):
            try:
                text = field.get().strip()
                if text != current_value:
                    value = float(text.replace(",", "."))
                    if name == "octaves":
                        changed = replace(shape, q=q_for_bandwidth(shape.frequency, value))
                    else:
                        changed = replace(shape, **{name: value})
                    self._write(changed)
            except (ValueError, OverflowError) as error:
                self._set_message(str(error))
                return "break"
            self._close_cell()
            self.table.focus_set()
            self._set_message()
            return "break"

        field.bind("<Return>", commit)
        field.bind("<Escape>", lambda _event: self._close_cell())
        field.bind("<FocusOut>", lambda _event: self._close_cell())
        return "break"

    def _edit_selected(self, default: Filter | None = None) -> None:
        if not (self.enabled and self.preset):
            return
        self._close_cell()
        original = self.selected_shape
        initial = default or original
        if not initial or initial.kind == NEUTRAL:
            initial = Filter(PEAK, gain=3.)
        result = self._ask(SectionDialog, f"{CHANNELS[self.path]} · Point {self.selected + 1}",
                           initial, original is None)
        if result is None or not self.enabled:
            return
        try:
            if result != original:
                self._write(result)
            elif self.both.get():
                self._write(result, copy_existing=True)
        except (ValueError, OverflowError) as error:
            self._set_message(str(error))

    def _ask(self, dialog, *args):
        self.modal_open = True
        try:
            return dialog(self, *args).result
        finally:
            self.modal_open = False

    def _copy(self, source: int, target: int) -> None:
        if not (self.enabled and self.preset):
            return
        self._close_cell()
        before = self.preset
        result = before.copy_path(source, target)
        if before == result:
            self._set_message("The nine sections already match.")
            return
        self._remember(before)
        self.path = target
        if target not in self.visible_paths:
            self.view.set(CHANNELS[target])
        self._restore(result)
        self._set_message(f"{CHANNELS[source]} copied to {CHANNELS[target]} · Nine sections, including gain.")

    def _remember(self, before: Preset) -> None:
        self.undo_stack.append(before)
        self.redo_stack.clear()

    def _write(self, shape: Filter, record: bool = True, copy_existing: bool = False) -> None:
        exact = self.preset.section(self.preset.paths[self.path][self.selected]) if copy_existing else None
        self._write_sections(((self.selected, shape),), record, exact)

    def _write_sections(self, updates: tuple[tuple[int, Filter], ...], record: bool = True,
                        exact=None) -> None:
        before = self.preset
        updated = before
        for band, shape in updates:
            coefficients = shape.coefficients() if exact is None else exact
            updated = updated.edit(self.path, band, coefficients, self.both.get())
        self.preset = updated
        for path in updated.edit_paths(self.path, self.both.get()):
            for band, shape in updates:
                self.sections[path][band] = shape
        if record and before != self.preset:
            self._remember(before)
        self._refresh_rows()
        self._controls()
        self._set_message()
        self._draw()
        if before != self.preset:
            self.on_change()

    def _undo(self) -> None:
        if self.enabled and self.undo_stack:
            self.redo_stack.append(self.preset)
            self._restore(self.undo_stack.pop())

    def _redo(self) -> None:
        if self.enabled and self.redo_stack:
            self.undo_stack.append(self.preset)
            self._restore(self.redo_stack.pop())

    def _free_sections(self, cuts_first: bool = False) -> list[int]:
        count = len(self.sections[self.path])
        order = (count - 2, count - 1, *range(count - 2)) if cuts_first and count == 9 else range(count)
        paths = self.preset.edit_paths(self.path, self.both.get())
        return [band for band in order if all(self.sections[path][band] == Filter(NEUTRAL) for path in paths)]

    def _add(self, kind: str, frequency=None, gain=None) -> None:
        if self.enabled and self.preset:
            shape = Filter(kind, frequency or DEFAULT_HZ.get(kind, 1000.),
                           gain if gain is not None else (3. if kind in GAIN_KINDS else 0.))
            self._add_filters((shape,), kind in (HIGH_PASS, LOW_PASS))

    def _add_filters(self, shapes: tuple[Filter, ...], cuts: bool = False) -> None:
        free = self._free_sections(cuts)
        if len(free) < len(shapes):
            space = "one empty section" if len(shapes) == 1 else "two empty sections"
            self._set_message(f"This filter requires {space}. Remove an existing filter to make room.")
            return
        prior = self.selected
        self.selected = free[0]
        try:
            self._write_sections(tuple(zip(free, shapes)))
        except ValueError as error:
            self.selected = prior
            self._set_message(str(error))
            return
        self._select(self.selected)

    def _add_crossover(self, kind: str, family: str) -> None:
        if not (self.enabled and self.preset):
            return
        values = self._ask(FilterDialog, f"{kind} · {family}",
                           (("Cutoff (Hz)", int(DEFAULT_HZ[kind])),))
        if values is not None:
            try:
                self._add_filters(crossover(kind, family, values[0]), cuts=True)
            except ValueError as error:
                self._set_message(str(error))

    def _add_tone(self, *, tilt: bool) -> None:
        if not (self.enabled and self.preset):
            return
        if tilt:
            values = self._ask(FilterDialog, "Tilt EQ",
                               (("Pivot (Hz)", 1000), ("Treble gain (dB)", 3)))
            if values is None:
                return
            frequency, gain = values
            shelves = (Filter(LOW_SHELF, frequency, -gain), Filter(HIGH_SHELF, frequency, gain))
        else:
            values = self._ask(FilterDialog, "Baxandall-style tone",
                               (("Bass frequency (Hz)", 100), ("Bass gain (dB)", 3),
                                ("Treble frequency (Hz)", 8000), ("Treble gain (dB)", 3)))
            if values is None:
                return
            low, low_gain, high, high_gain = values
            shelves = (Filter(LOW_SHELF, low, low_gain), Filter(HIGH_SHELF, high, high_gain))
        self._add_filters(shelves)

    def _neutralize(self, _event=None) -> None:
        if self.enabled and self.preset:
            self._close_cell()
            self._write(Filter(NEUTRAL))
            self._set_message(f"Point {self.selected + 1} is empty. You can add another filter there.")

    def _select_gain(self) -> None:
        if not (self.enabled and self.preset):
            return
        current = next((index for index, shape in enumerate(self.sections[self.path])
                        if shape and shape.kind == GAIN), None)
        if current is not None:
            self._select(current)
            self._edit_selected()
            return
        current = next(iter(self._free_sections()), None)
        if current is None:
            self._set_message("DSP gain needs an empty section. Remove a filter to make room.")
            return
        self._select(current)
        self._edit_selected(Filter(GAIN))

    def _bounds(self) -> tuple[int, int, int, int]:
        return 56, 24, max(84, self.graph.winfo_width() - 25), max(63, self.graph.winfo_height() - 32)

    def _x(self, hz, bounds):
        left, _, right, _ = bounds
        return left + math.log10(clamp(hz, MIN_HZ, MAX_HZ) / MIN_HZ) / 3 * (right - left)

    def _y(self, gain, bounds):
        _, top, _, bottom = bounds
        return top + (MAX_DB - clamp(gain, MIN_DB, MAX_DB)) / (MAX_DB - MIN_DB) * (bottom - top)

    def _coordinates(self, x, y):
        left, top, right, bottom = self._bounds()
        xf = clamp((x - left) / (right - left), 0., 1.)
        yf = clamp((y - top) / (bottom - top), 0., 1.)
        return MIN_HZ * 1000 ** xf, MAX_DB - yf * (MAX_DB - MIN_DB)

    def _draw_curve(self, path, preset, bounds, color, width, dash=()) -> None:
        points = []
        for hz, db in zip(FREQUENCIES, preset.curve(path, FREQUENCIES)):
            points.extend((self._x(hz, bounds), self._y(db, bounds)))
        self.graph.create_line(*points, fill=color, width=width, dash=dash)

    def _draw(self) -> None:
        if not self.chart_visible:
            return
        graph = self.graph
        graph.delete("all")
        self.nodes.clear()
        bounds = self._bounds()
        left, top, right, bottom = bounds
        for db in (18, 12, 6, 0, -6, -12, -24, -36, -48):
            y = self._y(db, bounds)
            graph.create_line(left, y, right, y, fill="#496376" if db == 0 else LINE)
            graph.create_text(left - 8, y, text="0" if db == 0 else f"{db:+}", fill=MUTED, anchor="e")
        for hz, label in ((20, "20"), (50, "50"), (100, "100"), (200, "200"), (500, "500"),
                          (1000, "1k"), (2000, "2k"), (5000, "5k"), (10000, "10k"), (20000, "20k")):
            x = self._x(hz, bounds)
            graph.create_line(x, top, x, bottom, fill=LINE)
            graph.create_text(x, bottom + 13, text=label, fill=MUTED)
        graph.create_text(left - 8, 9, text="dB", fill=MUTED, anchor="e")
        graph.create_text(right, bottom + 24, text="Hz", fill=MUTED, anchor="e")
        if not self.preset:
            return
        paths = self.visible_paths
        if self.preset.has_shared_outputs and 2 in paths and 3 in paths:
            hidden = 2 if self.path == 3 else 3
            paths = tuple(path for path in paths if path != hidden)
        for path in paths:
            if self.dirty and any(self.preset.section(offset) != self.reference.section(offset)
                                  for offset in self.preset.paths[path]):
                self._draw_curve(path, self.reference, bounds, REFERENCE_COLORS[path], 1, (2, 4))
        for path in paths:
            dash = (6, 5) if path == 1 and len(paths) > 1 else ()
            self._draw_curve(path, self.preset, bounds, CHANNEL_COLORS[path], 2, dash)
            for index, shape in enumerate(self.sections[path]):
                if not shape or shape.kind == NEUTRAL:
                    continue
                y_value = shape.gain if shape.kind in GAIN_KINDS else (-10 if shape.kind == NOTCH else -3)
                x, y = self._x(shape.frequency, bounds), self._y(y_value, bounds)
                for delta in (0, 18, -18, 36, -36, 54, -54, 72, -72, 90, -90):
                    yy = y + delta
                    if top - 1 <= yy <= bottom + 1 and not any(
                        abs(x - px) < 16 and abs(yy - py) < 16 for px, py in self.nodes.values()
                    ):
                        y = yy
                        break
                self.nodes[path, index] = (x, y)
        for (path, index), (x, y) in self.nodes.items():
            color = CHANNEL_COLORS[path]
            selected = (path, index) == (self.path, self.selected)
            r = 9 if selected else 8
            graph.create_oval(x-r, y-r, x+r, y+r, fill=color if selected else PANEL,
                              outline=color, width=2)
            graph.create_text(x, y, text=str(index + 1), fill=GRAPH if selected else TEXT,
                              font=("TkDefaultFont", 9, "bold"))

    def _node_at(self, x, y) -> tuple[int, int] | None:
        closest = min(self.nodes, key=lambda band: math.dist((x, y), self.nodes[band]), default=None)
        if closest is not None and math.dist((x, y), self.nodes[closest]) <= 13:
            return closest
        return None

    def _press(self, event) -> None:
        if not self.enabled or not self.preset:
            return
        point = self._node_at(event.x, event.y)
        if point is None:
            return
        self._close_cell()
        path, band = point
        self.graph.focus_set()
        self._select(band, path)
        self.drag = Drag(self.preset, self.sections[path][band], event.x, event.y)

    def _double_click(self, event) -> None:
        if self._node_at(event.x, event.y) is None:
            left, top, right, bottom = self._bounds()
            if left <= event.x <= right and top <= event.y <= bottom:
                hz, db = self._coordinates(event.x, event.y)
                self._add(PEAK, round(hz, 2), round(clamp(db, MIN_DB, 12), 2))

    def _move(self, event) -> None:
        if not self.enabled or self.drag is None:
            return
        drag = self.drag
        shape = drag.settings
        dx = event.x - drag.x if shape.kind in FREQUENCY_KINDS else 0
        dy = event.y - drag.y if shape.kind in GAIN_KINDS else 0
        if abs(dx) < 2 and abs(dy) < 2:
            if self.preset != drag.preset:
                self._restore(drag.preset)
            return
        left, top, right, bottom = self._bounds()
        hz, gain = shape.frequency, shape.gain
        if dx:
            hz = clamp(hz * 1000 ** (dx / (right - left)), 10, MAX_HZ)
        if dy:
            gain = clamp(gain - (MAX_DB - MIN_DB) * dy / (bottom - top), MIN_DB, 12)
        try:
            self._write(replace(shape, frequency=round(hz, 2), gain=round(gain, 3)), record=False)
        except ValueError as error:
            self._set_message(str(error))
            return

    def _release(self, _event) -> None:
        if self.drag and self.preset != self.drag.preset:
            self._remember(self.drag.preset)
        self.drag = None
        self._controls()

    def _hover(self, event) -> None:
        self.graph.delete("cursor")
        if not self.preset:
            return
        left, top, right, bottom = self._bounds()
        if not (left <= event.x <= right and top <= event.y <= bottom):
            return
        point = self._node_at(event.x, event.y)
        self.graph.configure(cursor="hand2" if point is not None else "crosshair")
        if point is not None:
            path, band = point
            shape = self.sections[path][band]
            label = f"{CHANNELS[path]} · Point {band + 1} · {shape.kind}"
        else:
            frequency, _ = self._coordinates(event.x, event.y)
            gains = [f"{CHANNELS[path]} {self.preset.curve(path, [frequency])[0]:+.1f} dB"
                     for path in self.visible_paths]
            label = " · ".join((f"{frequency:.0f} Hz", *gains))
        self.graph.create_text(right - 6, top + 12, text=label, fill=TEXT, anchor="e", tags="cursor")
