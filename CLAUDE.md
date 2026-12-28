# Pixakeet

App desktop per Windows (Python, customtkinter, Pillow). Interfaccia, messaggi e documenti sono in italiano.

## Comandi
- Prove: `.venv\Scripts\python -m pytest` (quelle di `test_ui.py` aprono la finestra vera, nascosta)
- Lint: `.venv\Scripts\python -m ruff check .`
- Exe: `build.bat` → `dist\Pixakeet.exe`

## Regole
- Le foto dell'utente possono essere copie uniche. Ogni scrittura passa da `core.write_new` (mai sovrascrive) o `core.replace_file` (atomica); mai `open(percorso, "wb")` su un file dell'utente.
- Le immagini dell'utente si aprono solo con `core.open_raw` / `core.open_image`, che limitano i decoder ammessi.
- Su Windows un file aperto non si può rinominare né eliminare: letture brevi (miniature, anteprime, dati), rinomine ed eliminazioni passano da `core.FILE_LOCK`. Conversione e pulizia leggono senza blocco: `App.busy` impedisce che parta una rinomina nel frattempo.
- Prima di salvare con Pillow svuotare `img.info`: alcuni encoder copiano da lì commenti, XMP ed EXIF.
- `ui.py`: i thread di lavoro non toccano i widget, passano da `self.events`. Dentro `except ... as e` non usare `e` in una lambda differita.
- Solo `ui.py` e `ui_recognize.py` conoscono l'interfaccia; gli altri moduli (tranne `theme.py`) non importano né loro né tkinter.
- Un originale non si elimina mai con `os.remove`: passa da `trash.send`, che rifiuta dove Windows cancellerebbe per sempre. Nei test è finto (`conftest.py`), tranne con il marcatore `real_trash`.
- I file dell'utente prendono il nome proposto dall'AI solo dopo la conferma in `ReviewWindow` (i collage PSA sono file nuovi e non ci passano).
- Le etichette italiane (formati, modalità, proporzioni) sono anche i valori salvati in `settings.json` e nelle ricette: cambiarle fa perdere le scelte dell'utente.
- `settings.OLD_PATH` è la cartella di Photo Suite: si legge soltanto.
- Immagini in `assets/`: si modificano le sorgenti in `assets/brand/` e si rilancia `render.py`. La mascotte nasce dallo scheletro comune agli altri progetti: si adatta, non si ridisegna.
- Nei test le impostazioni vanno deviate su una cartella temporanea (vedi `window` in `test_ui.py`).
- Versione in `pixakeet/__init__.py`; ogni modifica visibile va in `CHANGELOG.md` e, se cambia l'uso, in `README.md`.
