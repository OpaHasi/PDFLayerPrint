from __future__ import annotations

import os
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import fitz
from PIL import Image, ImageTk

from updater import check_for_update, download_update, install_update
from winprint import GdiPrintJob, get_default_printer, list_printers


APP_TITLE = "PDFLayerPrint"
APP_VERSION = "1.0.0"
GITHUB_OWNER = "OpaHasi"
GITHUB_REPO = "PDFLayerPrint"
PREVIEW_DPI = 130

THEMES = {
    "dark": {
        "window": "#101318",
        "panel": "#171b22",
        "preview": "#0d1117",
        "text": "#e7edf4",
        "title": "#f4f7fb",
        "muted": "#b8c3d1",
        "button": "#263142",
        "button_hover": "#334257",
        "button_pressed": "#1f2937",
        "tool": "#202733",
        "input": "#f4f7fb",
        "input_text": "#111827",
        "input_border": "#6b7a90",
        "accent": "#2f81f7",
        "accent_hover": "#4b95ff",
        "accent_pressed": "#1d6bd6",
        "canvas_border": "#2b3442",
        "page_shadow": "#05070a",
        "placeholder": "#8795a8",
    },
    "light": {
        "window": "#eef2f7",
        "panel": "#ffffff",
        "preview": "#dfe5ee",
        "text": "#172033",
        "title": "#101827",
        "muted": "#4b5b70",
        "button": "#d9e2ef",
        "button_hover": "#cbd8e8",
        "button_pressed": "#b9c8dc",
        "tool": "#e6edf6",
        "input": "#ffffff",
        "input_text": "#101827",
        "input_border": "#a8b4c5",
        "accent": "#1f6feb",
        "accent_hover": "#3b82f6",
        "accent_pressed": "#185abc",
        "canvas_border": "#b9c5d6",
        "page_shadow": "#c5cedb",
        "placeholder": "#607086",
    },
}


class PDFLayerPrintApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{APP_TITLE} {APP_VERSION}")
        self.geometry("1240x820")
        self.minsize(980, 680)

        self.doc: fitz.Document | None = None
        self.pdf_path: Path | None = None
        self.page_index = 0
        self.layers: list[dict] = []
        self.layer_vars: dict[int, tk.BooleanVar] = {}
        self.preview_photo: ImageTk.PhotoImage | None = None
        self.preview_render_job: str | None = None
        self.zoom = 1.0
        self.print_dpi = tk.IntVar(value=220)
        self.print_copies = tk.IntVar(value=1)
        self.print_scale = tk.StringVar(value="100 %")
        self.print_pages = tk.StringVar(value="")
        self.theme_name = tk.StringVar(value="dark")
        self.status = tk.StringVar(value="PDF öffnen, Layer auswählen, drucken.")
        self.current_page_label = tk.StringVar(value="Seite - / -")
        self.printer = tk.StringVar(value="")
        self.print_scope = tk.StringVar(value="all")
        self.panels: list[RoundedPanel] = []
        self.layer_canvas: tk.Canvas | None = None
        self.preview_canvas: tk.Canvas | None = None

        self._configure_style()
        self._build_menu()
        self._build_layout()
        self._load_printers()
        self.apply_theme()
        self.after(1600, lambda: self.check_updates(silent=True))

    def _configure_style(self) -> None:
        theme = THEMES[self.theme_name.get()]
        self.configure(bg=theme["window"])
        style = ttk.Style(self)
        style.theme_use("clam")
        self.option_add("*TCombobox*Listbox.background", theme["input"])
        self.option_add("*TCombobox*Listbox.foreground", theme["input_text"])
        self.option_add("*TCombobox*Listbox.selectBackground", theme["accent"])
        self.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        style.configure(".", background=theme["window"], foreground=theme["text"], font=("Segoe UI", 10))
        style.configure("TFrame", background=theme["window"])
        style.configure("Panel.TFrame", background=theme["panel"], borderwidth=0, relief="flat")
        style.configure("Toolbar.TFrame", background=theme["window"])
        style.configure("TLabel", background=theme["window"], foreground=theme["text"])
        style.configure("Muted.TLabel", background=theme["panel"], foreground=theme["muted"])
        style.configure("PanelTitle.TLabel", background=theme["panel"], foreground=theme["title"], font=("Segoe UI Semibold", 11))
        style.configure("TButton", background=theme["button"], foreground=theme["title"], borderwidth=0, padding=(14, 8))
        style.map("TButton", background=[("active", theme["button_hover"]), ("pressed", theme["button_pressed"])])
        style.configure("Accent.TButton", background=theme["accent"], foreground="#ffffff", padding=(16, 9))
        style.map("Accent.TButton", background=[("active", theme["accent_hover"]), ("pressed", theme["accent_pressed"])])
        style.configure("Tool.TButton", background=theme["tool"], foreground=theme["title"], padding=(10, 7))
        style.configure("TCheckbutton", background=theme["panel"], foreground=theme["text"], padding=(2, 5))
        style.map("TCheckbutton", background=[("active", theme["panel"])], foreground=[("disabled", theme["muted"])])
        style.configure("TRadiobutton", background=theme["panel"], foreground=theme["text"], padding=(2, 4))
        style.map("TRadiobutton", background=[("active", theme["panel"])], foreground=[("disabled", theme["muted"])])
        style.configure(
            "TCombobox",
            fieldbackground=theme["input"],
            background=theme["input"],
            foreground=theme["input_text"],
            selectbackground=theme["input"],
            selectforeground=theme["input_text"],
            bordercolor=theme["input_border"],
            lightcolor=theme["input_border"],
            darkcolor=theme["input_border"],
            arrowcolor=theme["input_text"],
            borderwidth=1,
            padding=(8, 5),
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", theme["input"]), ("!disabled", theme["input"])],
            foreground=[("readonly", theme["input_text"]), ("!disabled", theme["input_text"])],
            selectbackground=[("readonly", theme["input"]), ("!disabled", theme["input"])],
            selectforeground=[("readonly", theme["input_text"]), ("!disabled", theme["input_text"])],
        )
        style.configure(
            "TEntry",
            fieldbackground=theme["input"],
            background=theme["input"],
            foreground=theme["input_text"],
            insertcolor=theme["input_text"],
            bordercolor=theme["input_border"],
            lightcolor=theme["input_border"],
            darkcolor=theme["input_border"],
            borderwidth=1,
            padding=(8, 6),
        )
        style.map(
            "TEntry",
            fieldbackground=[("!disabled", theme["input"])],
            foreground=[("!disabled", theme["input_text"])],
        )
        style.configure("Horizontal.TProgressbar", background=theme["accent"], troughcolor=theme["tool"], borderwidth=0)

    def _build_menu(self) -> None:
        menu = tk.Menu(self, tearoff=False)
        settings = tk.Menu(menu, tearoff=False)
        settings.add_radiobutton(label="Dark Mode", variable=self.theme_name, value="dark", command=self.apply_theme)
        settings.add_radiobutton(label="Light Mode", variable=self.theme_name, value="light", command=self.apply_theme)
        settings.add_separator()
        settings.add_command(label="Nach Updates suchen", command=lambda: self.check_updates(silent=False))
        menu.add_cascade(label="Settings", menu=settings)
        self.config(menu=menu)

    def check_updates(self, silent: bool = False) -> None:
        thread = threading.Thread(target=self._check_updates_worker, args=(silent,), daemon=True)
        thread.start()

    def _check_updates_worker(self, silent: bool) -> None:
        try:
            update = check_for_update(GITHUB_OWNER, GITHUB_REPO, APP_VERSION)
        except Exception as exc:
            if not silent:
                error = str(exc)
                self.after(0, lambda: messagebox.showerror(APP_TITLE, f"Update-Pruefung fehlgeschlagen:\n{error}"))
            return

        if update is None:
            if not silent:
                self.after(0, lambda: messagebox.showinfo(APP_TITLE, "Du verwendest bereits die neueste Version."))
            return

        def ask_install() -> None:
            install = messagebox.askyesno(
                APP_TITLE,
                f"Version {update.version} ist verfuegbar.\n\nJetzt herunterladen und installieren?",
            )
            if install:
                self._download_and_install_update(update)

        self.after(0, ask_install)

    def _download_and_install_update(self, update) -> None:
        if not getattr(sys, "frozen", False):
            messagebox.showinfo(APP_TITLE, "Updates koennen nur in der gepackten EXE installiert werden.")
            return
        self.status.set(f"Update {update.version} wird heruntergeladen...")
        thread = threading.Thread(target=self._download_update_worker, args=(update,), daemon=True)
        thread.start()

    def _download_update_worker(self, update) -> None:
        try:
            downloaded = download_update(update)
            self.after(0, lambda: self.status.set("Update wird installiert..."))
            install_update(downloaded)
        except Exception as exc:
            error = str(exc)
            self.after(0, lambda: messagebox.showerror(APP_TITLE, f"Update konnte nicht installiert werden:\n{error}"))
            self.after(0, lambda: self.status.set("Update fehlgeschlagen."))

    def apply_theme(self) -> None:
        self._configure_style()
        theme = THEMES[self.theme_name.get()]
        for panel in self.panels:
            panel.set_colors(theme["window"], theme["panel"])
        if self.layer_canvas:
            self.layer_canvas.configure(bg=theme["panel"])
        if self.preview_canvas:
            self.preview_canvas.configure(bg=theme["preview"])
            self._draw_preview()

    def _build_layout(self) -> None:
        root = ttk.Frame(self, padding=16, style="TFrame")
        root.grid(row=0, column=0, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        self.layer_panel = RoundedPanel(root)
        self.panels.append(self.layer_panel)
        self.layer_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.layer_panel.configure(width=280)
        self.layer_panel.grid_propagate(False)
        self._build_layer_panel(self.layer_panel.content)

        preview_panel = RoundedPanel(root)
        self.panels.append(preview_panel)
        preview_panel.grid(row=0, column=1, sticky="nsew")
        preview_panel.content.columnconfigure(0, weight=1)
        preview_panel.content.rowconfigure(1, weight=1)
        self._build_preview_panel(preview_panel.content)

        print_panel = RoundedPanel(root)
        self.panels.append(print_panel)
        print_panel.grid(row=0, column=2, sticky="nsew", padx=(12, 0))
        print_panel.configure(width=280)
        print_panel.grid_propagate(False)
        self._build_print_panel(print_panel.content)

    def _build_layer_panel(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent, style="Panel.TFrame")
        header.pack(fill="x", padx=16, pady=(16, 10))
        ttk.Label(header, text="Layer", style="PanelTitle.TLabel").pack(side="left")
        ttk.Button(header, text="Alle auswählen", command=lambda: self.set_all_layers(True), style="Tool.TButton").pack(
            side="right", padx=(6, 0)
        )
        ttk.Button(header, text="Alle abwählen", command=lambda: self.set_all_layers(False), style="Tool.TButton").pack(
            side="right"
        )

        ttk.Button(parent, text="PDF öffnen", command=self.open_pdf, style="Accent.TButton").pack(fill="x", padx=16, pady=(0, 14))

        self.layer_canvas = tk.Canvas(parent, bg="#171b22", highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.layer_canvas.yview)
        self.layer_list = ttk.Frame(self.layer_canvas, style="Panel.TFrame")
        self.layer_list.bind("<Configure>", lambda _: self.layer_canvas.configure(scrollregion=self.layer_canvas.bbox("all")))
        self.layer_canvas.create_window((0, 0), window=self.layer_list, anchor="nw")
        self.layer_canvas.configure(yscrollcommand=scrollbar.set)
        self.layer_canvas.pack(side="left", fill="both", expand=True, padx=(16, 0), pady=(0, 16))
        scrollbar.pack(side="right", fill="y", padx=(0, 12), pady=(0, 16))

    def _build_preview_panel(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent, style="Panel.TFrame")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16, pady=(16, 10))
        header.columnconfigure(3, weight=1)
        ttk.Button(header, text="<", width=3, command=lambda: self.go_page(-1), style="Tool.TButton").grid(row=0, column=0)
        ttk.Label(header, textvariable=self.current_page_label, style="PanelTitle.TLabel").grid(row=0, column=1, padx=10)
        ttk.Button(header, text=">", width=3, command=lambda: self.go_page(1), style="Tool.TButton").grid(row=0, column=2)
        ttk.Label(header, textvariable=self.status, style="Muted.TLabel").grid(row=0, column=3, sticky="w", padx=14)
        ttk.Button(header, text="-", width=3, command=lambda: self.change_zoom(0.85), style="Tool.TButton").grid(row=0, column=4, padx=(8, 2))
        ttk.Button(header, text="100", width=4, command=self.reset_preview_zoom, style="Tool.TButton").grid(row=0, column=5, padx=2)
        ttk.Button(header, text="+", width=3, command=lambda: self.change_zoom(1.18), style="Tool.TButton").grid(row=0, column=6, padx=(2, 0))

        self.preview_canvas = tk.Canvas(parent, bg="#0d1117", highlightthickness=0, bd=0, xscrollincrement=24, yscrollincrement=24)
        y_scroll = ttk.Scrollbar(parent, orient="vertical", command=self.preview_canvas.yview)
        x_scroll = ttk.Scrollbar(parent, orient="horizontal", command=self.preview_canvas.xview)
        self.preview_canvas.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.preview_canvas.grid(row=1, column=0, sticky="nsew", padx=(16, 0), pady=(0, 0))
        y_scroll.grid(row=1, column=1, sticky="ns", padx=(0, 16), pady=(0, 0))
        x_scroll.grid(row=2, column=0, sticky="ew", padx=(16, 0), pady=(0, 16))
        self.preview_canvas.bind("<Configure>", lambda _: self.schedule_render_preview())
        self.preview_canvas.bind("<MouseWheel>", self._on_preview_mousewheel)
        self.preview_canvas.bind("<Shift-MouseWheel>", self._on_preview_shift_mousewheel)

    def _build_print_panel(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Druck", style="PanelTitle.TLabel").pack(anchor="w", padx=16, pady=(16, 10))
        ttk.Button(parent, text="Drucken", command=self.print_pdf, style="Accent.TButton").pack(fill="x", padx=16, pady=(0, 16))

        ttk.Label(parent, text="Drucker", style="Muted.TLabel").pack(anchor="w", padx=16)
        self.printer_box = ttk.Combobox(parent, textvariable=self.printer, state="readonly")
        self.printer_box.pack(fill="x", padx=16, pady=(4, 14))
        ttk.Button(parent, text="Drucker neu laden", command=self._load_printers, style="Tool.TButton").pack(fill="x", padx=16, pady=(0, 18))

        ttk.Label(parent, text="Umfang", style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Radiobutton(parent, text="Alle Seiten", value="all", variable=self.print_scope).pack(anchor="w", padx=16)
        ttk.Radiobutton(parent, text="Aktuelle Seite", value="current", variable=self.print_scope).pack(anchor="w", padx=16, pady=(0, 16))

        ttk.Label(parent, text="Seiten (optional)", style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Entry(parent, textvariable=self.print_pages).pack(fill="x", padx=16, pady=(4, 4))
        ttk.Label(parent, text="z.B. 2, 4-5 oder 4,5,6,7", style="Muted.TLabel").pack(anchor="w", padx=16, pady=(0, 16))

        ttk.Label(parent, text="Druckauflösung", style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Combobox(parent, textvariable=self.print_dpi, state="readonly", values=[150, 220, 300]).pack(fill="x", padx=16, pady=(4, 16))

        ttk.Label(parent, text="Größe", style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Combobox(parent, textvariable=self.print_scale, state="readonly", values=["100 %", "An Seite anpassen"]).pack(
            fill="x", padx=16, pady=(4, 16)
        )

        ttk.Label(parent, text="Kopien", style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Combobox(parent, textvariable=self.print_copies, state="readonly", values=[1, 2, 3, 4, 5]).pack(
            fill="x", padx=16, pady=(4, 16)
        )

        ttk.Label(
            parent,
            text="Sichtbare Layer werden gedruckt.",
            style="Muted.TLabel",
            wraplength=230,
            justify="left",
        ).pack(anchor="w", padx=16, pady=(6, 0))

        self.progress = ttk.Progressbar(parent, mode="determinate")
        self.progress.pack(fill="x", padx=16, pady=(24, 12))

    def _load_printers(self) -> None:
        try:
            printers = list_printers()
            default = get_default_printer()
        except Exception as exc:
            printers = []
            default = ""
            self.status.set(f"Drucker konnten nicht gelesen werden: {exc}")
        self.printer_box.configure(values=printers)
        if default:
            self.printer.set(default)
        elif printers:
            self.printer.set(printers[0])

    def open_pdf(self) -> None:
        filename = filedialog.askopenfilename(
            title="PDF auswählen",
            filetypes=[("PDF-Dateien", "*.pdf")],
        )
        if not filename:
            return
        try:
            if self.doc:
                self.doc.close()
            self.doc = fitz.open(filename)
            if self.doc.needs_pass:
                raise ValueError("Verschlüsselte PDFs werden nicht unterstützt.")
            self.pdf_path = Path(filename)
            self.page_index = 0
            self.zoom = 1.0
            self.refresh_layers()
            self.render_preview()
            self.status.set(self.pdf_path.name)
        except Exception as exc:
            self.doc = None
            messagebox.showerror(APP_TITLE, f"PDF konnte nicht geöffnet werden:\n{exc}")

    def refresh_layers(self) -> None:
        for child in self.layer_list.winfo_children():
            child.destroy()
        self.layer_vars.clear()
        self.layers = []
        if not self.doc:
            return

        try:
            self.layers = self.doc.layer_ui_configs()
        except Exception:
            self.layers = []

        if not self.layers:
            ttk.Label(
                self.layer_list,
                text="Dieses PDF enthält keine schaltbaren Layer.",
                style="Muted.TLabel",
                wraplength=240,
                justify="left",
            ).pack(anchor="w", padx=4, pady=8)
            return

        for layer in self.layers:
            number = int(layer["number"])
            text = layer.get("text") or f"Layer {number + 1}"
            depth = int(layer.get("depth") or 0)
            layer_type = layer.get("type", "checkbox")
            locked = bool(layer.get("locked"))
            var = tk.BooleanVar(value=bool(layer.get("on")))
            self.layer_vars[number] = var

            if layer_type == "label":
                label = ttk.Label(self.layer_list, text=text, style="Muted.TLabel")
                label.pack(anchor="w", fill="x", padx=(4 + depth * 16, 4), pady=(8, 2))
                continue

            cb = ttk.Checkbutton(
                self.layer_list,
                text=text,
                variable=var,
                command=lambda n=number: self.toggle_layer(n),
            )
            cb.pack(anchor="w", fill="x", padx=(4 + depth * 16, 4), pady=2)
            if locked:
                cb.state(["disabled"])

    def toggle_layer(self, number: int) -> None:
        if not self.doc:
            return
        action = fitz.PDF_OC_ON if self.layer_vars[number].get() else fitz.PDF_OC_OFF
        try:
            self.doc.set_layer_ui_config(number, action)
            self.render_preview()
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Layer konnte nicht umgeschaltet werden:\n{exc}")
            self.refresh_layers()

    def set_all_layers(self, visible: bool) -> None:
        if not self.doc:
            return
        for layer in self.layers:
            number = int(layer["number"])
            if layer.get("type") == "label" or layer.get("locked"):
                continue
            if number in self.layer_vars:
                self.layer_vars[number].set(visible)
                action = fitz.PDF_OC_ON if visible else fitz.PDF_OC_OFF
                self.doc.set_layer_ui_config(number, action)
        self.render_preview()

    def render_preview(self) -> None:
        if not self.preview_canvas:
            return
        if not self.doc:
            self.preview_canvas.delete("all")
            return
        try:
            page = self.doc.load_page(self.page_index)
            canvas_width = max(1, self.preview_canvas.winfo_width())
            canvas_height = max(1, self.preview_canvas.winfo_height())
            if canvas_width <= 1 or canvas_height <= 1:
                self.update_idletasks()
                canvas_width = max(1, self.preview_canvas.winfo_width())
                canvas_height = max(1, self.preview_canvas.winfo_height())

            fit_padding = 48
            fit_width = max(120, canvas_width - fit_padding)
            fit_height = max(120, canvas_height - fit_padding)
            base_scale = min(fit_width / page.rect.width, fit_height / page.rect.height)
            scale = max(0.1, base_scale * self.zoom)
            pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            self.preview_photo = ImageTk.PhotoImage(image)
            self.current_page_label.set(f"Seite {self.page_index + 1} / {self.doc.page_count}")
            self._draw_preview()
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Vorschau konnte nicht gerendert werden:\n{exc}")

    def schedule_render_preview(self) -> None:
        if self.preview_render_job:
            self.after_cancel(self.preview_render_job)
        self.preview_render_job = self.after(120, self._run_scheduled_preview_render)

    def _run_scheduled_preview_render(self) -> None:
        self.preview_render_job = None
        if self.doc:
            self.render_preview()
        else:
            self._draw_preview()

    def _draw_preview(self) -> None:
        if not self.preview_canvas:
            return
        theme = THEMES[self.theme_name.get()]
        self.preview_canvas.delete("all")
        if not self.preview_photo:
            self.preview_canvas.create_text(
                self.preview_canvas.winfo_width() // 2,
                self.preview_canvas.winfo_height() // 2,
                text="PDF öffnen",
                fill=theme["placeholder"],
                font=("Segoe UI Semibold", 18),
            )
            self.preview_canvas.configure(scrollregion=(0, 0, self.preview_canvas.winfo_width(), self.preview_canvas.winfo_height()))
            return
        margin = 24
        canvas_width = self.preview_canvas.winfo_width()
        canvas_height = self.preview_canvas.winfo_height()
        x = max(margin, (canvas_width - self.preview_photo.width()) // 2)
        y = max(margin, (canvas_height - self.preview_photo.height()) // 2)
        shadow_offset = 8
        self.preview_canvas.create_rectangle(
            x + shadow_offset,
            y + shadow_offset,
            x + self.preview_photo.width() + shadow_offset,
            y + self.preview_photo.height() + shadow_offset,
            fill=theme["page_shadow"],
            outline="",
        )
        self.preview_canvas.create_rectangle(
            x - 1,
            y - 1,
            x + self.preview_photo.width() + 1,
            y + self.preview_photo.height() + 1,
            fill="#f8fafc",
            outline=theme["canvas_border"],
        )
        self.preview_canvas.create_image(x, y, image=self.preview_photo, anchor="nw")
        bbox = self.preview_canvas.bbox("all")
        if bbox:
            self.preview_canvas.configure(scrollregion=(0, 0, max(canvas_width, bbox[2] + margin), max(canvas_height, bbox[3] + margin)))

    def change_zoom(self, factor: float) -> None:
        self.zoom = min(3.0, max(0.35, self.zoom * factor))
        self.render_preview()

    def reset_preview_zoom(self) -> None:
        self.zoom = 1.0
        self.render_preview()

    def _on_preview_mousewheel(self, event) -> str:
        if not self.preview_canvas:
            return "break"
        direction = -1 if event.delta > 0 else 1
        top, bottom = self.preview_canvas.yview()
        if direction > 0 and bottom >= 0.999 and self.doc and self.page_index < self.doc.page_count - 1:
            self.go_page(1)
        elif direction < 0 and top <= 0.001 and self.doc and self.page_index > 0:
            self.go_page(-1)
            self.preview_canvas.yview_moveto(1.0)
        else:
            self.preview_canvas.yview_scroll(direction * 3, "units")
        return "break"

    def _on_preview_shift_mousewheel(self, event) -> str:
        if self.preview_canvas:
            direction = -1 if event.delta > 0 else 1
            self.preview_canvas.xview_scroll(direction * 3, "units")
        return "break"

    def go_page(self, delta: int) -> None:
        if not self.doc:
            return
        self.page_index = min(max(0, self.page_index + delta), self.doc.page_count - 1)
        self.render_preview()

    def print_pdf(self) -> None:
        if not self.doc or not self.pdf_path:
            messagebox.showinfo(APP_TITLE, "Bitte zuerst eine PDF-Datei öffnen.")
            return
        printer = self.printer.get()
        if not printer:
            messagebox.showinfo(APP_TITLE, "Bitte einen Drucker auswählen.")
            return

        try:
            pages = self._selected_print_pages()
        except ValueError as exc:
            messagebox.showerror(APP_TITLE, str(exc))
            return
        layer_states = {number: var.get() for number, var in self.layer_vars.items()}
        pdf_path = self.pdf_path
        copies = int(self.print_copies.get())
        scale_mode = "fit" if self.print_scale.get() == "An Seite anpassen" else "actual"
        self.progress.configure(maximum=len(pages), value=0)
        self.status.set("Druck wird vorbereitet...")

        thread = threading.Thread(
            target=self._print_worker,
            args=(pdf_path, printer, pages, layer_states, int(self.print_dpi.get()), copies, scale_mode),
            daemon=True,
        )
        thread.start()

    def _selected_print_pages(self) -> list[int]:
        if not self.doc:
            return []
        page_text = self.print_pages.get().strip()
        if not page_text:
            return [self.page_index] if self.print_scope.get() == "current" else list(range(self.doc.page_count))

        selected: list[int] = []
        seen: set[int] = set()
        for raw_part in page_text.split(","):
            part = raw_part.strip()
            if not part:
                continue
            if "-" in part:
                start_text, end_text = [value.strip() for value in part.split("-", 1)]
                if not start_text.isdigit() or not end_text.isdigit():
                    raise ValueError("Bitte Seiten als Zahlen oder Bereiche eingeben, z.B. 2, 4-5 oder 4,5,6,7.")
                start = int(start_text)
                end = int(end_text)
                if start > end:
                    raise ValueError(f"Der Seitenbereich {part} ist ungültig.")
                page_numbers = range(start, end + 1)
            else:
                if not part.isdigit():
                    raise ValueError("Bitte Seiten als Zahlen oder Bereiche eingeben, z.B. 2, 4-5 oder 4,5,6,7.")
                page_numbers = [int(part)]

            for page_number in page_numbers:
                if page_number < 1 or page_number > self.doc.page_count:
                    raise ValueError(f"Seite {page_number} existiert nicht. Dieses PDF hat {self.doc.page_count} Seiten.")
                page_index = page_number - 1
                if page_index not in seen:
                    selected.append(page_index)
                    seen.add(page_index)

        if not selected:
            raise ValueError("Bitte mindestens eine Seite angeben oder das Feld leer lassen.")
        return selected

    def _print_worker(
        self,
        pdf_path: Path,
        printer: str,
        pages: list[int],
        layer_states: dict[int, bool],
        dpi: int,
        copies: int,
        scale_mode: str,
    ) -> None:
        try:
            with fitz.open(pdf_path) as print_doc:
                self._apply_layer_states(print_doc, layer_states)
                with GdiPrintJob(printer, pdf_path.name) as job:
                    total = len(pages) * copies
                    self.after(0, lambda: self.progress.configure(maximum=total))
                    printed = 0
                    for copy_index in range(copies):
                        for page_number in pages:
                            image, page_size = self._render_print_page(print_doc, page_number, dpi)
                            job.print_image(image, page_size_points=page_size, scale_mode=scale_mode)
                            printed += 1
                            self.after(0, lambda value=printed: self.progress.configure(value=value))
                            self.after(0, lambda value=printed: self.status.set(f"Drucke Seite {value} / {total}..."))
            self.after(0, lambda: self.status.set("Druckauftrag wurde gesendet."))
        except Exception as exc:
            error = str(exc)
            self.after(0, lambda: messagebox.showerror(APP_TITLE, f"Druck fehlgeschlagen:\n{error}"))
            self.after(0, lambda: self.status.set("Druck fehlgeschlagen."))

    def _apply_layer_states(self, doc: fitz.Document, layer_states: dict[int, bool]) -> None:
        for layer in doc.layer_ui_configs():
            number = int(layer["number"])
            if number not in layer_states or layer.get("type") == "label" or layer.get("locked"):
                continue
            action = fitz.PDF_OC_ON if layer_states[number] else fitz.PDF_OC_OFF
            doc.set_layer_ui_config(number, action)

    def _render_print_page(self, doc: fitz.Document, page_number: int, dpi: int) -> tuple[Image.Image, tuple[float, float]]:
        page = doc.load_page(page_number)
        scale = dpi / 72
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        return image, (page.rect.width, page.rect.height)


class RoundedPanel(tk.Canvas):
    def __init__(self, parent, radius: int = 18, bg: str = "#101318", fill: str = "#171b22", **kwargs) -> None:
        super().__init__(parent, bg=bg, highlightthickness=0, bd=0, **kwargs)
        self.radius = radius
        self.fill = fill
        self.content = ttk.Frame(self, style="Panel.TFrame")
        self.window = self.create_window(0, 0, window=self.content, anchor="nw")
        self.bind("<Configure>", self._resize)

    def set_colors(self, bg: str, fill: str) -> None:
        self.configure(bg=bg)
        self.fill = fill
        self.content.configure(style="Panel.TFrame")
        self._redraw()

    def _resize(self, event) -> None:
        self._redraw(event.width, event.height)
        self.coords(self.window, 0, 0)
        self.itemconfigure(self.window, width=event.width, height=event.height)

    def _redraw(self, width: int | None = None, height: int | None = None) -> None:
        width = width or self.winfo_width()
        height = height or self.winfo_height()
        self.delete("panel")
        self._round_rect(0, 0, width, height, self.radius, fill=self.fill, outline="", tags="panel")
        self.tag_lower("panel")

    def _round_rect(self, x1, y1, x2, y2, radius, **kwargs) -> None:
        points = [
            x1 + radius,
            y1,
            x2 - radius,
            y1,
            x2,
            y1,
            x2,
            y1 + radius,
            x2,
            y2 - radius,
            x2,
            y2,
            x2 - radius,
            y2,
            x1 + radius,
            y2,
            x1,
            y2,
            x1,
            y2 - radius,
            x1,
            y1 + radius,
            x1,
            y1,
        ]
        self.create_polygon(points, smooth=True, **kwargs)


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("PDFLayerPrint läuft nur unter Windows.")
    app = PDFLayerPrintApp()
    app.mainloop()
