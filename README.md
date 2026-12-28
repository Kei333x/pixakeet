# Photo Suite

Suite di strumenti foto per Windows: conversione HEIC e altri formati, ottimizzazione, collage, rinomina in blocco, pulizia dei metadati e gestione delle carte PSA tramite AI.

**Avvio:** doppio clic su `PhotoSuite.exe`. Non serve Python installato.

---

## Come si usa

1. **Aggiungi i file**: trascinali (o trascina intere cartelle) nella finestra, usa *+ Aggiungi file* / *+ Cartella*, oppure trascinali direttamente sull'icona dell'exe. Spunta *Sottocartelle* per includere anche il contenuto delle sottocartelle.
2. **Scegli lo strumento** dal menu a sinistra.
3. **Imposta le opzioni** nel pannello a destra e premi il pulsante in basso.

Le azioni si applicano **ai file selezionati**; se non ne selezioni nessuno, **a tutti** i file della lista (la riga sotto la lista indica sempre a cosa si applicheranno).
A fine operazione la barra di stato mostra il risultato e il pulsante **Apri cartella** apre la cartella di destinazione.

### Scorciatoie

| Tasto | Azione |
|---|---|
| `Ctrl+O` | Aggiungi file |
| `Ctrl+A` | Seleziona tutti i file |
| `Canc` | Rimuovi i file selezionati dalla lista (non dal disco) |
| Doppio clic | Apri il file con il visualizzatore di Windows |
| ▲ ▼ | Sposta i file selezionati (l'ordine conta per i collage) |

---

## Strumenti

### ⇄ Converti e ottimizza
- **Formati letti:** HEIC/HEIF, JPG, PNG, WEBP, AVIF, TIFF, BMP, GIF, JFIF.
- **Formati in uscita:** JPG, PNG, WEBP, AVIF oppure *Originale* (stesso formato, utile per ridimensionare o comprimere soltanto).
- **Qualità** da 40 a 100 (formati con perdita).
- **Ridimensiona** per lato lungo (non ingrandisce mai), larghezza, altezza o percentuale.
- **Peso massimo per file** in KB: la qualità viene ridotta automaticamente fino a rientrare nel limite e, se non basta, viene ridotta anche la risoluzione. Vale per JPG, WEBP e AVIF: negli altri formati il limite è ignorato.
- **Metadati:** mantieni l'EXIF, rimuovi solo il GPS oppure rimuovi tutto. Commenti e XMP non passano mai al file convertito.
- **Filigrana** di testo, con posizione e opacità regolabili.
- **Destinazione:** accanto agli originali, nella sottocartella `convertite`, oppure in una cartella a scelta; suffisso opzionale (es. `_web`). I file esistenti non vengono mai sovrascritti, nemmeno l'originale quando il formato non cambia (si aggiunge `_1`, `_2`, …).
- **Elimina originali** dopo la conversione (chiede conferma). Se formato, cartella e nome non cambiano, il file convertito prende il posto dell'originale.
- **GIF, WEBP, PNG, AVIF e TIFF con più fotogrammi o pagine:** la conversione usa solo il primo. Per non perdere gli altri, l'app rifiuta questi file con *Originale* e con *Elimina originali*. I HEIC e i JPG che contengono altre immagini vengono convertiti, ma l'originale resta e l'app lo segnala.
- **Preset rapidi:**

| Preset | Impostazioni |
|---|---|
| HEIC → JPG | JPG qualità 95, dimensioni e metadati invariati |
| Web | WEBP 80, lato lungo 1920 px, nessun metadato |
| Email | JPG 75, lato lungo 1280 px, max 500 KB, senza GPS |
| Social | JPG 90, larghezza 1080 px, nessun metadato |
| Vinted/eBay | JPG 85, lato lungo 1600 px, nessun metadato |

L'orientamento della foto (rotazione EXIF degli smartphone) viene sempre applicato correttamente.

### ▦ Collage
- **Unico collage:** tutti i file in un'unica immagine; ti chiede dove salvarla (JPG o PNG).
- **A coppie:** un collage ogni 2 file, nell'ordine della lista (es. fronte + retro), salvato come `NomePrimoFile_collage.jpg` accanto al primo file. Con un numero dispari di file l'ultimo resta fuori e l'app lo segnala.
- **Disposizione:** griglia (colonne automatiche o da 1 a 6), orizzontale o verticale.
- **Adattamento:** *Adatta* mostra l'intera immagine, *Riempi* ritaglia per riempire la cella.
- **Spaziatura, margine** e **colore di sfondo** regolabili.
- **Anteprima** prima di salvare.
- Con moltissime foto le celle vengono rimpicciolite: un collage non supera 150 megapixel né 65.000 px per lato.

### ✎ Rinomina in blocco
Schema del nome con segnaposto (i pulsanti sotto il campo inseriscono i più usati):

| Segnaposto | Significato |
|---|---|
| `{nome}` | nome originale |
| `{n}` / `{n:03}` | numero progressivo (`{n:03}` → 001, 002, …) |
| `{data}` / `{ora}` | data e ora di scatto EXIF (se manca, la data di modifica del file) |
| `{cartella}` | nome della cartella |
| `{ext}` | estensione originale, senza punto |
| `{larghezza}` / `{altezza}` | dimensioni in pixel |

Sono disponibili anche numero iniziale, trova/sostituisci e maiuscole/minuscole. L'anteprima si aggiorna mentre scrivi (mostra i primi 40 file).
Se un file non si può rinominare, per esempio perché aperto in un altro programma, l'intero lotto torna ai nomi originali.
**↶ Annulla** ripristina l'ultima rinomina (anche quelle fatte da *Carte PSA*), finché l'app resta aperta.

### ⌖ Metadati e privacy
- Mostra i dati del file selezionato: fotocamera, obiettivo, data di scatto, esposizione e **posizione GPS** (segnalata con ⚠, anche quando si trova fuori dall'EXIF).
- **Rimuovi tutti** i metadati oppure **solo il GPS**.
- Salva una **copia `_clean`** oppure **sovrascrive** l'originale (chiede conferma).
- L'orientamento, il profilo colore e la data del file restano sempre, così la foto si vede e si ordina come prima.
- *Solo GPS* toglie le coordinate ovunque, insieme a tutto il blocco XMP. I nomi di luoghi scritti a mano nei campi IPTC (didascalia, città) restano: per toglierli usa *Rimuovi tutti*.

| Formato | Come avviene la pulizia |
|---|---|
| JPG, PNG, WEBP, GIF | **Senza ricompressione**: i pixel restano identici, animazioni comprese |
| TIFF, BMP | Riscritto senza perdita, tutte le pagine |
| HEIC, AVIF | Ricodificato a qualità 95 |

I TIFF, HEIC e AVIF con più di 8 bit per canale scenderebbero a 8: per questi *Sovrascrivi* si rifiuta e resta disponibile solo la copia.

Nei JPG vengono tolti anche i contenuti accodati alla foto, perché possono contenere la posizione: il video delle *foto animate* e le immagini secondarie (mappa HDR, profondità). Succede anche con *Solo GPS*.

### ★ Carte PSA · AI
Per le foto di carte gradate PSA (richiede una chiave OpenRouter, vedi *Impostazioni*).

1. **Analizza:** l'AI riconosce fronte/retro, nome, numero della carta, seriale (cert) e voto. Analizza 4 foto in parallelo e non ripete l'analisi su file già analizzati. Se il servizio è occupato riprova da sola, per un massimo di 3 tentativi.
2. **Rinomina:** `Nome_Numero_XXX_front.jpg` / `Nome_Numero_XXX_back.jpg` (XXX = ultime 3 cifre del seriale).
3. **Collage:** fronte | retro affiancati, salvati come `Nome_Numero_Seriale.jpg` nella cartella del fronte.

Fronte e retro vengono abbinati **tramite il seriale**, in qualsiasi ordine. Se nel lotto c'è solo il retro e l'AI non ne ricava il nome, questo viene preso da un file `…_XXX_front` già presente nella stessa cartella, purché una sola carta abbia quelle 3 cifre.
Le foto vengono inviate a OpenRouter ridotte a 1600 px e senza metadati.
I passi 2 e 3 eseguono automaticamente l'analisi, se non è già stata fatta.

### ⚙ Impostazioni
- **Chiave API OpenRouter** e **modello** (predefinito `google/gemini-2.5-flash`), con il pulsante *Verifica chiave*.
- Tema **scuro/chiaro** (selettore in basso a sinistra).

Le impostazioni (chiave, ultime opzioni usate, tema) sono salvate in `%APPDATA%\PhotoSuite\settings.json`, **non** dentro l'exe. La chiave è **cifrata** con la protezione dati di Windows (DPAPI): si legge solo dal tuo account su questo PC. Una chiave salvata in chiaro dalla 1.0 viene cifrata al primo salvataggio. In alternativa la chiave può essere fornita con la variabile d'ambiente `OPENROUTER_API_KEY`.

---

## Per lo sviluppo

### Struttura

```
photo_suite\
├── PhotoSuite.py        punto di avvio
├── build.bat            prova il codice e crea l'exe
├── PhotoSuite.spec      configurazione di PyInstaller
├── requirements.txt     dipendenze dell'app
├── requirements-dev.txt dipendenze per test, lint e build
├── pyproject.toml       configurazione di pytest e ruff
├── CHANGELOG.md         cronologia delle versioni
├── .github\workflows\   test automatici su GitHub
├── assets\              icona (icon.ico, icon.png)
├── photo_suite\
│   ├── core.py          conversione, collage, rinomina, lettura metadati, scrittura sicura dei file
│   ├── metadata.py      pulizia dei metadati formato per formato
│   ├── ai.py            analisi, abbinamento e nomi delle carte PSA
│   ├── settings.py      lettura e scrittura di settings.json
│   ├── dpapi.py         cifratura della chiave API
│   └── ui.py            interfaccia (customtkinter + tkinterdnd2)
└── tests\               prove automatiche (anche sulla finestra vera, nascosta)
```

`core.py`, `metadata.py` e `ai.py` non dipendono dall'interfaccia e si possono usare anche da script.

### Eseguire dal sorgente
```
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python PhotoSuite.py [file o cartelle da caricare]
```
Testato con Python 3.14, Pillow 13, pillow-heif 1.9 e customtkinter 6. Pillow deve essere almeno 13.0: le versioni precedenti hanno vulnerabilità note nella lettura delle immagini.

### Prove e controllo del codice
```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

### Creare l'exe
```
build.bat
```
Prepara `.venv`, esegue le prove e, se passano, produce `dist\PhotoSuite.exe` (file unico, circa 30 MB). La versione si cambia in `photo_suite\__init__.py`.

---

## Problemi comuni

| Problema | Soluzione |
|---|---|
| *Inserisci la chiave API OpenRouter* o errore 401 nelle Carte PSA | Inserisci o rigenera la chiave in Impostazioni e premi *Verifica chiave* |
| Un file compare come «illeggibile» | Il file è danneggiato o non è un'immagine supportata (conta il contenuto, non l'estensione) |
| *Originale conservato* o *non si può eliminare* | La conversione è riuscita, ma l'originale contiene altre immagini oppure è aperto in un altro programma |
| *Ha più fotogrammi o pagine* | È un'immagine animata o multipagina: scegli un altro formato di uscita e lascia spenta *Elimina originali* |
| La chiave API risulta vuota dopo aver cambiato PC o account | La chiave è cifrata per l'utente Windows che l'ha salvata: inseriscila di nuovo |
| Il primo avvio dell'exe è lento | È normale: l'exe a file unico si estrae in una cartella temporanea |
| Windows SmartScreen blocca l'exe | *Ulteriori informazioni* → *Esegui comunque* (l'exe non è firmato digitalmente) |

La cronologia delle versioni è in [CHANGELOG.md](CHANGELOG.md).
