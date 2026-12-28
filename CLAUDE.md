# Photo Suite

App desktop per Windows (Python, customtkinter, Pillow). Interfaccia, messaggi e documenti sono in italiano.

## Comandi
- Prove: `.venv\Scripts\python -m pytest` (quelle di `test_ui.py` aprono la finestra vera, nascosta)
- Lint: `.venv\Scripts\python -m ruff check .`
- Exe: `build.bat` → `dist\PhotoSuite.exe`

## Regole
- Le foto dell'utente possono essere copie uniche. Ogni scrittura passa da `core.write_new` (mai sovrascrive) o `core.replace_file` (atomica); mai `open(percorso, "wb")` su un file dell'utente.
- Le immagini si aprono solo con `core.open_raw` / `core.open_image`, che limitano i decoder ammessi.
- Su Windows un file aperto non si può rinominare né eliminare: letture brevi (miniature, anteprime, dati), rinomine ed eliminazioni passano da `core.FILE_LOCK`. Conversione e pulizia leggono senza blocco: `App.busy` impedisce che parta una rinomina nel frattempo.
- Prima di salvare con Pillow svuotare `img.info`: alcuni encoder copiano da lì commenti, XMP ed EXIF.
- `ui.py`: i thread di lavoro non toccano i widget, passano da `self.events`. Dentro `except ... as e` non usare `e` in una lambda differita.
- `core.py`, `metadata.py`, `ai.py` e `settings.py` non importano `ui.py`.
- Nei test le impostazioni vanno deviate su una cartella temporanea (vedi `window` in `test_ui.py`).
- Versione in `photo_suite/__init__.py`; ogni modifica visibile va in `CHANGELOG.md` e, se cambia l'uso, in `README.md`.
