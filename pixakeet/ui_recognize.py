"""Pagina «Riconosci» e finestra in cui si controllano i nomi proposti dall'AI prima di usarli."""
import copy
import os
from tkinter import messagebox, ttk

import customtkinter as ctk

from . import ai, core, i18n, recognize, settings
from .i18n import tr
from .theme import ACCENT, BG, BORDER, DANGER, MARK, MUTED, SURFACE, SURFACE_2, TEXT, F, place, show

APP_NAME = "Pixakeet"
SIDES = {"Fronte": "front", "Retro": "back"}


class RecognizePage:
    """Parte di App: usa i suoi widget di base, la lista dei file e run_batch."""

    def _init_recognize(self):
        saved = settings.merge(self.cfg["recognize"], {
            "kind": "psa", "subject": "", "fields": "", "patterns": {}, "spacing": 0,
        }, {"kind": (*recognize.KINDS, "custom"), "spacing": range(61)})
        self.rc_patterns = {k: v for k, v in saved["patterns"].items() if isinstance(v, str)}
        self.rc_labels = {k.label: k.key for k in recognize.KINDS.values()} | {recognize.CUSTOM_LABEL: "custom"}
        self.rc = {"kind": ctk.StringVar(value=next(n for n, k in self.rc_labels.items() if k == saved["kind"])),
                   "subject": ctk.StringVar(value=saved["subject"]), "fields": ctk.StringVar(value=saved["fields"]),
                   "pattern": ctk.StringVar()}
        self.psa_spacing = ctk.IntVar(value=saved["spacing"])
        self._rc_shown = None

    def _page_recognize(self):
        outer, body, action = self._page_frame()
        box = self._section(body, outer, "Che cosa c'è nelle foto")
        self._option(box, list(self.rc_labels), self.rc["kind"], lambda v: self._sync_recognize(), width=330).grid(
            row=0, column=0, sticky="ew")
        self.rc_hint = ctk.CTkLabel(box, text="", font=F(12), text_color=MUTED, anchor="w", justify="left", wraplength=330)
        self.rc_hint.grid(row=1, column=0, sticky="ew", pady=(6, 0))

        self.rc_custom = self._group(body, outer)
        box = self._section(self.rc_custom, self.rc_custom, "La tua scheda", "Esempio: «copertina di un libro» e «titolo, autore, anno».")
        for row, (label, key) in enumerate((("Nelle foto c'è", "subject"), ("Dati da leggere, separati da virgole", "fields"))):
            ctk.CTkLabel(box, text=tr(label), font=F(12), text_color=TEXT, anchor="w").grid(row=row * 2, column=0, sticky="w", pady=(4, 2))
            self._entry(box, self.rc[key]).grid(row=row * 2 + 1, column=0, sticky="ew")

        self.rc_naming = self._group(body, outer)
        box = self._section(self.rc_naming, self.rc_naming, "Nome del file", "Un dato che manca sparisce dal nome. "
                            "{originale} è il nome di adesso.")
        self._entry(box, self.rc["pattern"]).grid(row=0, column=0, sticky="ew")
        self.rc_tokens = ctk.CTkLabel(box, text="", font=F(12), text_color=TEXT, anchor="w", justify="left", wraplength=330)
        self.rc_tokens.grid(row=1, column=0, sticky="ew", pady=(6, 0))

        self.rc_psa = self._group(body, outer)
        box = self._section(self.rc_psa, self.rc_psa, "Nomi e collage", "Foto: Nome_Numero_XXX_front / _back\n"
                            "Collage fronte | retro: Nome_Numero_Seriale.jpg")
        box.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(box, text=tr("Spaziatura"), font=F(12), text_color=TEXT).grid(row=0, column=0, sticky="w", padx=(0, 12))
        self._slider(box, self.psa_spacing, 0, 60, "{:.0f}px").grid(row=0, column=1, sticky="ew")

        box = self._section(body, outer, "Dati letti", "Le foto vengono inviate a OpenRouter, ridotte e senza metadati. "
                            "Quelle già lette non si inviano di nuovo.")
        self.rc_box = ctk.CTkTextbox(box, height=200, font=ctk.CTkFont(family="Consolas", size=12),
                                     fg_color=SURFACE_2, text_color=TEXT, corner_radius=8, wrap="none")
        self.rc_box.grid(row=0, column=0, sticky="ew")

        self._btn(action, tr("1 · Leggi"), lambda: self.run_recognize("analyze"), height=44, width=90).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.rc_rename_btn = self._btn(action, tr("2 · Rinomina…"), lambda: self.run_recognize("rename"), primary=True, height=44, width=120)
        self.rc_rename_btn.grid(row=0, column=1, sticky="ew", padx=4)
        self.rc_collage_btn = self._btn(action, tr("3 · Collage"), lambda: self.run_recognize("collage"), height=44, width=100)
        place(self.rc_collage_btn, row=0, column=2, sticky="ew", padx=(4, 0))
        action.grid_columnconfigure((0, 1, 2), weight=1)
        self._sync_recognize()
        return outer

    # ------------------------------------------------------------ scheda scelta

    def _kind_key(self):
        return self.rc_labels[self.rc["kind"].get()]

    def _kind(self):
        """La scheda scelta; per quella dell'utente può sollevare ValueError."""
        key = self._kind_key()
        return recognize.KINDS.get(key) or recognize.custom(self.rc["subject"].get(), self.rc["fields"].get())

    def _sync_recognize(self):
        key = self._kind_key()
        self._keep_pattern()
        self._rc_shown = key
        paired = key == "psa"
        for frame, visible in ((self.rc_custom, key == "custom"), (self.rc_naming, not paired), (self.rc_psa, paired)):
            show(frame, visible)
        show(self.rc_collage_btn, paired)
        self.rc_collage_btn.master.grid_columnconfigure(2, weight=int(paired))
        kind = recognize.KINDS.get(key)
        self.rc_hint.configure(text=tr(kind.hint if kind else "Decidi tu che cosa leggere e come usarlo nel nome."))
        if not paired:
            default = kind.pattern if kind else ""
            pattern = self.rc_patterns.get(key, default)
            self.rc["pattern"].set(i18n.tokens(pattern) if kind else pattern)  # i dati della scheda propria li chiama l'utente
            self.rc_tokens.configure(text=tr("Puoi usare: ") + i18n.tokens(" ".join(f"{{{k}}}" for k, _ in kind.fields)) if kind else
                                     tr("Vuoto: tutti i tuoi dati in fila. Altrimenti scrivili tra graffe, es. {autore}_{titolo}"))
        self._render_recognized()

    def _keep_pattern(self):
        if self._rc_shown and self._rc_shown != "psa":
            self.rc_patterns[self._rc_shown] = self.rc["pattern"].get().strip()

    def _save_recognize(self):
        self._keep_pattern()
        self.cfg["recognize"] = {"kind": self._kind_key(), "subject": self.rc["subject"].get(), "fields": self.rc["fields"].get(),
                                 "patterns": dict(self.rc_patterns), "spacing": int(self.psa_spacing.get())}
        self._save_cfg()

    def _results_for(self, kind, paths):
        return {p: self.results[p][kind.signature] for p in paths if kind.signature in self.results.get(p, {})}

    def _render_recognized(self):
        try:
            kind = self._kind()
            shown = self._results_for(kind, self.files)
        except ValueError:
            shown = {}
        self.rc_box.configure(state="normal")
        self.rc_box.delete("1.0", "end")
        for path, info in shown.items():
            values = " · ".join(info.get(k) or "?" for k, _ in kind.fields)
            side = {"front": tr("fronte · "), "back": tr("retro · ")}.get(info.get("side"), "")
            self.rc_box.insert("end", f"{os.path.basename(path)[:44]}\n  {side}{values}\n")
        if not shown:
            self.rc_box.insert("end", tr("Nessuna foto letta con questa scheda."))
        self.rc_box.configure(state="disabled")

    # ------------------------------------------------------------ azioni

    def run_recognize(self, step):
        targets = self._targets()
        if not targets or self._is_busy():
            return
        try:
            kind = self._kind()
        except ValueError as e:
            self._set_status(f"✕ {e}", DANGER)
            return
        self._save_recognize()
        known = self._results_for(kind, targets)
        missing = [p for p in targets if p not in known]
        again = step == "analyze" and not missing
        if again:
            if not self._ask(tr("Le {n} foto scelte sono già state lette.\nInviarle di nuovo all'AI? "
                                "I dati attuali, correzioni comprese, verranno sostituiti.", n=len(targets))):
                return
            missing = targets
        key, model = self.cfg.get("api_key"), self.cfg.get("model")
        no_key = []
        pattern = self.rc["pattern"].get().strip()  # adesso: durante la lettura si può cambiare scheda

        def read(path):
            digest = recognize.digest(path)
            info = None if again else self.memory.get(digest, kind)
            if info is None:
                if not key:
                    no_key.append(path)
                    return None
                info = ai.analyze(path, key, model, kind.question, kind.parse)
                self.memory.put(digest, kind, info)
            return digest, info

        def after_reading(results, errors):
            listed = set(self.files)  # un file tolto durante la lettura non va né ricordato né rinominato
            for path, (digest, info) in ((p, r) for p, r in results.items() if r and p in listed):
                self.digests[path] = digest
                self.results.setdefault(path, {})[kind.signature] = info
            errors = errors + self._save_memory()
            if no_key:
                errors.append(tr("{n} foto non lette: serve la chiave API OpenRouter, in Impostazioni", n=len(no_key)))
            self._render_recognized()
            ready = self._results_for(kind, [p for p in targets if p in listed])
            if step == "analyze" or not ready or self.skipped:
                self._finish(tr("✓ {n} foto lette", n=sum(1 for r in results.values() if r)), errors)
            elif step == "rename":
                self._review(kind, ready, pattern, errors)
            else:
                self._psa_collage(ready, errors)

        if missing and not key and not os.path.exists(self.memory.path):
            messagebox.showwarning(APP_NAME, tr("Inserisci la chiave API OpenRouter in Impostazioni."))
            self.show_page("settings")
        elif missing:
            self.run_batch(tr("Lettura AI"), missing, read, after_reading, workers=4)
        else:
            self.skipped = 0
            after_reading({}, [])

    def _save_memory(self):
        """Salva le analisi; restituisce gli avvisi da mostrare insieme all'esito."""
        try:
            self.memory.save()
        except OSError as e:
            return [tr("✕ Analisi non salvate: {e}", e=e)]
        return []

    def _review(self, kind, ready, pattern, errors):
        self._finish(tr("Controlla i nomi prima di rinominare"), errors)
        self._mood("ask")
        self.review = ReviewWindow(self, kind, ready, pattern, self._apply_review)

    def _apply_review(self, kind, results, plan):
        """results: dati corretti dall'utente. plan: rinomine confermate, vuoto se vuole solo correggere."""
        for path, info in results.items():
            if self.results.get(path, {}).get(kind.signature) != info:
                self.results.setdefault(path, {})[kind.signature] = info
                if path in self.digests:
                    self.memory.put(self.digests[path], kind, info)
        warnings = self._save_memory()
        self._render_recognized()
        if not plan:
            self._set_status(*(warnings[0], DANGER) if warnings else (tr("Correzioni salvate, nessun file rinominato"), MUTED))
            return

        def done(renamed, errors):
            self._after_rename(next(iter(renamed.values()), None) or [], warnings + errors, tr(" (annullabile da «Rinomina»)"))
            self._render_recognized()

        self.run_batch(tr("Rinomina"), [plan], core.apply_rename, done, key=lambda _: tr("Rinomina"))

    def _psa_collage(self, ready, prev_errors):
        groups = ai.group_cards(ready)
        cards = [c for c in groups if c["front"] and c["back"]]
        unpaired = len(groups) - len(cards)
        if not cards:
            self._finish(tr("Nessuna coppia fronte/retro trovata"), prev_errors)
            return
        spacing = int(self.psa_spacing.get())

        def work(card):
            img = core.build_collage([card["front"], card["back"]], layout="Orizzontale", spacing=spacing,
                                     margin=spacing, bg="#FFFFFF", fit="Adatta", max_cell=3000)
            path = os.path.join(os.path.dirname(card["front"]), ai.collage_name(card["info"]))
            return core.save_image(img, path, quality=95)

        def done(results, errors):
            outs = [r for r in results.values() if r]
            if outs:
                self.last_output_dir = os.path.dirname(outs[0])
            msg = tr("✓ {n} collage creati", n=len(outs))
            if unpaired:
                msg += tr(" · {n} file senza coppia", n=unpaired)
            self._finish(msg, prev_errors + errors)

        self.run_batch("Collage", cards, work, done, key=lambda c: c["front"])


class ReviewWindow(ctk.CTkToplevel):
    """Elenco «nome di adesso → nome nuovo» con la foto e i dati modificabili. Nulla cambia sul disco
    finché non si conferma."""

    def __init__(self, app, kind, results, pattern, on_confirm):
        super().__init__(app)
        self.app, self.kind, self.pattern, self.on_confirm = app, kind, pattern, on_confirm
        self.results = copy.deepcopy(results)
        self._group()
        # Le coppie di partenza restano tali anche mentre si riscrive il seriale che le unisce.
        self.pairs = {path: members for path, (members, _) in self.cards.items() if len(members) > 1}
        self.members = []  # i file a cui si applica la correzione in corso
        self.skip = set()
        self.plan = []
        self.current = None
        self._loading = False
        self._job = None
        self._token = 0

        self.title(tr("Controlla i nomi"))
        self.configure(fg_color=BG)
        self.geometry("1060x680")
        self.minsize(900, 600)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(16, 8))
        ctk.CTkLabel(head, text=tr("Controlla i nomi"), font=F(20, "bold"), text_color=TEXT).pack(anchor="w")
        ctk.CTkLabel(head, text=tr("L'AI può sbagliare a leggere. Scegli una riga, confronta con la foto e correggi i dati: il nome si aggiorna. "
                                "⚠ indica un dato non letto."), font=F(12), text_color=MUTED).pack(anchor="w")

        card = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=14, border_width=1, border_color=BORDER)
        card.grid(row=1, column=0, sticky="nsew", padx=(20, 10))
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(card, columns=("new",), selectmode="browse", style="Suite.Treeview")
        self.tree.heading("#0", text=tr("Nome di adesso"), anchor="w")
        self.tree.heading("new", text=tr("Nome nuovo"), anchor="w")
        scale = ctk.ScalingTracker.get_widget_scaling(app)
        self.tree.column("#0", width=round(230 * scale))
        self.tree.column("new", width=round(320 * scale))
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
        bar = ctk.CTkScrollbar(card, command=self.tree.yview)
        bar.grid(row=0, column=1, sticky="ns", pady=8, padx=(0, 4))
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        for path in results:
            self.tree.insert("", "end", iid=path, text="  " + os.path.basename(path), image=app.thumbs.get(path, ""))

        side = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=14, border_width=1, border_color=BORDER, width=360)
        side.grid(row=1, column=1, sticky="ns", padx=(0, 20))
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(1, weight=1)
        self.photo = ctk.CTkLabel(side, text="", width=330, height=240, font=F(12), text_color=MUTED)
        self.photo.grid(row=0, column=0, padx=14, pady=(14, 8))
        form = ctk.CTkScrollableFrame(side, fg_color="transparent", scrollbar_button_color=BORDER)
        form.grid(row=1, column=0, sticky="nsew", padx=4)
        form.grid_columnconfigure(1, weight=1)
        self.vars = {}
        row = 0
        if kind.paired:
            self.side_var = ctk.StringVar(value="Fronte")
            app._seg(form, list(SIDES), self.side_var, self._set_side).grid(row=0, column=0, columnspan=2, sticky="ew", padx=6, pady=(0, 6))
            row = 1
        for key, label in kind.fields:
            self.vars[key] = ctk.StringVar()
            ctk.CTkLabel(form, text=tr(label), font=F(12), text_color=TEXT, anchor="w").grid(row=row, column=0, sticky="w", padx=(6, 8), pady=3)
            app._entry(form, self.vars[key]).grid(row=row, column=1, sticky="ew", padx=(0, 6), pady=3)
            self.vars[key].trace_add("write", lambda *_, k=key: self._edited(k))
            row += 1

        def check(text, var, command=None):
            return ctk.CTkCheckBox(side, text=text, variable=var, command=command, font=F(12), text_color=TEXT,
                                   checkbox_width=18, checkbox_height=18, fg_color=MARK, hover_color=MARK)
        self.together = ctk.BooleanVar(value=True)  # spento: per separare due foto che l'AI ha unito per errore
        self.together_box = check(tr("Correggi anche l'altra faccia"), self.together)
        self.together_box.home = dict(row=2, column=0, sticky="w", padx=14, pady=(8, 0))
        self.include = ctk.BooleanVar(value=True)
        check(tr("Rinomina questo file"), self.include, self._toggle_skip).grid(row=3, column=0, sticky="w", padx=14, pady=(8, 12))

        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.grid(row=2, column=0, columnspan=2, sticky="ew", padx=20, pady=16)
        foot.grid_columnconfigure(0, weight=1)
        self.note = ctk.CTkLabel(foot, text="", font=F(12), text_color=MUTED, anchor="w")
        self.note.grid(row=0, column=0, sticky="ew")
        app._btn(foot, tr("Annulla"), self.close, height=40).grid(row=0, column=1, padx=4)
        app._btn(foot, tr("Salva solo le correzioni"), lambda: self.confirm(rename=False), height=40).grid(row=0, column=2, padx=4)
        self.ok = app._btn(foot, tr("Rinomina"), self.confirm, primary=True, height=40, width=150)
        self.ok.grid(row=0, column=3, padx=(4, 0))

        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        self.bind("<Control-Return>", lambda e: self.confirm())
        self.refresh()
        self.tree.selection_set(next(iter(results)))
        self._focus_job = self.after(150, self._take_focus)

    def _take_focus(self):
        """Finché si controllano i nomi, la finestra principale non deve cambiare la lista."""
        try:
            self.transient(self.app)
            self.lift()
            self.grab_set()
            self.focus_force()
        except Exception:
            pass  # finestra nascosta o già chiusa

    # ------------------------------------------------------------ dati

    def _group(self):
        """self.cards: {file: (i file della stessa carta, i suoi dati)}"""
        self.cards = {path: ([path], info) for path, info in self.results.items()}
        if self.kind.paired:
            for card in ai.group_cards(self.results):
                members = [p for p in (card["front"], card["back"]) if p]
                self.cards.update(dict.fromkeys(members, (members, card["info"])))

    def _on_select(self, _=None):
        selection = self.tree.selection()
        if not selection:
            return
        if self._job:
            self.refresh()
        self.current = selection[0]
        members, info = self.cards[self.current]
        self.members = self.pairs.get(self.current, members)
        self._loading = True
        for key, var in self.vars.items():
            var.set(info.get(key) or "")
        if self.kind.paired:
            self.side_var.set("Retro" if self.results[self.current]["side"] == "back" else "Fronte")
        self.together.set(True)
        show(self.together_box, len(self.members) > 1)
        self.include.set(self.current not in self.skip)
        self._loading = False
        self._load_photo(self.current)

    def _edited(self, key):
        if self._loading or not self.current:
            return
        value = self.kind.clean(key, self.vars[key].get())
        if not self.together.get():
            for path in self.members:
                self.pairs.pop(path, None)
        for path in self.members if self.together.get() else [self.current]:
            self.results[path] = self.results[path] | {key: value}
        self._schedule()

    def _set_side(self, label):
        if self.current:
            self.results[self.current] = self.results[self.current] | {"side": SIDES[label]}
            self._schedule()

    def _toggle_skip(self):
        if self.current:
            (self.skip.discard if self.include.get() else self.skip.add)(self.current)
            self._schedule()

    def _schedule(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(150, self.refresh)

    def refresh(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        self._group()
        try:
            self.plan = [(old, new) for old, new in recognize.plan(self.kind, self.results, self.pattern, self.skip) if old != new]
        except (OSError, ValueError) as e:
            self.plan = []
            self.note.configure(text=f"✕ {e}", text_color=DANGER)
            self.ok.configure(state="disabled", fg_color=SURFACE_2)
            return
        names = {old: os.path.basename(new) for old, new in self.plan}
        doubtful = 0
        for path in self.results:
            if path in self.skip:
                text = tr("— resta com'è")
            else:
                gaps = recognize.missing(self.kind, self.cards[path][1], self.pattern)
                doubtful += bool(gaps)
                text = ("⚠ " if gaps else "") + names.get(path, tr("— resta com'è"))
            self.tree.set(path, "new", text)
        n = len(self.plan)
        self.ok.configure(text=tr("Rinomina {n} file", n=n) if n else tr("Rinomina"), state="normal" if n else "disabled",
                          fg_color=ACCENT if n else SURFACE_2)
        self.note.configure(text=tr("⚠ {n} da controllare", n=doubtful) if doubtful else "", text_color=MUTED)

    # ------------------------------------------------------------ foto e chiusura

    def _load_photo(self, path):
        self._token += 1
        token = self._token

        def job():
            if token != self._token:
                return
            try:
                img = core.open_image(path, (330, 240))
            except Exception:
                img = None
            self.app.events.put(("call", lambda: self._show_photo(token, img)))
        self.photo.configure(image=self.app._blank, text="")  # mai la foto di un'altra riga accanto a questi dati
        self.app.preview_pool.submit(job)

    def _show_photo(self, token, img):
        if token == self._token and self.winfo_exists():
            self._image = ctk.CTkImage(img, img, size=img.size) if img else self.app._blank
            self.photo.configure(image=self._image, text="" if img else tr("Foto non leggibile"))

    def confirm(self, rename=True):
        self.refresh()
        plan = self.plan if rename else []
        if rename and not plan:
            return
        self.close(silent=True)
        self.on_confirm(self.kind, self.results, plan)

    def close(self, silent=False):
        self._token += 1
        for job in filter(None, (self._job, self._focus_job)):
            self.after_cancel(job)
        self.app.review = None
        self.grab_release()
        self.destroy()
        if not silent:
            self.app._set_status(tr("Nessun file rinominato"), MUTED)
