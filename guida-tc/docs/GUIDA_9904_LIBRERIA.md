# Guida alla porta 9904 · Libreria atti

Indirizzo: dalla v2.49 si apre dal 9903, cioè il nome del server in Tailscale seguito da `:9903/libreria` (dal telefono o dal Mac, con Tailscale acceso). Il vecchio indirizzo con `:9904` funziona ancora.
Questa guida si apre anche dalla pagina stessa: link **📘 Guida** in alto.

## In breve: cosa è e cosa non è

- La 9904 è il **cruscotto dello scaricatore** della libreria atti: mostra a che punto è lo scarico dei PDF, permette di metterlo in pausa, cambiare la velocità e scegliere le parole (i «termini») con cui si scelgono gli atti.
- La 9904 **non è il posto dove si cercano e si leggono gli atti**. Per cercare un Comune e vedere i suoi atti si usa la pagina **Libreria Comuni** del 9903: stesso indirizzo con `:9903/libreria-comuni`. I file veri stanno nella cartella `C:\Realized\library` del server.
- **Oggi lo scarico dei PDF è in pausa** (dalla versione 2.14.2): i siti Halley chiudono la connessione quando scarichiamo («Connection reset»). Il giro automatico fa solo le **schede** degli atti (senza rete). Quindi è normale vedere il cruscotto fermo o con numeri che non salgono.

## Cosa si vede nella pagina

Dall'alto in basso:

1. **Stato** (in corso / in pausa / fermo) e dove sta lavorando: Comune, fase, anno.
2. **Due barre**: la prima conta i Comuni fatti sul totale della provincia; la seconda dice a che punto è il Comune in corso (la ricerca vale il 40%, lo scarico il 60%).
3. **Otto riquadri con i numeri**: PDF scaricati, MB archiviati, atti trovati / fatti, doppioni · errori · Comuni bloccati, tempo trascorso, tempo stimato che manca, spazio libero sul disco, velocità.
   - Lo spazio libero è **verde** sopra 12 GB, **giallo** tra 6 e 12 GB, **rosso** sotto 6 GB.
4. **Pulsanti**: ⏸ Pausa / ▶ Riprendi, velocità da 1x a 100x.
5. **Finestre in parallelo**: una barra da 1 a 25 (quante richieste lavorano insieme).
6. **Tempi di estrazione**: una tabella Comune per Comune (tempo, atti, PDF, MB) con la media e la stima per i Comuni rimasti.
7. **Termini di selezione**: le parole con cui si sceglie se un atto interessa, la casella «Scarica tutto l'archivio» e il pulsante per filtrare l'archivio di Agerola.

La pagina si aggiorna da sola ogni 2 secondi. In alto a sinistra c'è l'ora dell'ultimo aggiornamento; se compare «lo scaricatore non scrive da oltre 2 minuti» vuol dire che lo scaricatore è fermo o si è bloccato. In quel caso (dalla versione 2.20.0) lo stato diventa rosso, «fermo · ultimo segnale …», e i numeri sotto sono quelli di quel momento, non di adesso.

## Tutorial passo passo

### 1. Controllare se lo scarico sta lavorando

1. Apri la pagina 9904.
2. Guarda lo **stato** in alto: verde «in corso» = sta lavorando; rosso «fermo · ultimo segnale …» = non sta lavorando da quella data.
3. Guarda la riga piccola in alto: se dice «lo scaricatore non scrive da oltre 2 minuti», non sta lavorando (oggi è il caso normale, perché lo scarico dei PDF è in pausa).
4. Per sapere quando ha girato l'ultima volta, il registro è `dati/libreria-giro.log` sul server: ogni riga ha data, ora e durata.

### 2. Mettere in pausa e riprendere

1. Premi **⏸ Pausa**: lo scaricatore finisce la richiesta in corso e si ferma.
2. Il pulsante diventa **▶ Riprendi**: premilo per ripartire dallo stesso punto.
3. La pausa vale solo per lo scarico in corso. Non ferma i giri notturni del 9903.

### 3. Cambiare la velocità o le finestre in parallelo

1. **Velocità** (1x … 100x): riduce l'attesa tra una richiesta e l'altra (0,6 secondi a 1x). Vale subito.
2. **Finestre in parallelo** (1 … 25): quante richieste lavorano insieme. Vale dalla fase successiva.
3. Consiglio: **resta a 1x–5x e 3–6 finestre**. Più in alto si va, più i siti dei Comuni ci bloccano.
4. Se un sito risponde «403» o «429» (= «non ti voglio» / «troppe richieste») il **freno automatico** riporta velocità e finestre a 1 e aspetta 30 secondi. Non serve fare niente.

### 4. Aggiungere o togliere un termine di selezione

1. Nel riquadro **Termini di selezione** scrivi la parola nuova (esempio: `teleriscaldamento`) e premi **＋ Aggiungi** o Invio.
2. Per togliere un termine, clicca sul suo pulsante (quello con la ✕).
3. Come si confronta: si cerca nell'**oggetto** dell'atto, senza maiuscole e senza accenti. Le parole corte (fino a 4 lettere, come `pod`, `pdr`, `gas`, `luce`, `enel`) valgono solo come **parola intera**: `gas` non trova «gastronomia». Le parole lunghe valgono anche come pezzo di parola: `energetic` trova «energetico» ed «energetica».
4. Le modifiche valgono **dalla prossima partenza** dello scaricatore, non da subito.

### 5. Scaricare tutto l'archivio di un Comune

1. Spunta **Scarica tutto l'archivio**: lo scaricatore ignora i termini e prende ogni atto. I file vanno in una cartella separata `<Comune>_tutto`.
2. Dopo, con **♻ Estrai solo i pertinenti** si ricava dall'archivio completo la cartella con i soli atti che hanno un termine, senza riscaricare niente.
3. Attenzione: questo pulsante oggi funziona **solo per Agerola (NA)**, il Comune di prova. Per altri Comuni serve il comando sul server: `python3 libreria_filtra.py <Comune>_tutto <Comune> <PROV>`.
4. Ricordati di togliere la spunta, altrimenti anche i giri successivi scaricano tutto.

### 6. Trovare i file scaricati

- **PDF**: `C:\Realized\library\<PROV>\<Comune>\<anno>\pdf\` (sotto c'è anche `testo\` con il testo estratto).
- **Schede degli atti** (una riga per atto, con numero, data, ufficio, responsabile, CIG, POD, PDR, fornitori, link): `dati/libreria-atti/<PROV>/<Comune>/<anno>.jsonl` e l'indice unico `indice.csv`, copiati anche in `C:\Realized\library`.

### 7. Cercare un Comune e leggerne gli atti

1. Apri **Libreria Comuni** sul 9903 (`:9903/libreria-comuni`).
2. Scrivi il nome del Comune o filtra per regione.
3. Apri la vista esplosa: anagrafica, atti di energia trovati sugli albi e spesa SIOPE.

## Come funziona dietro

### Due livelli

1. **Schede** (senza rete, veloci): per ogni Comune si leggono gli atti di energia già trovati dagli albi (`dati/atti-albo`, `dati/atti-energia`) e si scrive una scheda per atto dal 2025. Funziona per **tutte** le piattaforme di albo.
2. **PDF** (con rete, lento): si scaricano determine e delibere con un termine nell'oggetto. Funziona **solo per gli albi Halley**. Oggi è in pausa (vedi «Limiti noti»).

### Quando gira

- Il **giro della libreria** parte da solo ogni giorno alle **12:15** e alle **19:15** (lontano dal giro notturno delle 2:30).
- Un solo giro alla volta (c'è un «lucchetto»): se il giro precedente non è finito, il nuovo esce subito.
- Ordine delle province: prima Campania, Molise, Basilicata, Puglia, Calabria, poi tutte le altre d'Italia. Si possono scegliere le province nel file `dati/libreria-province.json` (esempio: `{"province": ["NA", "SA"]}`).
- Il registro con i tempi (durata per provincia, ritmo, stima per le rimaste) è in `dati/libreria-giro.log`.

### Regole di sicurezza

- I dati **si aggiungono, non si sostituiscono**: niente viene cancellato o riscritto.
- Sotto **12 GB** liberi lo scaricatore prova a liberare spazio; sotto **6 GB** si ferma.
- Se un Comune risponde 403 o 429 già alla prima richiesta, viene segnato «bloccato» e si passa al successivo.
- Solo regole Python, nessun modello di linguaggio: nessun costo di chiavi API.

## Limiti noti (da sapere prima di fidarsi dei numeri)

- **PDF fermi**: dal 13/12/2026 i siti Halley chiudono la connessione al nostro scarico (circa 395 Comuni, 0 PDF nuovi). Il giro fa solo le schede. Per riattivare i PDF si mette `"pdf": true` in `dati/libreria-province.json`, ma **finché non c'è uno scarico lento e dichiarato è sconsigliato**: si rischia di farsi bloccare per più tempo.
- **Solo Halley** per i PDF: per gli altri albi (Urbi, JCityGov, OpenWeb, VenereWeb…) ci sono le schede ma non i PDF.
- **Le schede contengono solo gli atti di energia** già trovati dai lettori degli albi, dal 2025 in poi. Un atto che il lettore dell'albo non ha visto non c'è nemmeno nella libreria.
- Il pulsante **📂 Apri cartella nel Finder** funziona solo quando la pagina gira su un Mac: sul server non apre niente. Usa Esplora file di Windows su `C:\Realized\library`.
- Il pulsante **♻ Estrai solo i pertinenti** vale solo per Agerola (vedi tutorial 5).
- I numeri del cruscotto riguardano **l'ultimo scarico PDF**, non le schede: un cruscotto «vuoto» non vuol dire libreria vuota.

## Se qualcosa non va

| Cosa vedi | Cosa vuol dire | Cosa fare |
|---|---|---|
| «lo scaricatore non scrive da oltre 2 minuti» | Lo scarico non è in corso (oggi è normale: PDF in pausa) | Niente. Per le schede guarda `dati/libreria-giro.log` |
| Spazio libero rosso | Meno di 6 GB liberi: lo scarico si ferma | Liberare spazio sul disco C: del server |
| Molti «bloccati» | I siti dei Comuni ci rifiutano | Abbassare velocità e finestre; non insistere |
| La pagina non si apre | Il servizio 9904 è fermo o il server è spento | Controllare Tailscale; sul server `systemctl status vins-9904` |
