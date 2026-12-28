# Pixakeet

App desktop per Windows (Python, customtkinter, Pillow). Interfaccia in inglese (predefinito) e italiano; commenti, CHANGELOG e questo file in italiano; `README.md` in inglese e `README.it.md` in italiano, da aggiornare insieme.

## Comandi
- Prove: `.venv\Scripts\python -m pytest` (quelle di `test_ui.py` aprono la finestra vera, nascosta)
- Lint: `.venv\Scripts\python -m ruff check .`
- Exe e installer: `build.bat` → `dist\Pixakeet.exe` e `dist\Pixakeet-<versione>-windows-x64-setup.exe`

## Regole
- Le foto dell'utente possono essere copie uniche. Ogni scrittura passa da `core.write_new` (mai sovrascrive) o `core.replace_file` (atomica); mai `open(percorso, "wb")` su un file dell'utente.
- Le immagini dell'utente si aprono solo con `core.open_raw` / `core.open_image`, che limitano i decoder ammessi.
- Su Windows un file aperto non si può rinominare né eliminare: letture brevi (miniature, anteprime, dati), rinomine ed eliminazioni passano da `core.FILE_LOCK`. Conversione e pulizia leggono senza blocco: `App.busy` impedisce che parta una rinomina nel frattempo.
- Prima di salvare con Pillow svuotare `img.info`: alcuni encoder copiano da lì commenti, XMP ed EXIF.
- `ui.py`: i thread di lavoro non toccano i widget, passano da `self.events`. Dentro `except ... as e` non usare `e` in una lambda differita.
- Solo `ui.py` e `ui_recognize.py` conoscono l'interfaccia; gli altri moduli (tranne `theme.py`) non importano né loro né tkinter.
- Un originale non si elimina mai con `os.remove`: passa da `trash.send`, che rifiuta dove Windows cancellerebbe per sempre. Nei test è finto (`conftest.py`), tranne con il marcatore `real_trash`.
- I file dell'utente prendono il nome proposto dall'AI solo dopo la conferma in `ReviewWindow` (i collage PSA sono file nuovi e non ci passano).
- Ogni testo visibile passa da `i18n.tr`: il testo italiano è la chiave e quello inglese sta in `i18n.EN` (`test_i18n.py` segnala i mancanti). Le etichette italiane (formati, modalità, proporzioni) sono anche i valori salvati in `settings.json` e nelle ricette, in qualsiasi lingua: cambiarle fa perdere le scelte dell'utente.
- Cambiare lingua ricostruisce la finestra: lo stato da conservare nasce in `_init_options` / `_init_recognize`, non nelle pagine.
- Per mostrare e nascondere un controllo usa `theme.place` / `theme.show`, mai `grid_remove`: customtkinter lo rimette in griglia quando cambia la scala.
- `settings.OLD_PATH` è la cartella di Photo Suite: si legge soltanto.
- Immagini in `assets/`: si modificano le sorgenti in `assets/brand/` e si rilancia `render.py`. La mascotte nasce dallo scheletro comune agli altri progetti: si adatta, non si ridisegna.
- Nei test le impostazioni vanno deviate su una cartella temporanea (vedi `window` in `test_ui.py`).
- L'exe non deve contenere codice GPL: la libheif di pip porta x265, quindi `Pixakeet.spec` la sostituisce con quella di `tools/libheif` (Kvazaar, scrive solo 8 bit). Un componente nuovo va aggiunto in `tools/notices.py`, che ferma la build se manca. A ogni release si allega `vendor/libheif/libheif-*-sources.zip`.
- L'installer svuota `_internal` a ogni aggiornamento: per questo la cartella è fissa e `/D=` viene ignorato. Con l'app aperta si ferma, non la chiude.
- Versione in `pixakeet/__init__.py`; ogni modifica visibile va in `CHANGELOG.md` e, se cambia l'uso, nei due README.
