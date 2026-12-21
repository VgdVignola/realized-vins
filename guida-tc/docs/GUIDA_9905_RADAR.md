# Guida alla porta 9905 · Radar gare e scadenze

Indirizzo: dalla v2.49 si apre dal 9903, cioè il nome del server in Tailscale seguito da `:9903/radar` (dal telefono o dal Mac, con Tailscale acceso). Il vecchio indirizzo con `:9905` funziona ancora.
Questa guida si apre anche dalla pagina stessa: link **📘 Guida** in alto.

## In breve: cosa è

La 9905 serve a trovare **i Comuni da chiamare per la fornitura di energia elettrica**, da due lati:

1. **Radar avvisi** (pagina principale `/`): avvisi, manifestazioni di interesse, gare, RdO MePA, determine a contrarre per un **nuovo fornitore** di energia elettrica, su mappa e in tabella.
2. **Scadenze contratti** (`/scadenze`): i contratti di energia dei Comuni con la **data di scadenza** e la data del **primo contatto** (6 mesi prima).

Poi ci sono pagine di servizio: **Comuni non censiti** (`/non-censiti`), **Giri di aggiornamento** (`/giri`), **Coda del lavoro a mano** (`/coda`) e **Aggiorna Comuni** (`/aggiorna-comuni`).

**Cosa sapere subito:** la lista del Radar avvisi si ricalcola **ogni notte** (dalla versione 2.20.0) e dopo ogni giro delle gare durante il giorno. Guarda sempre la data in alto («radar aggiornato il …»): se non è di oggi o di stanotte, il giro non è andato a buon fine; premi **solo ricalcola** (dura pochi minuti) prima di fidarti degli stati.

## Pagina 1 · Radar avvisi (`/`)

### Cosa si vede

- In alto: la data dell'ultimo ricalcolo, il numero di voci e i link a **⏳ Scadenze contratti** e **📘 Guida**.
- **Pulsanti di stato** con il conteggio: `attiva`, `recente`, `scaduta`, `storica`. Accesi = mostrati. All'apertura sono accesi solo attiva e recente.
- **Filtri**: tipi di procedura, regioni (scelta multipla), periodo di pubblicazione, ricerca libera per ente o testo.
- **Mappa** con un punto per avviso e una **legenda** che cambia colore ai punti.
- **Tabella**: stato, tipo, ente, data di pubblicazione, scadenza o termine per rispondere, importo, CIG, titolo, link.

### Cosa vogliono dire gli stati

| Stato | Significato |
|---|---|
| attiva | ha una scadenza letta e non ancora passata: **si può ancora rispondere** |
| recente | pubblicata da meno di 60 giorni, senza scadenza letta: da aprire e controllare |
| scaduta | la scadenza letta è passata |
| storica | più vecchia di 60 giorni e senza scadenza |

I calcoli valgono **al giorno dell'ultimo ricalcolo** (vedi la data in alto).

### Simboli accanto alle date

- **✓ verde** accanto a «Pubblicato»: date e importo letti davvero sulla pagina dell'avviso.
- **⚠ arancio**: la data di pubblicazione è il giorno in cui il radar ha trovato l'avviso, non quella vera.
- **ⓘ** accanto alla scadenza: il termine per rispondere è stato letto nell'atto; passa il mouse per vedere la frase.
- «nessun termine»: atto e allegati letti, non c'è un termine per rispondere (determina, adesione, impegno).
- «da controllare»: il testo non è più scaricabile dall'albo; il termine va letto aprendo l'atto.

### Tutorial

**A. Vedere gli avvisi a cui si può ancora rispondere in Campania**

1. Controlla la data in alto. Se non è di oggi o di stanotte, premi **solo ricalcola** e aspetta che accanto compaia «aggiornato il …».
2. Lascia acceso solo il pulsante **attiva**.
3. In **tutte le regioni** spunta Campania.
4. Clicca sull'intestazione **Scadenza / termine** per ordinare: in alto le più vicine.
5. Clicca **apri** su una riga per leggere l'avviso sul sito del Comune o sull'albo.

**B. Vedere cosa è uscito nell'ultimo mese**

1. Accendi **attiva** e **recente**.
2. Nel menu del periodo scegli **ultimi 30 giorni**.
3. Se vuoi solo le procedure «vere», in **tutti i tipi** spunta Manifestazione di interesse, Avviso pubblico, Indagine di mercato, Procedura negoziata, RdO / Trattativa MePA, Gara / Bando.

**C. Capire chi è il Comune prima di chiamare**

1. Clicca **📇** accanto al nome dell'ente (o «scheda» nel fumetto sulla mappa).
2. A destra si apre la **scheda radar**: punteggio con semaforo, abitanti, come compra (affidamenti diretti, convenzioni, gare), Consip, ultimo fornitore, spesa per l'energia (SIOPE 2023–2025 e 2026 parziale), qualificazione ANAC, come rivolgersi, contatti, e tutti i suoi avvisi nel radar.
3. Con **🗺 Scheda mappa 9903** vedi la scheda completa del 9903 nello stesso riquadro; con **↗** la apri in una finestra nuova.

**D. Colorare la mappa in modo utile**

1. Premi **🗺 Legenda** se non è visibile.
2. Nel menu della legenda scegli come colorare: stato dell'avviso, come compra l'energia (Consip, salvaguardia, libero), punteggio del Comune, canale di acquisto dai CIG ANAC, clienti preferiti.
3. Clicca su una voce della legenda per **nascondere** quei punti (anche dalla tabella); «mostra tutto» li rimette.

**E. Aggiornare il radar a mano**

1. Scegli la regione accanto al pulsante (Campania di base; «tutta Italia» dura molte ore).
2. Premi **⟳ Aggiorna il radar a oggi**: rilegge TED, i siti dei Comuni della regione e le pagine trovate, poi ricalcola e verifica date e termini. Accanto vedi la fase e i secondi passati.
3. Se ti basta ricalcolare con i dati già scaricati (per esempio la mattina, dopo il giro notturno), premi **solo ricalcola**: è molto più veloce.

**Altre comodità**: clic sulle intestazioni per ordinare; trascina le intestazioni per spostare le colonne (l'ordine resta salvato nel browser); **↺ colonne** rimette l'ordine iniziale. La tabella mostra al massimo 600 righe: se sono di più, restringi i filtri.

## Pagina 2 · Scadenze contratti (`/scadenze`)

### Cosa si vede

Una riga per contratto di energia (elettrica, gas, illuminazione) di ogni Comune d'Italia, con importo, data di sottoscrizione, **data di scadenza**, **affidabilità della data** (Liv.), **primo contatto** (= scadenza meno 6 mesi), CIG e i link agli atti. Le righe **arancio** scadono entro 6 mesi: è il momento di chiamare.

### Affidabilità della data (colonna Liv.)

| Liv. | Da dove viene la data | Quanto fidarsi |
|---|---|---|
| A | letta sulla determina (passa il mouse sulla data per la frase) | alta |
| B | contratto perfezionato + durata dichiarata ad ANAC | buona |
| C | data di pubblicazione + durata ANAC, o adesione a convenzione + 12 mesi | stima: verificare sull'atto |
| C~ | stima dalla cadenza dei rinnovi | errore tipico ±2–4 mesi: serve solo a decidere quando chiamare |
| D | nessuna durata | data da leggere sull'atto |

### Tutorial

**A. La lista della settimana**

1. Premi **📋 Lista della settimana**: mostra i Comuni grandi e medi (G e M) con scadenza entro 6 mesi.
2. Ordina per **Primo contatto**.
3. Per ogni riga apri **📄 Albo** (la determina che cita il CIG) o **📋 ANAC** (il record del CIG) per controllare la data prima di chiamare.

**B. Cercare un Comune o una provincia**

1. Scrivi il nome nel campo **Comune o oggetto**, oppure scegli regione e provincia.
2. Con **tutte le righe → solo contratti** togli allacci, pagamenti e altre voci che non sono contratti.
3. Con **salvaguardie** vedi i Comuni in salvaguardia: sono da contattare.

**C. Leggere le colonne dei link**

- 📄 Albo · 🏛 Trasparenza · 📎 PDF · 🌐 Sito: atti che citano davvero il CIG.
- «—» = cercato e non trovato su quella fonte; «·» = non ancora cercato.

## Pagina 3 · Comuni non censiti (`/non-censiti`)

Comuni che **non hanno nessun CIG di energia elettrica dal 2023**. Per ognuno si guarda l'ultimo contratto 2019–2022 (ANAC) e i pagamenti delle bollette (SIOPE, ultimi 12 mesi). La situazione più interessante è **«paga senza CIG»**: paga bollette ma non ha un contratto tracciato, quindi è probabilmente in **salvaguardia**. Da verificare e da chiamare. Filtri per situazione, evidenze negli atti, dimensione e regione.

## Pagine di servizio

- **Giri di aggiornamento** (`/giri`): esito degli ultimi giri automatici delle fonti (🟢 tutto ok · 🟡 avvisi · 🔴 errori) e anomalie aperte.
- **Coda del lavoro a mano** (`/coda`): Comuni da verificare a mano, in ordine di priorità. Quando hai controllato un Comune scegli lo stato e salva: resta segnato «a mano» con la data e **vale più del calcolo automatico**.
- **Aggiorna Comuni** (`/aggiorna-comuni`): aggiornamento completo di uno o più Comuni (nomi o codici IPA separati da virgola, o una provincia, o una regione). Prima premi **Mostra il piano** (cosa si aggiorna, con quale fonte, data dell'ultimo aggiornamento), poi **▶ Aggiorna tutto**. Si può mettere in pausa, fermare e ripartire dai Comuni rimasti. «Comuni in parallelo»: più alto = più veloce ma più memoria.

Queste tre pagine non hanno un link nell'intestazione: si aprono scrivendo l'indirizzo.

## Come funziona dietro

### Da dove vengono gli avvisi

1. **Albi e archivi dei Comuni** già letti dai giri (`dati/atti-albo`, `dati/atti-energia`), classificati per tipo di procedura con regole fisse (nessun modello di linguaggio).
2. **Siti dei Comuni**: pagine «Bandi di gara e contratti», avvisi e trasparenza; una pagina si riscarica solo se è cambiata.
3. **TED**: le gare europee sopra soglia (codici CPV della fornitura di energia elettrica).

Si tengono solo gli atti che parlano di fornitura di energia elettrica e si scartano liquidazioni, pagamenti, fatture, volture, bonus e simili. Da ogni avviso si leggono CIG, importo, scadenza e termine per rispondere, anche negli allegati.

### Da dove vengono le scadenze

- **ANAC** (CIG e SmartCIG): data del contratto e durata. Nessuna data viene inventata: senza durata la scadenza resta vuota (livello D).
- **Determine sugli albi** che citano il CIG: se la scadenza è scritta nell'atto diventa livello A.
- **SIOPE** (pagamenti delle bollette) per i Comuni non censiti. SIOPE non dice chi è il fornitore.

### Quando si aggiorna

| Cosa | Quando |
|---|---|
| Gare TED e siti dei Comuni della Campania | ogni notte (giro delle 2:30) e a reazione durante il giorno, quando la fonte cambia |
| Siti dei Comuni delle altre regioni | mercoledì e sabato, tre regioni a turno (massimo 2 ore per giro) |
| Scadenze contratti, determine nuove, salvaguardia | mercoledì e sabato |
| Albi delle altre piattaforme | mercoledì e sabato, a turno per provincia |
| Indice PA, tabelle L. 190, fonti sorvegliate | primo e terzo sabato del mese |
| Lista del Radar avvisi (ricalcolo con verifica di date e termini) | ogni notte, passo «radar» del giro delle 2:30 |
| Lista del Radar avvisi (ricalcolo veloce) | dopo ogni giro delle gare durante il giorno, e quando premi ⟳ Aggiorna o solo ricalcola |

Tutti i dati **si aggiungono, non si sostituiscono**.

## Limiti noti (da sapere prima di fidarsi dei numeri)

- **Fino alla versione 2.19 il Radar avvisi non si ricalcolava da solo**: gli stati potevano restare vecchi. Dalla 2.20.0 si ricalcola ogni notte; se la data in alto è vecchia, il passo «radar» della notte è fallito (lo vedi nella barra dei giri del 9903).
- **I siti dei Comuni si leggono ogni giorno solo per la Campania**. Le altre regioni passano a turno, tre per volta, il mercoledì e il sabato: un avviso fuori Campania può arrivare con giorni di ritardo. Per una regione precisa premi Aggiorna scegliendola.
- **Blocchi dei siti**: alcuni albi rifiutano le nostre richieste. I siti Halley chiudono la connessione allo scarico dei PDF; VenereWeb risponde 403 su molti Comuni (Piemonte in coda); www.servizipubblicaamministrazione.it rifiuta spesso (Calabria, Sicilia, Basilicata). Per quei Comuni avvisi e atti possono mancare.
- **Storico VenereWeb**: l'albo VenereWeb mostra solo le pubblicazioni in corso; lo storico si costruisce fotografando l'albo ogni 3 giorni (dalla versione 2.18.0, 14/12/2026), quindi gli atti tolti dall'albo prima delle fotografie mancano.
- **ANAC**: da agosto 2026 ripubblica ogni mese la stessa foto SmartCIG ferma a giugno. I doppioni sono già tolti, ma i contratti SmartCIG più recenti di giugno 2026 possono mancare.
- **Date stimate**: le scadenze di livello C e C~ sono stime. Prima di dire una data al Comune, aprire l'atto.
- **Le pagine sono a fondo scuro**: vanno portate a testo scuro su fondo chiaro come tutte le altre (da fare).

## Se qualcosa non va

| Cosa vedi | Cosa vuol dire | Cosa fare |
|---|---|---|
| «radar aggiornato il …» di giorni fa | La lista non è stata ricalcolata | Premere **solo ricalcola** |
| La mappa è grigia o vuota | Il browser non raggiunge le mappe OpenStreetMap o i filtri escludono tutto | Controllare internet; premere «tutti» nei filtri |
| La scheda 📇 dice «scheda non disponibile» | Il 9903 non risponde | Aspettare il riavvio (ogni 10 minuti arriva il codice nuovo) o controllare `systemctl status vins-9903` |
| Il pulsante Aggiorna è grigio | Un aggiornamento è già in corso | Aspettare: accanto si vede la fase |
| La pagina non si apre | Il servizio 9905 è fermo o il server è spento | Controllare Tailscale; sul server `systemctl status vins-9905` |
