from __future__ import annotations

import ctypes
import os
import locale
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
APP_VERSION = "1.1.0"
GITHUB_OWNER = "OpaHasi"
GITHUB_REPO = "PDFLayerPrint"
PREVIEW_DPI = 130

THEMES = {
    "dark": {
        "window": "#101418",
        "panel": "#171d22",
        "preview": "#eef3f6",
        "text": "#e7edf4",
        "title": "#f4f7fb",
        "muted": "#b8c3d1",
        "button": "#263239",
        "button_hover": "#314148",
        "button_pressed": "#1d282e",
        "tool": "#20292f",
        "input": "#f4f7fb",
        "input_text": "#111827",
        "input_border": "#6b7a90",
        "accent": "#0f766e",
        "accent_hover": "#11998e",
        "accent_pressed": "#0b5f59",
        "canvas_border": "#cbd8df",
        "page_shadow": "#c4d0d6",
        "placeholder": "#8795a8",
    },
    "light": {
        "window": "#f4f7f8",
        "panel": "#ffffff",
        "preview": "#e8eef2",
        "text": "#172033",
        "title": "#101827",
        "muted": "#4b5b70",
        "button": "#e4ecef",
        "button_hover": "#d6e4e8",
        "button_pressed": "#c6d6dc",
        "tool": "#edf3f5",
        "input": "#ffffff",
        "input_text": "#101827",
        "input_border": "#a8b4c5",
        "accent": "#0f766e",
        "accent_hover": "#11998e",
        "accent_pressed": "#0b5f59",
        "canvas_border": "#c2cfd6",
        "page_shadow": "#c7d2d8",
        "placeholder": "#607086",
    },
}

LANGUAGE_NAMES = {
    "de": "Deutsch",
    "en": "English",
    "es": "Español",
    "fr": "Français",
}

TRANSLATIONS = {
    "de": {
        "status_ready": "PDF öffnen, Layer auswählen, drucken.",
        "file_none": "Keine PDF geöffnet",
        "update_chip_current": "Aktuell",
        "appearance": "Darstellung",
        "close": "Schließen",
        "page_empty": "Seite - / -",
        "settings": "Settings",
        "dark_mode": "Dark Mode",
        "light_mode": "Light Mode",
        "language": "Sprache",
        "check_updates": "Nach Updates suchen",
        "layers": "Layer",
        "select_all_layers": "Alle auswählen",
        "deselect_all_layers": "Alle abwählen",
        "open_pdf": "PDF öffnen",
        "no_layers": "Dieses PDF enthält keine schaltbaren Layer.",
        "print": "Druck",
        "print_action": "Drucken",
        "printer": "Drucker",
        "reload_printers": "Drucker neu laden",
        "scope": "Umfang",
        "all_pages": "Alle Seiten",
        "current_page": "Aktuelle Seite",
        "pages_optional": "Seiten (optional)",
        "pages_example": "z.B. 2, 4-5 oder 4,5,6,7",
        "print_resolution": "Druckauflösung",
        "size": "Größe",
        "scale_actual": "100 %",
        "fit_to_page": "An Seite anpassen",
        "copies": "Kopien",
        "visible_layers_printed": "Sichtbare Layer werden gedruckt.",
        "pdf_placeholder": "PDF öffnen",
        "page_of": "Seite {current} / {total}",
        "pdf_filetypes": "PDF-Dateien",
        "select_pdf": "PDF auswählen",
        "encrypted_pdf": "Verschlüsselte PDFs werden nicht unterstützt.",
        "open_failed": "PDF konnte nicht geöffnet werden:\n{error}",
        "layer_toggle_failed": "Layer konnte nicht umgeschaltet werden:\n{error}",
        "preview_failed": "Vorschau konnte nicht gerendert werden:\n{error}",
        "need_pdf": "Bitte zuerst eine PDF-Datei öffnen.",
        "need_printer": "Bitte einen Drucker auswählen.",
        "printer_read_failed": "Drucker konnten nicht gelesen werden: {error}",
        "print_preparing": "Druck wird vorbereitet...",
        "printing_page": "Drucke Seite {value} / {total}...",
        "print_sent": "Druckauftrag wurde gesendet.",
        "print_failed": "Druck fehlgeschlagen:\n{error}",
        "print_failed_status": "Druck fehlgeschlagen.",
        "pages_invalid": "Bitte Seiten als Zahlen oder Bereiche eingeben, z.B. 2, 4-5 oder 4,5,6,7.",
        "pages_range_invalid": "Der Seitenbereich {range} ist ungültig.",
        "page_missing": "Seite {page} existiert nicht. Dieses PDF hat {total} Seiten.",
        "pages_empty": "Bitte mindestens eine Seite angeben oder das Feld leer lassen.",
        "update_failed": "Update-Prüfung fehlgeschlagen:\n{error}",
        "update_current": "Du verwendest bereits die neueste Version.",
        "update_available_title": "Update verfügbar",
        "update_available": "Version {version} ist verfügbar.\n\nJetzt herunterladen und installieren?",
        "ok": "OK",
        "later": "Später",
        "update_exe_only": "Updates können nur in der gepackten EXE installiert werden.",
        "update_downloading": "Update {version} wird heruntergeladen...",
        "update_installing": "Update wird installiert...",
        "update_install_failed": "Update konnte nicht installiert werden:\n{error}",
        "update_failed_status": "Update fehlgeschlagen.",
    },
    "en": {
        "status_ready": "Open a PDF, select layers, print.",
        "file_none": "No PDF open",
        "update_chip_current": "Up to date",
        "appearance": "Appearance",
        "close": "Close",
        "page_empty": "Page - / -",
        "settings": "Settings",
        "dark_mode": "Dark Mode",
        "light_mode": "Light Mode",
        "language": "Language",
        "check_updates": "Check for updates",
        "layers": "Layers",
        "select_all_layers": "Select all",
        "deselect_all_layers": "Deselect all",
        "open_pdf": "Open PDF",
        "no_layers": "This PDF does not contain switchable layers.",
        "print": "Print",
        "print_action": "Print",
        "printer": "Printer",
        "reload_printers": "Reload printers",
        "scope": "Scope",
        "all_pages": "All pages",
        "current_page": "Current page",
        "pages_optional": "Pages (optional)",
        "pages_example": "e.g. 2, 4-5 or 4,5,6,7",
        "print_resolution": "Print resolution",
        "size": "Size",
        "scale_actual": "100 %",
        "fit_to_page": "Fit to page",
        "copies": "Copies",
        "visible_layers_printed": "Visible layers will be printed.",
        "pdf_placeholder": "Open PDF",
        "page_of": "Page {current} / {total}",
        "pdf_filetypes": "PDF files",
        "select_pdf": "Select PDF",
        "encrypted_pdf": "Encrypted PDFs are not supported.",
        "open_failed": "PDF could not be opened:\n{error}",
        "layer_toggle_failed": "Layer could not be toggled:\n{error}",
        "preview_failed": "Preview could not be rendered:\n{error}",
        "need_pdf": "Please open a PDF file first.",
        "need_printer": "Please select a printer.",
        "printer_read_failed": "Printers could not be read: {error}",
        "print_preparing": "Preparing print job...",
        "printing_page": "Printing page {value} / {total}...",
        "print_sent": "Print job was sent.",
        "print_failed": "Printing failed:\n{error}",
        "print_failed_status": "Printing failed.",
        "pages_invalid": "Enter pages as numbers or ranges, e.g. 2, 4-5 or 4,5,6,7.",
        "pages_range_invalid": "The page range {range} is invalid.",
        "page_missing": "Page {page} does not exist. This PDF has {total} pages.",
        "pages_empty": "Enter at least one page or leave the field empty.",
        "update_failed": "Update check failed:\n{error}",
        "update_current": "You are already using the latest version.",
        "update_available_title": "Update available",
        "update_available": "Version {version} is available.\n\nDownload and install now?",
        "ok": "OK",
        "later": "Later",
        "update_exe_only": "Updates can only be installed in the packaged EXE.",
        "update_downloading": "Downloading update {version}...",
        "update_installing": "Installing update...",
        "update_install_failed": "Update could not be installed:\n{error}",
        "update_failed_status": "Update failed.",
    },
    "es": {
        "status_ready": "Abre un PDF, selecciona capas e imprime.",
        "file_none": "Ningún PDF abierto",
        "update_chip_current": "Actual",
        "appearance": "Apariencia",
        "close": "Cerrar",
        "page_empty": "Página - / -",
        "settings": "Configuración",
        "dark_mode": "Modo oscuro",
        "light_mode": "Modo claro",
        "language": "Idioma",
        "check_updates": "Buscar actualizaciones",
        "layers": "Capas",
        "select_all_layers": "Seleccionar todas",
        "deselect_all_layers": "Deseleccionar todas",
        "open_pdf": "Abrir PDF",
        "no_layers": "Este PDF no contiene capas conmutables.",
        "print": "Impresión",
        "print_action": "Imprimir",
        "printer": "Impresora",
        "reload_printers": "Recargar impresoras",
        "scope": "Alcance",
        "all_pages": "Todas las páginas",
        "current_page": "Página actual",
        "pages_optional": "Páginas (opcional)",
        "pages_example": "p. ej. 2, 4-5 o 4,5,6,7",
        "print_resolution": "Resolución de impresión",
        "size": "Tamaño",
        "scale_actual": "100 %",
        "fit_to_page": "Ajustar a página",
        "copies": "Copias",
        "visible_layers_printed": "Se imprimirán las capas visibles.",
        "pdf_placeholder": "Abrir PDF",
        "page_of": "Página {current} / {total}",
        "pdf_filetypes": "Archivos PDF",
        "select_pdf": "Seleccionar PDF",
        "encrypted_pdf": "No se admiten PDF cifrados.",
        "open_failed": "No se pudo abrir el PDF:\n{error}",
        "layer_toggle_failed": "No se pudo cambiar la capa:\n{error}",
        "preview_failed": "No se pudo renderizar la vista previa:\n{error}",
        "need_pdf": "Primero abre un archivo PDF.",
        "need_printer": "Selecciona una impresora.",
        "printer_read_failed": "No se pudieron leer las impresoras: {error}",
        "print_preparing": "Preparando impresión...",
        "printing_page": "Imprimiendo página {value} / {total}...",
        "print_sent": "El trabajo de impresión fue enviado.",
        "print_failed": "Error al imprimir:\n{error}",
        "print_failed_status": "Error al imprimir.",
        "pages_invalid": "Introduce páginas como números o rangos, p. ej. 2, 4-5 o 4,5,6,7.",
        "pages_range_invalid": "El rango de páginas {range} no es válido.",
        "page_missing": "La página {page} no existe. Este PDF tiene {total} páginas.",
        "pages_empty": "Introduce al menos una página o deja el campo vacío.",
        "update_failed": "Error al buscar actualizaciones:\n{error}",
        "update_current": "Ya estás usando la última versión.",
        "update_available_title": "Actualización disponible",
        "update_available": "La versión {version} está disponible.\n\n¿Descargar e instalar ahora?",
        "ok": "OK",
        "later": "Más tarde",
        "update_exe_only": "Las actualizaciones solo se pueden instalar en la EXE empaquetada.",
        "update_downloading": "Descargando actualización {version}...",
        "update_installing": "Instalando actualización...",
        "update_install_failed": "No se pudo instalar la actualización:\n{error}",
        "update_failed_status": "Error de actualización.",
    },
    "fr": {
        "status_ready": "Ouvrir un PDF, choisir les calques, imprimer.",
        "file_none": "Aucun PDF ouvert",
        "update_chip_current": "À jour",
        "appearance": "Apparence",
        "close": "Fermer",
        "page_empty": "Page - / -",
        "settings": "Paramètres",
        "dark_mode": "Mode sombre",
        "light_mode": "Mode clair",
        "language": "Langue",
        "check_updates": "Rechercher des mises à jour",
        "layers": "Calques",
        "select_all_layers": "Tout sélectionner",
        "deselect_all_layers": "Tout désélectionner",
        "open_pdf": "Ouvrir PDF",
        "no_layers": "Ce PDF ne contient pas de calques commutables.",
        "print": "Impression",
        "print_action": "Imprimer",
        "printer": "Imprimante",
        "reload_printers": "Recharger les imprimantes",
        "scope": "Étendue",
        "all_pages": "Toutes les pages",
        "current_page": "Page actuelle",
        "pages_optional": "Pages (facultatif)",
        "pages_example": "p. ex. 2, 4-5 ou 4,5,6,7",
        "print_resolution": "Résolution d'impression",
        "size": "Taille",
        "scale_actual": "100 %",
        "fit_to_page": "Adapter à la page",
        "copies": "Copies",
        "visible_layers_printed": "Les calques visibles seront imprimés.",
        "pdf_placeholder": "Ouvrir PDF",
        "page_of": "Page {current} / {total}",
        "pdf_filetypes": "Fichiers PDF",
        "select_pdf": "Choisir PDF",
        "encrypted_pdf": "Les PDF chiffrés ne sont pas pris en charge.",
        "open_failed": "Impossible d'ouvrir le PDF :\n{error}",
        "layer_toggle_failed": "Impossible de changer le calque :\n{error}",
        "preview_failed": "Impossible de rendre l'aperçu :\n{error}",
        "need_pdf": "Veuillez d'abord ouvrir un fichier PDF.",
        "need_printer": "Veuillez sélectionner une imprimante.",
        "printer_read_failed": "Impossible de lire les imprimantes : {error}",
        "print_preparing": "Préparation de l'impression...",
        "printing_page": "Impression page {value} / {total}...",
        "print_sent": "Le travail d'impression a été envoyé.",
        "print_failed": "Échec de l'impression :\n{error}",
        "print_failed_status": "Échec de l'impression.",
        "pages_invalid": "Saisissez des pages sous forme de nombres ou de plages, p. ex. 2, 4-5 ou 4,5,6,7.",
        "pages_range_invalid": "La plage de pages {range} n'est pas valide.",
        "page_missing": "La page {page} n'existe pas. Ce PDF contient {total} pages.",
        "pages_empty": "Saisissez au moins une page ou laissez le champ vide.",
        "update_failed": "Échec de la recherche de mise à jour :\n{error}",
        "update_current": "Vous utilisez déjà la dernière version.",
        "update_available_title": "Mise à jour disponible",
        "update_available": "La version {version} est disponible.\n\nTélécharger et installer maintenant ?",
        "ok": "OK",
        "later": "Plus tard",
        "update_exe_only": "Les mises à jour ne peuvent être installées que dans l'EXE empaqueté.",
        "update_downloading": "Téléchargement de la mise à jour {version}...",
        "update_installing": "Installation de la mise à jour...",
        "update_install_failed": "Impossible d'installer la mise à jour :\n{error}",
        "update_failed_status": "Échec de la mise à jour.",
    },
}


def detect_system_language() -> str:
    try:
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        windows_locale = locale.windows_locale.get(lang_id, "")
        language = windows_locale.split("_")[0].lower()
        if language in TRANSLATIONS:
            return language
    except Exception:
        pass

    try:
        language = (locale.getlocale()[0] or "").split("_")[0].lower()
    except Exception:
        language = ""
    named_languages = {
        "german": "de",
        "deutsch": "de",
        "english": "en",
        "spanish": "es",
        "español": "es",
        "french": "fr",
        "français": "fr",
    }
    language = named_languages.get(language, language)
    return language if language in TRANSLATIONS else "de"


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
        self.language = tk.StringVar(value=detect_system_language())
        self.print_dpi = tk.IntVar(value=220)
        self.print_copies = tk.IntVar(value=1)
        self.print_scale = tk.StringVar(value=self.tr("scale_actual"))
        self.print_pages = tk.StringVar(value="")
        self.theme_name = tk.StringVar(value="dark")
        self.status = tk.StringVar(value=self.tr("status_ready"))
        self.current_page_label = tk.StringVar(value=self.tr("page_empty"))
        self.file_title = tk.StringVar(value=self.tr("file_none"))
        self.update_status = tk.StringVar(value=self.tr("update_chip_current"))
        self.printer = tk.StringVar(value="")
        self.print_scope = tk.StringVar(value="all")
        self.settings_panel: tk.Toplevel | None = None
        self.main_frame: ttk.Frame | None = None
        self.panels: list[RoundedPanel] = []
        self.layer_canvas: tk.Canvas | None = None
        self.preview_canvas: tk.Canvas | None = None

        self._configure_style()
        self._build_layout()
        self._load_printers()
        self.apply_theme()
        self.after(1600, lambda: self.check_updates(silent=True))

    def tr(self, key: str, **kwargs) -> str:
        text = TRANSLATIONS.get(self.language.get(), TRANSLATIONS["de"]).get(key, TRANSLATIONS["de"].get(key, key))
        return text.format(**kwargs) if kwargs else text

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
        style.configure("AppBar.TFrame", background=theme["panel"])
        style.configure("TLabel", background=theme["window"], foreground=theme["text"])
        style.configure("Muted.TLabel", background=theme["panel"], foreground=theme["muted"])
        style.configure("PanelTitle.TLabel", background=theme["panel"], foreground=theme["title"], font=("Segoe UI Semibold", 11))
        style.configure("AppTitle.TLabel", background=theme["panel"], foreground=theme["title"], font=("Segoe UI Semibold", 13))
        style.configure("Chip.TLabel", background=theme["tool"], foreground=theme["accent"], font=("Segoe UI Semibold", 9), padding=(10, 4))
        style.configure("TinyMuted.TLabel", background=theme["panel"], foreground=theme["muted"], font=("Segoe UI", 9))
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
        settings.add_radiobutton(label=self.tr("dark_mode"), variable=self.theme_name, value="dark", command=self.apply_theme)
        settings.add_radiobutton(label=self.tr("light_mode"), variable=self.theme_name, value="light", command=self.apply_theme)
        language_menu = tk.Menu(settings, tearoff=False)
        for code, name in LANGUAGE_NAMES.items():
            language_menu.add_radiobutton(label=name, variable=self.language, value=code, command=self.change_language)
        settings.add_separator()
        settings.add_cascade(label=self.tr("language"), menu=language_menu)
        settings.add_command(label=self.tr("check_updates"), command=lambda: self.check_updates(silent=False))
        menu.add_cascade(label=self.tr("settings"), menu=settings)
        self.config(menu=menu)

    def change_language(self) -> None:
        if self.settings_panel and self.settings_panel.winfo_exists():
            self.settings_panel.destroy()
            self.settings_panel = None
        self._rebuild_interface()

    def _rebuild_interface(self) -> None:
        if self.preview_render_job:
            self.after_cancel(self.preview_render_job)
            self.preview_render_job = None
        is_fit = self.print_scale.get() in [translations["fit_to_page"] for translations in TRANSLATIONS.values()]
        is_current_update = self.update_status.get() in [translations["update_chip_current"] for translations in TRANSLATIONS.values()]
        self.print_scale.set(self.tr("fit_to_page") if is_fit else self.tr("scale_actual"))
        if is_current_update:
            self.update_status.set(self.tr("update_chip_current"))
        if self.main_frame:
            self.main_frame.destroy()
        self.panels = []
        self.layer_canvas = None
        self.preview_canvas = None
        self.preview_photo = None
        self._build_layout()
        self._load_printers()
        self.apply_theme()
        if self.doc:
            self.refresh_layers()
            self.render_preview()
            if self.pdf_path:
                self.file_title.set(self.pdf_path.name)
                self.status.set(self.pdf_path.name)
        else:
            self.file_title.set(self.tr("file_none"))
            self.status.set(self.tr("status_ready"))
            self.current_page_label.set(self.tr("page_empty"))

    def check_updates(self, silent: bool = False) -> None:
        thread = threading.Thread(target=self._check_updates_worker, args=(silent,), daemon=True)
        thread.start()

    def _check_updates_worker(self, silent: bool) -> None:
        try:
            update = check_for_update(GITHUB_OWNER, GITHUB_REPO, APP_VERSION)
        except Exception as exc:
            if not silent:
                error = str(exc)
                self.after(0, lambda: messagebox.showerror(APP_TITLE, self.tr("update_failed", error=error)))
            return

        if update is None:
            self.after(0, lambda: self.update_status.set(self.tr("update_chip_current")))
            if not silent:
                self.after(0, lambda: messagebox.showinfo(APP_TITLE, self.tr("update_current")))
            return

        def ask_install() -> None:
            self.update_status.set(f"{update.version}")
            install = self._ask_update_install(update.version)
            if install:
                self._download_and_install_update(update)

        self.after(0, ask_install)

    def _ask_update_install(self, version: str) -> bool:
        dialog = tk.Toplevel(self)
        dialog.title(self.tr("update_available_title"))
        dialog.transient(self)
        dialog.resizable(False, False)
        dialog.configure(bg=THEMES[self.theme_name.get()]["panel"])
        result = tk.BooleanVar(value=False)

        frame = ttk.Frame(dialog, padding=18, style="Panel.TFrame")
        frame.grid(row=0, column=0, sticky="nsew")
        ttk.Label(
            frame,
            text=self.tr("update_available", version=version),
            style="PanelTitle.TLabel",
            justify="left",
            wraplength=360,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 18))

        def close(value: bool) -> None:
            result.set(value)
            dialog.destroy()

        ttk.Button(frame, text=self.tr("later"), command=lambda: close(False), style="Tool.TButton").grid(row=1, column=0, sticky="e", padx=(0, 8))
        ttk.Button(frame, text=self.tr("ok"), command=lambda: close(True), style="Accent.TButton").grid(row=1, column=1, sticky="e")
        dialog.protocol("WM_DELETE_WINDOW", lambda: close(False))
        dialog.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - dialog.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
        dialog.grab_set()
        self.wait_window(dialog)
        return result.get()

    def _download_and_install_update(self, update) -> None:
        if not getattr(sys, "frozen", False):
            messagebox.showinfo(APP_TITLE, self.tr("update_exe_only"))
            return
        self.status.set(self.tr("update_downloading", version=update.version))
        thread = threading.Thread(target=self._download_update_worker, args=(update,), daemon=True)
        thread.start()

    def _download_update_worker(self, update) -> None:
        try:
            downloaded = download_update(update)
            self.after(0, lambda: self.status.set(self.tr("update_installing")))
            install_update(downloaded)
        except Exception as exc:
            error = str(exc)
            self.after(0, lambda: messagebox.showerror(APP_TITLE, self.tr("update_install_failed", error=error)))
            self.after(0, lambda: self.status.set(self.tr("update_failed_status")))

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
        self.main_frame = root
        root.grid(row=0, column=0, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(1, weight=1)

        app_bar = RoundedPanel(root, radius=16)
        self.panels.append(app_bar)
        app_bar.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 12))
        app_bar.configure(height=68)
        app_bar.grid_propagate(False)
        self._build_app_bar(app_bar.content)

        self.layer_panel = RoundedPanel(root)
        self.panels.append(self.layer_panel)
        self.layer_panel.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        self.layer_panel.configure(width=308)
        self.layer_panel.grid_propagate(False)
        self._build_layer_panel(self.layer_panel.content)

        preview_panel = RoundedPanel(root)
        self.panels.append(preview_panel)
        preview_panel.grid(row=1, column=1, sticky="nsew")
        preview_panel.content.columnconfigure(0, weight=1)
        preview_panel.content.rowconfigure(1, weight=1)
        self._build_preview_panel(preview_panel.content)

        print_panel = RoundedPanel(root)
        self.panels.append(print_panel)
        print_panel.grid(row=1, column=2, sticky="nsew", padx=(12, 0))
        print_panel.configure(width=304)
        print_panel.grid_propagate(False)
        self._build_print_panel(print_panel.content)

    def _build_app_bar(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(1, weight=1)
        left = ttk.Frame(parent, style="Panel.TFrame")
        left.grid(row=0, column=0, sticky="w", padx=18, pady=12)
        ttk.Label(left, text=APP_TITLE, style="AppTitle.TLabel").pack(anchor="w")
        ttk.Label(left, textvariable=self.file_title, style="TinyMuted.TLabel").pack(anchor="w", pady=(2, 0))

        ttk.Label(parent, textvariable=self.update_status, style="Chip.TLabel").grid(row=0, column=2, padx=(8, 6))
        language_box = ttk.Combobox(
            parent,
            textvariable=self.language,
            state="readonly",
            width=5,
            values=list(LANGUAGE_NAMES.keys()),
        )
        language_box.grid(row=0, column=3, padx=6, pady=15)
        language_box.bind("<<ComboboxSelected>>", lambda _: self.change_language())

        ttk.Button(parent, text=self.tr("dark_mode") if self.theme_name.get() == "light" else self.tr("light_mode"), command=self.toggle_theme, style="Tool.TButton").grid(
            row=0, column=4, padx=6, pady=14
        )
        ttk.Button(parent, text=self.tr("settings"), command=self.show_settings_panel, style="Tool.TButton").grid(row=0, column=5, padx=(6, 18), pady=14)

    def toggle_theme(self) -> None:
        self.theme_name.set("light" if self.theme_name.get() == "dark" else "dark")
        self._rebuild_interface()

    def show_settings_panel(self) -> None:
        if self.settings_panel and self.settings_panel.winfo_exists():
            self.settings_panel.lift()
            return
        theme = THEMES[self.theme_name.get()]
        panel = tk.Toplevel(self)
        self.settings_panel = panel
        panel.title(self.tr("settings"))
        panel.transient(self)
        panel.resizable(False, False)
        panel.configure(bg=theme["window"])
        panel.protocol("WM_DELETE_WINDOW", self.close_settings_panel)

        shell = RoundedPanel(panel, radius=18, bg=theme["window"], fill=theme["panel"], width=320, height=420)
        shell.pack(fill="both", expand=True, padx=10, pady=10)
        shell.content.columnconfigure(0, weight=1)

        ttk.Label(shell.content, text=self.tr("settings"), style="AppTitle.TLabel").grid(row=0, column=0, sticky="w", padx=20, pady=(22, 4))
        ttk.Label(shell.content, text=self.tr("appearance"), style="Muted.TLabel").grid(row=1, column=0, sticky="w", padx=20, pady=(18, 6))
        ttk.Radiobutton(shell.content, text=self.tr("dark_mode"), value="dark", variable=self.theme_name, command=self._settings_changed).grid(
            row=2, column=0, sticky="w", padx=20, pady=2
        )
        ttk.Radiobutton(shell.content, text=self.tr("light_mode"), value="light", variable=self.theme_name, command=self._settings_changed).grid(
            row=3, column=0, sticky="w", padx=20, pady=2
        )

        ttk.Label(shell.content, text=self.tr("language"), style="Muted.TLabel").grid(row=4, column=0, sticky="w", padx=20, pady=(22, 6))
        for offset, (code, name) in enumerate(LANGUAGE_NAMES.items(), start=5):
            ttk.Radiobutton(shell.content, text=name, value=code, variable=self.language, command=self._settings_changed).grid(
                row=offset, column=0, sticky="w", padx=20, pady=2
            )

        ttk.Button(shell.content, text=self.tr("check_updates"), command=lambda: self.check_updates(silent=False), style="Tool.TButton").grid(
            row=9, column=0, sticky="ew", padx=20, pady=(26, 8)
        )
        ttk.Button(shell.content, text=self.tr("close"), command=self.close_settings_panel, style="Accent.TButton").grid(
            row=10, column=0, sticky="ew", padx=20, pady=(4, 20)
        )

        panel.update_idletasks()
        width = 350
        height = 460
        x = self.winfo_rootx() + self.winfo_width() - width - 28
        y = self.winfo_rooty() + 86
        panel.geometry(f"{width}x{height}+{max(0, x)}+{max(0, y)}")
        panel.grab_set()

    def close_settings_panel(self) -> None:
        if self.settings_panel and self.settings_panel.winfo_exists():
            self.settings_panel.destroy()
        self.settings_panel = None

    def _settings_changed(self) -> None:
        self.close_settings_panel()
        self._rebuild_interface()
        self.show_settings_panel()

    def _build_layer_panel(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent, style="Panel.TFrame")
        header.pack(fill="x", padx=16, pady=(16, 10))
        ttk.Label(header, text=self.tr("layers"), style="PanelTitle.TLabel").pack(side="left")
        ttk.Button(header, text=self.tr("select_all_layers"), command=lambda: self.set_all_layers(True), style="Tool.TButton").pack(
            side="right", padx=(6, 0)
        )
        ttk.Button(header, text=self.tr("deselect_all_layers"), command=lambda: self.set_all_layers(False), style="Tool.TButton").pack(
            side="right"
        )

        ttk.Button(parent, text=self.tr("open_pdf"), command=self.open_pdf, style="Accent.TButton").pack(fill="x", padx=16, pady=(0, 14))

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
        ttk.Label(parent, text=self.tr("print"), style="PanelTitle.TLabel").pack(anchor="w", padx=16, pady=(16, 10))
        ttk.Button(parent, text=self.tr("print_action"), command=self.print_pdf, style="Accent.TButton").pack(fill="x", padx=16, pady=(0, 16))

        ttk.Label(parent, text=self.tr("printer"), style="Muted.TLabel").pack(anchor="w", padx=16)
        self.printer_box = ttk.Combobox(parent, textvariable=self.printer, state="readonly")
        self.printer_box.pack(fill="x", padx=16, pady=(4, 14))
        ttk.Button(parent, text=self.tr("reload_printers"), command=self._load_printers, style="Tool.TButton").pack(fill="x", padx=16, pady=(0, 18))

        ttk.Label(parent, text=self.tr("scope"), style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Radiobutton(parent, text=self.tr("all_pages"), value="all", variable=self.print_scope).pack(anchor="w", padx=16)
        ttk.Radiobutton(parent, text=self.tr("current_page"), value="current", variable=self.print_scope).pack(anchor="w", padx=16, pady=(0, 16))

        ttk.Label(parent, text=self.tr("pages_optional"), style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Entry(parent, textvariable=self.print_pages).pack(fill="x", padx=16, pady=(4, 4))
        ttk.Label(parent, text=self.tr("pages_example"), style="Muted.TLabel").pack(anchor="w", padx=16, pady=(0, 16))

        ttk.Label(parent, text=self.tr("print_resolution"), style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Combobox(parent, textvariable=self.print_dpi, state="readonly", values=[150, 220, 300]).pack(fill="x", padx=16, pady=(4, 16))

        ttk.Label(parent, text=self.tr("size"), style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Combobox(parent, textvariable=self.print_scale, state="readonly", values=[self.tr("scale_actual"), self.tr("fit_to_page")]).pack(
            fill="x", padx=16, pady=(4, 16)
        )

        ttk.Label(parent, text=self.tr("copies"), style="Muted.TLabel").pack(anchor="w", padx=16)
        ttk.Combobox(parent, textvariable=self.print_copies, state="readonly", values=[1, 2, 3, 4, 5]).pack(
            fill="x", padx=16, pady=(4, 16)
        )

        ttk.Label(
            parent,
            text=self.tr("visible_layers_printed"),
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
            self.status.set(self.tr("printer_read_failed", error=exc))
        self.printer_box.configure(values=printers)
        if default:
            self.printer.set(default)
        elif printers:
            self.printer.set(printers[0])

    def open_pdf(self) -> None:
        filename = filedialog.askopenfilename(
            title=self.tr("select_pdf"),
            filetypes=[(self.tr("pdf_filetypes"), "*.pdf")],
        )
        if not filename:
            return
        try:
            if self.doc:
                self.doc.close()
            self.doc = fitz.open(filename)
            if self.doc.needs_pass:
                raise ValueError(self.tr("encrypted_pdf"))
            self.pdf_path = Path(filename)
            self.page_index = 0
            self.zoom = 1.0
            self.refresh_layers()
            self.render_preview()
            self.file_title.set(self.pdf_path.name)
            self.status.set(self.pdf_path.name)
        except Exception as exc:
            self.doc = None
            messagebox.showerror(APP_TITLE, self.tr("open_failed", error=exc))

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
                text=self.tr("no_layers"),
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
                label.pack(anchor="w", fill="x", padx=(6 + depth * 16, 8), pady=(10, 3))
                continue

            row = self._create_layer_row(self.layer_list, text, var, number, depth)
            row.pack(anchor="w", fill="x", padx=(4 + depth * 14, 8), pady=4)
            if locked:
                for child in row.winfo_children():
                    child.configure(state="disabled")

    def _create_layer_row(self, parent: ttk.Frame, text: str, var: tk.BooleanVar, number: int, depth: int) -> tk.Frame:
        theme = THEMES[self.theme_name.get()]
        row = tk.Frame(parent, bg=theme["tool"], highlightthickness=0, bd=0)
        row.columnconfigure(0, weight=1)
        label = tk.Label(
            row,
            text=text,
            bg=theme["tool"],
            fg=theme["title"],
            font=("Segoe UI", 10),
            anchor="w",
        )
        label.grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=9)
        switch = tk.Checkbutton(
            row,
            text="ON" if var.get() else "OFF",
            variable=var,
            command=lambda n=number: self.toggle_layer(n),
            indicatoron=False,
            bg=theme["accent"] if var.get() else theme["button"],
            fg="#ffffff" if var.get() else theme["muted"],
            activebackground=theme["accent_hover"],
            activeforeground="#ffffff",
            selectcolor=theme["accent"],
            relief="flat",
            bd=0,
            padx=12,
            pady=4,
            font=("Segoe UI Semibold", 8),
        )
        switch.grid(row=0, column=1, sticky="e", padx=(0, 10), pady=7)
        return row

    def toggle_layer(self, number: int) -> None:
        if not self.doc:
            return
        action = fitz.PDF_OC_ON if self.layer_vars[number].get() else fitz.PDF_OC_OFF
        try:
            self.doc.set_layer_ui_config(number, action)
            self.refresh_layers()
            self.render_preview()
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("layer_toggle_failed", error=exc))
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
        self.refresh_layers()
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
            self.current_page_label.set(self.tr("page_of", current=self.page_index + 1, total=self.doc.page_count))
            self._draw_preview()
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("preview_failed", error=exc))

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
                text=self.tr("pdf_placeholder"),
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
            messagebox.showinfo(APP_TITLE, self.tr("need_pdf"))
            return
        printer = self.printer.get()
        if not printer:
            messagebox.showinfo(APP_TITLE, self.tr("need_printer"))
            return

        try:
            pages = self._selected_print_pages()
        except ValueError as exc:
            messagebox.showerror(APP_TITLE, str(exc))
            return
        layer_states = {number: var.get() for number, var in self.layer_vars.items()}
        pdf_path = self.pdf_path
        copies = int(self.print_copies.get())
        scale_mode = "fit" if self._print_scale_is_fit() else "actual"
        self.progress.configure(maximum=len(pages), value=0)
        self.status.set(self.tr("print_preparing"))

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
                    raise ValueError(self.tr("pages_invalid"))
                start = int(start_text)
                end = int(end_text)
                if start > end:
                    raise ValueError(self.tr("pages_range_invalid", range=part))
                page_numbers = range(start, end + 1)
            else:
                if not part.isdigit():
                    raise ValueError(self.tr("pages_invalid"))
                page_numbers = [int(part)]

            for page_number in page_numbers:
                if page_number < 1 or page_number > self.doc.page_count:
                    raise ValueError(self.tr("page_missing", page=page_number, total=self.doc.page_count))
                page_index = page_number - 1
                if page_index not in seen:
                    selected.append(page_index)
                    seen.add(page_index)

        if not selected:
            raise ValueError(self.tr("pages_empty"))
        return selected

    def _print_scale_is_fit(self) -> bool:
        return self.print_scale.get() in {translations["fit_to_page"] for translations in TRANSLATIONS.values()}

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
                            self.after(0, lambda value=printed: self.status.set(self.tr("printing_page", value=value, total=total)))
            self.after(0, lambda: self.status.set(self.tr("print_sent")))
        except Exception as exc:
            error = str(exc)
            self.after(0, lambda: messagebox.showerror(APP_TITLE, self.tr("print_failed", error=error)))
            self.after(0, lambda: self.status.set(self.tr("print_failed_status")))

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
        raise SystemExit("PDFLayerPrint runs on Windows only.")
    app = PDFLayerPrintApp()
    app.mainloop()
