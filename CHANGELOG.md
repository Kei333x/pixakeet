# Cronologia

## 2.1.0 — 2026-12-28

### Novità
- Installer per Windows, in inglese e italiano: vale solo per l'utente attuale e non chiede permessi di amministratore. La versione installata si apre prima dell'exe a file unico, che resta disponibile.

## 2.0.0 — 2026-12-28

**Photo Suite diventa Pixakeet**, con nome, icona e colori nuovi. Impostazioni e chiave API si ritrovano da sole; la cartella `%APPDATA%\PhotoSuite` resta intatta e la versione vecchia continua a funzionare.

### Novità
- Interfaccia in **inglese**, che è la lingua predefinita anche per chi arriva da Photo Suite. L'italiano si sceglie in *Settings* → *Language*. I segnaposto dei nomi funzionano in entrambe le lingue.
- Gli strumenti si chiamano Prepara, Componi, Rinomina, Privacy e Riconosci, con una riga di spiegazione. I preset sono diventati ricette: Apri ovunque, Per un sito, Da allegare, Da pubblicare, Annuncio.
- Ricette personali: si salvano con un nome tutte le opzioni di Prepara.
- Foto in PDF, una per pagina, in A4 o grandi quanto la foto.
- Ritaglio a proporzione (1:1, 4:5, 16:9, A4…), al centro o con bordi.
- «Riconosci» legge anche oggetti in vendita, scontrini e documenti, o i dati scelti da te. Le carte PSA funzionano come prima.
- I nomi proposti dall'AI si controllano e correggono accanto alla foto prima di rinominare. Prima la rinomina partiva subito.
- I dati letti dall'AI restano salvati sul PC, cifrati: la stessa foto non si paga due volte. Si cancellano da Impostazioni.
- Pulsante Ferma per le operazioni su più file.
- Scorciatoie: `Ctrl+1…6` cambia pagina, `Ctrl+Invio` preme il pulsante principale, `Alt+↑ ↓` sposta nella lista.
- L'app avvisa quando non riesce a stare sotto il peso massimo richiesto.

### Progetto
- L'exe non contiene più x265, che è GPL: i file HEIC si scrivono con Kvazaar (BSD). Si leggono come prima.
- *Settings* → *About* → *Licenses* apre le licenze di tutti i componenti (`THIRD-PARTY-NOTICES.txt`). I sorgenti di libheif e libde265 (LGPL) stanno accanto all'exe in ogni release.
- Il codice ha la licenza MIT. Nome e parrocchetto ne restano fuori: vedi `BRAND.md`.

### Cambia rispetto a prima
- **Incompatibile:** gli originali vanno nel Cestino invece di essere eliminati. Dove il Cestino non c'è (rete, schede, chiavette) restano al loro posto, con un avviso.
- **Incompatibile:** «Larghezza» e «Altezza» non ingrandiscono più le foto piccole, nemmeno con le ricette pronte. Per ingrandire si usa la percentuale.
- **Incompatibile:** l'exe si chiama `Pixakeet.exe`: i collegamenti a quello vecchio vanno rifatti.

### Correzioni
- I collage ignoravano il profilo colore: le foto Display P3 degli iPhone risultavano spente.
- Con PNG il campo «Peso massimo» era attivo ma senza effetto. Ora è spento.
- Pulire un AVIF animato e ruotato chiudeva l'app all'improvviso.
- «Solo GPS» falliva sui TIFF compressi con dati di scatto e, nei JPG, poteva rendere illeggibili le note del produttore.
- Convertendo un TIFF si perdeva tutto l'EXIF, anche con «Mantieni».
- Le foto molto rumorose non si salvavano in JPG a qualità alta.
- I PNG con un colore indicato come trasparente uscivano con quel colore sullo sfondo; i TIFF in virgola mobile uscivano neri.
- Le immagini in scala di grigi a 16 bit non avevano né miniatura né anteprima.
- Le foto animate (JPG con video) venivano eliminate con l'originale. Ora l'originale resta, con un avviso.
- «Sovrascrivi» cambiava la data di creazione del file.
- Un collage di migliaia di foto poteva superare il lato massimo di un JPG.
- L'EXIF delle foto ridotte o ritagliate dichiarava ancora le misure originali.
- Un file che aveva già il nome giusto poteva essere rinominato in `_1`, secondo l'ordine della lista.
- Le immagini oltre 300 megapixel vengono rifiutate subito: potevano esaurire la memoria.
- Un `settings.json` illeggibile veniva sovrascritto, perdendo chiave e ricette. Ora resta accanto a quello nuovo come `settings.json.bak`.
- Con lo schermo ingrandito la finestra poteva uscire dallo schermo e le righe della lista si sovrapponevano.

### Prestazioni
- Conversione e pulizia lavorano su un massimo di 4 foto insieme invece di 2; restano 2 con foto oltre 60 megapixel.

## 1.1.0 — 2026-12-22

### Perdita di dati
- Convertire un file nel suo stesso formato e nella stessa cartella sovrascriveva l'originale senza avvisare. Ora crea `_1`.
- Due conversioni in parallelo con lo stesso nome di uscita potevano sovrascriversi a vicenda.
- La pulizia dei metadati riduceva GIF, WEBP, PNG e TIFF animati o multipagina al primo fotogramma.
- Una rinomina interrotta lasciava file con estensione `.__ren__`. Ora il lotto torna ai nomi originali.
- «Elimina originali» cancellava HEIC e JPG con più immagini salvandone una sola. Ora l'originale resta, con un avviso.
- **Incompatibile:** le immagini animate o multipagina non si convertono più con «Originale» o «Elimina originali», perché ne restava solo il primo fotogramma.
- «Sovrascrivi» nei metadati ora chiede conferma, e la chiusura della finestra anche, se c'è un'operazione in corso.
- «Sovrascrivi» riduceva in silenzio a 8 bit i file con profondità maggiore. Ora si rifiuta.
- Un errore di scrittura durante la sovrascrittura poteva rovinare la foto: ora la sostituzione è atomica.

### Privacy e sicurezza
- «Rimuovi tutti» e «Solo GPS» lasciavano la posizione in XMP (anche dentro l'EXIF), immagini secondarie e video delle foto animate.
- La pulizia di un `.heif` creava un `.heic` pulito e lasciava intatto l'originale.
- «Rimuovi tutti» in conversione conservava i commenti JPEG e i metadati HEIC.
- La chiave API è cifrata con DPAPI e non può comparire nei messaggi di errore. **Incompatibile:** dopo il primo salvataggio la 1.0 non la legge più.
- I commenti contenuti nei JPG venivano inviati a OpenRouter insieme alla foto.
- Si aprono solo i formati supportati: un file PostScript rinominato `.jpg` non raggiunge più Ghostscript.
- Pillow 13.0 e requests 2.33 come versioni minime, per le vulnerabilità corrette.

### Correzioni
- Un errore in anteprima, o una chiave API sbagliata, bloccava per sempre gli aggiornamenti della finestra.
- Dopo «Rimuovi tutti» le foto degli smartphone risultavano ruotate.
- La pulizia dei metadati cambiava la data del file e, nei HEIC multipli, l'immagine principale.
- Colori sbagliati convertendo immagini CMYK e bianco pieno convertendo PNG a 16 bit.
- Rinumerando file già numerati comparivano suffissi `_1` superflui e sparivano righe dalla lista.
- Il pulsante «Rimuovi» non funzionava con il cursore in un campo di testo.
- Testi tagliati in Converti, Rinomina e Impostazioni; suggerimenti dei campi mai visibili.
- «A coppie» con due soli file chiedeva dove salvare; con un numero dispari ignorava l'ultimo in silenzio.
- Le foto doppie della stessa faccia di una carta PSA venivano ignorate.
- Un retro PSA poteva prendere il nome di un'altra carta con le stesse 3 cifre finali. Ora, nel dubbio, non sceglie.
- Con il servizio AI occupato l'analisi falliva subito. Ora fa fino a 3 tentativi.
- Nella rinomina `{larghezza}` e `{altezza}` risultavano scambiate per le foto scattate in verticale.
- Numeri non validi in «Dimensioni» e «Peso massimo» erano sostituiti in silenzio: ora vengono segnalati.
- Un `settings.json` danneggiato poteva impedire l'avvio.
- Errore con percorsi relativi passati da riga di comando.

### Prestazioni
- I collage caricano una foto alla volta e hanno un limite di dimensioni.
- Miniature e anteprime JPEG sono decodificate a risoluzione ridotta; l'anteprima non aspetta più le miniature.
- Cartelle, metadati e rinomine vengono elaborati in background.

### Progetto
- Test automatici, lint, CI su GitHub, build in ambiente isolato a partire da `PhotoSuite.spec`.

## 1.0

Prima versione: unisce Collage Maker e HEIC to JPG. Nuova interfaccia, conversione multi-formato con preset, rinomina con annullamento, pulizia dei metadati e flusso PSA con una sola chiamata AI per foto.
