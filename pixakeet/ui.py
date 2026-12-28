"""Interfaccia di Pixakeet."""
import atexit
import os
import queue
import re
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from tkinter import colorchooser, filedialog, messagebox, ttk

import customtkinter as ctk
from PIL import Image, ImageTk
from tkinterdnd2 import DND_FILES, TkinterDnD

from . import __version__, ai, core, i18n, recipes, recognize, settings
from .i18n import tr
from .theme import (
    ACCENT,
    ACCENT_HOVER,
    BG,
    BORDER,
    DANGER,
    FIELD,
    FONT,
    MARK,
    MUTED,
    ON_ACCENT,
    ROW_SELECTED,
    SELECTED,
    SELECTED_HOVER,
    SIDEBAR,
    SIDEBAR_HOVER,
    SUCCESS,
    SURFACE,
    SURFACE_2,
    TEXT,
    F,
    asset,
    picture,
    place,
    resource,
    show,
)
from .ui_recognize import APP_NAME, RecognizePage

MOODS = ("idle", "work", "ask", "error")
WORKERS = min(4, max(2, (os.cpu_count() or 2) // 2))  # oltre 4 si guadagna poco e la memoria cresce
HUGE_PIXELS = 60_000_000
PREVIEW_SIZE = (240, 200)
COLLAGE_WORKERS = 2  # un collage può occupare centinaia di MB
PAGES = [("convert", "Prepara", "formato, misure, peso"), ("collage", "Componi", "collage, coppie, PDF"),
         ("rename", "Rinomina", "nomi e numeri in serie"), ("meta", "Privacy", "via posizione e dati"),
         ("recognize", "Riconosci", "l'AI legge e propone il nome")]


class Stopped(Exception):
    """L'utente ha premuto Ferma durante un lavoro a più passi."""


class App(RecognizePage, ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self, initial_paths=()):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        self.cfg = settings.load()
        i18n.use(self.cfg["language"])
        ctk.set_appearance_mode(self.cfg.get("appearance", "dark"))

        self.title(APP_NAME)
        self._fit_to_screen()
        self.configure(fg_color=BG)
        self._set_icon()

        self.files = []          # percorsi in ordine
        self.info = {}           # path -> dict(format,size,bytes)
        self.thumbs = {}         # path -> PhotoImage
        self.results = {}        # path -> {firma della scheda: dati letti dall'AI}
        self.digests = {}        # path -> impronta del contenuto, chiave delle analisi salvate
        self.memory = recognize.Memory(os.path.join(settings.DIR, "recognized.json"))
        self.review = None       # finestra «Controlla i nomi», se aperta
        self.undo_stack = []     # liste di (vecchio, nuovo)
        self.last_output_dir = None
        self.busy = False
        self.skipped = 0         # elementi saltati con Ferma nell'ultima operazione
        self.cancelled = threading.Event()
        self.events = queue.Queue()
        self.pool = ThreadPoolExecutor(max_workers=3)
        self.preview_pool = ThreadPoolExecutor(max_workers=1)  # l'anteprima non aspetta le miniature
        self._preview_token = 0
        self.lists_version = 0   # cambia quando le miniature in arrivo non valgono più
        self._meta_token = 0

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._init_options()
        self._init_recognize()
        self._build()
        self._style_tree()
        self.show_page("convert")

        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self._on_drop)
        self.bind("<Delete>", lambda e: self._on_delete_key())
        self.bind("<Control-a>", lambda e: None if self._typing() else self.tree.selection_set(self.tree.get_children()))
        self.bind("<Control-o>", lambda e: self.add_files())
        for number, key in enumerate((*(page for page, _, _ in PAGES), "settings"), start=1):
            self.bind(f"<Control-Key-{number}>", lambda e, key=key: self.show_page(key))
        self.bind("<Control-Return>", lambda e: self._main_action())
        for key, delta in (("Up", -1), ("Down", 1)):
            self.bind(f"<Alt-{key}>", lambda e, delta=delta: self.move_selected(delta))
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(60, self._pump_events)
        if initial_paths:
            self.after(200, lambda: self.add_paths(initial_paths))

    # ------------------------------------------------------------ struttura

    def _fit_to_screen(self):
        """Con l'ingrandimento di Windows al 150% lo schermo utile può essere più piccolo della finestra."""
        scale = self._get_window_scaling()
        width, height = self.winfo_screenwidth() / scale - 20, self.winfo_screenheight() / scale - 90
        self.geometry(f"{min(1360, int(width))}x{min(840, int(height))}")
        self.minsize(min(1120, int(width)), min(620, int(height)))

    def _set_scaling(self, new_widget_scaling, new_window_scaling):
        super()._set_scaling(new_widget_scaling, new_window_scaling)
        self.after(50, self._rescale_list)

    def _set_icon(self):
        ico = asset("icon.ico")
        if os.path.exists(ico):
            try:
                self.iconbitmap(ico)
                self.after(250, lambda: self.iconbitmap(ico))  # CTk reimposta l'icona dopo l'avvio
            except Exception:
                pass

    def _init_options(self):
        """Le opzioni nascono una volta sola: restano quando le pagine si ricostruiscono in un'altra lingua."""
        saved = recipes.clean(self.cfg["convert"])
        self.cv = {k: ctk.StringVar(value=saved[k]) for k in ("out_format", "crop", "crop_mode", "resize_mode", "metadata",
                                                              "watermark", "watermark_pos", "output", "suffix")}
        self.cv.update(quality=ctk.IntVar(value=saved["quality"]),
                       watermark_opacity=ctk.IntVar(value=saved["watermark_opacity"]),
                       resize_value=ctk.StringVar(value=str(saved["resize_value"])),
                       max_kb=ctk.StringVar(value=str(saved["max_kb"] or "")),
                       delete_original=ctk.BooleanVar(value=False))
        if self.cv["output"].get() not in ("Stessa cartella", "Sottocartella") and not os.path.isdir(self.cv["output"].get()):
            self.cv["output"].set("Stessa cartella")

        s = settings.merge(self.cfg["collage"], {
            "mode": "Unico collage", "layout": "Griglia", "columns": "Auto", "fit": "Adatta",
            "spacing": 16, "margin": 16, "bg": "#FFFFFF",
        }, {"mode": ("Unico collage", "A coppie", "PDF"), "layout": core.LAYOUTS, "fit": core.FITS,
            "columns": ("Auto", "1", "2", "3", "4", "5", "6"), "spacing": range(101), "margin": range(101)})
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", s["bg"]):
            s["bg"] = "#FFFFFF"
        self.cl = {
            "mode": ctk.StringVar(value=s["mode"]),
            "layout": ctk.StringVar(value=s["layout"]),
            "columns": ctk.StringVar(value=s["columns"]),
            "fit": ctk.StringVar(value=s["fit"]),
            "spacing": ctk.IntVar(value=s["spacing"]),
            "margin": ctk.IntVar(value=s["margin"]),
            "bg": ctk.StringVar(value=s["bg"]),
        }
        self.pdf = settings.merge(self.cfg["pdf"], {"page": "A4", "margin": 10, "weight": "Medio"},
                                  {"page": core.PDF_PAGES, "margin": range(41), "weight": core.PDF_WEIGHTS})
        self.pdf = {k: (ctk.IntVar if k == "margin" else ctk.StringVar)(value=v) for k, v in self.pdf.items()}

        self.rn = {"pattern": ctk.StringVar(value=i18n.tokens("{nome}")), "start": ctk.StringVar(value="1"),
                   "find": ctk.StringVar(), "replace": ctk.StringVar(), "case": ctk.StringVar(value="Invariato")}
        for v in self.rn.values():
            v.trace_add("write", lambda *a: self._schedule_rename_preview())
        self.mt = {"mode": ctk.StringVar(value="Rimuovi tutti"), "dest": ctk.StringVar(value="Copia _clean")}
        self.st_key = ctk.StringVar(value=self.cfg.get("api_key", ""))
        self.st_model = ctk.StringVar(value=self.cfg["model"])
        self.recursive_var = ctk.BooleanVar(value=self.cfg["recursive"])
        self.output_choice = ctk.StringVar(value=self._output_label())
        self.language_choice = ctk.StringVar(value=i18n.LANGUAGES[i18n.language()])

    def _build(self):
        self._build_sidebar()
        self._build_queue()
        self._build_panel()

    def _set_language(self, name):
        """Ricostruisce la finestra nella lingua scelta. File, opzioni e dati letti restano."""
        language = next(k for k, v in i18n.LANGUAGES.items() if v == name)
        if language == i18n.language():
            return
        if self._is_busy():
            self.language_choice.set(i18n.LANGUAGES[i18n.language()])
            return
        self._keep_pattern()
        self._rc_shown = None
        page, selected = self.current_page, self.tree.selection()
        parts = (self.sidebar, self.queue_side, self.panel)
        self._cancel_timers(parts)
        for part in parts:
            part.destroy()
        i18n.use(language)
        self.cfg["language"] = language
        self.language_choice.set(name)
        self.rn["pattern"].set(i18n.tokens(self.rn["pattern"].get()))
        self._build()
        self._fill_tree()
        self.tree.selection_set(selected)
        self._refresh_counts()
        self.show_page(page)
        if self._save_cfg():
            self._set_status(tr("✓ Lingua cambiata"), SUCCESS)

    def _cancel_timers(self, parts):
        """I controlli di customtkinter lasciano timer in attesa anche dopo la distruzione: il loro comando
        non esisterebbe più, oppure tkinter ne avrebbe già riusato il nome per un altro."""
        commands, widgets = set(), list(parts)
        while widgets:
            widget = widgets.pop()
            commands.update(widget._tclCommands or ())
            widgets += widget.winfo_children()
        for timer in self.tk.splitlist(self.tk.call("after", "info")):
            script = self.tk.splitlist(self.tk.call("after", "info", timer))[0]
            if str(script).split()[0] in commands:
                self.tk.call("after", "cancel", timer)

    def _build_sidebar(self):
        bar = self.sidebar = ctk.CTkFrame(self, width=228, corner_radius=0, fg_color=SIDEBAR, border_width=0)
        bar.grid(row=0, column=0, sticky="nsw")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(bar, text="", image=picture("wordmark-light.png", 36, "wordmark-dark.png")).grid(
            row=0, column=0, sticky="w", padx=22, pady=(24, 18))

        self.nav = {}
        for i, (key, label, sub) in enumerate(PAGES, start=1):
            self._nav_item(bar, tr(label), tr(sub), key, i)

        bar.grid_rowconfigure(10, weight=1)
        self.moods = {m: picture(f"mascot-{m}.png", 104) for m in MOODS}
        self.mascot = ctk.CTkLabel(bar, text="", image=self.moods["idle"])
        self.mascot.grid(row=10, column=0, sticky="s", pady=(8, 10))
        self._nav_item(bar, tr("Impostazioni"), "", "settings", 11)

        theme = ctk.CTkSegmentedButton(bar, values=[tr("Scuro"), tr("Chiaro")], command=self._toggle_theme, font=F(12), text_color=TEXT,
                                       fg_color=SURFACE_2, unselected_color=SURFACE_2, unselected_hover_color=BORDER,
                                       selected_color=SELECTED, selected_hover_color=SELECTED_HOVER)
        theme.set(tr("Scuro" if self.cfg.get("appearance") == "dark" else "Chiaro"))
        theme.grid(row=12, column=0, sticky="ew", padx=16, pady=(8, 20))

    def _nav_item(self, parent, label, sub, key, row):
        item = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=10, cursor="hand2")
        item.grid(row=row, column=0, sticky="ew", padx=12, pady=2)
        title = ctk.CTkLabel(item, text=label, font=F(14, "bold"), anchor="w", height=20)
        title.pack(fill="x", padx=12, pady=(7, 0 if sub else 7))
        labels = [title]
        if sub:
            labels.append(ctk.CTkLabel(item, text=sub, font=F(11), anchor="w", height=16))
            labels[1].pack(fill="x", padx=12, pady=(0, 7))
        for widget in (item, *labels):
            widget.bind("<Button-1>", lambda e: self.show_page(key))
            widget.bind("<Enter>", lambda e: self.current_page != key and item.configure(fg_color=SIDEBAR_HOVER))
            widget.bind("<Leave>", lambda e: self.current_page != key and item.configure(fg_color="transparent"))
        self.nav[key] = item, labels

    def _mood(self, mood):
        """Il ciuffo accompagna lo stato, che è sempre anche scritto."""
        self.mascot.configure(image=self.moods[mood])

    def _build_queue(self):
        wrap = self.queue_side = ctk.CTkFrame(self, fg_color="transparent")
        wrap.grid(row=0, column=1, sticky="nsew", padx=(20, 10), pady=20)
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_rowconfigure(2, weight=1)

        head = ctk.CTkFrame(wrap, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(head, text=tr("File"), font=F(22, "bold"), text_color=TEXT).pack(side="left")
        self.count_label = ctk.CTkLabel(head, text="", font=F(13), text_color=MUTED)
        self.count_label.pack(side="left", padx=12, pady=(6, 0))

        tools = ctk.CTkFrame(wrap, fg_color="transparent")
        tools.grid(row=1, column=0, sticky="ew", pady=(12, 10))
        ctk.CTkCheckBox(head, text=tr("Sottocartelle"), variable=self.recursive_var, font=F(12),
                        checkbox_width=18, checkbox_height=18, fg_color=MARK, hover_color=MARK,
                        text_color=MUTED).pack(side="right", pady=(6, 0))
        self._btn(tools, tr("+  Aggiungi file"), self.add_files, primary=True, width=126).pack(side="left")
        self._btn(tools, tr("+  Cartella"), self.add_folder, width=92).pack(side="left", padx=6)
        self._btn(tools, tr("Svuota"), self.clear_files, width=62).pack(side="right")
        self._btn(tools, tr("Rimuovi"), self.remove_selected, width=74).pack(side="right", padx=5)
        self._btn(tools, "▼", lambda: self.move_selected(1), width=32).pack(side="right")
        self._btn(tools, "▲", lambda: self.move_selected(-1), width=32).pack(side="right", padx=(0, 4))

        card = ctk.CTkFrame(wrap, fg_color=SURFACE, corner_radius=14, border_width=1, border_color=BORDER)
        card.grid(row=2, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(card, columns=("fmt", "dim", "size"), selectmode="extended", style="Suite.Treeview")
        self.tree.heading("#0", text=tr("Nome"), anchor="w")
        self.tree.heading("fmt", text=tr("Formato"), anchor="w")
        self.tree.heading("dim", text=tr("Dimensioni"), anchor="w")
        self.tree.heading("size", text=tr("Peso"), anchor="e")
        self.tree.column("size", anchor="e")
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
        sb = ctk.CTkScrollbar(card, command=self.tree.yview)
        sb.grid(row=0, column=1, sticky="ns", pady=8, padx=(0, 4))
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", lambda e: self._open_selected())

        self.empty = ctk.CTkFrame(card, fg_color="transparent")
        ctk.CTkLabel(self.empty, text="", image=picture("bird.png", 190)).pack()
        ctk.CTkLabel(self.empty, text=tr("Trascina qui foto o cartelle"), font=F(17, "bold"), text_color=TEXT).pack(pady=(4, 2))
        ctk.CTkLabel(self.empty, text="HEIC · JPG · PNG · WEBP · AVIF · TIFF · BMP · GIF",
                     font=F(12), text_color=MUTED).pack()
        self._btn(self.empty, tr("Sfoglia…"), self.add_files, primary=True).pack(pady=14)
        self.empty.place(relx=.5, rely=.5, anchor="center")

        prev = ctk.CTkFrame(wrap, fg_color=SURFACE, corner_radius=14, border_width=1, border_color=BORDER, height=230)
        prev.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        prev.grid_propagate(False)
        prev.grid_columnconfigure(1, weight=1)
        prev.grid_rowconfigure(0, weight=1)
        self._blank = ctk.CTkImage(Image.new("RGBA", (1, 1), (0, 0, 0, 0)), size=(1, 1))
        self.preview = ctk.CTkLabel(prev, text=tr("Nessuna anteprima"), font=F(12), text_color=MUTED, width=PREVIEW_SIZE[0])
        self.preview.grid(row=0, column=0, padx=14, pady=14, sticky="nsw")
        self.preview_info = ctk.CTkLabel(prev, text="", font=F(12), text_color=MUTED, justify="left", anchor="nw")
        self.preview_info.grid(row=0, column=1, sticky="nw", padx=6, pady=18)
        prev.bind("<Configure>", lambda e: self._wrap_preview_info(e.width))

        self.scope_label = ctk.CTkLabel(wrap, text="", font=F(12), text_color=MUTED, anchor="w")
        self.scope_label.grid(row=4, column=0, sticky="ew", pady=(8, 0))

    def _build_panel(self):
        panel = self.panel = ctk.CTkFrame(self, width=400, fg_color=SURFACE, corner_radius=0)
        panel.grid(row=0, column=2, sticky="nse")
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        self.page_title = ctk.CTkLabel(panel, text="", font=F(19, "bold"), text_color=TEXT, anchor="w")
        self.page_title.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 4))

        self.page_host = ctk.CTkFrame(panel, fg_color="transparent")
        self.page_host.grid(row=1, column=0, sticky="nsew")
        self.page_host.grid_columnconfigure(0, weight=1)
        self.page_host.grid_rowconfigure(0, weight=1)

        foot = ctk.CTkFrame(panel, fg_color=SURFACE_2, corner_radius=0)
        foot.grid(row=2, column=0, sticky="ew")
        foot.grid_columnconfigure(0, weight=1)
        self.progress = ctk.CTkProgressBar(foot, height=6, progress_color=MARK, corner_radius=3)
        self.progress.set(0)
        self.progress.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(14, 6))
        self.status = ctk.CTkLabel(foot, text=tr("Pronto"), font=F(12), text_color=MUTED, anchor="w", justify="left",
                                   wraplength=260)
        self.status.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 14))
        self.open_btn = ctk.CTkButton(foot, text=tr("Apri cartella"), width=100, height=28, font=F(12),
                                      fg_color="transparent", border_width=1, border_color=BORDER,
                                      text_color=TEXT, hover_color=SURFACE, command=self._open_output)
        self.open_btn.home = dict(row=1, column=1, padx=(0, 20), pady=(0, 14))
        self.stop_btn = ctk.CTkButton(foot, text=tr("Ferma"), width=100, height=28, font=F(12, "bold"),
                                      fg_color="transparent", border_width=1, border_color=DANGER,
                                      text_color=DANGER, hover_color=SURFACE, command=self._stop)
        self.stop_btn.home = self.open_btn.home

        self.pages = {
            "convert": (tr("Prepara"), self._page_convert()),
            "collage": (tr("Componi"), self._page_collage()),
            "rename": (tr("Rinomina"), self._page_rename()),
            "meta": (tr("Privacy"), self._page_meta()),
            "recognize": (tr("Riconosci"), self._page_recognize()),
            "settings": (tr("Impostazioni"), self._page_settings()),
        }

    def show_page(self, key):
        self.current_page = key
        for _, frame in self.pages.values():
            frame.grid_forget()
        title, frame = self.pages[key]
        frame.grid(row=0, column=0, sticky="nsew")
        self.page_title.configure(text=title)
        for k, (item, labels) in self.nav.items():
            item.configure(fg_color=ACCENT if k == key else "transparent")
            for label, color in zip(labels, (TEXT, MUTED), strict=False):
                label.configure(text_color=ON_ACCENT if k == key else color)
        if key == "rename":
            self._refresh_rename_preview()
        if key == "meta":
            self._refresh_meta()
        if key == "recognize":
            self._render_recognized()
        self._update_scope()

    def _main_action(self):
        {"convert": self.run_convert, "collage": self.run_collage, "rename": self.run_rename, "meta": self.run_strip,
         "recognize": lambda: self.run_recognize("rename"), "settings": self._save_settings}[self.current_page]()

    def report_callback_exception(self, exc, value, tb):
        """L'exe non ha console: senza questo gli errori imprevisti sparirebbero in silenzio."""
        if sys.stderr:
            traceback.print_exception(exc, value, tb)
        self._set_status(f"✕ {value or exc.__name__}", DANGER)

    def _save_cfg(self):
        try:
            settings.save(self.cfg)
            return True
        except OSError as e:
            self._set_status(tr("✕ Impostazioni non salvate: {e}", e=e), DANGER)
            return False

    # ------------------------------------------------------------ widget helper

    def _btn(self, parent, text, cmd, primary=False, width=None, danger=False, height=34):
        kw = dict(text=text, command=cmd, height=height, corner_radius=9, font=F(13, "bold" if primary else "normal"))
        if width:
            kw["width"] = width
        if primary:
            kw.update(fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ON_ACCENT, text_color_disabled=MUTED)
        elif danger:
            kw.update(fg_color="transparent", border_width=1, border_color=DANGER, text_color=DANGER, hover_color=SURFACE_2)
        else:
            kw.update(fg_color=SURFACE_2, hover_color=BORDER, text_color=TEXT)
        return ctk.CTkButton(parent, **kw)

    def _ask(self, text):
        self._mood("ask")
        answer = messagebox.askyesno(APP_NAME, text)
        self._mood("idle")
        return answer

    def _group(self, body, outer):
        """Gruppo di sezioni da mostrare o nascondere insieme: si passa a _section due volte."""
        frame = ctk.CTkFrame(body, fg_color="transparent")
        place(frame, row=outer._row, column=0, sticky="ew")
        frame.grid_columnconfigure(0, weight=1)
        frame._row = 0
        outer._row += 1
        return frame

    def _page_frame(self):
        outer = ctk.CTkFrame(self.page_host, fg_color="transparent")
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(0, weight=1)
        body = ctk.CTkScrollableFrame(outer, fg_color="transparent", scrollbar_button_color=BORDER)
        body.grid(row=0, column=0, sticky="nsew", padx=8)
        body.grid_columnconfigure(0, weight=1)
        action = ctk.CTkFrame(outer, fg_color="transparent")
        action.grid(row=1, column=0, sticky="ew", padx=24, pady=(8, 16))
        action.grid_columnconfigure(0, weight=1)
        outer._row = 0
        return outer, body, action

    def _section(self, body, outer, title, hint=None):
        ctk.CTkLabel(body, text=tr(title).upper(), font=F(11, "bold"), text_color=MUTED, anchor="w").grid(
            row=outer._row, column=0, sticky="ew", padx=16, pady=(16, 6))
        outer._row += 1
        box = ctk.CTkFrame(body, fg_color="transparent")
        box.grid(row=outer._row, column=0, sticky="ew", padx=16)
        box.grid_columnconfigure(0, weight=1)
        outer._row += 1
        if hint:
            ctk.CTkLabel(body, text=tr(hint), font=F(11), text_color=MUTED, anchor="w", justify="left",
                         wraplength=330).grid(row=outer._row, column=0, sticky="ew", padx=16, pady=(4, 0))
            outer._row += 1
        return box

    def _translated(self, values, var, command):
        """Le scelte restano in italiano nel codice e nelle impostazioni: qui si traduce solo ciò che si vede."""
        back = {tr(v): v for v in values}
        shown = ctk.StringVar(value=tr(var.get()))
        var.trace_add("write", lambda *_: shown.set(tr(var.get())))

        def chosen(text):
            var.set(back[text])
            if command:
                command(back[text])
        return dict(values=list(back), variable=shown, command=chosen)

    def _seg(self, parent, values, var, command=None):
        s = ctk.CTkSegmentedButton(parent, **self._translated(values, var, command), font=F(12), height=32,
                                   selected_color=SELECTED, selected_hover_color=SELECTED_HOVER,
                                   unselected_color=SURFACE_2, unselected_hover_color=BORDER,
                                   fg_color=SURFACE_2, text_color=TEXT)
        return s

    def _entry(self, parent, var, width=None):
        kw = dict(textvariable=var, height=32, font=F(13), corner_radius=8, border_color=FIELD,
                  fg_color=SURFACE_2, text_color=TEXT)
        if width:
            kw["width"] = width
        return ctk.CTkEntry(parent, **kw)

    def _option(self, parent, values, var, command=None, width=150):
        return ctk.CTkOptionMenu(parent, **self._translated(values, var, command), font=F(12), width=width, height=32,
                                 fg_color=SURFACE_2, button_color=SURFACE_2, button_hover_color=BORDER,
                                 text_color=TEXT, dropdown_font=F(12), corner_radius=8)

    def _slider(self, parent, var, frm, to, fmt="{:.0f}", command=None):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.grid_columnconfigure(0, weight=1)
        lbl = ctk.CTkLabel(row, text=fmt.format(var.get()), font=F(12, "bold"), text_color=TEXT, width=46, anchor="e")

        def changed(v):
            lbl.configure(text=fmt.format(float(v)))
            if command:
                command(v)
        ctk.CTkSlider(row, from_=frm, to=to, variable=var, number_of_steps=int(to - frm), command=changed,
                      button_color=MARK, button_hover_color=MARK, progress_color=MARK
                      ).grid(row=0, column=0, sticky="ew")
        lbl.grid(row=0, column=1, padx=(8, 0))
        row.refresh = lambda: lbl.configure(text=fmt.format(var.get()))
        return row

    def _labeled(self, box, row, label, widget):
        ctk.CTkLabel(box, text=tr(label), font=F(12), text_color=TEXT, anchor="w").grid(row=row, column=0, sticky="w", pady=4)
        widget.grid(row=row, column=1, sticky="e", pady=4)

    # ------------------------------------------------------------ pagina: converti

    def _page_convert(self):
        outer, body, action = self._page_frame()
        box = self._section(body, outer, "Ricette")
        self.recipe_grid = ctk.CTkFrame(box, fg_color="transparent")
        self.recipe_grid.grid(row=0, column=0, sticky="ew")
        self.recipe_grid.grid_columnconfigure((0, 1), weight=1, uniform="ricette")
        self._render_recipes()

        box = self._section(body, outer, "Formato di uscita")
        self._seg(box, list(core.OUTPUT_FORMATS), self.cv["out_format"], lambda v: self._sync_convert()).grid(row=0, column=0, sticky="ew")
        self.quality_row = ctk.CTkFrame(box, fg_color="transparent")
        place(self.quality_row, row=1, column=0, sticky="ew", pady=(12, 0))
        self.quality_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self.quality_row, text=tr("Qualità"), font=F(12), text_color=TEXT).grid(row=0, column=0, padx=(0, 12))
        self.quality_slider = self._slider(self.quality_row, self.cv["quality"], 40, 100)
        self.quality_slider.grid(row=0, column=1, sticky="ew")

        box = self._section(body, outer, "Proporzione e dimensioni",
                            "Le misure in px sono un massimo: le foto più piccole non vengono ingrandite. "
                            "Peso vuoto = nessun limite.")
        box.grid_columnconfigure(1, weight=0)
        self._option(box, list(core.RESIZE_MODES), self.cv["resize_mode"],
                     lambda v: self._sync_convert(), width=160).grid(row=1, column=0, sticky="w")
        self.resize_entry = self._entry(box, self.cv["resize_value"], width=90)
        self.resize_entry.grid(row=1, column=1, sticky="e", padx=(8, 0))
        self.resize_unit = ctk.CTkLabel(box, text="px", font=F(12), text_color=MUTED, width=20)
        self.resize_unit.grid(row=1, column=2, padx=(6, 0))
        crop = ctk.CTkFrame(box, fg_color="transparent")
        crop.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 10))
        crop.grid_columnconfigure(1, weight=1)
        self._option(crop, list(core.CROPS), self.cv["crop"], lambda v: self._sync_convert(), width=110).grid(row=0, column=0, sticky="w")
        self.crop_seg = self._seg(crop, list(core.CROP_MODES), self.cv["crop_mode"])
        self.crop_seg.grid(row=0, column=1, sticky="e", padx=(8, 0))
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(row, text=tr("Peso massimo per file"), font=F(12), text_color=TEXT).grid(row=0, column=0, sticky="w")
        self.weight_entry = self._entry(row, self.cv["max_kb"], width=90)
        self.weight_entry.grid(row=0, column=1)
        ctk.CTkLabel(row, text="KB", font=F(12), text_color=MUTED, width=20).grid(row=0, column=2, padx=(6, 0))

        box = self._section(body, outer, "Metadati")
        self._seg(box, list(core.METADATA_MODES), self.cv["metadata"]).grid(row=0, column=0, sticky="ew")

        box = self._section(body, outer, "Filigrana", "Testo in sovraimpressione, es. © Nome 2026. Vuoto = nessuna filigrana.")
        box.grid_columnconfigure(1, weight=1)
        self._entry(box, self.cv["watermark"]).grid(row=0, column=0, columnspan=2, sticky="ew")
        self._option(box, list(core.WATERMARK_POSITIONS),
                     self.cv["watermark_pos"], width=150).grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.opacity_slider = self._slider(box, self.cv["watermark_opacity"], 10, 100, "{:.0f}%")
        self.opacity_slider.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=(8, 0))

        box = self._section(body, outer, "Destinazione")
        box.grid_columnconfigure(1, weight=1)
        self.output_menu = self._option(box, ["Stessa cartella", "Sottocartella", "Scegli cartella…"],
                                        self.output_choice, self._choose_output, width=180)
        self.output_menu.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(box, text=tr("Suffisso"), font=F(12), text_color=MUTED).grid(row=0, column=1, sticky="e", padx=6)
        self._entry(box, self.cv["suffix"], width=80).grid(row=0, column=2, sticky="e")
        self.output_path_label = ctk.CTkLabel(box, text="", font=F(11), text_color=MUTED, anchor="w", wraplength=330, justify="left")
        self.output_path_label.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(4, 0))
        ctk.CTkCheckBox(box, text=tr("Sposta gli originali nel Cestino dopo la conversione"), variable=self.cv["delete_original"],
                        font=F(12), text_color=DANGER, fg_color=DANGER, hover_color=DANGER, border_color=DANGER,
                        checkbox_width=18, checkbox_height=18).grid(row=2, column=0, columnspan=3, sticky="w", pady=(10, 0))

        self.convert_btn = self._btn(action, tr("Prepara"), self.run_convert, primary=True, height=44)
        self.convert_btn.grid(row=0, column=0, sticky="ew")
        self._sync_convert()
        return outer

    def _output_label(self):
        v = self.cv["output"].get()
        return v if v in ("Stessa cartella", "Sottocartella") else "Cartella scelta"

    def _choose_output(self, choice):
        if choice == "Scegli cartella…":
            path = filedialog.askdirectory(title=tr("Cartella di destinazione"))
            if path:
                self.cv["output"].set(path)
            self.output_choice.set(self._output_label())
        else:
            self.cv["output"].set(choice)
        self._sync_convert()

    def _sync_convert(self):
        fmt = self.cv["out_format"].get()
        lossy = fmt in ("JPG", "WEBP", "AVIF", "Originale")
        show(self.quality_row, lossy)
        self.weight_entry.configure(state="normal" if lossy else "disabled", text_color=TEXT if lossy else MUTED)
        self.crop_seg.configure(state="disabled" if self.cv["crop"].get() == "Originale" else "normal")
        mode = self.cv["resize_mode"].get()
        self.resize_entry.configure(state="disabled" if mode == "Nessuno" else "normal")
        self.resize_unit.configure(text="%" if mode == "Percentuale" else "px")
        out = self.cv["output"].get()
        self.output_path_label.configure(text={"Stessa cartella": tr("Accanto ai file originali"),
                                               "Sottocartella": tr("In una cartella «convertite» accanto agli originali")}.get(out, out))

    def _render_recipes(self):
        for widget in self.recipe_grid.winfo_children():
            widget.destroy()

        def chip(parent, text, command, **more):
            return ctk.CTkButton(parent, text=text, height=30, corner_radius=15, font=F(12), hover_color=BORDER, text_color=TEXT,
                                 border_width=1, border_color=BORDER, command=command, **({"fg_color": SURFACE_2} | more))

        own = self.cfg["recipes"] = {n: recipes.clean(v) for n, v in self.cfg["recipes"].items()}
        cells = [(tr(name), lambda n=name: self._apply_recipe(tr(n), recipes.builtin(n)), False) for name in recipes.BUILTIN]
        cells += [(name, lambda n=name: self._apply_recipe(n, own[n]), True) for name in own]
        for i, (name, command, removable) in enumerate(cells):
            cell = ctk.CTkFrame(self.recipe_grid, fg_color="transparent")
            cell.grid(row=len(recipes.BUILTIN) + i if removable else i // 2, column=0 if removable else i % 2,
                      columnspan=2 if removable else 1, padx=3, pady=3, sticky="ew")
            cell.grid_columnconfigure(0, weight=1)
            chip(cell, name, command, width=60).grid(row=0, column=0, sticky="ew")
            if removable:
                chip(cell, "✕", lambda n=name: self._remove_recipe(n), width=30).grid(row=0, column=1, padx=(3, 0))
        i = len(recipes.BUILTIN)
        chip(self.recipe_grid, tr("+ Salva queste opzioni"), self._save_recipe, fg_color="transparent").grid(
            row=i // 2, column=i % 2, padx=3, pady=3, sticky="ew")

    def _apply_recipe(self, name, values):
        for k, v in values.items():
            self.cv[k].set(("" if k == "max_kb" and not v else str(v)) if k in ("resize_value", "max_kb") else v)
        folder = self.cv["output"].get()
        lost = folder not in ("Stessa cartella", "Sottocartella") and not os.path.isdir(folder)
        if lost:
            self.cv["output"].set("Stessa cartella")
        self.output_choice.set(self._output_label())
        self.quality_slider.refresh()
        self.opacity_slider.refresh()
        self._sync_convert()
        if lost:
            self._set_status(tr("Ricetta «{name}» applicata, ma la cartella {folder} non c'è più: "
                                "i file andranno accanto agli originali", name=name, folder=folder), DANGER)
        else:
            self._set_status(tr("Ricetta «{name}» applicata", name=name), MUTED)

    def _save_recipe(self):
        try:
            self._convert_options()
        except ValueError as e:
            self._set_status(f"✕ {e}", DANGER)
            return
        typed = ctk.CTkInputDialog(title=tr("Nuova ricetta"), text=tr("Nome della ricetta.\nSalva tutte le opzioni di questa pagina, "
                                   "tranne il Cestino per gli originali.")).get_input()
        if typed is None:
            return
        try:
            name = recipes.check_name(typed)
        except ValueError as e:
            self._set_status(tr("✕ Ricetta non salvata: {e}", e=e), DANGER)
            return
        same = next((n for n in self.cfg["recipes"] if n.casefold() == name.casefold()), None)
        if same and not self._ask(tr("La ricetta «{name}» esiste già. Sostituirla?", name=same)):
            return
        if same:
            del self.cfg["recipes"][same]
        self.cfg["recipes"][name] = dict(self.cfg["convert"])
        saved = self._save_cfg()
        self._render_recipes()
        if saved:
            self._set_status(tr("✓ Ricetta «{name}» salvata", name=name), SUCCESS)

    def _remove_recipe(self, name):
        if self._ask(tr("Eliminare la ricetta «{name}»?", name=name)):
            del self.cfg["recipes"][name]
            self._save_cfg()
            self._render_recipes()

    def _workers(self, paths):
        """Le foto enormi si lavorano due alla volta: ognuna può occupare più di un GB."""
        sizes = [self.info.get(p, {}).get("size") for p in paths]  # None: non ancora letta, potrebbe essere enorme
        return WORKERS if all(size and size[0] * size[1] <= HUGE_PIXELS for size in sizes) else min(WORKERS, 2)

    def _positive_int(self, var, label):
        try:
            value = int(var.get().strip())
        except ValueError:
            value = 0
        if value < 1:
            raise ValueError(tr("{label}: inserisci un numero intero maggiore di zero", label=tr(label)))
        return value

    def _convert_options(self):
        resizing = self.cv["resize_mode"].get() != "Nessuno"
        resize_value = self._positive_int(self.cv["resize_value"], "Dimensioni") if resizing else 1920
        max_kb = 0
        if self.cv["max_kb"].get().strip():
            try:
                max_kb = self._positive_int(self.cv["max_kb"], "Peso massimo")
            except ValueError:
                if self.cv["out_format"].get() != "PNG":  # con PNG il campo è spento e non conta
                    raise
        o = core.ConvertOptions(
            out_format=self.cv["out_format"].get(), quality=int(self.cv["quality"].get()),
            crop=self.cv["crop"].get(), crop_mode=self.cv["crop_mode"].get(),
            resize_mode=self.cv["resize_mode"].get(), resize_value=resize_value,
            max_kb=max_kb, metadata=self.cv["metadata"].get(),
            watermark=self.cv["watermark"].get(), watermark_pos=self.cv["watermark_pos"].get(),
            watermark_opacity=int(self.cv["watermark_opacity"].get()), output=self.cv["output"].get(),
            suffix=self.cv["suffix"].get(), delete_original=self.cv["delete_original"].get())
        self.cfg["convert"] = {k: getattr(o, k) for k in recipes.DEFAULTS}
        self._save_cfg()
        return o

    def run_convert(self):
        targets = self._targets()
        if not targets or self._is_busy():
            return
        try:
            opts = self._convert_options()
        except ValueError as e:
            self._set_status(f"✕ {e}", DANGER)
            return
        if opts.delete_original and not self._ask(
                tr("Dopo la conversione gli originali di {n} file andranno nel Cestino.\nContinuare?", n=len(targets))):
            return
        def done(results, errors):
            ok = {src: r for src, r in results.items() if r}
            if opts.delete_original:
                self._replace_paths({src: r.path for src, r in ok.items() if not r.note}, reload=True)
            if ok:
                self.last_output_dir = os.path.dirname(next(iter(ok.values())).path)
            errors = errors + [f"{os.path.basename(src)}: {text}" for src, r in ok.items() for text in (r.warning, r.note) if text]
            before = sum(r.before for r in ok.values())
            after = sum(r.after for r in ok.values())
            pct = ((before - after) / before * 100) if before else 0
            msg = tr("✓ {n} file · {before} → {after}", n=len(ok), before=core.human_size(before), after=core.human_size(after))
            msg += f" ({'−' if pct >= 0 else '+'}{abs(pct):.0f}%)"
            self._finish(msg, errors)

        self.run_batch(tr("Preparazione"), targets, lambda p: core.convert_image(p, opts), done, workers=self._workers(targets))

    # ------------------------------------------------------------ pagina: collage

    def _page_collage(self):
        outer, body, action = self._page_frame()
        box = self._section(body, outer, "Che cosa creare",
                            "«A coppie» crea un collage ogni 2 file nell'ordine della lista (es. fronte + retro). "
                            "«PDF» mette una foto per pagina. Usa ▲ ▼ per riordinare.")
        self._seg(box, ["Unico collage", "A coppie", "PDF"], self.cl["mode"], lambda v: self._sync_collage()).grid(row=0, column=0, sticky="ew")

        page = self.pdf_page = self._group(body, outer)
        box = self._section(page, page, "Pagine del PDF", "Le pagine A4 si girano da sole: verticali o orizzontali come la foto.")
        self._seg(box, list(core.PDF_PAGES), self.pdf["page"]).grid(row=0, column=0, sticky="ew")
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(row, text=tr("Margine"), font=F(12), text_color=TEXT).grid(row=0, column=0, padx=(0, 12))
        self._slider(row, self.pdf["margin"], 0, 40, "{:.0f} mm").grid(row=0, column=1, sticky="ew")
        box = self._section(page, page, "Peso del PDF")
        self._seg(box, list(core.PDF_WEIGHTS), self.pdf["weight"]).grid(row=0, column=0, sticky="ew")

        page = self.collage_page = self._group(body, outer)
        box = self._section(page, page, "Disposizione")
        self._seg(box, list(core.LAYOUTS), self.cl["layout"]).grid(row=0, column=0, columnspan=2, sticky="ew")
        box.grid_columnconfigure(1, weight=1)
        self._labeled(box, 1, "Colonne (griglia)", self._option(box, ["Auto", "1", "2", "3", "4", "5", "6"], self.cl["columns"], width=100))
        self._labeled(box, 2, "Adattamento", self._seg(box, list(core.FITS), self.cl["fit"]))

        box = self._section(page, page, "Spazi")
        box.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(box, text=tr("Spaziatura"), font=F(12), text_color=TEXT).grid(row=0, column=0, sticky="w", padx=(0, 12))
        self._slider(box, self.cl["spacing"], 0, 100, "{:.0f}px").grid(row=0, column=1, sticky="ew")
        ctk.CTkLabel(box, text=tr("Margine"), font=F(12), text_color=TEXT).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=(8, 0))
        self._slider(box, self.cl["margin"], 0, 100, "{:.0f}px").grid(row=1, column=1, sticky="ew", pady=(8, 0))

        box = self._section(page, page, "Sfondo")
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.grid(row=0, column=0, sticky="w")
        for color in ("#FFFFFF", "#000000", "#1A1D24", "#F3EDE2", "#E5E7EB"):
            ctk.CTkButton(row, text="", width=30, height=30, corner_radius=15, fg_color=color, hover_color=color,
                          border_width=1, border_color=BORDER, command=lambda c=color: self._set_bg(c)).pack(side="left", padx=3)
        ctk.CTkButton(row, text="…", width=30, height=30, corner_radius=15, fg_color=SURFACE_2, hover_color=BORDER,
                      text_color=TEXT, command=self._pick_bg).pack(side="left", padx=3)
        self.bg_swatch = ctk.CTkLabel(row, text=self.cl["bg"].get(), font=F(12), text_color=MUTED)
        self.bg_swatch.pack(side="left", padx=10)

        action.grid_columnconfigure(1, weight=1)
        self.collage_preview_btn = self._btn(action, tr("Anteprima"), self.preview_collage, height=44)
        place(self.collage_preview_btn, row=0, column=0, sticky="ew", padx=(0, 6))
        self.collage_btn = self._btn(action, tr("Crea collage"), self.run_collage, primary=True, height=44)
        self.collage_btn.grid(row=0, column=1, sticky="ew")
        self._sync_collage()
        return outer

    def _sync_collage(self):
        pdf = self.cl["mode"].get() == "PDF"
        show(self.pdf_page, pdf)
        show(self.collage_page, not pdf)
        show(self.collage_preview_btn, not pdf)
        self.collage_btn.configure(text=tr("Crea PDF") if pdf else tr("Crea collage"))
        self.collage_btn.grid(row=0, column=0 if pdf else 1, columnspan=2 if pdf else 1, sticky="ew")

    def _set_bg(self, c):
        self.cl["bg"].set(c)
        self.bg_swatch.configure(text=c)

    def _pick_bg(self):
        c = colorchooser.askcolor(color=self.cl["bg"].get(), title=tr("Colore sfondo"))[1]
        if c:
            self._set_bg(c)

    def _collage_kwargs(self):
        cols = self.cl["columns"].get()
        self.cfg["collage"] = {k: v.get() for k, v in self.cl.items()}
        self._save_cfg()
        return dict(layout=self.cl["layout"].get(), columns=0 if cols == "Auto" else int(cols),
                    spacing=int(self.cl["spacing"].get()), margin=int(self.cl["margin"].get()),
                    bg=self.cl["bg"].get(), fit=self.cl["fit"].get())

    def _collage_groups(self, targets):
        if self.cl["mode"].get() == "A coppie":
            return [targets[i:i + 2] for i in range(0, len(targets) - 1, 2)]
        return [targets]

    def preview_collage(self):
        targets = self._targets(minimum=2)
        if not targets:
            return
        group = self._collage_groups(targets)[0]
        kw = self._collage_kwargs()
        kw["max_cell"] = 700
        self._set_status(tr("Genero anteprima…"), MUTED)

        def job():
            img = core.build_collage(group, **kw)
            self.events.put(("call", lambda: self._show_image_window(img, tr("Anteprima collage"))))
            self.events.put(("call", lambda: self._set_status(tr("Anteprima pronta"), MUTED)))
        self.preview_pool.submit(self._guard(job))

    def _save_dialog(self, first, stem, ext, types):
        return filedialog.asksaveasfilename(title=tr("Salva con nome"), initialdir=os.path.dirname(first), filetypes=types, confirmoverwrite=False,
                                            initialfile=f"{stem}_{datetime.now():%Y%m%d_%H%M%S}{ext}", defaultextension=ext)

    def run_pdf(self):
        targets = self._targets()
        if not targets or self._is_busy():
            return
        page, margin, weight = (self.pdf[k].get() for k in ("page", "margin", "weight"))
        self.cfg["collage"] = {k: v.get() for k, v in self.cl.items()}
        self.cfg["pdf"] = {"page": page, "margin": int(margin), "weight": weight}
        self._save_cfg()
        dest = self._save_dialog(targets[0], tr("foto"), ".pdf", [("PDF", "*.pdf")])
        if not dest:
            return

        def on_page(number):
            if self.cancelled.is_set():
                raise Stopped
            self.events.put(("progress", ("PDF", number, len(targets))))

        def work(paths):
            return core.write_new(dest, core.build_pdf(paths, page, int(margin), weight, on_page))

        def done(results, errors):
            out = next(iter(results.values()), None)
            if out:
                self.last_output_dir = os.path.dirname(out)
                self._finish(tr("✓ {name} · {n} pagine · {size}", name=os.path.basename(out), n=len(targets),
                                size=core.human_size(os.path.getsize(out))), errors)
            else:
                self.skipped = 0
                self._finish(tr("PDF non creato") if errors else tr("Fermato: nessun PDF creato"), errors)

        self.run_batch("PDF", [targets], work, done, key=lambda _: "PDF", stoppable=True)

    def run_collage(self):
        if self.cl["mode"].get() == "PDF":
            self.run_pdf()
            return
        targets = self._targets(minimum=2)
        if not targets or self._is_busy():
            return
        groups = self._collage_groups(targets)
        paired = self.cl["mode"].get() == "A coppie"
        kw = self._collage_kwargs()
        if not paired:
            dest = self._save_dialog(groups[0][0], "collage", ".jpg", [("JPEG", "*.jpg"), ("PNG", "*.png")])
            if not dest:
                return
        else:
            dest = None

        def work(group):
            img = core.build_collage(group, **kw)
            if dest:
                return core.save_image(img, dest)
            stem = os.path.splitext(os.path.basename(group[0]))[0]
            return core.save_image(img, os.path.join(os.path.dirname(group[0]), f"{stem}_collage.jpg"))

        def done(results, errors):
            outs = [r for r in results.values() if r]
            if outs:
                self.last_output_dir = os.path.dirname(outs[0])
            leftover = tr(" · l'ultimo file è senza coppia") if paired and len(targets) % 2 else ""
            self._finish(tr("✓ {n} collage creati", n=len(outs)) + leftover, errors)

        self.run_batch("Collage", groups, work, done, key=lambda g: g[0], workers=COLLAGE_WORKERS)

    def _show_image_window(self, img, title):
        win = ctk.CTkToplevel(self)
        win.title(title)
        win.configure(fg_color=BG)
        sw, sh = self.winfo_screenwidth() * .8, self.winfo_screenheight() * .8
        view = img.copy()
        view.thumbnail((int(sw), int(sh)))
        cimg = ctk.CTkImage(light_image=view, dark_image=view, size=view.size)
        ctk.CTkLabel(win, image=cimg, text="").pack(padx=16, pady=16)
        ctk.CTkLabel(win, text=tr("{w} × {h} px (anteprima ridotta)", w=img.width, h=img.height), font=F(12), text_color=MUTED).pack(pady=(0, 12))
        win.after(100, win.lift)
        win.after(120, win.focus_force)

    # ------------------------------------------------------------ pagina: rinomina

    def _page_rename(self):
        outer, body, action = self._page_frame()
        box = self._section(body, outer, "Schema nome", "Clicca un segnaposto per inserirlo. {data} usa la data di scatto EXIF.")
        self.pattern_entry = self._entry(box, self.rn["pattern"])
        self.pattern_entry.grid(row=0, column=0, sticky="ew")
        chips = ctk.CTkFrame(box, fg_color="transparent")
        chips.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        for i, tok in enumerate(map(i18n.tokens, ("{nome}", "{n:03}", "{data}", "{ora}", "{cartella}", "{larghezza}x{altezza}"))):
            ctk.CTkButton(chips, text=tok, height=26, corner_radius=13, font=F(11), fg_color=SURFACE_2,
                          hover_color=BORDER, text_color=TEXT, command=lambda t=tok: self._insert_token(t)
                          ).grid(row=i // 3 + i // 5, column=0 if i == 5 else i % 3, columnspan=3 if i == 5 else 1,
                                 padx=2, pady=2, sticky="ew")
            chips.grid_columnconfigure(i % 3, weight=1)

        box = self._section(body, outer, "Opzioni")
        box.grid_columnconfigure(1, weight=1)
        self._labeled(box, 0, "Numero iniziale", self._entry(box, self.rn["start"], width=80))
        self._labeled(box, 1, "Trova", self._entry(box, self.rn["find"], width=180))
        self._labeled(box, 2, "Sostituisci con", self._entry(box, self.rn["replace"], width=180))
        self._labeled(box, 3, "Maiuscole", self._option(box, list(core.CASES), self.rn["case"], width=180))

        box = self._section(body, outer, "Anteprima")
        self.rename_preview = ctk.CTkTextbox(box, height=240, font=ctk.CTkFont(family="Consolas", size=12),
                                             fg_color=SURFACE_2, text_color=TEXT, corner_radius=8, wrap="none")
        self.rename_preview.grid(row=0, column=0, sticky="ew")

        action.grid_columnconfigure(1, weight=1)
        self.undo_btn = self._btn(action, tr("↶ Annulla"), self._undo_once, height=44, width=110)
        self.undo_btn.grid(row=0, column=0, padx=(0, 6))
        self._btn(action, tr("Rinomina"), self.run_rename, primary=True, height=44).grid(row=0, column=1, sticky="ew")
        return outer

    def _insert_token(self, tok):
        self.pattern_entry.insert("insert", tok)

    def _schedule_rename_preview(self):
        if getattr(self, "_rn_job", None):
            self.after_cancel(self._rn_job)
        self._rn_job = self.after(250, self._refresh_rename_preview)

    def _rename_planner(self, paths, batch=None):
        """Legge i campi adesso, sul thread della finestra; il piano si può calcolare altrove."""
        try:
            start = int(self.rn["start"].get() or 1)
        except ValueError:
            start = 1
        pattern, case, find, replace = (self.rn[k].get() for k in ("pattern", "case", "find", "replace"))
        return lambda: core.plan_rename(paths, pattern, start, case, find, replace, batch=batch)

    def _refresh_rename_preview(self):
        if not hasattr(self, "rename_preview") or self.current_page != "rename":
            return
        batch = self._targets(quiet=True)
        targets = batch[:40]
        self.rename_preview.configure(state="normal")
        self.rename_preview.delete("1.0", "end")
        if not targets:
            self.rename_preview.insert("end", tr("Aggiungi dei file per vedere l'anteprima."))
        else:
            try:
                for old, new in self._rename_planner(targets, batch)():
                    self.rename_preview.insert("end", f"{os.path.basename(old)}\n  → {os.path.basename(new)}\n")
                if len(batch) > len(targets):
                    self.rename_preview.insert("end", tr("… e altri {n} file", n=len(batch) - len(targets)))
            except Exception as e:
                self.rename_preview.insert("end", tr("Schema non valido: {e}", e=e))
        self.rename_preview.configure(state="disabled")

    def run_rename(self):
        targets = self._targets()
        if not targets or self._is_busy():
            return
        make_plan = self._rename_planner(targets)

        def done(results, errors):
            self._after_rename(next(iter(results.values()), None) or [], errors, tr(" · puoi annullare"))
            self._refresh_rename_preview()

        self.run_batch(tr("Rinomina"), [targets], lambda _: core.apply_rename(make_plan()), done, key=lambda _: tr("Rinomina"))

    def _after_rename(self, renamed, errors, how_to_undo):
        self._replace_paths(dict(renamed))
        if renamed:
            self.undo_stack.append(renamed)
            self.last_output_dir = os.path.dirname(renamed[0][1])
        self._finish(tr("✓ {n} file rinominati", n=len(renamed)) + how_to_undo if renamed else tr("Nessun nome cambiato"), errors)

    def _undo_once(self):
        """Un doppio clic annullerebbe due rinomine."""
        button = self.undo_btn
        button.configure(state="disabled")
        self.after(600, lambda: button.winfo_exists() and button.configure(state="normal"))
        self.undo_rename()

    def undo_rename(self):
        if not self.undo_stack:
            self._set_status(tr("Niente da annullare"), MUTED)
            return
        if self._is_busy():
            return
        batch = [(new, old) for old, new in self.undo_stack[-1] if os.path.exists(new)]
        try:
            reverted = core.apply_rename(batch)
        except OSError as e:
            messagebox.showerror(APP_NAME, tr("Annullamento non riuscito: {e}", e=e))
            return
        self.undo_stack.pop()
        self._replace_paths(dict(reverted))
        self._refresh_rename_preview()
        self._set_status(tr("↶ Ripristinati {n} nomi", n=len(reverted)), SUCCESS)

    # ------------------------------------------------------------ pagina: metadati

    def _page_meta(self):
        outer, body, action = self._page_frame()
        box = self._section(body, outer, "File selezionato")
        self.meta_box = ctk.CTkTextbox(box, height=280, font=F(12), fg_color=SURFACE_2, text_color=TEXT,
                                       corner_radius=8, wrap="word")
        self.meta_box.grid(row=0, column=0, sticky="ew")

        box = self._section(body, outer, "Pulizia", "JPG, PNG, WEBP e GIF: qualità identica, senza ricompressione. "
                                                    "Orientamento e profilo colore restano. "
                                                    "Utile prima di pubblicare o vendere online.")
        self._seg(box, ["Rimuovi tutti", "Solo GPS"], self.mt["mode"]).grid(row=0, column=0, sticky="ew")
        self._seg(box, ["Copia _clean", "Sovrascrivi"], self.mt["dest"]).grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self._btn(action, tr("Pulisci metadati"), self.run_strip, primary=True, height=44).grid(row=0, column=0, sticky="ew")
        return outer

    def _refresh_meta(self):
        if not hasattr(self, "meta_box") or self.current_page != "meta":
            return
        sel = self.tree.selection()
        path = sel[0] if sel else (self.files[0] if self.files else None)
        self._meta_token += 1
        token = self._meta_token
        if not path:
            self._show_meta(token, tr("Seleziona un file per vederne i metadati."))
            return

        def job():
            if token != self._meta_token:
                return
            try:
                text = "".join(f"{k}\n   {v}\n" for k, v in core.read_metadata(path))
            except Exception as e:
                text = tr("Impossibile leggere i metadati: {e}", e=e)
            self.events.put(("call", lambda: self._show_meta(token, text)))
        self.preview_pool.submit(job)

    def _show_meta(self, token, text):
        if token != self._meta_token:
            return
        self.meta_box.configure(state="normal")
        self.meta_box.delete("1.0", "end")
        self.meta_box.insert("end", text)
        self.meta_box.configure(state="disabled")

    def run_strip(self):
        targets = self._targets()
        if not targets or self._is_busy():
            return
        mode = "gps" if self.mt["mode"].get() == "Solo GPS" else "all"
        overwrite = self.mt["dest"].get() == "Sovrascrivi"
        if overwrite and not self._ask(
                tr("I metadati verranno tolti direttamente da {n} file, senza copia.\n\n"
                   "• Foto animate: si perde anche il video allegato.\n"
                   "• HEIC e AVIF: vengono ricompressi a qualità 95.\n\nContinuare?", n=len(targets))):
            return

        def work(path):
            if overwrite:
                return core.strip_metadata(path, mode)
            stem, ext = os.path.splitext(path)
            return core.strip_metadata(path, mode, f"{stem}_clean{ext}")

        def done(results, errors):
            outs = [r for r in results.values() if r]
            if outs:
                self.last_output_dir = os.path.dirname(outs[0])
            if overwrite:
                self._replace_paths({p: p for p in outs}, reload=True)
            self._refresh_meta()
            self._finish(tr("✓ Metadati rimossi da {n} file", n=len(outs)), errors)

        self.run_batch(tr("Pulizia metadati"), targets, work, done, workers=self._workers(targets))

    # ------------------------------------------------------------ pagina: impostazioni

    def _page_settings(self):
        outer, body, action = self._page_frame()
        box = self._section(body, outer, "Lingua")
        self._seg(box, list(i18n.LANGUAGES.values()), self.language_choice,
                  lambda name: self.after_idle(self._set_language, name)).grid(row=0, column=0, sticky="ew")

        box = self._section(body, outer, "OpenRouter (per Riconosci)",
                            "La chiave è salvata solo su questo PC, cifrata per il tuo utente Windows, in\n%APPDATA%\\Pixakeet\\settings.json")
        box.grid_columnconfigure(0, weight=1)
        self.key_entry = self._entry(box, self.st_key)
        self.key_entry.configure(show="•")
        self.key_entry.grid(row=0, column=0, sticky="ew")
        self._btn(box, "👁", self._toggle_key, width=36).grid(row=0, column=1, padx=(6, 0))
        ctk.CTkLabel(box, text=tr("Modello"), font=F(12), text_color=TEXT, anchor="w").grid(row=1, column=0, sticky="w", pady=(10, 4))
        self._entry(box, self.st_model).grid(row=2, column=0, columnspan=2, sticky="ew")
        self._btn(box, tr("Verifica chiave"), self._test_key).grid(row=3, column=0, sticky="w", pady=(10, 0))

        box = self._section(body, outer, "Analisi salvate", "I dati letti dall'AI restano su questo PC, cifrati, "
                            "per non inviare e pagare due volte la stessa foto.")
        self._btn(box, tr("Dimentica le analisi salvate"), self._forget).grid(row=0, column=0, sticky="w")

        box = self._section(body, outer, "Scorciatoie")
        tips = tr("Trascina file o cartelle nella finestra\nCtrl+O  aggiungi file\nCtrl+A  seleziona tutto\n"
                  "Canc  rimuovi dalla lista\nDoppio clic  apri il file\n"
                  "Ctrl+1…6  cambia pagina\nCtrl+Invio  pulsante principale\nAlt+↑ ↓  sposta nella lista\n\n"
                  "Le azioni lavorano sui file selezionati;\n"
                  "senza selezione, su tutta la lista.")
        ctk.CTkLabel(box, text=tips, font=F(12), text_color=MUTED, justify="left", anchor="w").grid(row=0, column=0, sticky="w")

        box = self._section(body, outer, "Informazioni")
        ctk.CTkLabel(box, text=f"{APP_NAME} {__version__}", font=F(12), text_color=MUTED, anchor="w").grid(row=0, column=0, sticky="w")
        self._btn(box, tr("Licenze"), self._open_licenses, height=32).grid(row=1, column=0, sticky="w", pady=(8, 0))

        self._btn(action, tr("Salva impostazioni"), self._save_settings, primary=True, height=44).grid(row=0, column=0, sticky="ew")
        return outer

    def _open_licenses(self):
        try:
            os.startfile(resource("THIRD-PARTY-NOTICES.txt"))
        except OSError as e:
            self._set_status(tr("✕ Licenze non aperte: {e}", e=e), DANGER)

    def _forget(self):
        if self._is_busy() or not self._ask(tr("Dimenticare tutti i dati letti dall'AI, correzioni comprese?\n"
                                            "Le foto e i loro nomi non cambiano.")):
            return
        try:
            count = self.memory.clear()
        except OSError as e:
            self._set_status(tr("✕ Analisi non eliminate: {e}", e=e), DANGER)
            return
        self.results.clear()
        self._set_status(tr("✓ Dimenticate {n} foto", n=count), SUCCESS)

    def _toggle_key(self):
        self.key_entry.configure(show="" if self.key_entry.cget("show") else "•")

    def _save_settings(self):
        self.cfg["api_key"] = self.st_key.get().strip()
        self.cfg["model"] = self.st_model.get().strip() or settings.DEFAULT_MODEL
        if self._save_cfg():
            self._set_status(tr("✓ Impostazioni salvate"), SUCCESS)

    def _test_key(self):
        key = self.st_key.get().strip()
        self._set_status(tr("Verifica in corso…"), MUTED)

        def job():
            usage = ai.test_key(key).get("usage")
            msg = tr("✓ Chiave valida") + (tr(" · utilizzo ${usage:.2f}", usage=usage) if isinstance(usage, (int, float)) else "")
            self.events.put(("call", lambda: self._set_status(msg, SUCCESS)))
        self.preview_pool.submit(self._guard(job))

    # ------------------------------------------------------------ coda file

    def add_files(self):
        exts = " ".join(f"*{e}" for e in sorted(core.INPUT_EXT))
        paths = filedialog.askopenfilenames(title=tr("Aggiungi foto"), filetypes=[(tr("Immagini"), exts), (tr("Tutti i file"), "*.*")])
        if paths:
            self.add_paths(paths)

    def add_folder(self):
        folder = filedialog.askdirectory(title=tr("Aggiungi cartella"))
        if folder:
            self.add_paths([folder])

    def _on_drop(self, event):
        self.add_paths(self.tk.splitlist(event.data))

    def add_paths(self, paths):
        recursive = self.recursive_var.get()
        if recursive != self.cfg.get("recursive"):
            self.cfg["recursive"] = recursive
            self._save_cfg()
        paths = [os.path.abspath(p) for p in paths]
        self._set_status(tr("Leggo i file…"), MUTED)

        def job():  # una cartella di rete o molto grande non deve bloccare la finestra
            found, failed = [], []
            for p in paths:
                try:
                    if os.path.isdir(p):
                        found += core.scan_folder(p, recursive)
                    elif core.is_image(p):
                        found.append(p)
                except OSError as e:
                    failed.append(f"{os.path.basename(p)}: {e.strerror or e}")
            self.events.put(("call", lambda: self._insert_files(found, failed)))
        self.pool.submit(self._guard(job))

    def _insert_files(self, found, failed):
        known = {os.path.normcase(p) for p in self.files}
        added = 0
        for f in found:
            key = os.path.normcase(f)
            if key in known:
                continue
            known.add(key)
            added += 1
            self.files.append(f)
            self.tree.insert("", "end", iid=f, text="  " + os.path.basename(f), values=("…", "", ""))
            self.pool.submit(self._load_thumb, f, self.lists_version)
        self._list_changed()
        if failed:
            self._set_status(tr("✕ Non leggibile: ") + "; ".join(failed[:3]), DANGER)
        else:
            self._set_status(tr("Aggiunti {n} file", n=added) if added else tr("Nessuna nuova immagine trovata"), MUTED)

    def _load_thumb(self, path, version):
        side = self.thumb_side
        try:
            info = core.image_info(path)
            im = core.open_image(path, (side - 2, side - 2))
            canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
            canvas.paste(im.convert("RGBA"), ((side - im.width) // 2, (side - im.height) // 2))
            self.events.put(("thumb", (path, canvas, info, version)))
        except Exception as e:
            self.events.put(("thumb", (path, None, {"format": "ERR", "size": (0, 0), "bytes": 0, "error": str(e)}, version)))

    def _apply_thumb(self, path, img, info, version):
        if not self.tree.exists(path):
            return
        if version != self.lists_version:  # letta prima di una rinomina: il nome può essere passato a un'altra foto
            self.pool.submit(self._load_thumb, path, self.lists_version)
            return
        self.info[path] = info
        self.tree.item(path, values=self._row_values(info))
        if img is not None:
            photo = ImageTk.PhotoImage(img)
            self.thumbs[path] = photo
            self.tree.item(path, image=photo)

    def _on_delete_key(self):
        if not self._typing():
            self.remove_selected()

    def remove_selected(self):
        selected = set(self.tree.selection())
        if not selected:
            return
        self.tree.delete(*selected)
        self.files = [p for p in self.files if p not in selected]
        for p in selected:
            self.thumbs.pop(p, None)
            self._forget_file(p)
        self._list_changed()
        self._show_preview(None)

    def _forget_file(self, path):
        """Lo stesso percorso può tornare con un'altra foto: i dati letti restano solo nelle analisi salvate."""
        for known in (self.info, self.results, self.digests):
            known.pop(path, None)

    def _typing(self):
        try:
            return self.focus_get().__class__.__name__ in ("Entry", "Text")
        except KeyError:  # il menu a tendina aperto non è un widget noto a tkinter
            return False

    def clear_files(self):
        self.tree.delete(*self.tree.get_children())
        self.files.clear()
        self.thumbs.clear()
        self.info.clear()
        self.results.clear()
        self.digests.clear()
        self._list_changed()
        self._show_preview(None)

    def move_selected(self, delta):
        selection = set(self.tree.selection())
        sel = [p for p in self.files if p in selection]
        if not sel:
            return
        order = sel if delta < 0 else list(reversed(sel))
        for p in order:
            i = self.files.index(p)
            j = i + delta
            if 0 <= j < len(self.files) and self.files[j] not in sel:
                self.files[i], self.files[j] = self.files[j], self.files[i]
                self.tree.move(p, "", j)
        self.tree.see(sel[0])
        self._list_changed()

    def _replace_paths(self, mapping, reload=False):
        """Aggiorna la lista dopo una rinomina o una sostituzione. Il lotto si applica tutto insieme:
        con nomi che scalano (1→2, 2→3) un file alla volta si scontrerebbe con il successivo.
        reload: il contenuto è cambiato, quindi miniatura e dati vanno riletti."""
        mapping = {old: new for old, new in mapping.items() if old in self.files and os.path.exists(new)}
        if not mapping:
            return
        self.lists_version += 1
        selected = {mapping.get(p, p) for p in self.tree.selection()}
        thumbs = {mapping.get(p, p): t for p, t in self.thumbs.items()}
        for known in (self.results, self.digests):
            known.update({new: known.pop(old) for old, new in mapping.items() if old in known})
        if reload:
            for new in mapping.values():
                self.digests.pop(new, None)
                if new in self.results:
                    self.pool.submit(self._guard(lambda path=new: self._renew_digest(path)))
        self.files = list(dict.fromkeys(mapping.get(p, p) for p in self.files))
        self.info = {mapping.get(p, p): i for p, i in self.info.items()}
        self.thumbs = thumbs
        self.tree.delete(*self.tree.get_children())
        self._fill_tree()
        self.tree.selection_set([p for p in self.files if p in selected])
        for new in mapping.values():
            if reload or new not in self.info:
                self.pool.submit(self._load_thumb, new, self.lists_version)
        self._refresh_counts()

    def _renew_digest(self, path):
        """Il contenuto è cambiato ma la foto è la stessa: i dati già letti e pagati valgono anche per il file nuovo."""
        digest = recognize.digest(path)

        def keep():
            if path in self.results:
                self.digests[path] = digest
                self.memory.adopt(digest, self.results[path])
                self._save_memory()
        self.events.put(("call", keep))

    def _fill_tree(self):
        for p in self.files:
            self.tree.insert("", "end", iid=p, text="  " + os.path.basename(p), image=self.thumbs.get(p, ""),
                             values=self._row_values(self.info.get(p)))

    def _row_values(self, info):
        if not info:
            return "…", "", ""
        w, h = info["size"]
        return info["format"], f"{w} × {h}" if w else tr("illeggibile"), core.human_size(info["bytes"]) if info["bytes"] else ""

    def _list_changed(self):
        self._refresh_counts()
        if self.current_page == "rename":
            self._schedule_rename_preview()
        elif self.current_page == "meta":
            self._refresh_meta()

    def _refresh_counts(self):
        n = len(self.files)
        total = sum(self.info.get(p, {}).get("bytes", 0) for p in self.files)
        self.count_label.configure(text=tr("{n} file · {size}", n=n, size=core.human_size(total)) if n else "")
        if n:
            self.empty.place_forget()
        else:
            self.empty.place(relx=.5, rely=.5, anchor="center")
        self._update_scope()

    def _update_scope(self):
        if not hasattr(self, "scope_label"):
            return
        n, s = len(self.files), len(self.tree.selection())
        if not n:
            text = ""
        elif s:
            text = tr("Le azioni si applicano ai {n} file selezionati", n=s) if s > 1 else tr("Le azioni si applicano al file selezionato")
        else:
            text = tr("Le azioni si applicano a tutti i {n} file (seleziona per limitarle)", n=n)
        self.scope_label.configure(text=text)
        if hasattr(self, "convert_btn"):
            count = s or n
            self.convert_btn.configure(text=tr("Prepara {n} file", n=count) if count else tr("Prepara"))

    def _targets(self, minimum=1, quiet=False):
        sel = set(self.tree.selection())
        targets = [p for p in self.files if p in sel] if sel else list(self.files)
        if len(targets) < minimum and not quiet:
            self._set_status(tr("Aggiungi dei file per iniziare") if not self.files else
                             tr("Servono almeno {n} file", n=minimum), DANGER)
            return []
        return targets

    def _on_select(self, _=None):
        self._update_scope()
        sel = self.tree.selection()
        self._show_preview(sel[0] if sel else None)
        if self.current_page == "meta":
            self._refresh_meta()
        elif self.current_page == "rename":
            self._schedule_rename_preview()

    def _show_preview(self, path):
        self._preview_token += 1
        token = self._preview_token
        if not path:
            self.preview.configure(image=self._blank, text=tr("Nessuna anteprima"))
            self.preview_info.configure(text="")
            return

        def job():
            if token != self._preview_token:  # nel frattempo è stato selezionato altro
                return
            img = core.open_image(path, PREVIEW_SIZE)
            self.events.put(("call", lambda: self._set_preview(token, path, img)))
        self.preview_pool.submit(self._guard(job))

    def _set_preview(self, token, path, img):
        if token != self._preview_token:
            return
        cimg = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
        self._preview_img = cimg
        self.preview.configure(image=cimg, text="")
        info = self.info.get(path) or {}
        lines = [os.path.basename(path), ""]
        if info.get("size"):
            w, h = info["size"]
            lines.append(f"{w} × {h} px  ·  {w * h / 1e6:.1f} MP")
            lines.append(f"{info['format']}  ·  {core.human_size(info['bytes'])}")
        lines += ["", os.path.dirname(path)]
        self.preview_info.configure(text="\n".join(lines))

    def _wrap_preview_info(self, width):
        room = width / ctk.ScalingTracker.get_widget_scaling(self) - PREVIEW_SIZE[0] - 48
        self.preview_info.configure(wraplength=max(120, int(room)))

    def _open_selected(self):
        sel = self.tree.selection()
        if sel:
            os.startfile(sel[0])

    def _open_output(self):
        if self.last_output_dir and os.path.isdir(self.last_output_dir):
            os.startfile(self.last_output_dir)

    # ------------------------------------------------------------ esecuzione in background

    def _guard(self, fn):
        def wrapped():
            try:
                fn()
            except Exception as e:
                message = f"✕ {e}"  # «e» non esiste più quando la lambda viene eseguita
                self.events.put(("call", lambda: self._set_status(message, DANGER)))
        return wrapped

    def _is_busy(self):
        if self.busy:
            self._set_status(tr("Attendi la fine dell'operazione in corso"), DANGER)
        elif self.review:
            self.review.lift()
        return self.busy or bool(self.review)

    def run_batch(self, title, items, work, done, key=lambda x: x, workers=1, stoppable=None):
        if self._is_busy():
            return
        self.busy = True
        self.cancelled.clear()
        self.last_output_dir = None
        show(self.open_btn, False)
        self.progress.set(0)
        total = len(items)
        if total > 1 if stoppable is None else stoppable:
            self.stop_btn.configure(state="normal", text=tr("Ferma"))
            show(self.stop_btn, True)
        self._set_status(f"{title}: 0 / {total}", MUTED)

        def runner():
            results, errors = {}, []
            lock = threading.Lock()
            count = [0]

            def one(item):
                if self.cancelled.is_set():
                    return
                k = key(item)
                try:
                    res = work(item)
                except Stopped:
                    return
                except Exception as e:
                    res = None
                    with lock:
                        errors.append(f"{os.path.basename(k)}: {e}")
                with lock:
                    results[k] = res
                    count[0] += 1
                    c = count[0]
                self.events.put(("progress", (title, c, total)))

            with ThreadPoolExecutor(max_workers=workers) as ex:
                list(ex.map(one, items))
            self.events.put(("done", (done, results, errors, total - count[0])))

        threading.Thread(target=runner, daemon=True).start()

    def _stop(self):
        self.cancelled.set()
        self.stop_btn.configure(state="disabled", text=tr("Mi fermo…"))

    def _pump_events(self):
        thumbs_changed = False
        try:
            for _ in range(200):  # a lotti, per lasciare respiro alla finestra
                kind, data = self.events.get_nowait()
                thumbs_changed |= kind == "thumb"
                try:
                    self._handle_event(kind, data)
                except Exception:
                    self.report_callback_exception(*sys.exc_info())
        except queue.Empty:
            pass
        finally:
            if thumbs_changed:
                self._refresh_counts()
            self.after(50, self._pump_events)

    def _handle_event(self, kind, data):
        if kind == "thumb":
            self._apply_thumb(*data)
        elif kind == "progress":
            title, count, total = data
            self.progress.set(count / total)
            self._set_status(f"{title}: {count} / {total}", MUTED)
        elif kind == "done":
            done, results, errors, self.skipped = data
            self.busy = False
            show(self.stop_btn, False)
            done(results, errors)
        elif kind == "call":
            data()

    def _finish(self, msg, errors):
        self.progress.set(1)
        if self.skipped:
            msg += tr("\nFermato: {n} non elaborati", n=self.skipped)
        if errors:
            msg += tr("\n⚠ {n} avvisi", n=len(errors))
            self._set_status(msg, DANGER)
            messagebox.showwarning(APP_NAME, tr("Alcuni file richiedono attenzione:\n\n") + "\n".join(errors[:12]) +
                                   (tr("\n… e altri {n}", n=len(errors) - 12) if len(errors) > 12 else ""))
        else:
            self._set_status(msg, SUCCESS)
        if self.last_output_dir:
            show(self.open_btn, True)

    def _set_status(self, text, color=MUTED):
        self.status.configure(text=text, text_color=color)
        self._mood("error" if color == DANGER else "work" if self.busy else "idle")

    # ------------------------------------------------------------ tema

    def _toggle_theme(self, value):
        mode = "dark" if value == tr("Scuro") else "light"
        ctk.set_appearance_mode(mode)
        self.cfg["appearance"] = mode
        self._save_cfg()
        self.after(50, self._style_tree)

    def _rescale_list(self):
        self._style_tree()
        self.lists_version += 1
        for path in self.files:
            self.pool.submit(self._load_thumb, path, self.lists_version)

    def _style_tree(self):
        """La lista è un controllo di ttk: a differenza degli altri non segue da sola la scala dello schermo."""
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        self.thumb_side = round(36 * scale)
        for column, width in (("#0", 200), ("fmt", 74), ("dim", 118), ("size", 82)):
            self.tree.column(column, width=round(width * scale), stretch=column == "#0")
        dark = ctk.get_appearance_mode() == "Dark"
        i = 1 if dark else 0
        bg, fg, head, sel = SURFACE[i], TEXT[i], SURFACE[i], ROW_SELECTED[i]
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Suite.Treeview", background=bg, fieldbackground=bg, foreground=fg, rowheight=round(42 * scale),
                        borderwidth=0, relief="flat", font=(FONT, -round(13 * scale)))
        style.map("Suite.Treeview", background=[("selected", sel)], foreground=[("selected", fg)])
        style.configure("Suite.Treeview.Heading", background=head, foreground=MUTED[i], relief="flat",
                        borderwidth=0, font=(FONT, -round(12 * scale), "bold"), padding=(round(8 * scale), round(8 * scale)))
        style.map("Suite.Treeview.Heading", background=[("active", SURFACE_2[i])])
        style.layout("Suite.Treeview", [("Suite.Treeview.treearea", {"sticky": "nswe"})])

    def _on_close(self):
        if self.busy and not messagebox.askyesno(
                APP_NAME, tr("C'è un'operazione in corso.\nInterromperla e chiudere? I file già elaborati restano.")):
            return
        self.cancelled.set()
        try:
            self.memory.save()  # analisi già pagate di una lettura interrotta
        except OSError:
            pass
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.preview_pool.shutdown(wait=False, cancel_futures=True)
        self.destroy()


def main():
    ctk.set_default_color_theme("blue")
    args = [a for a in sys.argv[1:] if os.path.exists(a)]
    app = App(args)
    atexit.register(app.memory.save)  # una foto in lettura mentre si chiude è già pagata: qui la risposta è arrivata
    app.mainloop()
