"""Lingua dell'interfaccia: inglese predefinito, italiano a scelta.

Il testo italiano fa da chiave e resta il valore usato nel codice, in settings.json e nelle ricette:
si traduce solo ciò che si legge, così cambiare lingua non fa perdere nessuna scelta."""
import re

LANGUAGES = {"en": "English", "it": "Italiano"}
DEFAULT = "en"
_language = DEFAULT

# Segnaposto inglesi dei nomi di file. Quelli italiani valgono in entrambe le lingue.
TOKENS = {"name": "nome", "date": "data", "time": "ora", "folder": "cartella", "width": "larghezza", "height": "altezza",
          "original": "originale", "title": "titolo", "brand": "marca", "color": "colore", "size": "misura",
          "issuer": "emittente", "type": "tipo", "total": "totale"}


def use(language):
    global _language
    _language = language if language in LANGUAGES else DEFAULT


def language():
    return _language


def tr(text, /, **values):
    """Testo nella lingua scelta. Una coppia (singolare, plurale) si sceglie con il valore n."""
    if _language == "en":
        text = EN.get(text, text)
        if isinstance(text, tuple):
            text = text[values.get("n") != 1]
    return text.format(**values) if values else text


def tokens(pattern):
    """Schema del nome con i segnaposto noti nella lingua scelta."""
    names = {it: en for en, it in TOKENS.items()} if _language == "en" else TOKENS
    return re.sub(r"\{(\w+)", lambda m: "{" + names.get(m.group(1), m.group(1)), pattern)


EN = {
    # struttura e lista
    "Prepara": "Prepare", "formato, misure, peso": "format, dimensions, file size",
    "Componi": "Combine", "collage, coppie, PDF": "collages, pairs, PDF",
    "Rinomina": "Rename", "nomi e numeri in serie": "names and numbers in bulk",
    "Privacy": "Privacy", "via posizione e dati": "remove location and data",
    "Riconosci": "Recognize", "l'AI legge e propone il nome": "AI reads and suggests names",
    "Impostazioni": "Settings", "Scuro": "Dark", "Chiaro": "Light",
    "File": "Files", "+  Aggiungi file": "+  Add files", "+  Cartella": "+  Folder", "Sottocartelle": "Subfolders",
    "Svuota": "Clear", "Rimuovi": "Remove", "Nome": "Name", "Formato": "Format", "Dimensioni": "Dimensions", "Peso": "Size",
    "Trascina qui foto o cartelle": "Drop photos or folders here", "Sfoglia…": "Browse…",
    "Nessuna anteprima": "No preview", "Pronto": "Ready", "Apri cartella": "Open folder", "Ferma": "Stop",
    "Mi fermo…": "Stopping…", "illeggibile": "unreadable",
    "{n} file · {size}": ("{n} file · {size}", "{n} files · {size}"),
    "Le azioni si applicano al file selezionato": "Actions apply to the selected file",
    "Le azioni si applicano ai {n} file selezionati": "Actions apply to the {n} selected files",
    "Le azioni si applicano a tutti i {n} file (seleziona per limitarle)":
        ("Actions apply to the file in the list", "Actions apply to all {n} files (select some to limit them)"),
    "Aggiungi dei file per iniziare": "Add some files to get started",
    "Servono almeno {n} file": "At least {n} files are needed",
    "Aggiungi foto": "Add photos", "Immagini": "Images", "Tutti i file": "All files", "Aggiungi cartella": "Add folder",
    "Leggo i file…": "Reading files…", "✕ Non leggibile: ": "✕ Unreadable: ",
    "Aggiunti {n} file": ("Added {n} file", "Added {n} files"),
    "Nessuna nuova immagine trovata": "No new images found",
    "Attendi la fine dell'operazione in corso": "Wait for the current operation to finish",
    "\nFermato: {n} non elaborati": "\nStopped: {n} not processed",
    "\n⚠ {n} avvisi": ("\n⚠ {n} warning", "\n⚠ {n} warnings"),
    "Alcuni file richiedono attenzione:\n\n": "Some files need your attention:\n\n",
    "\n… e altri {n}": "\n… and {n} more",
    "C'è un'operazione in corso.\nInterromperla e chiudere? I file già elaborati restano.":
        "An operation is in progress.\nStop it and close? Files already processed are kept.",

    # scelte
    "Originale": "Original", "Ritaglia": "Crop", "Aggiungi bordi": "Add borders", "Come la foto": "Same as photo",
    "Leggero": "Small", "Medio": "Medium", "Massimo": "Large",
    "Nessuno": "Keep size", "Lato lungo": "Long side", "Larghezza": "Width", "Altezza": "Height", "Percentuale": "Percentage",
    "Mantieni": "Keep", "Rimuovi GPS": "Remove GPS", "Rimuovi tutti": "Remove all",
    "Basso destra": "Bottom right", "Basso sinistra": "Bottom left", "Alto destra": "Top right", "Alto sinistra": "Top left",
    "Centro": "Center", "Griglia": "Grid", "Orizzontale": "Horizontal", "Verticale": "Vertical", "Adatta": "Fit", "Riempi": "Fill",
    "Invariato": "Unchanged", "minuscolo": "lowercase", "MAIUSCOLO": "UPPERCASE", "Iniziali Maiuscole": "Title Case",
    "Stessa cartella": "Same folder", "Sottocartella": "Subfolder", "Cartella scelta": "Chosen folder",
    "Scegli cartella…": "Choose folder…", "Unico collage": "One collage", "A coppie": "In pairs",
    "Solo GPS": "GPS only", "Copia _clean": "_clean copy", "Sovrascrivi": "Overwrite", "Fronte": "Front", "Retro": "Back",

    # prepara
    "Ricette": "Recipes", "Apri ovunque": "Open anywhere", "Per un sito": "For a website", "Da allegare": "To attach",
    "Da pubblicare": "To post", "Annuncio": "Listing", "+ Salva queste opzioni": "+ Save these options",
    "Formato di uscita": "Output format", "Qualità": "Quality", "Proporzione e dimensioni": "Aspect ratio and dimensions",
    "Le misure in px sono un massimo: le foto più piccole non vengono ingrandite. Peso vuoto = nessun limite.":
        "Pixel values are a maximum: smaller photos are not enlarged. Empty file size = no limit.",
    "Peso massimo per file": "Maximum file size", "Metadati": "Metadata", "Filigrana": "Watermark",
    "Testo in sovraimpressione, es. © Nome 2026. Vuoto = nessuna filigrana.":
        "Text over the photo, e.g. © Name 2026. Empty = no watermark.",
    "Destinazione": "Destination", "Suffisso": "Suffix",
    "Sposta gli originali nel Cestino dopo la conversione": "Move originals to the Recycle Bin when done",
    "Cartella di destinazione": "Destination folder", "Accanto ai file originali": "Next to the original files",
    "In una cartella «convertite» accanto agli originali": "In a “converted” folder next to the originals",
    "convertite": "converted",
    "Ricetta «{name}» applicata": "Recipe “{name}” applied",
    "Ricetta «{name}» applicata, ma la cartella {folder} non c'è più: i file andranno accanto agli originali":
        "Recipe “{name}” applied, but the folder {folder} no longer exists: files will go next to the originals",
    "Nuova ricetta": "New recipe",
    "Nome della ricetta.\nSalva tutte le opzioni di questa pagina, tranne il Cestino per gli originali.":
        "Recipe name.\nSaves every option on this page, except sending originals to the Recycle Bin.",
    "✕ Ricetta non salvata: {e}": "✕ Recipe not saved: {e}",
    "La ricetta «{name}» esiste già. Sostituirla?": "The recipe “{name}” already exists. Replace it?",
    "✓ Ricetta «{name}» salvata": "✓ Recipe “{name}” saved", "Eliminare la ricetta «{name}»?": "Delete the recipe “{name}”?",
    "scrivi un nome per la ricetta": "enter a name for the recipe",
    "il nome può avere al massimo {n} caratteri": "the name can have at most {n} characters",
    "«{name}» è già una ricetta pronta: scegli un altro nome": "“{name}” is a built-in recipe: choose another name",
    "{label}: inserisci un numero intero maggiore di zero": "{label}: enter a whole number greater than zero",
    "Peso massimo": "Maximum file size",
    "Dopo la conversione gli originali di {n} file andranno nel Cestino.\nContinuare?":
        ("After converting, the original of {n} file will go to the Recycle Bin.\nContinue?",
         "After converting, the originals of {n} files will go to the Recycle Bin.\nContinue?"),
    "✓ {n} file · {before} → {after}": ("✓ {n} file · {before} → {after}", "✓ {n} files · {before} → {after}"),
    "Preparazione": "Preparing", "Prepara {n} file": ("Prepare {n} file", "Prepare {n} files"),

    # componi
    "Che cosa creare": "What to create",
    "«A coppie» crea un collage ogni 2 file nell'ordine della lista (es. fronte + retro). "
    "«PDF» mette una foto per pagina. Usa ▲ ▼ per riordinare.":
        "“In pairs” makes one collage for every 2 files, in list order (e.g. front + back). "
        "“PDF” puts one photo per page. Use ▲ ▼ to reorder.",
    "Pagine del PDF": "PDF pages",
    "Le pagine A4 si girano da sole: verticali o orizzontali come la foto.": "A4 pages turn by themselves to match each photo.",
    "Margine": "Margin", "Peso del PDF": "PDF file size", "Disposizione": "Layout", "Colonne (griglia)": "Columns (grid)",
    "Adattamento": "Photo fit", "Spazi": "Spacing", "Spaziatura": "Gap", "Sfondo": "Background", "Anteprima": "Preview",
    "Crea collage": "Create collage", "Crea PDF": "Create PDF", "Colore sfondo": "Background color",
    "Genero anteprima…": "Creating preview…", "Anteprima collage": "Collage preview", "Anteprima pronta": "Preview ready",
    "Salva con nome": "Save as", "foto": "photos",
    "✓ {name} · {n} pagine · {size}": ("✓ {name} · {n} page · {size}", "✓ {name} · {n} pages · {size}"),
    "PDF non creato": "PDF not created", "Fermato: nessun PDF creato": "Stopped: no PDF created",
    " · l'ultimo file è senza coppia": " · the last file has no pair",
    "✓ {n} collage creati": ("✓ {n} collage created", "✓ {n} collages created"),
    "{w} × {h} px (anteprima ridotta)": "{w} × {h} px (reduced preview)",
    "Troppe immagini per un solo collage": "Too many images for a single collage",

    # rinomina
    "Schema nome": "Name pattern",
    "Clicca un segnaposto per inserirlo. {data} usa la data di scatto EXIF.":
        "Click a placeholder to insert it. {date} uses the EXIF capture date.",
    "Opzioni": "Options", "Numero iniziale": "Start number", "Trova": "Find", "Sostituisci con": "Replace with",
    "Maiuscole": "Letter case", "↶ Annulla": "↶ Undo",
    "Aggiungi dei file per vedere l'anteprima.": "Add some files to see the preview.",
    "… e altri {n} file": ("… and {n} more file", "… and {n} more files"), "Schema non valido: {e}": "Invalid pattern: {e}",
    " · puoi annullare": " · you can undo this",
    "✓ {n} file rinominati": ("✓ {n} file renamed", "✓ {n} files renamed"), "Nessun nome cambiato": "No names changed",
    "Niente da annullare": "Nothing to undo", "Annullamento non riuscito: {e}": "Could not undo: {e}",
    "↶ Ripristinati {n} nomi": ("↶ Restored {n} name", "↶ Restored {n} names"),
    "formato numero «{fmt}» non valido (esempio: {{n:03}})": "invalid number format “{fmt}” (example: {{n:03}})",
    "{now} (era {old})": "{now} (was {old})", "{e}. Nomi non ripristinati: {names}": "{e}. Names not restored: {names}",

    # privacy
    "File selezionato": "Selected file", "Pulizia": "Cleaning",
    "JPG, PNG, WEBP e GIF: qualità identica, senza ricompressione. Orientamento e profilo colore restano. "
    "Utile prima di pubblicare o vendere online.":
        "JPG, PNG, WEBP and GIF: identical quality, no recompression. Orientation and color profile are kept. "
        "Useful before posting or selling online.",
    "Pulisci metadati": "Clean metadata", "Seleziona un file per vederne i metadati.": "Select a file to see its metadata.",
    "Impossibile leggere i metadati: {e}": "Cannot read the metadata: {e}",
    "I metadati verranno tolti direttamente da {n} file, senza copia.\n\n• Foto animate: si perde anche il video allegato.\n"
    "• HEIC e AVIF: vengono ricompressi a qualità 95.\n\nContinuare?":
        ("Metadata will be removed directly from {n} file, without a copy.\n\n• Motion photos: the attached video is lost too.\n"
         "• HEIC and AVIF: recompressed at quality 95.\n\nContinue?",
         "Metadata will be removed directly from {n} files, without a copy.\n\n• Motion photos: the attached video is lost too.\n"
         "• HEIC and AVIF: recompressed at quality 95.\n\nContinue?"),
    "✓ Metadati rimossi da {n} file": ("✓ Metadata removed from {n} file", "✓ Metadata removed from {n} files"),
    "Pulizia metadati": "Cleaning metadata", "Modalità colore": "Color mode", "nessun metadato": "no metadata",
    "Marca": "Brand", "Modello": "Model", "Obiettivo": "Lens", "Data scatto": "Date taken", "Data modifica": "Date modified",
    "Esposizione": "Exposure", "Diaframma": "Aperture", "Focale": "Focal length",
    "{lat:.6f}, {lon:.6f}  ⚠ posizione presente": "{lat:.6f}, {lon:.6f}  ⚠ location present",
    "⚠ dati GPS presenti": "⚠ GPS data present", "⚠ posizione presente fuori dall'EXIF": "⚠ location present outside EXIF",
    "assente": "none",

    # riconosci
    "Che cosa c'è nelle foto": "What is in the photos", "La tua scheda": "Your own card",
    "Esempio: «copertina di un libro» e «titolo, autore, anno».": "Example: “a book cover” and “title, author, year”.",
    "Nelle foto c'è": "The photos show", "Dati da leggere, separati da virgole": "Data to read, separated by commas",
    "Nome del file": "File name",
    "Un dato che manca sparisce dal nome. {originale} è il nome di adesso.":
        "Missing data is left out of the name. {original} is the current name.",
    "Nomi e collage": "Names and collages",
    "Foto: Nome_Numero_XXX_front / _back\nCollage fronte | retro: Nome_Numero_Seriale.jpg":
        "Photos: Name_Number_XXX_front / _back\nFront | back collage: Name_Number_Serial.jpg",
    "Dati letti": "Data read",
    "Le foto vengono inviate a OpenRouter, ridotte e senza metadati. Quelle già lette non si inviano di nuovo.":
        "Photos are sent to OpenRouter, reduced and without metadata. Those already read are not sent again.",
    "1 · Leggi": "1 · Read", "2 · Rinomina…": "2 · Rename…", "3 · Collage": "3 · Collage",
    "Decidi tu che cosa leggere e come usarlo nel nome.": "You decide what to read and how to use it in the name.",
    "Puoi usare: ": "You can use: ",
    "Vuoto: tutti i tuoi dati in fila. Altrimenti scrivili tra graffe, es. {autore}_{titolo}":
        "Empty: all your data in a row. Otherwise write them in braces, e.g. {author}_{title}",
    "fronte · ": "front · ", "retro · ": "back · ", "Nessuna foto letta con questa scheda.": "No photos read with this card.",
    "Le {n} foto scelte sono già state lette.\nInviarle di nuovo all'AI? I dati attuali, correzioni comprese, verranno sostituiti.":
        ("The chosen photo has already been read.\nSend it to the AI again? The current data, including your corrections, "
         "will be replaced.",
         "The {n} chosen photos have already been read.\nSend them to the AI again? The current data, including your corrections, "
         "will be replaced."),
    "{n} foto non lette: serve la chiave API OpenRouter, in Impostazioni": (
        "{n} photo not read: an OpenRouter API key is needed, in Settings",
        "{n} photos not read: an OpenRouter API key is needed, in Settings"),
    "✓ {n} foto lette": ("✓ {n} photo read", "✓ {n} photos read"),
    "Inserisci la chiave API OpenRouter in Impostazioni.": "Enter your OpenRouter API key in Settings.",
    "Lettura AI": "AI reading", "✕ Analisi non salvate: {e}": "✕ Readings not saved: {e}",
    "Controlla i nomi prima di rinominare": "Check the names before renaming",
    "Correzioni salvate, nessun file rinominato": "Corrections saved, no files renamed",
    " (annullabile da «Rinomina»)": " (undo from “Rename”)",
    "Nessuna coppia fronte/retro trovata": "No front/back pairs found",
    " · {n} file senza coppia": (" · {n} file without a pair", " · {n} files without a pair"),
    "Controlla i nomi": "Check the names",
    "L'AI può sbagliare a leggere. Scegli una riga, confronta con la foto e correggi i dati: il nome si aggiorna. "
    "⚠ indica un dato non letto.":
        "AI can misread. Pick a row, compare it with the photo and correct the data: the name updates. ⚠ marks data it could not read.",
    "Nome di adesso": "Current name", "Nome nuovo": "New name", "Rinomina questo file": "Rename this file", "Annulla": "Cancel",
    "Salva solo le correzioni": "Save corrections only", "— resta com'è": "— unchanged",
    "Rinomina {n} file": ("Rename {n} file", "Rename {n} files"), "⚠ {n} da controllare": "⚠ {n} to check",
    "Nessun file rinominato": "No files renamed", "Foto non leggibile": "Unreadable photo",
    "Correggi anche l'altra faccia": "Correct the other side too",
    "Carta gradata PSA": "PSA graded card",
    "Riconosce fronte e retro e li abbina con il seriale, in qualsiasi ordine.":
        "Tells front from back and pairs them by serial number, in any order.",
    "Numero": "Number", "Seriale": "Serial", "Voto": "Grade",
    "Oggetto in vendita": "Item for sale", "Dà un nome chiaro alle foto di un annuncio.": "Gives listing photos a clear name.",
    "Oggetto": "Item", "Colore": "Color", "Misura": "Size",
    "Scontrino o documento": "Receipt or document",
    "Mette data, emittente e importo nel nome.": "Puts date, issuer and amount in the name.",
    "Data": "Date", "Emittente": "Issuer", "Tipo": "Type", "Totale": "Total", "Scheda tua": "Your own card",
    "scrivi che cosa c'è nelle foto": "describe what the photos show",
    "scrivi almeno un dato da leggere": "enter at least one piece of data to read",
    "al massimo {n} dati": "at most {n} pieces of data",
    "Connessione fallita ({name})": "Connection failed ({name})", "Chiave API non valida (401)": "Invalid API key (401)",
    "Risposta dell'API non leggibile": "Unreadable API response", "Risposta dell'API senza contenuto": "API response without content",
    "Chiave API OpenRouter mancante: inseriscila in Impostazioni.": "OpenRouter API key missing: enter it in Settings.",
    "Risposta non valida: {text}": "Invalid response: {text}", "Inserisci prima una chiave": "Enter a key first",

    # impostazioni
    "Lingua": "Language", "✓ Lingua cambiata": "✓ Language changed", "OpenRouter (per Riconosci)": "OpenRouter (for Recognize)",
    "La chiave è salvata solo su questo PC, cifrata per il tuo utente Windows, in\n%APPDATA%\\Pixakeet\\settings.json":
        "The key is stored only on this PC, encrypted for your Windows user, in\n%APPDATA%\\Pixakeet\\settings.json",
    "Verifica chiave": "Check key", "Analisi salvate": "Saved readings",
    "I dati letti dall'AI restano su questo PC, cifrati, per non inviare e pagare due volte la stessa foto.":
        "Data read by the AI stays on this PC, encrypted, so the same photo is never sent and paid for twice.",
    "Dimentica le analisi salvate": "Forget saved readings", "Scorciatoie": "Shortcuts",
    "Trascina file o cartelle nella finestra\nCtrl+O  aggiungi file\nCtrl+A  seleziona tutto\nCanc  rimuovi dalla lista\n"
    "Doppio clic  apri il file\nCtrl+1…6  cambia pagina\nCtrl+Invio  pulsante principale\nAlt+↑ ↓  sposta nella lista\n\n"
    "Le azioni lavorano sui file selezionati;\nsenza selezione, su tutta la lista.":
        "Drop files or folders into the window\nCtrl+O  add files\nCtrl+A  select all\nDel  remove from the list\n"
        "Double click  open the file\nCtrl+1…6  switch page\nCtrl+Enter  main button\nAlt+↑ ↓  move in the list\n\n"
        "Actions work on the selected files;\nwith no selection, on the whole list.",
    "Licenze": "Licenses", "✕ Licenze non aperte: {e}": "✕ Could not open the licenses: {e}",
    "Informazioni": "About", "Salva impostazioni": "Save settings",
    "Dimenticare tutti i dati letti dall'AI, correzioni comprese?\nLe foto e i loro nomi non cambiano.":
        "Forget all data read by the AI, including your corrections?\nPhotos and their names do not change.",
    "✕ Analisi non eliminate: {e}": "✕ Readings not deleted: {e}",
    "✓ Dimenticate {n} foto": ("✓ Forgot {n} photo", "✓ Forgot {n} photos"),
    "✓ Impostazioni salvate": "✓ Settings saved", "✕ Impostazioni non salvate: {e}": "✕ Settings not saved: {e}",
    "Verifica in corso…": "Checking…", "✓ Chiave valida": "✓ Valid key", " · utilizzo ${usage:.2f}": " · usage ${usage:.2f}",

    # motore
    "ha più di 8 bit per canale e perderebbe qualità: usa «Copia _clean»":
        "has more than 8 bits per channel and would lose quality: use “_clean copy”",
    "immagine troppo grande: {w} × {h} px": "image too large: {w} × {h} px",
    "Dimensioni richieste troppo grandi: {w} × {h} px": "Requested dimensions are too large: {w} × {h} px",
    "ha più fotogrammi o pagine: ne resterebbe solo il primo": "has several frames or pages: only the first would be kept",
    "EXIF troppo grande per un JPG: scegli «Rimuovi tutti»": "EXIF too large for a JPG: choose “Remove all”",
    "originale conservato: contiene altre immagini o un video": "original kept: it contains other images or a video",
    "non si riesce a scendere sotto il peso richiesto: {size}": "cannot get below the requested file size: {size}",
    "originale conservato: {e}": "original kept: {e}",
    "Non è un JPEG": "Not a JPEG", "JPEG corrotto": "Corrupt JPEG", "JPEG senza dati immagine": "JPEG without image data",
    "Blocco EXIF troppo grande per un JPEG": "EXIF block too large for a JPEG",
    "PNG corrotto": "Corrupt PNG", "WEBP corrotto": "Corrupt WEBP", "GIF corrotto": "Corrupt GIF",
    "il Cestino è disponibile solo su Windows": "the Recycle Bin is only available on Windows",
    "unità non riconosciuta": "drive not recognized", "questa unità non ha il Cestino": "this drive has no Recycle Bin",
    "il Cestino è disattivato per questa unità": "the Recycle Bin is turned off for this drive",
    "il file è troppo grande per il Cestino": "the file is too large for the Recycle Bin",
    "percorso troppo lungo per il Cestino": "path too long for the Recycle Bin",
    "il file è aperto in un altro programma o protetto": "the file is open in another program or protected",
}
