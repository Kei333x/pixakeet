<p align="center">
  <img src="assets/icon.png" width="112" alt="Parrocchetto col ciuffo che tiene una foto">
</p>

<h1 align="center">Pixakeet</h1>

<p align="center">
  <b>Prepara, componi, rinomina e pulisci tante foto insieme, su Windows.</b><br>
  Tutto avviene sul tuo PC: niente account, niente telemetria.
</p>

<p align="center">
  <a href="https://github.com/Kei333x/pixakeet/releases/latest"><img src="https://img.shields.io/github/v/release/Kei333x/pixakeet" alt="Ultima versione"></a>
  <a href="https://github.com/Kei333x/pixakeet/actions/workflows/ci.yml"><img src="https://github.com/Kei333x/pixakeet/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4" alt="Windows 10 e 11">
  <a href="LICENSE"><img src="https://img.shields.io/badge/code%20license-MIT-blue.svg" alt="Licenza del codice: MIT"></a>
</p>

<p align="center"><a href="README.md">English</a> · <b>Italiano</b></p>

<p align="center">
  <img src="docs/screenshots/prepare.png" width="840" alt="Pagina Prepara: elenco delle foto, anteprima e opzioni di conversione">
</p>

| | |
|---|---|
| **Prepara** | Converte HEIC, JPG, PNG, WEBP, AVIF, TIFF, BMP e GIF; ritaglia, ridimensiona e resta sotto un peso massimo |
| **Componi** | Collage, coppie fronte e retro, PDF con una foto per pagina |
| **Rinomina** | Nomi, date e numeri in serie, con anteprima e annullamento |
| **Privacy** | Mostra e toglie posizione e altri dati nascosti |
| **Riconosci** | Un'AI facoltativa legge scontrini, oggetti in vendita e carte e propone i nomi, che controlli prima |

Solo *Riconosci* invia foto online, a OpenRouter e con la tua chiave. Gli originali non vengono mai sovrascritti senza chiedere e vanno nel Cestino invece di essere eliminati. L'interfaccia parte in inglese: l'italiano si sceglie in *Settings* → *Language*.

<p align="center">
  <img src="docs/screenshots/privacy.png" width="415" alt="Pagina Privacy con la posizione salvata in una foto">
  <img src="docs/screenshots/check-names.png" width="415" alt="Finestra Controlla i nomi con i nomi proposti per quattro scontrini">
</p>

<p align="center"><sub>Immagini e dati dimostrativi, interfaccia in inglese.</sub></p>

## Scaricare

Dall'[ultima release](https://github.com/Kei333x/pixakeet/releases/latest) prendi uno dei due:

- **Installer**, `Pixakeet-<versione>-windows-x64-setup.exe`: aggiunge Pixakeet al menu Start, solo per il tuo utente e senza permessi di amministratore. Si apre prima e si aggiorna installandolo di nuovo sopra.
- **Portatile**, `Pixakeet-<versione>-windows-amd64.zip`: estrailo e fai doppio clic su `Pixakeet.exe`.

Serve Windows 10 o 11 a 64 bit, non Python. Non sono firmati digitalmente, quindi SmartScreen può mostrare un avviso: confronta l'impronta del file con `SHA256SUMS.txt` (`Get-FileHash <file>`), poi *Ulteriori informazioni* → *Esegui comunque*.

Le impostazioni restano dopo gli aggiornamenti e anche se disinstalli, in `%APPDATA%\Pixakeet`. Fino alla 1.1 l'app si chiamava **Photo Suite**: impostazioni e chiave vengono riprese da sole.

**Indice:** [Come si usa](#come-si-usa) · [Strumenti](#strumenti) · [Impostazioni](#impostazioni) · [Per lo sviluppo](#per-lo-sviluppo) · [Problemi comuni](#problemi-comuni) · [Licenza](#licenza)

---

## Come si usa

1. **Aggiungi i file**: trascinali (o trascina intere cartelle) nella finestra, usa *+ Aggiungi file* / *+ Cartella*, oppure trascinali direttamente sull'icona dell'exe. Spunta *Sottocartelle* per includere anche il contenuto delle sottocartelle.
2. **Scegli lo strumento** dal menu a sinistra.
3. **Imposta le opzioni** nel pannello a destra e premi il pulsante in basso.

Le azioni si applicano **ai file selezionati**; se non ne selezioni nessuno, **a tutti** i file della lista (la riga sotto la lista indica sempre a cosa si applicheranno).
A fine operazione la barra di stato mostra il risultato e il pulsante **Apri cartella** apre la cartella di destinazione. Durante un'operazione su più file il pulsante **Ferma** la interrompe: i file già fatti restano, quelli in corso vengono completati.
Il ciuffo del parrocchetto segue lo stato scritto nella barra: morbido quando è pronto, a metà mentre lavora, dritto quando aspetta una tua risposta, piatto se qualcosa non va.

### Scorciatoie

| Tasto | Azione |
|---|---|
| `Ctrl+O` | Aggiungi file |
| `Ctrl+A` | Seleziona tutti i file |
| `Canc` | Rimuovi i file selezionati dalla lista (non dal disco) |
| `Ctrl+1` … `Ctrl+6` | Cambia pagina |
| `Ctrl+Invio` | Pulsante principale della pagina; in *Controlla i nomi*, conferma |
| `Alt+↑` `Alt+↓` oppure ▲ ▼ | Sposta i file selezionati (l'ordine conta per collage e PDF) |
| Doppio clic | Apri il file con il visualizzatore di Windows |

---

## Strumenti

### Prepara
- **Formati letti:** HEIC/HEIF, JPG, PNG, WEBP, AVIF, TIFF, BMP, GIF, JFIF.
- **Formati in uscita:** JPG, PNG, WEBP, AVIF oppure *Originale* (stesso formato, utile per ridimensionare o comprimere soltanto).
- **Qualità** da 40 a 100 (formati con perdita).
- **Proporzione:** 1:1, 4:5, 3:4, 2:3, 9:16, A4, 5:4, 4:3, 3:2 e 16:9. *Ritaglia* taglia al centro, *Aggiungi bordi* tiene la foto intera e aggiunge bordi bianchi (trasparenti se la foto ha trasparenze).
- **Ridimensiona** per lato lungo, larghezza, altezza o percentuale. Le misure in pixel sono un massimo e non ingrandiscono mai; per ingrandire usa una percentuale sopra 100.
- **Peso massimo per file** in KB: la qualità viene ridotta automaticamente fino a rientrare nel limite e, se non basta, viene ridotta anche la risoluzione. Se il limite resta irraggiungibile, il file esce il più leggero possibile e l'app lo segnala. Vale per JPG, WEBP e AVIF: con PNG il campo è spento, e con *Originale* il limite è ignorato negli altri formati.
- **Metadati:** mantieni l'EXIF, rimuovi solo il GPS oppure rimuovi tutto. Commenti, XMP e dati dei programmi di fotoritocco non passano mai al file convertito.
- **Filigrana** di testo, con posizione e opacità regolabili.
- **Destinazione:** accanto agli originali, nella sottocartella `convertite` (`converted` in inglese), oppure in una cartella a scelta; suffisso opzionale (es. `_web`). I file esistenti non vengono mai sovrascritti, nemmeno l'originale quando il formato non cambia (si aggiunge `_1`, `_2`, …).
- **Sposta gli originali nel Cestino** dopo la conversione (chiede conferma). Se formato, cartella e nome non cambiano, il file convertito prende il nome dell'originale. Se il Cestino non può accogliere il file (unità di rete, schede e chiavette, Cestino disattivato, file troppo grande), l'originale resta dov'è e l'app lo segnala.
- **GIF, WEBP, PNG, AVIF e TIFF con più fotogrammi o pagine:** la conversione usa solo il primo. Per non perdere gli altri, l'app rifiuta questi file con *Originale* e quando gli originali vanno nel Cestino. I HEIC e i JPG che contengono altre immagini o un video (foto animate) vengono convertiti, ma l'originale resta e l'app lo segnala.
- **Ricette:** un clic imposta formato, proporzione, misure, peso e metadati; filigrana e destinazione restano com'erano.

| Ricetta | Impostazioni |
|---|---|
| Apri ovunque | JPG qualità 95, dimensioni e metadati invariati (utile per i HEIC) |
| Per un sito | WEBP 80, lato lungo massimo 1920 px, nessun metadato |
| Da allegare | JPG 75, lato lungo massimo 1280 px, max 500 KB, senza GPS |
| Da pubblicare | JPG 90, larghezza massima 1080 px, nessun metadato |
| Annuncio | JPG 85, lato lungo massimo 1600 px, nessun metadato |

- **Ricette tue:** *+ Salva queste opzioni* salva con un nome tutte le opzioni della pagina, filigrana e destinazione comprese. L'invio degli originali nel Cestino non si salva: si sceglie ogni volta. La ✕ accanto al nome elimina la ricetta.

L'orientamento della foto (rotazione EXIF degli smartphone) viene sempre applicato correttamente.

### Componi
- **Unico collage:** tutti i file in un'unica immagine; ti chiede dove salvarla (JPG o PNG).
- **A coppie:** un collage ogni 2 file, nell'ordine della lista (es. fronte + retro), salvato come `NomePrimoFile_collage.jpg` accanto al primo file. Con un numero dispari di file l'ultimo resta fuori e l'app lo segnala.
- **PDF:** una foto per pagina, nell'ordine della lista, in un file che scegli tu. Pagine A4 (verticali o orizzontali come la foto) oppure grandi quanto la foto, margine da 0 a 40 mm e tre livelli di peso. I metadati delle foto non entrano nel PDF.
- **Disposizione dei collage:** griglia (colonne automatiche o da 1 a 6), orizzontale o verticale.
- **Adattamento:** *Adatta* mostra l'intera immagine, *Riempi* ritaglia per riempire la cella.
- **Spaziatura, margine** e **colore di sfondo** regolabili.
- **Anteprima** prima di salvare.
- Con moltissime foto le celle vengono rimpicciolite: un collage non supera 150 megapixel né 65.000 px per lato.

### Rinomina
Schema del nome con segnaposto (i pulsanti sotto il campo inseriscono i più usati):

| Segnaposto | Significato |
|---|---|
| `{nome}` | nome originale |
| `{n}` / `{n:03}` | numero progressivo (`{n:03}` → 001, 002, …) |
| `{data}` / `{ora}` | data e ora di scatto EXIF (se manca, la data di modifica del file) |
| `{cartella}` | nome della cartella |
| `{ext}` | estensione originale, senza punto |
| `{larghezza}` / `{altezza}` | dimensioni in pixel |

I segnaposto inglesi (`{name}`, `{date}`, …) funzionano comunque, in qualsiasi lingua. Sono disponibili anche numero iniziale, trova/sostituisci e maiuscole/minuscole. L'anteprima si aggiorna mentre scrivi (mostra i primi 40 file).
Se un file non si può rinominare, per esempio perché aperto in un altro programma, l'intero lotto torna ai nomi originali.
**↶ Annulla** ripristina l'ultima rinomina (anche quelle fatte da *Riconosci*), finché l'app resta aperta.

### Privacy
- Mostra i dati del file selezionato: fotocamera, obiettivo, data di scatto, esposizione e **posizione GPS** (segnalata con ⚠, anche quando si trova fuori dall'EXIF).
- **Rimuovi tutti** i metadati oppure **solo il GPS**.
- Salva una **copia `_clean`** oppure **sovrascrive** l'originale (chiede conferma).
- L'orientamento, il profilo colore e le date del file restano sempre, così la foto si vede e si ordina come prima.
- *Solo GPS* toglie le coordinate ovunque, insieme a tutto il blocco XMP. I nomi di luoghi scritti a mano nei campi IPTC (didascalia, città) restano: per toglierli usa *Rimuovi tutti*.

| Formato | Come avviene la pulizia |
|---|---|
| JPG, PNG, WEBP, GIF | **Senza ricompressione**: i pixel restano identici, animazioni comprese |
| TIFF, BMP | Riscritto senza perdita, tutte le pagine. Con *Solo GPS* un TIFF con dati di scatto si salva senza compressione e può pesare di più |
| HEIC, AVIF | Ricodificato a qualità 95 |

I TIFF, HEIC e AVIF con più di 8 bit per canale scenderebbero a 8: per questi *Sovrascrivi* si rifiuta e resta disponibile solo la copia.

Nei JPG vengono tolti anche i contenuti accodati alla foto, perché possono contenere la posizione: il video delle *foto animate* e le immagini secondarie (mappa HDR, profondità). Succede anche con *Solo GPS*.

### Riconosci
L'AI guarda le foto, ne legge i dati e propone un nome. Richiede una chiave OpenRouter (vedi *Impostazioni*): le foto vengono inviate a OpenRouter ridotte a 1600 px e senza metadati.

| Scheda | Dati letti | Nome proposto |
|---|---|---|
| Carta gradata PSA | nome, numero, seriale, voto, fronte o retro | `Nome_Numero_XXX_front` / `_back` (XXX = ultime 3 cifre del seriale) |
| Oggetto in vendita | oggetto, marca, colore, misura | `{titolo}_{marca}_{colore}_{misura}` |
| Scontrino o documento | data, emittente, tipo, totale | `{data}_{emittente}_{totale}` |
| Scheda tua | fino a 8 dati scelti da te | tutti i dati in fila |

Lo schema del nome si può cambiare, tranne che per le carte PSA. Un dato che manca sparisce dal nome insieme al suo separatore; `{originale}` è il nome di adesso. Una foto senza alcun dato tiene il suo nome.

1. **Leggi:** analizza 4 foto in parallelo. Se il servizio è occupato riprova da sola, per un massimo di 3 tentativi.
2. **Rinomina…:** apre *Controlla i nomi*, con la foto accanto ai dati letti. Puoi correggere ogni dato, escludere un file o annullare: **nessun file cambia nome finché non confermi**. ⚠ segnala i dati che l'AI non ha letto.
3. **Collage** (solo carte PSA): fronte | retro affiancati, salvati come `Nome_Numero_Seriale.jpg` nella cartella del fronte. Usa i dati letti, correzioni comprese: se vuoi controllarli prima, passa da *Rinomina…*.

I passi 2 e 3 leggono da soli le foto non ancora lette. I dati letti e le tue correzioni restano salvati sul PC: la stessa foto non viene inviata e pagata due volte, nemmeno se cambia nome o cartella. Per rileggerla premi *Leggi* quando tutte le foto scelte sono già state lette.

Nelle carte PSA fronte e retro vengono abbinati **tramite il seriale**, in qualsiasi ordine. Una correzione vale per entrambi finché è spuntato *Correggi anche l'altra faccia*. Se nel lotto c'è solo il retro e l'AI non ne ricava il nome, questo viene preso da un file `…_XXX_front` già presente nella stessa cartella, purché una sola carta abbia quelle 3 cifre.

### Impostazioni
- **Lingua:** inglese o italiano. Il cambio è immediato e conserva file e opzioni.
- **Chiave API OpenRouter** e **modello** (predefinito `google/gemini-2.5-flash`), con il pulsante *Verifica chiave*.
- **Dimentica le analisi salvate:** elimina dal PC tutti i dati letti dall'AI.
- Tema **scuro/chiaro** (selettore in basso a sinistra).

Le impostazioni (lingua, chiave, ultime opzioni usate, ricette, tema) sono salvate in `%APPDATA%\Pixakeet\settings.json`, **non** dentro l'exe. La chiave è **cifrata** con la protezione dati di Windows (DPAPI): si legge solo dal tuo account su questo PC. In alternativa la chiave può essere fornita con la variabile d'ambiente `OPENROUTER_API_KEY`.

I dati letti dall'AI stanno in `%APPDATA%\Pixakeet\recognized.json`, cifrati come la chiave: possono contenere importi e nomi presi da scontrini e documenti.

Se arrivi da Photo Suite, le impostazioni si leggono da `%APPDATA%\PhotoSuite` finché non ne salvi di nuove. Quella cartella non viene modificata. **La 1.0 vi salvava la chiave in chiaro:** quando non usi più la versione vecchia, eliminala.

---

## Per lo sviluppo

### Struttura

```
├── Pixakeet.py          punto di avvio
├── build.bat            prova il codice e crea l'exe e l'installer
├── Pixakeet.spec        configurazione di PyInstaller
├── requirements.txt     dipendenze dell'app
├── requirements-dev.txt dipendenze per test, lint e build
├── pyproject.toml       configurazione di pytest e ruff
├── CHANGELOG.md         cronologia delle versioni
├── LICENSE              licenza MIT, per il codice
├── THIRD-PARTY-NOTICES.txt  licenze di tutto ciò che sta nell'exe e nell'installer (in inglese)
├── tools\               compila libheif senza parti GPL e l'installer, elenca le licenze
├── BRAND.md             ciò che la licenza non copre: nome e mascotte (in inglese)
├── SECURITY.md          come segnalare una vulnerabilità (in inglese)
├── docs\screenshots\    immagini di questa pagina
├── .github\workflows\   test automatici su GitHub
├── assets\              icona, parrocchetto e scritta usati dall'app
│   └── brand\           sorgenti dei disegni e render.py, che li rigenera con Chrome
├── pixakeet\
│   ├── core.py          conversione, ritaglio, collage, PDF, rinomina, scrittura sicura dei file
│   ├── metadata.py      pulizia dei metadati formato per formato
│   ├── trash.py         spostamento nel Cestino, con rifiuto se non è recuperabile
│   ├── recipes.py       ricette pronte e controllo di quelle salvate
│   ├── ai.py            invio delle foto a OpenRouter, regole delle carte PSA
│   ├── recognize.py     schede di Riconosci, nomi proposti, analisi salvate
│   ├── i18n.py          lingue dell'interfaccia e testi inglesi
│   ├── settings.py      lettura e scrittura di settings.json
│   ├── dpapi.py         cifratura della chiave API
│   ├── theme.py         colori, carattere e immagini
│   ├── ui.py            interfaccia (customtkinter + tkinterdnd2)
│   └── ui_recognize.py  pagina Riconosci e finestra Controlla i nomi
└── tests\               prove automatiche (anche sulla finestra vera, nascosta)
```

I moduli diversi da `ui*.py` e `theme.py` non dipendono dall'interfaccia e si possono usare anche da script.

### Eseguire dal sorgente
```
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python Pixakeet.py [file o cartelle da caricare]
```
Testato con Python 3.14, Pillow 13, pillow-heif 1.9 e customtkinter 6. Pillow deve essere almeno 13.0: le versioni precedenti hanno vulnerabilità note nella lettura delle immagini.

### Prove e controllo del codice
```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

### Creare l'exe e l'installer
```
build.bat
```
Prepara `.venv`, esegue le prove e, se passano, produce `dist\Pixakeet.exe` (file unico, circa 25 MB). La prima volta compila anche libheif, e servono Docker e PowerShell 7: quella del pacchetto pillow-heif include x265, che è GPL. Alla fine controlla che ogni componente dell'exe sia in `THIRD-PARTY-NOTICES.txt`.

Poi crea l'installer, `dist\Pixakeet-<versione>-windows-x64-setup.exe`, con [NSIS](https://nsis.sourceforge.io) 3.11 o successivo. Se NSIS è in una cartella insolita, indicala nella variabile d'ambiente `NSIS`. La versione si cambia in `pixakeet\__init__.py`.

---

## Problemi comuni

| Problema | Soluzione |
|---|---|
| *Inserisci la chiave API OpenRouter* o errore 401 in Riconosci | Inserisci o rigenera la chiave in Impostazioni e premi *Verifica chiave* |
| Un file compare come «illeggibile» | Il file è danneggiato o non è un'immagine supportata (conta il contenuto, non l'estensione) |
| *Originale conservato* | La conversione è riuscita, ma l'originale contiene altre immagini o un video, è aperto in un altro programma o la sua unità non ha il Cestino |
| *Ha più fotogrammi o pagine* | È un'immagine animata o multipagina: scegli un altro formato di uscita e lascia spento *Sposta gli originali nel Cestino* |
| La chiave API risulta vuota dopo aver cambiato PC o account | La chiave è cifrata per l'utente Windows che l'ha salvata: inseriscila di nuovo |
| L'exe è lento ad aprirsi | È normale: l'exe a file unico si estrae ogni volta in una cartella temporanea. La versione installata si apre prima |
| Windows SmartScreen blocca l'exe o l'installer | *Ulteriori informazioni* → *Esegui comunque* (non sono firmati digitalmente) |
| L'installer dice che Pixakeet è aperto | Chiudilo e premi *Riprova*: l'installer non lo chiude mai a forza, per non interrompere una conversione |

La cronologia delle versioni è in [CHANGELOG.md](CHANGELOG.md).

## Licenza

[MIT](LICENSE): puoi usare, modificare e ridistribuire il codice liberamente. È fornito così com'è, senza garanzie. Il nome e il parrocchetto non rientrano nella licenza MIT: vedi [BRAND.md](BRAND.md). L'exe contiene anche software di altri, ogni parte con la propria licenza: vedi [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt) o *Impostazioni* → *Informazioni* → *Licenze*. I sorgenti di libheif e libde265 (LGPL) sono allegati a ogni release. Il carattere della scritta è un sottoinsieme rinominato di Merriweather Sans, con licenza [OFL](assets/brand/OFL-MerriweatherSans.txt).
