/* Guide interattive — tutorial che si sovrappongono alla dashboard.
   Il resto dello schermo si scurisce, resta illuminato solo l'elemento di cui si parla;
   un fumetto spiega cosa fare. Tre tipi di passo:
     leggi  → si va avanti con «Avanti»
     clic   → la guida aspetta che tu clicchi l'elemento illuminato
     scrivi → la guida aspetta che tu scriva nel campo illuminato
   Le guide non salvano mai dati: nei moduli si chiude sempre senza salvare. */

const Tour = {
  guida:null, id:'', i:0, el:null, fatto:false, _via:[],
  CHIAVE:'guida-tc-tour-fatti',

  /* ------------------------------------------------------------ le guide */
  GUIDE:{
    primi:{titolo:'Primi passi', durata:'2 minuti', pagina:'', passi:[
      {sel:'.brand', titolo:'VinS', testo:'Questo è <b>VinS</b>, il tuo strumento di lavoro da Tecnico Commerciale: clienti, agenda, messaggi, sopralluoghi, offerte e gestionale in un posto solo. L’icona della scheda del browser è il pallino giallo con la V.'},
      {sel:'#vins-v2-etichetta', facoltativo:true, titolo:'Quale VinS stai usando', testo:'La fascia in alto dice la versione e la porta: <b>VinS v3 · porta 9901</b> è la copia in ristrutturazione (7 pagine, un solo modo per ogni cosa). Il lavoro di tutti i giorni resta sulla v2 (9900) finché la v3 non è pronta.'},
      {sel:'#menu', titolo:'Le pagine del lavoro', testo:'In alto le pagine di tutti i giorni: <b>Oggi</b>, <b>Clienti</b>, <b>Agenda</b>, <b>Messaggi</b>, <b>Sopralluoghi</b>. Il resto è in <b>Altro</b> (si apre e si chiude con un clic) e sotto c’è il <b>Manuale operativo</b>.'},
      {sel:'#q', titolo:'Dove lo trovo?', testo:'Scrivi cosa vuoi fare («chiudere una nota», «creare il cliente su gestionale», «piano di battaglia») e VinS ti dice dove andare. L’ultima riga passa la domanda a VgdV.'},
      {sel:'#brain-drop', facoltativo:true, titolo:'📥 Companybrain', testo:'Trascina qui file o cartelle: entrano intatti nell’archivio e poi li classifichi dal <b>Brain</b>.'},
      {sel:'#versione', titolo:'La versione e le novità', testo:'Il numero della versione: un clic apre lo <b>storico</b>, con cosa è cambiato e, su ogni voce, «Apri» e «❓ Guida» per provare subito la novità.'},
      {sel:'#wa-switch', titolo:'WhatsApp', testo:'Pallino <b>verde</b>: il numero è collegato e i messaggi arrivano da soli. <b>Giallo</b>: da collegare con il QR. Si vedono anche i messaggi che mandi dal telefono.'},
      {sel:'#mail-switch', titolo:'Mail', testo:'La casella che VinS legge, con le ultime 50 mail e la ricerca. Verde = aggiornata da poco, giallo = vecchia, rosso = errore.'},
      {sel:'#sync-g', titolo:'↻ Sync G: aggiorna tutto', testo:'Un solo tasto per WhatsApp, mail, Google Calendar e Google Tasks. <b>Verde</b> allineato, <b>giallo</b> modifiche in attesa, <b>rosso</b> errore. Parte da solo ogni 15 minuti (nella copia di sviluppo è spento).'},
      {sel:'#meteo-bt', titolo:'Meteo su Napoli', testo:'Oggi e i 7 giorni dopo con la % di pioggia: <b>rosse oltre il 30%</b>, attenzione ai sopralluoghi.'},
      {sel:'#piu-bolla', titolo:'＋ Tutte le funzioni veloci', testo:'Il tasto ＋ in basso a destra: nuovo cliente, nuovo preventivo, nuovo sopralluogo, bigliettino, 🎙 registra, piramide, VgdV e 🐞 segnala. Sul telefono le stesse funzioni stanno nella barra in basso.'},
      {sel:'#aiuto-sez', titolo:'❓ Aiuto della pagina', testo:'Su ogni pagina: la <b>guida</b> (a cosa serve e come si usa), un <b>esempio animato</b> e, dove c’è, il <b>tutorial</b> sulla pagina vera.'},
      {sel:'#aiuto-bt', titolo:'? Guide', testo:'Tutti i tutorial e il <b>percorso completo</b>, capitolo per capitolo, nell’ordine in cui si lavora.'}
    ]},

    dashboard:{titolo:'Dashboard e sottoprodotti', durata:'2 minuti', pagina:'dashboard', passi:[
      {vista:'dashboard', testo_:'Dashboard', dove:'#contenuto h1', titolo:'La settimana a colpo d’occhio', testo:'In alto la <b>condizione operativa</b> (cap. 9): confronta questa settimana con la precedente e ti dice cosa fare (start up, rischio, allarme, ritmo, prosperità).'},
      {testo_:'Sottoprodotti della settimana', dove:'#contenuto h2', titolo:'I sottoprodotti', testo:'I risultati intermedi che portano alla vendita: telefonate su nuovi, appuntamenti, incontri, richieste, sopralluoghi, preventivi, chiusure. Le barre li confrontano con l’obiettivo del mansionario.'},
      {sel:'[data-sp="telefonateNuovi"]', azione:'scrivi', esempio:'0', min:1, titolo:'Si aggiornano quasi da soli', testo:'Molti numeri arrivano da soli: note dei clienti, esiti delle telefonate ai possibili clienti, attività chiuse in Agenda. Qui puoi correggerli a mano. <b>Prova a scrivere un numero</b> (non salviamo).'},
      {testo_:'Salva la settimana', dove:'#contenuto button', titolo:'Salvare', testo:'Con questo pulsante salvi le correzioni. Adesso <b>non premerlo</b>: era solo una prova.'},
      {testo_:'Genera il piano di battaglia', dove:'#contenuto button', titolo:'Il piano di battaglia', testo:'Il piano si consegna il <b>giovedì entro le 17</b>: xlsx compilato e caricato su gestionale (regola d’area), e si discute il lunedì 9–11. Da qui prepari il testo con i numeri della settimana già inseriti.'}
    ], dopo:() => { if(vistaCorrente === 'dashboard') vaiA('dashboard'); }},

    agenda:{titolo:'Agenda: impegni, recap e bozze', durata:'3 minuti', pagina:'agenda', passi:[
      {vista:'agenda', sotto:'matrice', testo_:'Q1', dove:'#contenuto h2, #contenuto h3', titolo:'La matrice delle priorità', testo:'Gli impegni divisi in 4 riquadri: <b>Q1 fai subito</b>, <b>Q2 pianifica</b> (dove si costruisce il lavoro), Q3 delega o raggruppa, Q4 elimina.'},
      {testo_:'+ Impegno', dove:'#contenuto button', azione:'clic', titolo:'Nuovo impegno', testo:'<b>Clicca qui</b> per vedere come si crea un impegno.'},
      {sel:'#ag-cliente', facoltativo:true, contenitore:'.campo', titolo:'Collega il cliente', testo:'Scegli il cliente dell’appuntamento: così la dashboard prepara da sola i <b>recap</b> (3 giorni prima, 24 ore prima, la mattina, il grazie della sera) come bozze da approvare.'},
      {sel:'#ag-luogo', facoltativo:true, contenitore:'.campo', titolo:'Il luogo', testo:'Il luogo serve per la mappa, i tempi di viaggio e l’indirizzo nei recap.'},
      {sel:'#modale .chiudi', azione:'clic', titolo:'Chiudi senza salvare', testo:'<b>Clicca la ×</b> per chiudere: era solo per vedere il modulo.'},
      {testo_:'✉️ Da inviare', dove:'#contenuto button', azione:'clic', titolo:'Le bozze da approvare', testo:'<b>Clicca</b>: qui trovi recap degli appuntamenti, solleciti delle fatture e ricevute, già scritti.'},
      {sel:'#bz-box', titolo:'Approvi sempre tu', testo:'Leggi la bozza, correggila se vuoi, poi <b>Approva e invia</b>: parte e finisce nella cartella del cliente. <b>Copia</b> per incollarla in Outlook, <b>Scarta</b> se non serve. Nessun messaggio parte da solo.'},
      {testo_:'€ Pagamenti', dove:'#contenuto button', titolo:'Pagamenti del giorno', testo:'Le scadenze e i solleciti delle fatture messi nel calendario.'},
      {testo_:'Arretrati', dove:'#contenuto button', titolo:'Gli arretrati', testo:'Le attività scadute e non chiuse: vanno completate, riprogrammate o archiviate con una nota. Quando chiudi un’attività fatta, indichi i <b>sottoprodotti</b> ottenuti e si sommano alla settimana.'},
      {vista:'agenda', sotto:'matrice', testo_:'✉️ Recap di domani', dove:'#contenuto button', titolo:'Il recap per te', testo:'Il riepilogo della giornata di domani per te (mail, calendario, WhatsApp): impegni, pagamenti, ricorrenze, sottoprodotti da recuperare.'}
    ], dopo:() => { if(typeof Agenda !== 'undefined') Agenda.vista = 'matrice'; }},

    clienti:{titolo:'Clienti: anagrafica e scheda', durata:'3 minuti', pagina:'clienti', passi:[
      {vista:'clienti', prima:() => { Clienti.vista = 'elenco'; Clienti.cerca = ''; }, testo_:'Clienti', dove:'#contenuto h1', titolo:'L’anagrafica', testo:'Il portafoglio clienti: quelli della lista aziendale e quelli che aggiungi tu. Lo stato (potenziale, attivo, fidelizzato…) si calcola dalle delibere, come nel cap. 5.'},
      {sel:'#cl-cerca', azione:'scrivi', esempio:'Caracciolo', min:3, titolo:'Cerca', testo:'<b>Scrivi</b> un nome, un telefono, una via o un codice CRM: l’elenco si filtra mentre scrivi.'},
      {sel:'.tabdati', titolo:'Cosa vedi in ogni riga', testo:'📍 indirizzo trovato sulla mappa · zona di Napoli · ⚠ cose da sistemare con la % di scheda completa · ⏰ il prossimo richiamo in scadenza.'},
      {sel:'#cl-stato', contenitore:'.campo', titolo:'Filtri', testo:'Filtra per stato. L’ultima voce, <b>«Da seguire oggi e in ritardo»</b>, ti mostra solo chi devi richiamare.'},
      {testo_:'Importa lista base', dove:'#contenuto button', titolo:'Liste dall’azienda', testo:'Quando l’azienda ti manda una nuova lista, la importi da qui: archivia una copia e aggiunge solo le novità, senza toccare le tue correzioni.'},
      {testo_:'Apri', dove:'.tabdati button', azione:'clic', titolo:'La scheda del cliente', testo:'<b>Clicca «Apri»</b> su un cliente.'},
      {sel:'#cl-com', facoltativo:true, titolo:'Comunicazioni', testo:'Le ultime mail e i messaggi WhatsApp del cliente, e la cartella in cui sono archiviati.'},
      {sel:'.cl-diario', titolo:'Le note', testo:'Le note degli incontri e delle telefonate, con le azioni da fare e le date. C’è una guida dedicata: «Scrivere una nota».'},
      {sel:'#modale .chiudi', azione:'clic', titolo:'Chiudi la scheda', testo:'<b>Clicca la ×</b> per tornare all’elenco.'}
    ], dopo:() => { if(typeof Clienti !== 'undefined'){ Clienti.cerca = ''; if(vistaCorrente === 'clienti') vaiA('clienti'); } }},

    note:{titolo:'Scrivere una nota dopo un incontro', durata:'2 minuti', pagina:'clienti', passi:[
      {vista:'clienti', prima:() => { Clienti.vista = 'elenco'; const c = STATO.clienti[0]; if(c) Clienti.apri(c.id); },
       testo_:'+ Nuova nota', dove:'#modale button', azione:'clic', titolo:'Nuova nota', testo:'Dopo ogni incontro o telefonata: <b>clicca «+ Nuova nota»</b>.'},
      {sel:'#n-ora', contenitore:'.griglia', titolo:'Quando e quanto', testo:'Data, ora e durata. Se hai usato il <b>timer della telefonata</b> nella scheda ▽, la durata è già scritta.'},
      {sel:'.nt-arg-k', contenitore:'.campo', titolo:'Argomenti trattati', testo:'Spunta di cosa avete parlato; sotto puoi aggiungerne altri a parole tue.'},
      {sel:'#n-testo', azione:'scrivi', esempio:'Ha 12 condomini al Vomero, assemblea il 25', min:5, titolo:'Il recap', testo:'<b>Scrivi</b> cosa vi siete detti, chi decide, i tempi: è la traccia per la prossima volta.'},
      {sel:'#n-fase', contenitore:'.campo', titolo:'Fase della piramide', testo:'Fin dove sei arrivato (approccio, indagine, stimolazione…): la piramide ▽ mostrerà dove è fermo ogni cliente e cosa fare dopo.'},
      {sel:'.nt-sp', contenitore:'.campo', titolo:'Sottoprodotti ottenuti', testo:'Sono già proposti dal tipo di contatto: si sommano da soli alla settimana.'},
      {sel:'.nt-a-testo', azione:'scrivi', esempio:'Mandare il preventivo', min:3, contenitore:'.nt-riga', titolo:'Da fare', testo:'<b>Scrivi</b> la prossima azione e dalle una data (con il menu «rapido»): comparirà nei promemoria e nella piramide.'},
      {sel:'#modale .azioni', titolo:'Salvare', testo:'«Salva nota» la salverebbe. Adesso chiudiamo <b>senza salvare</b>.'},
      {sel:'#modale .chiudi', azione:'clic', titolo:'Chiudi', testo:'<b>Clicca la ×</b>.'}
    ]},

    mappa:{titolo:'Mappa e giro della giornata', durata:'2 minuti', pagina:'clienti', passi:[
      {vista:'clienti', prima:() => { Clienti.vista = 'mappa'; }, ricarica:true, sel:'.cl-legenda', titolo:'Cosa vedi', testo:'Amministratori (pallino giallo), condomini (quadrato blu), cantieri aperti (✕ rossa). Spunta o togli le caselle per vedere solo quelli che ti servono.'},
      {sel:'#cl-mappa', titolo:'La mappa', testo:'Clicca un punto: vedi chi c’è, il telefono, «Apri in Google Maps» e <b>«+ Aggiungi al giro»</b>.'},
      {testo_:'🎯 La mia posizione', dove:'#contenuto button', titolo:'Da dove parti', testo:'Rileva dove sei: il giro partirà da qui.'},
      {sel:'#cl-giro', titolo:'Il giro migliore', testo:'Con le tappe aggiunte premi <b>«Calcola il giro migliore»</b>: ordine, minuti con il traffico e il link per aprire tutto il giro in Google Maps.'}
    ], dopo:() => { if(typeof Clienti !== 'undefined'){ Clienti.vista = 'elenco'; if(vistaCorrente === 'clienti') vaiA('clienti'); } }},

    prospetti:{titolo:'Possibili clienti e telefonate', durata:'2 minuti', pagina:'prospetti', passi:[
      {vista:'prospetti', testo_:'Possibili clienti', dove:'#contenuto h1', titolo:'Separati dai clienti', testo:'Le liste di contatti da acquisire, tue. Diventano clienti quando fissi l’appuntamento o nasce il rapporto.'},
      {testo_:'Importa contatti', dove:'#contenuto button', titolo:'Da dove arrivano', testo:'Studi trovati su Google Maps (con telefono), Registro Imprese (senza telefono, da completare) o un elenco incollato. Chi è già cliente viene saltato.'},
      {sel:'.pr-imbuto', titolo:'Le fasi', testo:'Da contattare → in contatto → interessato → appuntamento → cliente. Dopo 3 tentativi a vuoto va in pausa 30 giorni.'},
      {testo_:'📞 Da chiamare ora', dove:'#contenuto button', titolo:'La coda di chiamata', testo:'Prima i richiami scaduti, poi i nuovi più promettenti. Dopo ogni telefonata premi l’<b>esito</b>: «parlato» conta come telefonata su nuovi, «appuntamento» anche come appuntamento preso.'},
      {sel:'#contenuto .kpi', titolo:'I numeri della settimana', testo:'Telefonate su nuovi e appuntamenti si aggiornano da soli con gli esiti.'}
    ]},

    comunicazioni:{titolo:'Comunicazioni, WhatsApp e mail', durata:'2 minuti', pagina:'comunicazioni', passi:[
      {vista:'comunicazioni', testo_:'Comunicazioni', dove:'#contenuto h1', titolo:'Tutto in un posto', testo:'I messaggi WhatsApp e le mail dei clienti, raggruppati per cliente, con bozze di risposta da rivedere.'},
      {sel:'.cz-box', facoltativo:true, titolo:'Mittenti da censire', testo:'Chi ti ha scritto ma non è tra i clienti: <b>Crea cliente</b>, <b>Collega a…</b> un cliente esistente, <b>Possibile cliente</b> o <b>Ignora</b>. Solo dopo i messaggi vanno nella sua cartella.'},
      {testo_:'↻ Sincronizza WhatsApp', dove:'#contenuto button', titolo:'Aggiornare', testo:'I messaggi arrivano da soli; con questi pulsanti forzi un controllo subito.'},
      {sel:'#wa-switch', azione:'clic', titolo:'I canali collegati', testo:'<b>Clicca</b> per vedere numeri e caselle.'},
      {sel:'#canali-righe-wa', titolo:'Numeri WhatsApp', testo:'Ogni numero ha l’interruttore <b>Aggiornamenti</b> e il numero previsto (✎). «+ Aggiungi numero» mostra il QR da inquadrare con il telefono.'},
      {sel:'#canali-righe-mail', titolo:'Caselle mail', testo:'Con la ✎ scegli quali mail leggere (es. la cartella Realized S.r.l.) e chi le inoltra: il mittente vero viene letto nel testo dell’inoltro.'},
      {sel:'#modale .chiudi', azione:'clic', titolo:'Chiudi', testo:'<b>Clicca la ×</b>.'}
    ]},

    pagamenti:{titolo:'Pagamenti, fatture e solleciti', durata:'2 minuti', pagina:'pagamenti', passi:[
      {vista:'pagamenti', testo_:'Pagamenti', dove:'#contenuto h1', titolo:'Contratti e fatture', testo:'Per ogni lavoro: contratto, fatture, pagamenti ricevuti. La dashboard calcola scadenze e ritardi e prepara i messaggi.'},
      {testo_:'Impostazioni solleciti', dove:'#contenuto button', titolo:'Prima cosa: l’IBAN', testo:'Inserisci qui <b>IBAN e intestatario</b>: finiscono in tutti i messaggi al cliente.'},
      {testo_:'+ Contratto', dove:'#contenuto button', azione:'clic', titolo:'Nuovo contratto', testo:'<b>Clicca</b> per vedere il modulo.'},
      {sel:'.pag-pdf', facoltativo:true, titolo:'Dal PDF', testo:'Carica il PDF del contratto: i campi si compilano da soli, tu li controlli.'},
      {sel:'#pc-soggetto', contenitore:'.campo', titolo:'Chi paga', testo:'Amministratore o privato: il primo messaggio con la fattura cambia tono e contenuto.'},
      {sel:'#pc-terminiGiorni', contenitore:'.campo', titolo:'I termini', testo:'Giorni per pagare e decorrenza (data fattura o fine mese): da qui si calcola la scadenza di ogni fattura.'},
      {sel:'#modale .chiudi', azione:'clic', titolo:'Chiudi senza salvare', testo:'<b>Clicca la ×</b>. Le bozze dei solleciti (all’emissione, −15, −7, −1, poi +1, +3, +7, +15) le trovi in Agenda → Da inviare.'}
    ]},

    piramide:{titolo:'Piramide, telefonata di 5 minuti e sottoprodotti', durata:'3 minuti', pagina:'', passi:[
      {prima:() => { if(typeof Piramide !== 'undefined' && !Piramide.aperto) Piramide.commuta(); }, intro:true, titolo:'Apri la piramide', testo:'La piramide si apre dal tasto <b>＋ → 🔺 Piramide</b>. Ora la apro io per te.'},
      {sel:'.pir-svg', titolo:'Dove sono fermi i clienti', testo:'Ogni gradino è una fase della vendita (cap. 3): approccio, indagine, stimolazione, soluzione, obiezioni, chiusura. Clicca un gradino: come si fa, quando passare avanti, chi è fermo lì.'},
      {testo_:'📞 Telefonata', dove:'.pir-schede button', azione:'clic', titolo:'La telefonata di 5 minuti', testo:'<b>Clicca</b> per la guida alla telefonata di primo contatto.'},
      {sel:'.tel-timer', titolo:'Il timer', testo:'Avvialo quando l’amministratore risponde: la guida sotto segue il tempo e ti mostra la fase in cui dovresti essere. A 4:30 ti avvisa di chiudere.'},
      {sel:'.tel-guida', titolo:'Gli spunti', testo:'Per ogni fase: obiettivo e frasi pronte (script diretto o da referral, risposte alle obiezioni).'},
      {testo_:'📊 Sottoprodotti', dove:'.pir-schede button', azione:'clic', titolo:'I sottoprodotti', testo:'<b>Clicca</b> per l’imbuto della settimana.'},
      {sel:'.sp-oggi', titolo:'Obiettivo di oggi', testo:'Quanti te ne servono oggi per chiudere la settimana, e la condizione operativa.'},
      {sel:'.sp-tab', titolo:'Settimana per settimana', testo:'Questa settimana e le due precedenti. Clicca una riga per vedere da dove arrivano i numeri. Più sotto: la tua resa reale e il <b>fisso da 1.000 €</b> dell’Allegato 2.'},
      {sel:'#pir-pannello .pir-testa button', azione:'clic', titolo:'Chiudi', testo:'<b>Clicca la ×</b>.'}
    ]},

    settimana:{titolo:'Settimana tipo e piano di battaglia', durata:'2 minuti', pagina:'agenda', passi:[
      {vista:'agenda', sotto:'settimanaTipo', testo_:'Settimana tipo', dove:'#contenuto button', titolo:'La settimana tipo', testo:'Le attività che si ripetono ogni settimana: riunione di gruppo il <b>lunedì 9–11</b>, telefonate mar e gio 9–11, verifica di metà settimana il <b>mercoledì 16:30–18</b> con l’RC, piano di battaglia il <b>giovedì entro le 17</b> su gestionale, recap vocale alle 18.'},
      {sel:'.st-obiettivi', titolo:'Gli obiettivi della settimana', testo:'Telefonate, appuntamenti, incontri, richieste, sopralluoghi, preventivi e venduto dal resoconto Albert. Si aggiornano ogni settimana.'},
      {sel:'.st-cal', titolo:'Il calendario fisso', testo:'Clic su uno spazio vuoto per aggiungere un’attività ricorrente, clic su un blocco per cambiarla o chiuderla. Sono le stesse ricorrenze della Matrice e di Google Calendar.'},
      {sel:'.st-eventi', titolo:'Eventi particolari', testo:'Gli impegni una tantum delle prossime 2 settimane: quelli urgenti in rosso con ⚠. Le regole e i parametri stanno nel file di istruzioni del piano settimanale (Tools/agenda).'}
    ], dopo:() => { if(typeof Agenda !== 'undefined') Agenda.vista = 'matrice'; }},

    vocali:{titolo:'Note vocali, codifica e recap', durata:'2 minuti', pagina:'vocali', passi:[
      {vista:'vocali', testo_:'Nuova nota', dove:'#contenuto h3', titolo:'Registra', testo:'Scegli il tipo (anche <b>🌙 Recap della giornata</b> e <b>🛠 Miglioramento VinS</b>), il cliente se c’è, e registra o carica un audio.'},
      {sel:'.nv-filtri', titolo:'Codifica in azioni', testo:'Appena trascritta, ogni nota viene <b>codificata</b> dall’LLM di Impostazioni in azioni: appuntamenti, cose da fare, scheda cliente, possibili clienti, segnalazioni VinS. Il timbro dice «codificata ✓», «in parte» o «da codificare». «✨ Codifica tutte» sistema le arretrate; «🛠 Coda VinS» raccoglie errori e miglioramenti.'},
      {sel:'#nv-elenco', titolo:'La scheda della nota', testo:'Aprendo una nota vedi le azioni proposte: correggi data, cliente e testo, poi <b>Applica</b> o <b>Scarta</b>. Nulla parte da solo, e la trascrizione va nel diario di ogni cliente coinvolto.'},
      {sel:'#piu-bolla', titolo:'Il recap delle 18', testo:'Da lunedì a venerdì alle 18 VinS ti ricorda la nota di chiusura della giornata: la confronta con l’agenda del giorno e con le note ancora da codificare.'}
    ]},

    fidelizzazione:{titolo:'Fidelizzazione dei clienti', durata:'2 minuti', pagina:'fidelizzazione', passi:[
      {vista:'fidelizzazione', testo_:'Cruscotto contatti', dove:'#contenuto button', titolo:'Il cruscotto', testo:'Per ogni cliente con la spunta <b>⭐ Fidelizzato</b>: quante volte è stato contattato ogni mese (📣 eventi, ✉️ messaggi, 📞 telefonate, 🤝 incontri) e un semaforo sull’obiettivo del mansionario: sentito ogni settimana, visitato ogni mese.'},
      {sel:'.fd-kpi', titolo:'Chi rischia di raffreddarsi', testo:'In alto: quanti non senti da più di 7 giorni e quanti non visiti da più di 30.'},
      {testo_:'Occasioni e invii', dove:'#contenuto button', azione:'clic', titolo:'Le occasioni', testo:'<b>Clicca</b>: il calendario delle feste e delle stagioni, 1–2 al mese, con testi e biglietti da far approvare all’RA.'},
      {sel:'.fd-occ', titolo:'Bozze in blocco', testo:'«Prepara le bozze» crea un messaggio per ogni fidelizzato sul suo canale, con il biglietto allegato. Le approvi tutte insieme (WhatsApp uno ogni ~75 secondi) o una per una in Agenda → Da inviare.'}
    ], dopo:() => { if(typeof Fidelizzazione !== 'undefined') Fidelizzazione.scheda = 'cruscotto'; }},

    v2:{titolo:'✨ La nuova VinS più semplice', durata:'2 minuti', pagina:'oggi', passi:[
      {vista:'oggi', intro:true, titolo:'Si parte da «Oggi»', testo:'Tre colonne: <b>Da fare adesso</b>, <b>Fatto oggi</b>, <b>Da chiudere stasera</b> (gestionale, recap delle 18, Delta, piano di battaglia).'},
      {sel:'.og-piu', facoltativo:true, titolo:'＋ Attività', testo:'Ogni chiamata, incontro o sopralluogo si registra <b>una volta sola</b>: scheda cliente, sottoprodotti, agenda e gestionale si aggiornano insieme.'},
      {sel:'#menu .principale', facoltativo:true, titolo:'Il menu corto', testo:'Cinque voci: <b>Oggi, Clienti, Agenda, Messaggi, Sopralluoghi</b>. Tutto il resto è in <b>Altro</b>.'},
      {sel:'#piu-bolla', facoltativo:true, titolo:'Un solo tasto', testo:'Il <b>＋</b> in basso raccoglie Attività, Registra, Calendario, Piramide, VgdV e Segnala.'},
      {intro:true, titolo:'Salute e regole', testo:'In <b>Altro → Salute e regole</b> il semaforo dei servizi, «Ripara» e le regole di lavoro in un file solo.'}
    ]},

    gesti:{titolo:'🖐 I gesti sul telefono', durata:'3 minuti', pagina:'gesti', passi:[
      {vista:'gesti', intro:true, titolo:'Perché i gesti', testo:'Fuori ufficio si usa una mano sola: con <b>1, 2 e 3 dita</b> navighi VinS senza cercare i pulsanti. Questa è la <b>configurazione standard</b>; ogni gesto si può cambiare in questa pagina.'},
      {intro:true, titolo:'Le zone libere', testo:'I <b>bordi laterali</b> restano all’«Indietro» di Android, il <b>bordo in basso</b> alla Home. Parti sempre un po’ dentro lo schermo. Nel <b>calendario ruotato</b> valgono i suoi gesti; mappe e campi di testo non sono toccati.'},
      {intro:true, titolo:'1 dito — navigare', testo:'<b>⬅️ ➡️ sul contenuto</b>: pagina successiva/precedente (Oggi → Chiama → Agenda → Messaggi → Clienti → Sopralluoghi). <b>⬇️ in cima</b>: aggiorna (Sync G). <b>Doppio tocco sul titolo</b>: torna in cima.'},
      {intro:true, titolo:'1 dito — sugli elenchi', testo:'<b>➡️ su una riga</b>: fatto (Chiamato, Segna inviato, Caricata). <b>⬅️ su una riga</b>: rimanda o salta (Non serve). <b>Pressione lunga su una riga</b>: menu con Chiama, WhatsApp, ＋ Attività, Apri la scheda.'},
      {intro:true, titolo:'2 dita — viste', testo:'<b>⬅️ ➡️</b>: cliente successivo/precedente nella scheda aperta, oppure area successiva nel sopralluogo. <b>⬆️ ⬇️</b>: cambia il raggruppamento (es. in gestionale: per giorno, cliente, tipo). <b>Stringi / allarga</b>: vista compatta o dettagliata. <b>Tocco con 2 dita</b>: Indietro (chiude la finestra).'},
      {intro:true, titolo:'3 dita — scorciatoie', testo:'<b>⬆️</b> apre il ＋ · <b>⬇️</b> 🎙 registra · <b>⬅️ ➡️</b> pagine recenti · <b>tocco</b> 🔎 cerca. Se sul tuo Pixel hai attivato lo screenshot con 3 dita, cambia questi gesti qui.'},
      {sel:'.g-tab', facoltativo:true, titolo:'Cambiare un gesto', testo:'Accanto a ogni gesto scegli l’<b>azione</b> dal menu: cambia subito e resta salvata su questo telefono. Le righe in giallo sono diverse dallo standard.'},
      {intro:true, titolo:'La barra in basso', testo:'Quattro tasti attorno al ＋. Nel ＋ trovi tutte le funzioni: quelle già nella barra sono <b>trasparenti</b>. <b>Tieni premuta una tessera</b> e trascinala su un tasto della barra per sostituirlo; trascina un tasto su un altro per scambiarli.'},
      {intro:true, titolo:'Riscontri e standard', testo:'Durante un gesto compare l’<b>etichetta</b> al centro e il telefono <b>vibra</b> quando l’azione parte. «<b>↺ Torna allo standard</b>» ripristina tutto; l’interruttore in alto spegne i gesti.'}
    ]},

    albert:{titolo:'Caricare le attività su gestionale', durata:'3 minuti', pagina:'albert', passi:[
      {sel:'#menu .cap[data-vista="albert"]', titolo:'Quante ne mancano', testo:'Accanto alla voce del menu, un <b>pallino colorato per tipo</b> con il numero di attività ancora da caricare: 🔵 telefonate, 🟢 incontri, 🟠 sopralluoghi, 🩵 SMS/mail.'},
      {vista:'albert', prima:() => { Albert.vista = 'elenco'; }, sel:'.ab-sl', facoltativo:true, titolo:'Il caricamento dal browser', testo:'<b>🚀 Carica</b> apre gestionale su «Nuova Attività» e lo script <b>Tampermonkey</b> compila la scheda da solo. La prima volta installa lo script da qui.'},
      {sel:'.ab-tab thead', facoltativo:true, titolo:'Le colonne di gestionale', testo:'Per ogni attività: <b>Tipo, Motivo, Ramo, Categoria</b> (di base Generica · Building · IMPERMEABILIZZAZIONI) e la <b>nota</b> che andrà su Albert.'},
      {sel:'.ab-azioni', facoltativo:true, titolo:'Carica, modifica, elimina', testo:'<b>🚀</b> avvia il caricamento, <b>✏️</b> apre la finestra con tutti i campi (si salvano da soli), <b>🗑</b> la toglie dall’elenco senza cancellare la nota d’origine.'},
      {intro:true, titolo:'La nota: massimo 128 caratteri', testo:'Spazi compresi, con data e orario: <i>01/10/2026 ore 10:51 - Esito: parlato · …</i>. Oltre il limite la nota è rossa e il caricamento si blocca finché non la accorci.'},
      {intro:true, titolo:'Il salvataggio resta tuo', testo:'Su gestionale controlli i campi e premi <b>💾</b>. Poi nel riquadro verde <b>«✓ Salvata, segna in VinS»</b>: l’attività esce dall’elenco e i pallini si aggiornano. Se gestionale trova omonimi, clicchi quello giusto e lo script prosegue.'}
    ]},

    toni:{titolo:'Il tono dei messaggi', durata:'1 minuto', pagina:'comunicazioni', passi:[
      {vista:'comunicazioni', sel:'.tono-barra', facoltativo:true, titolo:'Quattro registri', testo:'Sopra ogni messaggio: <b>🎩 Formale tecnico</b> (Lei, titolo e cognome) · <b>🤝 Cordiale</b> (Lei, caldo) · <b>👋 Tu, per nome</b> · <b>🍻 Amico stretto</b>. Un tocco riscrive il testo cambiando solo il registro.'},
      {intro:true, titolo:'Il tono di base del cliente', testo:'Nella scheda del cliente (✏️ Modifica) scegli il <b>«Tono di base dei messaggi»</b>: bozze WhatsApp, SMS, mail e promemoria di quel cliente si adattano da soli. Date, importi, indirizzi e firma non cambiano; invii sempre tu.'}
    ]},

    telefono:{titolo:'📱 VinS sul telefono (Pixel 9)', durata:'2 minuti', pagina:'', passi:[
      {intro:true, titolo:'L’indirizzo giusto', testo:'Sul telefono apri <b>https://macbook-air-di-vincenzo.tail3c1ed9.ts.net</b> con Tailscale acceso. Con https funzionano il microfono e l’installazione: Chrome → ⋮ → <b>Installa app</b>.'},
      {intro:true, titolo:'Ruota il telefono', testo:'In orizzontale si apre il <b>calendario a tutto schermo</b>, lo stesso del Mac; tornando in verticale torni dov’eri. Al primo tocco VinS chiede il tutto schermo di Android.'},
      {intro:true, titolo:'I gesti', testo:'<b>Un dito ⬅️➡️</b> giorno avanti/indietro · <b>un dito ⬆️⬇️</b> scorre le ore · <b>due dita ⬆️⬇️</b> Giorno / 3 giorni / Settimana / Mese · <b>allarga o stringi</b> zoom delle ore (anche ＋ −) · <b>doppio tocco a due dita</b> oggi.'},
      {intro:true, titolo:'Modificare il calendario', testo:'<b>Tocco</b> su un impegno o su uno spazio libero = modifica o nuovo. <b>Pressione lunga e trascina</b> = sposta giorno e ora (dal bordo in basso cambi la durata), con ↩ Annulla e avvisi per riunione del lunedì e verifica del mercoledì.'},
      {intro:true, titolo:'Fasce e voce', testo:'<b>▦</b> mostra o nasconde fasce di lavoro e spazi liberi. <b>🎙</b> detta: «Sposta Rossi a giovedì alle 10», «Aggiungi sopralluogo Bianchi domani alle 15»: vedi l’anteprima e premi ✔ Applica.'}
    ]},

    vgdv:{titolo:'L’assistente VgdV', durata:'1 minuto', pagina:'', passi:[
      {prima:() => { if(typeof Assistente !== 'undefined' && !Assistente.aperto) Assistente.commuta(true); },
       sel:'#assist-dom', azione:'scrivi', esempio:'Come sto andando con i sottoprodotti?', min:5, titolo:'Fai una domanda', testo:'VgdV si apre dal tasto <b>＋ → 💬 VgdV</b> (o con ⌘K). <b>Scrivi</b> una domanda: sul mansionario, sui numeri, su come rispondere a un’obiezione. Puoi anche trascinare un file.'},
      {sel:'#assist-mic', facoltativo:true, titolo:'Parlare invece di scrivere', testo:'Il microfono detta la domanda; la spunta «voce» fa leggere la risposta.'},
      {sel:'#assist-corpo', titolo:'Le risposte', testo:'Risponde come un supervisore e dice sempre con quale motore lavora. Per chiudere: la × in alto o di nuovo ⌘K. La domanda di prova non è stata inviata.'}
    ], dopo:() => { if(typeof Assistente !== 'undefined' && Assistente.aperto) Assistente.commuta(); }}
  },
  /* ------------------------------------------------ il percorso completo
     Tutte le guide in sequenza, nell'ordine in cui si lavora, con una scheda di
     apertura per ogni capitolo e alla fine il piano di miglioramento sui dati veri. */
  CAPITOLI:[
    ['primi', 'Orientarsi', 'Prima di tutto: dove sono gli strumenti e cosa ti dicono i pallini in alto. Ogni mattina uno sguardo lì ti dice se WhatsApp e mail sono collegati e se c’è qualcosa da recuperare.'],
    ['dashboard', 'Misurare la settimana', 'Il mansionario (cap. 9) chiede di guardare i numeri ogni settimana: i sottoprodotti sono la strada che porta alla vendita. <b>Buona pratica:</b> il lunedì guarda la condizione operativa, il giovedì entro le 17 consegna il piano di battaglia su Albert.'],
    ['clienti', 'Il portafoglio clienti', 'L’anagrafica è la base di tutto: recap, mappa, solleciti e comunicazioni funzionano solo se le schede sono complete. <b>Buona pratica:</b> completa ogni giorno una scheda con ⚠ da sistemare.'],
    ['note', 'Dopo ogni incontro', 'La nota è la tua memoria: argomenti, recap e prossimo passo con una data. <b>Buona pratica:</b> scrivila entro 10 minuti dall’incontro, in macchina, prima del successivo.'],
    ['mappa', 'Organizzare il giro', 'Mezze giornate per zona: meno strada, più incontri. <b>Buona pratica:</b> il giovedì, mentre fissi gli appuntamenti, guarda la mappa e raggruppa per quartiere.'],
    ['prospetti', 'Trovare clienti nuovi', 'L’amministratore è il terminale giusto (cap. 4). Le liste di possibili clienti sono separate dai clienti e tue. <b>Buona pratica:</b> tieni sempre almeno 40 contatti in coda per la settimana.'],
    ['piramide', 'Telefonare e vendere', 'La piramide rovesciata (cap. 3): prima vendi te stesso, poi l’azienda, il prodotto, il prezzo. <b>Buona pratica:</b> martedì e giovedì 9:00–12:30, timer acceso, massimo 5 minuti a telefonata, obiettivo l’appuntamento.'],
    ['settimana', 'Il ritmo della settimana', 'La settimana tipo del mansionario adattata alle regole d’area: riunione del lunedì, verifica del mercoledì, piano di battaglia del giovedì. <b>Buona pratica:</b> ogni giovedì alle 14:30 apri gestionale e compila il piano; ogni sera alle 18 registra il recap.'],
    ['vocali', 'Parlare invece di scrivere', 'Ogni nota vocale diventa azioni: appuntamenti, richiami, schede cliente aggiornate. <b>Buona pratica:</b> registra in macchina subito dopo l’incontro e applica le azioni la sera.'],
    ['agenda', 'Pianificare e confermare', 'L’Agenda è il tuo segretario: impegni, recap ai clienti, pagamenti, arretrati. <b>Buona pratica:</b> collega sempre il cliente all’appuntamento, così i recap si preparano da soli; ogni mattina svuota «Da inviare».'],
    ['comunicazioni', 'Tenere i contatti', 'WhatsApp e mail finiscono nella scheda e nella cartella del cliente. <b>Buona pratica:</b> censisci subito chi ti scrive la prima volta: da lì in poi viene riconosciuto da solo.'],
    ['pagamenti', 'Incassare', 'Il compenso matura solo quando il cliente paga (contratto, All. 3). <b>Buona pratica:</b> registra la fattura il giorno dell’emissione: il primo messaggio con i termini parte già corretto.'],
    ['fidelizzazione', 'Tenere vicini i clienti', 'Il cliente fidelizzato va sentito ogni settimana e visitato ogni mese (cap. 5). <b>Buona pratica:</b> ogni lunedì guarda il cruscotto e chiama chi è in giallo o rosso.'],
    ['vgdv', 'Farsi aiutare', 'VgdV conosce il mansionario e i tuoi numeri: usalo per preparare un incontro, rispondere a un’obiezione o capire cosa migliorare.']
  ],

  percorso(){
    const passi = [];
    this.CAPITOLI.forEach(([id, nome, perche], n) => {
      const g = this.GUIDE[id], prec = n ? this.GUIDE[this.CAPITOLI[n - 1][0]] : null;
      const cap = 'Cap. ' + (n + 1) + '/' + this.CAPITOLI.length + ' · ' + nome;
      passi.push({intro:true, cap, titolo:'Capitolo ' + (n + 1) + ' — ' + nome,
        testo: perche + `<p class="tour-cap-info">In questo capitolo: <b>${U.esc(g.titolo)}</b> · ${g.passi.length} passi · ${g.durata}</p>`,
        prima: () => { try { chiudiModale(); if(prec && prec.dopo) prec.dopo(); if(typeof Piramide !== 'undefined' && Piramide.aperto) Piramide.commuta();
                             if(typeof Assistente !== 'undefined' && Assistente.aperto) Assistente.commuta(); } catch(e){} }});
      g.passi.forEach(x => passi.push(Object.assign({}, x, {cap})));
    });
    passi.push({intro:true, cap:'Il tuo piano', titolo:'Cosa migliorare adesso', testo:'<p>Controllo i tuoi dati…</p>',
      prima: async () => {
        const ultimo = this.GUIDE[this.CAPITOLI[this.CAPITOLI.length - 1][0]];
        try { if(ultimo.dopo) ultimo.dopo(); if(typeof Assistente !== 'undefined' && Assistente.aperto) Assistente.commuta(); } catch(e){}
        const p = this.guida.passi[this.guida.passi.length - 1];
        p.testo = await this.piano();
      }});
    return {titolo:'Percorso completo', durata:'circa 25 minuti', passi};
  },

  /* il piano di miglioramento: controlli sui dati veri, ognuno con un «Vai» */
  async piano(){
    const voci = [];
    const add = (ok, testo, vai, guida) => voci.push({ok, testo, vai, guida});
    const prendi = async u => { try { return await API.get(u); } catch(e){ return null; } };
    const [canali, bozze, agenda, pag, prosp] = await Promise.all([prendi('/canali'), prendi('/bozze'), prendi('/agenda'), prendi('/pagamenti'), prendi('/prospetti')]);
    if(canali){
      const wa = (canali.whatsapp || []).some(w => w.connesso);
      add(wa, wa ? 'WhatsApp collegato' : 'WhatsApp non collegato: i messaggi dei clienti non arrivano', 'comunicazioni', 'comunicazioni');
      const mail = ((canali.email || {}).caselle || []).filter(c => c.attivo);
      const mailOk = mail.length && mail.every(c => !c.errore);
      add(mailOk, mailOk ? 'Posta collegata e letta' : 'Nessuna casella mail attiva o c’è un errore', 'comunicazioni', 'comunicazioni');
      if(canali.daCensire) add(false, canali.daCensire + ' mittenti da censire: crea la loro posizione cliente', 'comunicazioni', 'comunicazioni');
    }
    const iban = pag && ((pag.impostazioni || {}).iban);
    add(!!iban, iban ? 'IBAN impostato per le fatture' : 'IBAN non impostato: i messaggi delle fatture avrebbero «[IBAN da impostare]»', 'pagamenti', 'pagamenti');
    const cl = STATO.clienti || [];
    const daSistemare = cl.filter(c => (c.avvisi || []).length).length;
    if(cl.length) add(!daSistemare, daSistemare ? daSistemare + ' schede clienti con ⚠ da sistemare (email, cellulare, nome)' : 'Schede clienti complete', 'clienti', 'clienti');
    const luoghi = (typeof Clienti !== 'undefined' && Clienti.luoghi) || [];
    const nonLoc = luoghi.filter(l => !l.lat).length;
    if(luoghi.length) add(!nonLoc, nonLoc ? nonLoc + ' indirizzi non ancora sulla mappa: «📍 Localizza indirizzi»' : 'Tutti gli indirizzi sono sulla mappa', 'clienti', 'mappa');
    const senzaNote = cl.filter(c => !(c.seguiti || []).length).length;
    if(cl.length) add(senzaNote < cl.length, senzaNote === cl.length ? 'Nessuna nota ancora: dopo il primo incontro scrivine una' : (cl.length - senzaNote) + ' clienti con note', 'clienti', 'note');
    if(agenda){
      const oggi = U.oggi();
      const futuri = (agenda.voci || []).filter(v => v.tipo === 'una' && (v.data || '') >= oggi && /incontr|sopralluog|appuntament|assemble/i.test(v.t || ''));
      const senza = futuri.filter(v => !v.clienteId).length;
      if(futuri.length) add(!senza, senza ? senza + ' appuntamenti senza cliente collegato: niente recap automatici' : 'Appuntamenti collegati ai clienti: i recap si preparano da soli', 'agenda', 'agenda');
    }
    if(bozze){
      if(bozze.bozze.length) add(false, bozze.bozze.length + ' bozze da approvare in Agenda → Da inviare', 'agenda', 'agenda');
      bozze.interni.forEach(x => add(false, x.testo, 'agenda', 'agenda'));
    }
    if(prosp) add((prosp.prospetti || []).length >= 40, (prosp.prospetti || []).length ? (prosp.prospetti || []).length + ' possibili clienti in lista (obiettivo: almeno 40 da chiamare a settimana)' : 'Nessuna lista di possibili clienti: importa gli studi da Google Maps', 'prospetti', 'prospetti');
    if(typeof Piramide !== 'undefined'){
      const a = Piramide.analisi(), rit = a.righe.filter(r => r.ritardo > 0 && Piramide.IMBUTO.includes(r.k));
      add(!rit.length, rit.length ? 'Sottoprodotti in ritardo: ' + rit.map(r => r.o.nome.toLowerCase()).slice(0, 3).join(', ') : 'Sottoprodotti al passo', 'dashboard', 'piramide');
    }
    const da = voci.filter(v => !v.ok), ok = voci.filter(v => v.ok);
    return `<p>${da.length ? 'Ecco da dove partire, in ordine:' : 'Tutto in ordine: continua così.'}</p>
      <ul class="tour-piano">${da.concat(ok).map(v => `<li class="${v.ok ? 'ok' : 'da'}">${v.ok ? '✓' : '⚠'} ${U.esc(v.testo)}
        ${v.ok ? '' : `<button class="b piccolo" onclick="Tour.chiudi();vaiA('${v.vai}')">Vai</button>
          <a href="#" onclick="Tour.avvia('${v.guida}');return false">guida</a>`}</li>`).join('')}</ul>
      <p class="tour-cap-info">Riapri il percorso o le singole guide quando vuoi dal pulsante «? Guide».</p>`;
  },

  cartaPercorso(){
    let da = 0;
    try { da = Number(localStorage.getItem('guida-tc-percorso-passo') || 0); } catch(e){}
    const fatto = this.fatti().includes('percorso'), tot = this.percorso().passi.length;
    return `<div class="tour-percorso"><div><b>🧭 Percorso completo</b>
        <small>Tutti gli strumenti in sequenza, nell’ordine in cui si lavora, con consigli per usarli al meglio e alla fine il tuo piano di miglioramento · ${this.CAPITOLI.length} capitoli · circa 25 minuti</small></div>
      <div class="tour-percorso-az">${da > 0 && !fatto ? `<button class="b primario piccolo" onclick="chiudiModale();Tour.avvia('percorso', ${da})">Riprendi (passo ${da + 1}/${tot})</button>
          <button class="b piccolo" onclick="chiudiModale();Tour.avvia('percorso')">Da capo</button>`
        : `<button class="b primario piccolo" onclick="chiudiModale();Tour.avvia('percorso')">${fatto ? '✓ Rifai' : 'Inizia'}</button>`}
        <button class="b piccolo" onclick="chiudiModale();Tour.avvia('percorso', ${tot - 1})">Solo il piano</button></div></div>`;
  },

  PAGINE:{dashboard:'dashboard', agenda:'agenda', clienti:'clienti', prospetti:'prospetti', comunicazioni:'comunicazioni', pagamenti:'pagamenti'},

  /* ------------------------------------------------------------ motore */
  fatti(){ try { return JSON.parse(localStorage.getItem(this.CHIAVE) || '[]'); } catch(e){ return []; } },
  segna(id){ try { const f = this.fatti(); if(!f.includes(id)) f.push(id); localStorage.setItem(this.CHIAVE, JSON.stringify(f)); } catch(e){} },

  monta(){
    setTimeout(() => {
      let visto = false;
      try { visto = !!localStorage.getItem('guida-tc-tour-invito'); } catch(e){}
      if(visto || this.fatti().includes('primi')) return;
      const d = document.createElement('div');
      d.className = 'tour-invito'; d.id = 'tour-invito';
      d.innerHTML = `<div class="tour-invito-testa" title="Tieni premuto e trascina per spostare"><b>Prima volta qui?</b>
          <button class="tour-x" title="Chiudi" aria-label="Chiudi" onclick="Tour.chiudiInvito()">×</button></div>
        <p>Un giro guidato di un minuto: ti mostro dove sono gli strumenti.</p>
        <div class="azioni"><button class="b primario piccolo" onclick="Tour.chiudiInvito();Tour.avvia('primi')">Giro di 1 minuto</button>
        <button class="b piccolo" onclick="Tour.chiudiInvito();Tour.avvia('percorso')">Percorso completo</button>
        <button class="b fantasma piccolo" onclick="Tour.chiudiInvito()">Più tardi</button></div>`;
      document.body.appendChild(d);
      this.spostabile(d);
    }, 2500);
  },
  chiudiInvito(){ try { localStorage.setItem('guida-tc-tour-invito', '1'); } catch(e){} const d = document.getElementById('tour-invito'); if(d) d.remove();
    if(this._invitoResize){ window.removeEventListener('resize', this._invitoResize); this._invitoResize = null; } },

  /* v2.27.3 — il riquadro «Prima volta qui?» si sposta tenendo premuto (mouse, dito o penna) in un punto
     qualsiasi che non sia un pulsante; resta sempre dentro lo schermo, anche se la finestra si rimpicciolisce. */
  spostabile(d){
    const dentro = (x, y) => {
      const W = window.innerWidth, H = window.innerHeight, w = d.offsetWidth, h = d.offsetHeight;
      d.style.left = Math.round(Math.max(4, Math.min(W - w - 4, x))) + 'px';
      d.style.top = Math.round(Math.max(4, Math.min(H - h - 4, y))) + 'px';
      d.style.bottom = 'auto'; d.style.right = 'auto';
    };
    let via = null;
    d.addEventListener('pointerdown', e => {
      if(e.button > 0 || e.target.closest('button, a, input, select, textarea')) return;
      const r = d.getBoundingClientRect();
      via = {id:e.pointerId, dx:e.clientX - r.left, dy:e.clientY - r.top};
      d.setPointerCapture(e.pointerId); d.classList.add('trascino'); e.preventDefault();
    });
    d.addEventListener('pointermove', e => { if(via && e.pointerId === via.id) dentro(e.clientX - via.dx, e.clientY - via.dy); });
    const fine = e => { if(!via || e.pointerId !== via.id) return; via = null; d.classList.remove('trascino');
      try { d.releasePointerCapture(e.pointerId); } catch(_){} };
    d.addEventListener('pointerup', fine); d.addEventListener('pointercancel', fine);
    this._invitoResize = () => { if(d.style.top) { const r = d.getBoundingClientRect(); dentro(r.left, r.top); } };
    window.addEventListener('resize', this._invitoResize);
  },

  apriElenco(){
    const f = this.fatti(), qui = Object.entries(this.GUIDE).find(([, g]) => g.pagina && g.pagina === vistaCorrente);
    const riga = ([id, g]) => `<div class="tour-riga"><div><b>${f.includes(id) ? '✓ ' : ''}${U.esc(g.titolo)}</b>
        <small>${g.passi.length} passi · ${g.durata}</small></div>
      <button class="b ${f.includes(id) ? '' : 'primario'} piccolo" onclick="chiudiModale();Tour.avvia('${id}')">${f.includes(id) ? 'Rivedi' : 'Avvia'}</button></div>`;
    modale(`<h3>Guide passo passo</h3>
      ${typeof Dove !== 'undefined' ? `<div class="dove-box"><label for="dove-q"><b>Dove lo trovo?</b> Scrivi cosa vuoi fare</label>
        <input id="dove-q" type="search" autocomplete="off" placeholder="Es. cambiare lo stato di un cliente, foto del sopralluogo…"
          oninput="Dove.cerca(this.value)"><div id="dove-ris"></div></div>` : ''}
      <p class="cl-origine">Ogni guida illumina gli strumenti uno alla volta e ti chiede di cliccare o scrivere. Non salva nulla: nei moduli si chiude sempre senza salvare. Esc per uscire.</p>
      ${this.cartaPercorso()}
      ${qui ? '<h4 class="tour-sez">Per questa pagina</h4>' + riga(qui) : ''}
      <h4 class="tour-sez">Tutte le guide (${f.filter(x => this.GUIDE[x]).length}/${Object.keys(this.GUIDE).length} fatte)</h4>
      ${Object.entries(this.GUIDE).map(riga).join('')}`);
    setTimeout(() => { const q = document.getElementById('dove-q'); if(q && !matchMedia('(pointer:coarse)').matches) q.focus(); }, 80);
  },

  async avvia(id, da){
    this.chiudi(true);
    this.guida = id === 'percorso' ? this.percorso() : this.GUIDE[id]; this.id = id;
    this.i = Math.max(0, Math.min(Number(da) || 0, (this.guida ? this.guida.passi.length : 1) - 1));
    if(!this.guida) return;
    const velo = document.createElement('div'); velo.id = 'tour-velo'; velo.className = 'tour-velo';
    const buco = document.createElement('div'); buco.id = 'tour-buco'; buco.className = 'tour-buco';
    const fum = document.createElement('div'); fum.id = 'tour-fumetto'; fum.className = 'tour-fumetto';
    document.body.append(velo, buco, fum);
    const ridisegna = () => this.posiziona();
    window.addEventListener('resize', ridisegna); window.addEventListener('scroll', ridisegna, true);
    const tasti = e => { if(e.key === 'Escape'){ e.stopPropagation(); this.chiudi(); } };
    document.addEventListener('keydown', tasti, true);
    this._globali = () => { window.removeEventListener('resize', ridisegna); window.removeEventListener('scroll', ridisegna, true);
                            document.removeEventListener('keydown', tasti, true); };
    this._timer = setInterval(() => { if(this.el && !document.contains(this.el)){ const p = this.guida.passi[this.i]; this.el = this.trova(p); } this.posiziona(); }, 400);
    this.passo();
  },

  trova(p){
    if(!p) return null;
    const vis = e => e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
    let e = null;
    if(p.sel) e = [...document.querySelectorAll(p.sel)].find(vis) || null;
    else if(p.testo_) e = [...document.querySelectorAll(p.dove || 'button, a, h1, h2, h3')].find(x => vis(x) && (x.innerText || '').trim().startsWith(p.testo_)) || null;
    if(e && p.contenitore) e = e.closest(p.contenitore) || e;
    return e;
  },

  async passo(){
    const g = this.guida;
    if(!g) return;
    (this._via || []).forEach(f => f()); this._via = [];
    const p = g.passi[this.i];
    this.fatto = !p.azione || p.azione === 'leggi';
    if(this.id === 'percorso') try { localStorage.setItem('guida-tc-percorso-passo', String(this.i)); } catch(e){}
    try {
      if(p.vista === 'agenda' && p.sotto && typeof Agenda !== 'undefined') Agenda.vista = p.sotto;
      if(p.prima) await p.prima();
      if(p.vista && (vistaCorrente !== p.vista || p.ricarica || p.sotto)) await vaiA(p.vista);
    } catch(e){ console.warn('[guida]', e); }
    let el = null;
    for(let t = 0; t < 25 && !el && !p.intro; t++){ el = this.trova(p); if(!el) await new Promise(r => setTimeout(r, 160)); }
    if(!el && p.facoltativo && this.i < g.passi.length - 1){ this.i++; return this.passo(); }
    this.el = el;
    if(el){
      el.scrollIntoView({block:'center', behavior:'smooth'});
      await new Promise(r => setTimeout(r, 380));
      this.ascolta(p, el);
    }
    this.disegnaFumetto(p, !!el);
    this.posiziona();
  },

  ascolta(p, el){
    if(p.azione === 'clic'){
      const f = () => { this.fatto = true; setTimeout(() => this.avanti(), 350); };
      el.addEventListener('click', f, {once:true});
      this._via.push(() => el.removeEventListener('click', f));
    }
    if(p.azione === 'scrivi'){
      const campo = el.matches('input,textarea,select') ? el : el.querySelector('input,textarea');
      if(!campo) { this.fatto = true; return; }
      setTimeout(() => campo.focus(), 400);
      const f = () => {
        const ok = (campo.value || '').trim().length >= (p.min || 1);
        if(ok && !this.fatto){ this.fatto = true; this.disegnaFumetto(p, true); }
      };
      campo.addEventListener('input', f);
      this._via.push(() => campo.removeEventListener('input', f));
    }
  },

  disegnaFumetto(p, trovato){
    const g = this.guida, fum = document.getElementById('tour-fumetto');
    if(!fum) return;
    const ultimo = this.i === g.passi.length - 1;
    const invito = p.intro ? '' : !trovato ? '<p class="tour-avviso">Non vedo questo elemento adesso (forse dipende dai dati): vai pure avanti.</p>'
      : p.azione === 'clic' ? '<p class="tour-invito-az">👉 Clicca sull’elemento illuminato</p>'
      : p.azione === 'scrivi' ? `<p class="tour-invito-az">✍️ Scrivi nel campo illuminato${p.esempio ? ', per esempio: <i>' + U.esc(p.esempio) + '</i>' : ''} ${this.fatto ? '<b class="tour-ok">✓ fatto</b>' : ''}</p>` : '';
    const puoi = this.fatto || !trovato;
    fum.classList.toggle('intro', !!p.intro);
    fum.innerHTML = `<div class="tour-intest"><span>${U.esc(g.titolo)}${p.cap ? ' · ' + U.esc(p.cap) : ''} · ${this.i + 1}/${g.passi.length}</span>
        <button class="tour-x" title="Chiudi la guida (Esc)" onclick="Tour.chiudi()">×</button></div>
      <div class="tour-barra"><i style="width:${Math.round(100 * (this.i + 1) / g.passi.length)}%"></i></div>
      <h4>${U.esc(p.titolo || '')}</h4><div class="tour-testo">${p.testo || ''}</div>${invito}
      <div class="tour-comandi">
        <button class="b fantasma piccolo" ${this.i ? '' : 'disabled'} onclick="Tour.indietro()">← Indietro</button>
        ${!puoi ? '<a href="#" class="tour-salta" onclick="Tour.avanti(true);return false">salta</a>' : ''}
        <button class="b primario piccolo" ${puoi ? '' : 'disabled'} onclick="Tour.avanti(true)">${ultimo ? 'Fine ✓' : 'Avanti →'}</button></div>`;
  },

  posiziona(){
    const buco = document.getElementById('tour-buco'), velo = document.getElementById('tour-velo'), fum = document.getElementById('tour-fumetto');
    if(!buco || !fum) return;
    const W = window.innerWidth, H = window.innerHeight;
    if(!this.el || !document.contains(this.el)){
      buco.style.display = 'none';
      velo.style.clipPath = 'none';
      fum.style.left = Math.max(12, (W - fum.offsetWidth) / 2) + 'px'; fum.style.top = Math.max(12, (H - fum.offsetHeight) / 2) + 'px';
      return;
    }
    const r = this.el.getBoundingClientRect(), pad = 6;
    const x = Math.max(0, r.left - pad), y = Math.max(0, r.top - pad);
    const w = Math.min(W - x, r.width + 2 * pad), h = Math.min(H - y, r.height + 2 * pad);
    Object.assign(buco.style, {display:'block', left:x + 'px', top:y + 'px', width:w + 'px', height:h + 'px'});
    // velo con un foro: fuori si blocca il clic, dentro il foro l'elemento resta cliccabile
    velo.style.clipPath = `path(evenodd, "M0 0H${W}V${H}H0Z M${x} ${y}h${w}v${h}h${-w}Z")`;
    const fw = fum.offsetWidth, fh = fum.offsetHeight, m = 14;
    let left = Math.min(Math.max(12, r.left), W - fw - 12), top;
    if(r.bottom + m + fh < H) top = r.bottom + m;
    else if(r.top - m - fh > 0) top = r.top - m - fh;
    else { top = Math.max(12, Math.min(H - fh - 12, r.top)); left = r.right + m + fw < W ? r.right + m : Math.max(12, r.left - m - fw); }
    fum.style.left = left + 'px'; fum.style.top = top + 'px';
  },

  avanti(forza){
    if(!this.guida) return;
    if(!forza && !this.fatto) return;
    if(this.i >= this.guida.passi.length - 1){
      const id = this.id, titolo = this.guida.titolo;
      this.segna(id);
      if(id === 'percorso'){ this.CAPITOLI.forEach(([g]) => this.segna(g)); try { localStorage.removeItem('guida-tc-percorso-passo'); } catch(e){} }
      this.chiudi(); avviso('Guida completata: «' + titolo + '» ✓', 'ok'); return;
    }
    this.i++; this.passo();
  },
  indietro(){ if(this.i > 0){ this.i--; this.passo(); } },

  chiudi(silenzioso){
    (this._via || []).forEach(f => f()); this._via = [];
    if(this._globali) this._globali(); this._globali = null;
    clearInterval(this._timer);
    ['tour-velo', 'tour-buco', 'tour-fumetto'].forEach(id => { const e = document.getElementById(id); if(e) e.remove(); });
    const g = this.guida;
    this.guida = null; this.el = null;
    if(g && !silenzioso){
      try { if(document.getElementById('velo').classList.contains('aperto') && document.querySelector('#modale #n-testo, #modale #pc-cliente, #modale #ag-cliente, #modale .canali')) chiudiModale(); } catch(e){}
      try { if(typeof Piramide !== 'undefined' && Piramide.aperto) Piramide.commuta(); } catch(e){}
      try { if(g.dopo) g.dopo(); } catch(e){}
    }
  }
};
