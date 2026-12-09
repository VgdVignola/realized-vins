/* Aiuto di sezione — il pulsante «❓ Aiuto» in alto porta la guida della pagina aperta.
   Tre schede: Guida (a cosa serve e come si usa), Esempio (una dimostrazione animata con il
   CSS: un cursore finto clicca e scrive su una copia semplificata della pagina, senza toccare
   i dati veri) e Tutorial (la guida passo passo sulla pagina vera, dove c'è: Tour.GUIDE).
   Autore: Vincenzo Arch. Vignola — Scheda VgdV per Realized (v1.95.0) */

const Aiuto = {
  vista:'', scheda:'guida', _timer:null,

  /* per ogni sezione: titolo, a cosa serve, come si usa, consigli, esempio animato, tutorial.
     Esempio: el = elementi della pagina finta (tipo: tab, btn, campo, riga, foto, box, sel),
     passi = dove va il cursore, cosa fa (clic o scrivi) e la didascalia. */
  SEZ:{
    oggi:{titolo:'Oggi', scopo:'La pagina da cui lavori tutto il giorno: cosa fare adesso, cosa hai fatto, cosa chiudere stasera.',
      passi:['«Da fare adesso»: impegni di oggi ancora aperti (✓ per chiuderli con l’esito), le prime chiamate di «Da telefonare» e i messaggi da inviare.',
        'Ogni chiamata, incontro o sopralluogo si registra UNA volta con «＋ Attività»: va nella scheda del cliente, nei sottoprodotti, in Agenda (prossimo passo) e su Albert.',
        '«Fatto oggi» si riempie da solo con quello che registri.',
        '«Da chiudere stasera»: 🚀 Carica tutte su gestionale, recap vocale delle 18, Delta e, il giovedì, il piano di battaglia.'],
      consigli:['La nota per gestionale si vede mentre scrivi, con il conteggio dei caratteri.', 'Sul telefono la barra in basso porta a Oggi, Chiama, ＋, Calendario, Messaggi.']},

    messaggi:{titolo:'Messaggi', scopo:'Tutto quello che c’è da mandare in un posto: promemoria degli appuntamenti e bozze (recap, solleciti, ricevute, fidelizzazione, eventi e inviti).',
      passi:['In alto i promemoria WhatsApp: «Apri in WhatsApp», invii tu, poi «Segna inviato».',
        '«🖼 Invia con scheda» manda il messaggio con la scheda grafica (logo, tua foto e recapiti); «👁 Anteprima» la mostra prima.',
        'Sotto le bozze da approvare, divise per tipo (anche «📣 Eventi e inviti»). Il recapito si corregge nella bozza: giallo se manca.',
        'Sopra ogni testo la barra «Tono» cambia il registro (Formale, Consuetudine, Tu, Amico, Famiglia).'],
      consigli:['Ai clienti nulla parte senza il tuo ok.', 'Canali, numeri e impostazioni dei promemoria stanno in «Comunicazioni».', 'Chi ha dato il diniego non riceve informative, ma riceve i messaggi di servizio.']},

    gesti:{titolo:'Gesti sul telefono', scopo:'Navigare VinS con 1, 2 e 3 dita; ogni gesto ha un’azione che puoi cambiare.',
      passi:['1 dito ⬅️➡️ sul contenuto: pagina successiva/precedente · ⬇️ in cima: aggiorna · doppio tocco sul titolo: in cima.',
        '1 dito ➡️/⬅️ su una riga: fatto / rimanda · pressione lunga: menu della riga.',
        '2 dita ⬅️➡️: cliente o area successiva · ⬆️⬇️: raggruppa · stringi/allarga: compatto/dettagliato · tocco: indietro.',
        '3 dita ⬆️: ＋ · ⬇️: registra · ⬅️➡️: pagine recenti · tocco: cerca.',
        'Per cambiarli: scegli l’azione accanto al gesto; «Torna allo standard» ripristina.'],
      consigli:['La configurazione è salvata su ogni telefono.', 'Bordi laterali e bordo in basso restano ad Android.'], tour:'gesti'},

    salute:{titolo:'Salute e regole', scopo:'Il semaforo dei servizi di VinS e le regole di lavoro in un file solo.',
      passi:['Verde ok, giallo da guardare, rosso fermo: a destra c’è cosa fare.', '«Ripara» riordina le copie di sicurezza in _backup (oltre 30 giorni si cancellano).', 'Le «Regole di lavoro» (orari, riunioni fisse, nota gestionale, sconto, manutenzione) valgono per tutta la dashboard: modifica e «Salva le regole».'],
      consigli:['Una regola si cambia qui una volta sola, non nel codice.']},

    dashboard:{titolo:'Dashboard', scopo:'I numeri della settimana: condizione operativa, sottoprodotti contro gli obiettivi del contratto, piano di battaglia del giovedì (entro le 17, su gestionale).',
      passi:['Guarda in alto la condizione operativa: dice se sei in allarme, a ritmo o in abbondanza.', 'Controlla i sottoprodotti: le barre li confrontano con gli obiettivi.', 'Correggi a mano i numeri che non tornano e premi «Salva la settimana».', 'Il giovedì entro le 17 prepara il piano di battaglia e caricalo in xlsx su gestionale; si discute il lunedì 9–11.'],
      consigli:['I numeri veri stanno su gestionale e Delta: la dashboard è una copia di lavoro.', 'Carica i dati su Delta ogni sera.'],
      tour:'dashboard',
      demo:{el:[{id:'c', tipo:'box', t:'Condizione: RITMO DESIDERATO'}, {id:'a', tipo:'riga', t:'Appuntamenti  ▓▓▓▓▓░░  18 / 24'}, {id:'i', tipo:'campo', t:'Incontri fatti'}, {id:'s', tipo:'btn', t:'Salva la settimana'}, {id:'p', tipo:'btn', t:'Genera il piano di battaglia'}],
        passi:[{su:'c', d:'Leggi la condizione della settimana'}, {su:'a', d:'Le barre: fatto contro obiettivo'}, {su:'i', scrivi:'20', d:'Correggi un numero a mano'}, {su:'s', clic:1, d:'Salva'}, {su:'p', clic:1, d:'Venerdì: il piano di battaglia'}]}},

    recap:{titolo:'Recap settimana', scopo:'Il riepilogo della settimana dal modello versionato: sottoprodotti, vendite e attività.',
      passi:['Apri la settimana da riepilogare.', 'Controlla sottoprodotti e vendite già compilati.', 'Aggiungi le attività che non rientrano nei sottoprodotti.', 'Esporta o copia il recap.'],
      consigli:['Il file del recap riporta la versione del modello e della dashboard.'],
      demo:{el:[{id:'w', tipo:'sel', t:'Settimana 38 · 14–20 set'}, {id:'s', tipo:'riga', t:'Sottoprodotti · 6 voci compilate'}, {id:'n', tipo:'campo', t:'Altre attività'}, {id:'e', tipo:'btn', t:'Copia il recap'}],
        passi:[{su:'w', clic:1, d:'Scegli la settimana'}, {su:'s', d:'I numeri arrivano già compilati'}, {su:'n', scrivi:'Formazione con RA', d:'Aggiungi il resto'}, {su:'e', clic:1, d:'Copia e invia'}]}},

    guidato:{titolo:'VinSore', scopo:'Il preventivatore guidato: dalla scheda M-COM del sopralluogo alla bozza di preventivo con le voci gestionale, le opzioni e l’offerta composta. L’LLM propone, tu confermi; si salva da solo.',
      passi:['Apri VinSore dalla pratica («🧭 VinSore»): legge da solo l’M-COM-2 / 2,5 e le foto, oppure trascinali nella zona tratteggiata al passo 1.',
        'Passo 1 · Fabbricato: tipologia, zone di allestimento (800 € per zona), affaccio, ostacoli. Controlla e correggi i «Dati letti dalla scheda» (tutto è modificabile) e premi «Confermo».',
        'Passo 2 · Recap e conferma (obbligatorio): i controlli automatici e l’LLM verificano che interventi, fronti e opzioni siano in linea con la richiesta. Rispondi alle domande a pulsanti e premi «Confermo: sviluppa la bozza».',
        'Passo 3 · Interventi: foto, misure e fronti (anche più fronti con livelli diversi). «Rielabora tutto» o «Dillo all’LLM» ordinano il testo libero.',
        'Passo 4 · Bozza di preventivo: cambia voci, quantità e prezzi (clic sul capitolo o sulla voce); con più opzioni scegli «Inclusa» o «Opzionale»: l’allestimento si paga una sola volta. «Componi l’offerta» dà il testo.',
        'Controllo finale dell’LLM e «Confermo la bozza». Tutto si salva da solo: ritrovi la bozza riaprendo la pratica.'],
      consigli:['«🧭 Aiuto VgdV» in alto: chiedi cosa fare adesso o come si fa una cosa, risponde con i nomi esatti dei pulsanti.', 'Il parere dell’LLM è un aiuto e può sbagliare: fidati dei controlli automatici e controlla sempre le misure.', 'Sola messa in sicurezza: il prezzo viene dalle pratiche archiviate (una voce con ferri, Geolite e boiacca nel testo).', 'Guida completa: md/GUIDA-VinSore.md', 'Una versione recuperabile sta in ~/Hermes/Backup VinSore/.'],
      demo:{el:[{id:'d', tipo:'box', t:'📥 Trascina qui l’M-COM compilato'}, {id:'r', tipo:'btn', t:'✓ Confermo il recap'}, {id:'f', tipo:'campo', t:'Fronti: 4 × 15 ml'}, {id:'o', tipo:'sel', t:'Opzione 1 → Inclusa'}, {id:'b', tipo:'btn', t:'✓ Confermo la bozza'}],
        passi:[{su:'d', clic:1, d:'La scheda viene letta: i dati si correggono'}, {su:'r', clic:1, d:'Il recap è obbligatorio: confermi cosa si svilupperà'}, {su:'f', scrivi:'4 fronti da 15 ml, solo messa in sicurezza', d:'Fronti e misure, anche a parole'}, {su:'o', clic:1, d:'Opzioni incluse o opzionali: allestimento una sola volta'}, {su:'b', clic:1, d:'Bozza confermata: si salva da sola'}]}},

    agenda:{titolo:'Agenda', scopo:'Il calendario della settimana (si apre da solo), la matrice importante/urgente, la settimana tipo, le conferme degli appuntamenti e i recap come bozze da approvare.',
      passi:['Dal menu si apre il Calendario della settimana: a sinistra appuntamenti e attività (corsie affiancate se si sovrappongono), a destra i blocchi della settimana tipo.',
        'Premi «+ Impegno», collega il cliente, il luogo ed eventuali partecipanti (in copia o che partecipano).',
        '«Chiedi la conferma»: il cliente riceve il messaggio con «Aggiungi a Google Calendar» e Maps; lo stato diventa ⏳ in attesa, ✅ confermato, 🔁 da spostare, ❌ disdetto.',
        'Senza conferma a 24 ore arriva l’avviso urgente (Telegram e VinS): annulla e proponi 2 date, confermato a voce, oppure aspetta.',
        'I recap (3 giorni prima alle 18, mattina stessa) si preparano da soli come bozze in «✉️ Da inviare».',
        '«🗓 Settimana tipo»: le fasce fisse con i posti; «Arretrati»: quello che è scaduto e va chiuso.'],
      consigli:['Nessun messaggio parte da solo: approvi sempre tu (unica eccezione: la tua rubrica VgdV, se il messaggio è completo).', 'Telefonate agli amministratori: 9:00–12:30, mai il lunedì.', 'Sul telefono in orizzontale si apre lo stesso calendario a tutto schermo.', 'Ogni impegno sincronizzato su Google Calendar avvisa 30 e 5 minuti prima.', 'Settimana tipo: riunione lun 9–11, verifica mer 16:30–18, piano di battaglia gio entro le 17.'],
      tour:'agenda',
      demo:{el:[{id:'n', tipo:'btn', t:'+ Impegno'}, {id:'c', tipo:'campo', t:'Cliente'}, {id:'k', tipo:'btn', t:'Chiedi la conferma'}, {id:'s', tipo:'box', t:'⏳ in attesa → ✅ confermato'}, {id:'b', tipo:'btn', t:'✉️ Da inviare (3)'}],
        passi:[{su:'n', clic:1, d:'Nuovo impegno'}, {su:'c', scrivi:'Studio Rossi', d:'Collega il cliente'}, {su:'k', clic:1, d:'Chiedi la conferma'}, {su:'s', d:'Lo stato si aggiorna con la risposta'}, {su:'b', clic:1, d:'I recap sono bozze: approvi tu'}]}},

    sopralluoghi:{titolo:'Sopralluoghi', scopo:'Dal sopralluogo all’offerta: cliente e indirizzo, parti del fabbricato, aree con le foto, domande, verbale M-COM-2 da approvare e preventivo M-COM-4 in Word.',
      passi:['«Nuovo sopralluogo»: scegli il cliente e cerca l’indirizzo con Google.',
        '«Parti del fabbricato»: facciate, corpi di fabbrica, cortili, vani scala, copertura, con misure, priorità (urgente o programmabile) e «su strada». Ogni parte diventa un blocco dell’offerta, con il suo subtotale.',
        'Aggiungi le aree di intervento e carica le foto (anche molte insieme o HEIC): si rinominano da sole e gli originali restano conservati.',
        'Rispondi alle domande: i voti vanno da 1 · pessimo a 5 · ottimo e suggeriscono l’urgenza.',
        '«📄 Verbale M-COM-2» (barra in alto) porta alla compilazione: crea il Word, rileggilo e premi «✔ Approva il verbale». Se il verbale cambia, l’approvazione si azzera.',
        '«➡ Preventivo»: scegli i cicli e le quantità per parte; «➕ Altri lavori» aggiunge lavori fuori catalogo (titolo, descrizione, quantità).',
        'Il riquadro riservato «💶 Costi e resa» calcola ricavo, costo e MLC con il semaforo al 55%, il prezzo minimo e lo sconto massimo. Non va mai al cliente.',
        'Genera l’offerta: senza verbale approvato compare il banner M-COM-2; con dati mancanti il semaforo è rosso e «⚠ Genera comunque» crea il Word lo stesso, da completare.'],
      consigli:['Il verbale M-COM-2 va compilato in ogni parte e prima dell’M-COM-4.', 'Invita l’amministratore o un consigliere di peso.', 'Preventivo entro 2 giorni dal sopralluogo, consegnato a mano.', 'Il preventivo ufficiale resta su gestionale: «📋 Scheda per gestionale» prepara macrofasi e quantità.'],
      demo:{el:[{id:'n', tipo:'btn', t:'+ Nuovo sopralluogo'}, {id:'p', tipo:'riga', t:'Parte: Facciata su strada · urgente · 320 mq'}, {id:'f', tipo:'foto', t:'001 · 002 · 003'}, {id:'v', tipo:'btn', t:'📄 Verbale M-COM-2 → ✔ Approva'}, {id:'o', tipo:'btn', t:'➡ Preventivo · Genera l’offerta'}],
        passi:[{su:'n', clic:1, d:'Apri il sopralluogo'}, {su:'p', d:'Le parti del fabbricato con misure e priorità'}, {su:'f', d:'Le foto si rinominano da sole'}, {su:'v', clic:1, d:'Prima il verbale, approvato'}, {su:'o', clic:1, d:'Poi l’offerta M-COM-4 in Word'}]}},

    vocali:{titolo:'Note vocali', scopo:'Registri un audio: viene trascritto, codificato in azioni e chiuso con «✅ Chiudi la nota» (agenda, promemoria, messaggi al cliente). Alle 18 il recap della giornata.',
      passi:['Premi 🎙 Registra e parla; scegli il tipo (Evento, Persona conosciuta, Bug VinS, Idea VinS, Recap della giornata) oppure ✨ Riconosci da solo.',
        'Ferma: trascrizione, analisi e codifica partono da sole.',
        'Appena la nota è analizzata si apre «✅ Chiudi la nota»: esito (appuntamento, non risponde, preventivo, assemblea, altro), appuntamenti da mettere in agenda, promemoria e follow-up automatici, WhatsApp di recap e mail con invito calendario.',
        'Follow-up già pronti: non risponde → richiamo il giorno dopo · preventivo → telefonata dopo 2 giorni · assemblea → richiamo per l’esito · conferma dell’appuntamento il giorno prima · richiesta di 2–5 nominativi.',
        '«Salva come bozze» lascia i messaggi da approvare; «Chiudi e invia tutto» li manda con il tuo ok. Puoi segnare «chiusura attuata» anche a mano.',
        'In «Codifica in azioni» correggi data, cliente e testo; Applica (una o tutte) o Scarta: la trascrizione va nel diario dei clienti coinvolti.'],
      consigli:['Le note da chiudere hanno il badge in elenco finché non le chiudi.', 'Dal telefono il microfono funziona solo in https.', 'Lun–ven alle 18 registra il recap: VinS te lo ricorda finché manca.', 'Ai clienti non parte nulla senza il tuo ok.'],
      tour:'vocali',
      demo:{el:[{id:'r', tipo:'btn', t:'🎙 Registra'}, {id:'t', tipo:'box', t:'Trascrizione: «sopralluogo da Barone giovedì alle 10…»'}, {id:'e', tipo:'sel', t:'Esito: Appuntamento fissato'}, {id:'a', tipo:'riga', t:'📅 Sopralluogo Barone · gio 10:00'}, {id:'g', tipo:'btn', t:'✅ Salva come bozze'}],
        passi:[{su:'r', clic:1, d:'Registra'}, {su:'t', d:'Trascrizione automatica'}, {su:'e', clic:1, d:'Chiudi la nota: l’esito'}, {su:'a', d:'Appuntamento e follow-up già pronti'}, {su:'g', clic:1, d:'I messaggi restano bozze finché non dici tu'}]}},

    info:{titolo:'Info di lavoro', scopo:'Chi è chi e cosa sapere sul lavoro: colleghi e referenti aziendali, persone conosciute utili, uffici, fornitori, regole e contatti. Non sono clienti né possibili clienti.',
      passi:['Premi «+ Nuova info» e scegli il tipo (persona, ufficio, fornitore, regola, contatto, altro).', 'Scrivi chi è, cosa fa e come raggiungerlo.', 'Le voci arrivano anche dalle note vocali (azione «ℹ️ Info di lavoro»).'],
      consigli:['Le persone di Info di lavoro compaiono anche nel grafo del Brain.'],
      demo:{el:[{id:'n', tipo:'btn', t:'+ Nuova info'}, {id:'t', tipo:'sel', t:'Tipo: 👤 persona'}, {id:'c', tipo:'campo', t:'Chi è'}],
        passi:[{su:'n', clic:1, d:'Nuova voce'}, {su:'t', clic:1, d:'Il tipo'}, {su:'c', scrivi:'Andrea Barbiero · RC NA1', d:'Chi è e cosa fa'}]}},

    fidelizzazione:{titolo:'Fidelizzazione', scopo:'Comunicazioni ricorrenti (1–2 al mese, per feste e stagioni) ai clienti con la spunta ⭐ Fidelizzato e cruscotto dei contatti mese per mese.',
      passi:['Nella scheda del cliente (o dall’Appunto veloce) scegli il livello: mailing list, fidelizzato o fidelizzato attivo; poi i canali (WhatsApp, mail, mailing list marketing, recall) con il consenso informato di ciascuno (data e modo).', 'Il filtro «Fidelizzazione» di Clienti mostra chi è a ogni livello; «Mailing list per marketing .xlsx» esporta chi ha dato il consenso.', 'Il Cruscotto conta ogni mese messaggi per eventi, altri messaggi, telefonate e incontri, con il semaforo sull’obiettivo (≥4 contatti e 1 incontro al mese).', 'In «Occasioni e invii» scegli il ramo: 🏢 Amministratori (20 occasioni tecniche, una per servizio, con il finanziamento) o 🏠 Privati (10 occasioni di manutenzione per chi ha già fatto lavori). I testi stanno in CALENDARIO-FIDELIZZAZIONE-AMMINISTRATORI.md e -PRIVATI.md.', 'Il ramo del cliente viene dal tipo (privato → Privati, gli altri → Amministratori) e si cambia nella scheda, accanto al canale.', '«Prepara le bozze» (o da solo 3 giorni prima, se l’occasione è approvata) e poi «Approva e invia tutte»: il biglietto parte come immagine.'],
      consigli:['Sconto del mese (−10%): titolo «Priv./Amm. – Mese – Argomento −10%», occhiello solo «Sconto del mese», argomento in grassetto giallo, nessun codice. Con stato «approvato» la frase entra da sola nelle bozze del mese. Ogni sconto ha la sua locandina: clic sulla miniatura.', 'Nel sottotitolo dei biglietti: seleziona il testo e usa ★ Evidenzia o i pallini colorati (con o senza grassetto).', 'Locandine A4 da stampa (▯ verticale, ▭ orizzontale) con il QR del contatto: nell’orizzontale la foto ha lo stesso taglio della verticale, allineata al testo.', 'Al 01/10/2026 testi, biglietti e sconti sono segnati «approvato» su indicazione di Vincenzo: l’ok dell’RA va annotato nei file.', 'Compleanni e onomastici non sono qui: stanno in Agenda → Ricorrenze.', 'Chi è in giallo o rosso nel cruscotto va chiamato questa settimana.'],
      tour:'fidelizzazione',
      demo:{el:[{id:'s', tipo:'box', t:'⭐ Fidelizzato · 📱 WhatsApp'}, {id:'k', tipo:'riga', t:'Studio Barone · set: 📣1 📞2 🤝1  🟢'}, {id:'o', tipo:'riga', t:'🎃 Halloween · invio 29/10 · approvato'}, {id:'p', tipo:'btn', t:'Prepara le bozze'}, {id:'i', tipo:'btn', t:'Approva e invia tutte (24)'}],
        passi:[{su:'s', clic:1, d:'La spunta nella scheda cliente'}, {su:'k', d:'Il cruscotto mese per mese'}, {su:'o', d:'L’occasione del mese'}, {su:'p', clic:1, d:'Bozze per tutti i fidelizzati'}, {su:'i', clic:1, d:'Invio scaglionato, con il biglietto'}]}},

    lavoro:{titolo:'Sessione di lavoro', scopo:'Le azioni del giorno ordinate per importanza e urgenza, con una sessione guidata.',
      passi:['Guarda i badge colorati: quante azioni ci sono per tipo.', 'Avvia la sessione: ti propone un’azione alla volta.', 'Segna l’esito e passa alla successiva.'],
      consigli:['Parti dal quadrante importante e urgente.'],
      demo:{el:[{id:'b', tipo:'riga', t:'🔴 4 urgenti · 🟡 7 importanti'}, {id:'s', tipo:'btn', t:'▶ Avvia sessione'}, {id:'a', tipo:'box', t:'Telefona a Studio Bianchi (fattura −7 gg)'}, {id:'f', tipo:'btn', t:'Fatto → prossima'}],
        passi:[{su:'b', d:'Quante azioni ti aspettano'}, {su:'s', clic:1, d:'Avvia'}, {su:'a', d:'Un’azione alla volta'}, {su:'f', clic:1, d:'Segna e vai avanti'}]}},

    clienti:{titolo:'Clienti', scopo:'L’anagrafica di lavoro: schede con stato, semaforo, livello, diario, posizione e liste di lavoro. Da qui parte tutto quello che fai con un cliente.',
      passi:['Cerca per nome, telefono o indirizzo; filtra per file di origine, tipo di soggetto, «Livello ≥», Semaforo, Lista di lavoro e Fidelizzazione.',
        'Il semaforo dice chi sentire: 🔴 non interessato, escluso o numero inesistente · 🟡 richiamo scaduto o di oggi, da ricontattare, in Da telefonare · 🟢 sentito da poco (15 giorni, 7 per attivi e fidelizzati) · ⚪ fermo o mai sentito. Con 🎨 lo cambi a mano, con nota e scadenza.',
        'Il livello 1–6 (sei sfumature di blu) pesa delibere, tasso di delibera, richieste, condomini e pagamenti: 1 Freddo · 2 Tiepido · 3 Collezionista · 4 Promettente · 5 Fedele · 6 Partner. Si ricalcola a ogni lista importata.',
        'Nella scheda: stato (anche «Non valutabile», con nota obbligatoria), 📍 Posizione con mappa, Apri in Maps e Percorso, diario, fabbricati, comunicazioni e fidelizzazione.',
        'Liste di lavoro: scegli la lista dal filtro; «📝 Appunto» su ogni riga apre l’Appunto veloce (tipo, esito, note, data e motivo del ricontatto → diario, Da fare e agenda) con la spunta ✓ fatto · ✕ escludi · ↻ da ricontattare · ✎ altre note.',
        '«📵 Non risponde · richiamare» registra la telefonata senza risposta e mette il richiamo al primo giorno utile (da martedì a venerdì).',
        '«🆕 Crea su gestionale (EDAC)»: scegli il tipo di soggetto (Privato, Condominio, Amministratore, Azienda, Studio Tecnico, Struttura Religiosa, Altro), controlli i dati e lo script compila «Nuovo Soggetto» su gestionale, fermandosi prima di Salva.',
        '«📞 Link per fissare una telefonata» prepara il link personale: il cliente sceglie un orario libero nelle tue fasce telefoniche.',
        'Nuovo cliente: trascina, incolla o scegli immagini (scheda gestionale, bigliettino, Maps) e testo, poi «📇 Rielabora testo e immagini»: Gemini compila una scheda sola.'],
      consigli:['Cliente attivo: sentilo ogni settimana, visitalo ogni mese.', 'Dopo un appuntamento ottenuto chiedi 2–5 nominativi di colleghi.', 'Il «Tono di base dei messaggi» della scheda riscrive bozze e promemoria nel registro scelto.', '«⬇ Esporta rubrica EA .csv» prepara i contatti per Google Contatti; «Tabella clienti (Excel, non rubrica)» è solo la tabella.', 'I doppioni sono certi solo per telefono, email o codice fiscale.'],
      tour:'clienti',
      demo:{el:[{id:'q', tipo:'campo', t:'Cerca cliente'}, {id:'f', tipo:'tab', t:'Semaforo 🟡 · Livello ≥ 4 · Lista di lavoro'}, {id:'r', tipo:'riga', t:'🟡 Studio Barone · L5 · richiamo oggi'}, {id:'a', tipo:'btn', t:'📝 Appunto veloce'}, {id:'n', tipo:'btn', t:'📵 Non risponde · richiamare'}],
        passi:[{su:'q', scrivi:'Barone', d:'Cerca il cliente'}, {su:'f', clic:1, d:'Filtra per semaforo, livello o lista'}, {su:'r', clic:1, d:'Apri la scheda'}, {su:'a', clic:1, d:'Esito, note e data del ricontatto'}, {su:'n', clic:1, d:'Non risponde? Richiamo al primo giorno utile'}]}},

    prospetti:{titolo:'Possibili clienti', scopo:'I prospect separati dai clienti: liste per zona, mappa per fase, telefonate con esito.',
      passi:['Scegli la lista o la zona.', 'Telefona e segna l’esito: conta tra le telefonate su nuovi.', 'Con l’appuntamento il prospect diventa cliente.'],
      consigli:['I doppioni sono certi solo per telefono, email o codice fiscale.'],
      tour:'prospetti',
      demo:{el:[{id:'l', tipo:'sel', t:'Lista: Napoli Lead'}, {id:'r', tipo:'riga', t:'Studio Esposito · Vomero · 081…'}, {id:'e', tipo:'sel', t:'Esito: appuntamento'}, {id:'c', tipo:'btn', t:'→ Diventa cliente'}],
        passi:[{su:'l', clic:1, d:'Scegli la lista'}, {su:'r', clic:1, d:'Telefona'}, {su:'e', clic:1, d:'Segna l’esito'}, {su:'c', clic:1, d:'Passa ai clienti'}]}},

    comunicazioni:{titolo:'Comunicazioni', scopo:'WhatsApp e mail in un posto, anche quelli che mandi dal telefono o da Gmail, con le bozze pronte da approvare e i promemoria degli appuntamenti.',
      passi:['Controlla i pallini in alto: verde = collegato. «↻ Sync G» aggiorna WhatsApp, mail, Google Calendar e Tasks.',
        'Apri una conversazione del cliente: ci sono anche i messaggi mandati dal telefono, da WhatsApp Web e da Gmail (Inviati degli ultimi 30 giorni).',
        'Chi ti scrive la prima volta va censito: diventa cliente (anche con ruolo «avvocato») e da lì viene riconosciuto da solo.',
        'Le risposte sono bozze: le approvi tu. «🖼 Invia con scheda» aggiunge la scheda grafica con logo, foto e recapiti.',
        'Sopra ogni testo la barra «Tono»: 🎩 Formale · 🤝 Consuetudine · 👋 Tu · 🍻 Amico · Famiglia. Un clic riscrive il testo cambiando solo il registro (date, importi e firma restano).',
        '🔔 Promemoria degli appuntamenti: conferma subito, recap 3 giorni prima alle 18 e la mattina stessa; ognuno con interruttore e orario.'],
      consigli:['Messaggi e mail ai clienti partono solo con il tuo ok.', 'Diniego: chi risponde «no» o «stop» a un’informativa non le riceve più, ma riceve i messaggi di servizio.', 'Il tono si cambia anche per un solo messaggio, senza toccare quello di base del cliente.'],
      tour:'comunicazioni',
      demo:{el:[{id:'w', tipo:'tab', t:'📱 WhatsApp · ✉️ Mail'}, {id:'c', tipo:'riga', t:'Barone: «mi manda il preventivo?»'}, {id:'b', tipo:'box', t:'Bozza: «Buongiorno avvocato, …»'}, {id:'a', tipo:'btn', t:'🖼 Invia con scheda'}],
        passi:[{su:'w', clic:1, d:'Scegli il canale'}, {su:'c', clic:1, d:'Apri la conversazione'}, {su:'b', d:'La bozza è già pronta'}, {su:'a', clic:1, d:'Invii solo tu'}]}},

    proposte:{titolo:'Proposte commerciali', scopo:'Proposte e presentazioni per gli amministratori, con anteprima.',
      passi:['Scegli il cliente e il modello.', 'Inserisci importo e testi.', 'Guarda l’anteprima e salva.'],
      consigli:[],
      demo:{el:[{id:'c', tipo:'campo', t:'Cliente'}, {id:'i', tipo:'campo', t:'Importo'}, {id:'a', tipo:'box', t:'Anteprima della proposta'}],
        passi:[{su:'c', scrivi:'Studio Barone', d:'Cliente'}, {su:'i', scrivi:'12.000', d:'Importo'}, {su:'a', d:'Anteprima'}]}},

    preventivi:{titolo:'Preventivi e listini', scopo:'Compila l’offerta M-COM-4 in Word dal modello scelto («Modello preventivo 1» o «Stampo gestionale»): parti del fabbricato, lavorazioni con i cicli, conti in chiaro, calo rifiuti sempre presente, sconto, commerciale, foto del sopralluogo.',
      passi:['In alto a destra scegli il modello.', 'In «Compila offerta» scegli il cliente o riprendi da un sopralluogo: parti e quantità arrivano già compilate.',
        'Ogni parte (facciata, cortile, copertura…) ha priorità, stato della delibera (proposta, deliberata, rifiutata, da riproporre) e subtotale; le «varianti in alternativa» non si sommano; «tutte le parti insieme» può avere uno sconto.',
        'Aggiungi le lavorazioni: ogni ciclo porta le sue fasi. Sotto ogni riga c’è il conto in chiaro (es. «60 mq × 12 € + 1 g × 1300 €») con gli avvisi: quantità a zero, misure mancanti, prezzo non a listino («RICHIEDERE A RC»).',
        '«✎ Compila gli spazi dalle misure» riempie i ____ delle fasi quando l’unità coincide (mq, ml, giorni).',
        'L’occupazione di suolo pubblico si conta a giorni ed è a carico del cliente.',
        'Sconto in percentuale o in euro; il 3% di sicurezza si ricalcola sui lavori scontati.',
        'Scegli il commerciale e le condizioni di pagamento. Campi rosa obbligatori, gialli facoltativi; guarda il semaforo e premi «Genera l’offerta» (o «⚠ Genera comunque»).'],
      consigli:['Marginalità almeno del 55%.', 'La «Verifica preliminare di fattibilità» non si modifica mai.', 'Sopra 20.000 € serve il contratto M-COM-5; sopra 50.000 € la valutazione con l’Area Manager.', 'Il preventivo si consegna a mano; se non si può, mail e poi telefonata.', 'Senza verbale M-COM-2 approvato l’offerta mostra il banner: prima il verbale.'],
      demo:{el:[{id:'m', tipo:'sel', t:'Modello: Modello preventivo 1'}, {id:'p', tipo:'riga', t:'Parte 1 · Facciata · deliberata · € 8.400'}, {id:'l', tipo:'riga', t:'60 mq × 12 € + 1 g × 1300 € = 2020 €'}, {id:'s', tipo:'tab', t:'Sconto  ◉ 10%'}, {id:'g', tipo:'btn', t:'Genera l’offerta'}],
        passi:[{su:'m', clic:1, d:'Scegli il modello'}, {su:'p', d:'Le parti con il loro subtotale'}, {su:'l', d:'Il conto in chiaro sotto ogni lavorazione'}, {su:'s', clic:1, d:'Lo sconto, se serve'}, {su:'g', clic:1, d:'Il Word va in 2_Preventivo'}]}},

    locandine:{titolo:'Materiale promozionale', scopo:'Locandine e materiali da stampare o inviare.',
      passi:['Scegli il modello.', 'Personalizza i testi.', 'Scarica o stampa.'], consigli:[],
      demo:{el:[{id:'m', tipo:'sel', t:'Locandina condominio'}, {id:'t', tipo:'campo', t:'Titolo'}, {id:'s', tipo:'btn', t:'Stampa'}],
        passi:[{su:'m', clic:1, d:'Modello'}, {su:'t', scrivi:'Facciate senza ponteggi', d:'Testo'}, {su:'s', clic:1, d:'Stampa'}]}},

    libreria:{titolo:'Libreria modelli', scopo:'I modelli di testi, mail e documenti pronti da riusare.',
      passi:['Cerca il modello.', 'Aprilo e copialo o usalo in una bozza.'], consigli:[],
      demo:{el:[{id:'q', tipo:'campo', t:'Cerca modello'}, {id:'r', tipo:'riga', t:'Mail · invio preventivo'}, {id:'c', tipo:'btn', t:'Copia'}],
        passi:[{su:'q', scrivi:'preventivo', d:'Cerca'}, {su:'r', clic:1, d:'Apri'}, {su:'c', clic:1, d:'Copia'}]}},

    documenti:{titolo:'Documenti', scopo:'Moduli ISO (M-COM-2, 4, 5, 10…) e documenti di lavoro.',
      passi:['Trova il modulo che serve.', 'Aprilo o scaricalo.'], consigli:['Il contratto M-COM-5 non si modifica: le integrazioni vanno in un allegato.'],
      demo:{el:[{id:'r', tipo:'riga', t:'M-COM-10 · Reclamo'}, {id:'a', tipo:'btn', t:'Apri'}],
        passi:[{su:'r', clic:1, d:'Scegli il modulo'}, {su:'a', clic:1, d:'Aprilo'}]}},

    archivio:{titolo:'Archivio', scopo:'Le pratiche per palazzo: 02_LAVORI/anno/mese/cliente/lavoro con 1_Sopralluogo e 2_Preventivo, foto e rinomina.',
      passi:['Cerca il cliente o il palazzo.', 'Apri la pratica e le sue cartelle.', 'Rinomina le foto con lo standard prima di caricarle su Albert.'],
      consigli:['gestionale resta il registro ISO: l’archivio è la copia di lavoro.'],
      demo:{el:[{id:'q', tipo:'campo', t:'Cliente'}, {id:'p', tipo:'riga', t:'📁 2026 / 09_settembre / Francesco Esposito'}, {id:'f', tipo:'foto', t:'1_Sopralluogo · 2_Preventivo'}],
        passi:[{su:'q', scrivi:'Esposito', d:'Cerca'}, {su:'p', clic:1, d:'Apri la pratica'}, {su:'f', d:'Le cartelle del lavoro'}]}},

    manutenzione:{titolo:'Manutenzione file', scopo:'Foto leggere (≤1 MB, 150 dpi), nomi standard, originali conservati.',
      passi:['Scegli la cartella.', 'Guarda l’anteprima delle modifiche.', 'Conferma: gli originali restano salvati.'], consigli:['Rinomina solo prima di caricare su Albert.'],
      demo:{el:[{id:'c', tipo:'sel', t:'Cartella foto'}, {id:'a', tipo:'box', t:'12 foto · da 4,1 MB a 0,8 MB'}, {id:'o', tipo:'btn', t:'Conferma'}],
        passi:[{su:'c', clic:1, d:'Cartella'}, {su:'a', d:'Anteprima'}, {su:'o', clic:1, d:'Conferma'}]}},

    pagamenti:{titolo:'Pagamenti', scopo:'Fatture e scadenze con i solleciti come bozze: e0, −15, −7, −1, +1, +3, +7, +15, poi ogni 7 giorni.',
      passi:['Controlla ogni giorno le scadenze.', 'Apri la fattura: vedi il sollecito pronto.', 'Telefona, poi incontro, poi mail. Approva la bozza se serve.'],
      consigli:['La vendita si conclude con l’incasso.', 'Mai lo scontro con l’amministratore: il debitore è il condominio.', 'Oltre 90 giorni o 20.000 € si decide con RA e DC.'],
      tour:'pagamenti',
      demo:{el:[{id:'f', tipo:'riga', t:'Fatt. 214 · Cond. Morghen · scade tra 7 gg'}, {id:'b', tipo:'box', t:'Bozza sollecito −7'}, {id:'a', tipo:'btn', t:'Approva'}],
        passi:[{su:'f', clic:1, d:'La fattura in scadenza'}, {su:'b', d:'Il sollecito è già scritto'}, {su:'a', clic:1, d:'Approvi tu'}]}},

    albert:{titolo:'Da caricare su gestionale', scopo:'Tutte le attività svolte (telefonate, incontri, sopralluoghi, mail e messaggi) pronte per «Nuova Attività» di Albert. Lo script compila, il salvataggio su gestionale resta tuo.',
      passi:['Nel menu i pallini dicono quante attività mancano per tipo: 🔵 telefonate, 🟢 incontri, 🟠 sopralluoghi, 🩵 SMS/mail, 🟣 appuntamenti.',
        'Ogni riga mostra Tipo, Motivo, Ramo e Categoria (di base Generica · Building · IMPERMEABILIZZAZIONI) e la nota. Il sopralluogo si carica come «Incontro» con motivo «Sopralluogo».',
        '✏️ apre «Modifica attività»: data, ora, tipo, motivo, ramo, categoria, note e il riquadro «Dati del cliente» (nome, tipo di soggetto, telefono, email, indirizzo, «Cerca (soggetto)»), che si salvano anche nella scheda del cliente.',
        'La nota consigliata è di 128 caratteri: oltre non è più bloccata, e «✂ Accorcia» la riscrive in stile telegrafico conservando chi, esito, richiesta e prossimo passo.',
        '⏰ sulla riga: nella nota c’è una call to action con una data. «Metti in agenda» (una o tutte) crea il richiamo; il filtro «Solo con seguito» le mostra tutte.',
        '🚀 Carica apre gestionale su «Nuova Attività» e lo script compila; controlli, salvi tu (💾) e premi «✓ Salvata, segna in VinS». «Carica tutte» fa il giro di un giorno.',
        '🆕 Crea cliente: se il cliente non è ancora su gestionale, lo script apre «Nuovo Soggetto», ti mostra i dati da verificare e compila solo dopo «Sì, ho verificato».'],
      consigli:['Ogni telefonata si registra su gestionale sul momento; a fine giornata si chiude tutto da qui.', 'Le date restano quelle vere: gestionale è il registro ISO 9001.', 'Serve Tampermonkey in Chrome con lo script di VinS installato (link nella pagina).', 'Lo script non preme mai Salva.'],
      tour:'albert',
      demo:{el:[{id:'r', tipo:'riga', t:'📞 Studio Barone · Generica · «10/10 ore 10:30 - Esito: richiama…»'}, {id:'x', tipo:'btn', t:'✂ Accorcia'}, {id:'c', tipo:'btn', t:'🚀 Carica'}, {id:'s', tipo:'btn', t:'✓ Salvata, segna in VinS'}],
        passi:[{su:'r', d:'L’attività da caricare'}, {su:'x', clic:1, d:'Nota lunga? Accorciala'}, {su:'c', clic:1, d:'gestionale si compila da solo'}, {su:'s', clic:1, d:'Hai salvato su gestionale: segna in VinS'}]}},

    note:{titolo:'Note di lavoro', scopo:'Appunti liberi di lavoro.', passi:['Scrivi la nota.', 'Si salva da sola.'], consigli:[],
      demo:{el:[{id:'n', tipo:'campo', t:'Nota'}], passi:[{su:'n', scrivi:'Chiedere listino a RC', d:'Scrivi'}]}},

    impostazioni:{titolo:'Impostazioni', scopo:'Chiavi, motori LLM, canali e preferenze della dashboard.',
      passi:['Scegli la voce da cambiare.', 'Salva.'], consigli:['Le chiavi API non si condividono mai.'],
      demo:{el:[{id:'m', tipo:'sel', t:'Motore LLM: Gemini'}, {id:'s', tipo:'btn', t:'Salva'}],
        passi:[{su:'m', clic:1, d:'Scegli'}, {su:'s', clic:1, d:'Salva'}]}},

    bigliettini:{titolo:'Bigliettini → rubrica', scopo:'Fotografi un biglietto da visita: VinS lo legge, tu controlli i dati e lo salvi in Clienti (lista «Bigliettini»), in Google Contatti o come file .vcf per il telefono.',
      passi:['Scatta o scegli la foto del fronte e, se c’è, del retro.', 'VinS legge i dati con Gemini: correggi i campi, il tipo di ogni numero e i gruppi suggeriti.', 'Il controllo dei doppioni guarda telefono ed email.', 'Aggiungi la data, l’evento o il luogo e una nota (anche dettata).', 'Salva in VinS, in Google Contatti e/o scarica il .vcf.'],
      consigli:['Scrivi subito dove l’hai conosciuto: fra un mese non lo ricorderai.', 'Dopo un incontro chiedi 2–5 nominativi di colleghi.'],
      demo:{el:[{id:'f', tipo:'foto', t:'Fronte · Retro'}, {id:'d', tipo:'box', t:'Studio Esposito · Amministratore · 333…'}, {id:'n', tipo:'campo', t:'Dove l’hai conosciuto'}, {id:'s', tipo:'btn', t:'Salva in rubrica'}],
        passi:[{su:'f', clic:1, d:'La foto del biglietto'}, {su:'d', d:'I dati letti, da controllare'}, {su:'n', scrivi:'Convegno ANACI 10/10', d:'La nota'}, {su:'s', clic:1, d:'Salva'}]}},

    rubrica:{titolo:'Rubrica', scopo:'Tutti i contatti del telefono con l’origine a colpo d’occhio: EA (blu e giallo) per il lavoro, VgdV (arancio) per i tuoi.',
      passi:['Filtra per origine o cerca per nome e numero.', '«📥 Importa contatti o pacchetto EA»: rubrica Google o pacchetti clienti EA (CSV o Excel) con anteprima, numeri in +39, doppioni uniti e collegamento ai clienti già in VinS; i conflitti di origine li decidi tu.', '⭐ segna i preferiti da mettere in copia negli appuntamenti.', 'Esporta .vcf con la sigla nel nome per il telefono.'],
      consigli:['I compleanni della rubrica finiscono in Ricorrenze.', 'Il CSV «rubrica EA» dei clienti si prepara da Clienti con «⬇ Esporta rubrica EA .csv».'],
      demo:{el:[{id:'f', tipo:'tab', t:'Tutti · EA · VgdV'}, {id:'r', tipo:'riga', t:'EA  Amm. Barone · +39 333…'}, {id:'i', tipo:'btn', t:'📥 Importa contatti'}, {id:'e', tipo:'btn', t:'Esporta .vcf'}],
        passi:[{su:'f', clic:1, d:'Filtra per origine'}, {su:'r', d:'La sigla davanti al nome'}, {su:'i', clic:1, d:'Importa con anteprima'}, {su:'e', clic:1, d:'Per il telefono'}]}},

    brain:{titolo:'Brain (archivio)', scopo:'Il sapere del progetto come un grafo tipo Obsidian: cartelle, file, clienti, luoghi e persone. Da qui si leggono, si classificano e si archiviano i file del companybrain.',
      passi:['Trascina file o cartelle sul riquadro «📥 Companybrain» della barra a sinistra: entrano intatti nell’ingresso, con la scheda di provenienza (i doppioni non entrano due volte).',
        '«⚙️ Motore»: «📖 Leggi l’ingresso» trasforma i file in testo (L1); di notte alle 02:00 lo fa da solo.',
        '«🏷 Da approvare»: Gemini propone tipo, data, soggetto, nome a norma e cartella; ✔ Approva, ⏸ Attesa, 🗑 Scarta, oppure «Approva le sicure» (≥85%) e «Approva tutte». Il Registro ha «Annulla».',
        'Nel grafo: colori per stato (da classificare, nome non a norma, a norma); clic su un nodo per il dettaglio, «Apri il file», ✔/✕ sulle menzioni proposte (L3).'],
      consigli:['Nome a norma: AAAA-MM-GG_TIPO_soggetto_descrizione.', 'Niente si sposta senza la tua approvazione.'],
      demo:{el:[{id:'d', tipo:'box', t:'📥 Companybrain · 12 da classificare'}, {id:'l', tipo:'btn', t:'📖 Leggi l’ingresso'}, {id:'a', tipo:'riga', t:'2026-10-07_VER_saggese_verbale · 92%'}, {id:'o', tipo:'btn', t:'✔ Approva'}],
        passi:[{su:'d', d:'Trascina i file sulla barra'}, {su:'l', clic:1, d:'Leggili'}, {su:'a', d:'La proposta di nome e cartella'}, {su:'o', clic:1, d:'Approvi tu'}]}},

    costi:{titolo:'Costi e resa (riservato)', scopo:'Quanto costa e quanto rende una lavorazione, dal tuo listino xlsx: ricavo, giorni, costo, MLC con semaforo al 55%, prezzo minimo, sconto massimo e compenso stimato. Mai nell’offerta al cliente.',
      passi:['Scegli la lavorazione dal listino e scrivi quantità e difficoltà.', 'I campi «e se…» cambiano prezzo, resa e materiale solo per il calcolo.', 'Aggiungi ancoraggi, sconto, altri costi o ricavi: i totali si aggiornano.', 'Guarda il semaforo della MLC e il prezzo minimo per il 55%.', '«💾 Salva il calcolo» per riaprirlo; «📋 Da completare (per l’RC)» elenca le celle vuote del listino.'],
      consigli:['Costo squadra 1.300 €/giorno per 2 persone; ancoraggio 800 € fino a 5 giorni.', 'Il compenso stimato segue il contratto: 9% della MLC fino al 55%, 11% oltre.'],
      demo:{el:[{id:'l', tipo:'sel', t:'Lavorazione: Ripristino frontalini'}, {id:'q', tipo:'campo', t:'Quantità (ml)'}, {id:'m', tipo:'box', t:'MLC 58% 🟢 · prezzo minimo € 3.420'}, {id:'s', tipo:'btn', t:'💾 Salva il calcolo'}],
        passi:[{su:'l', clic:1, d:'La lavorazione dal listino'}, {su:'q', scrivi:'40', d:'La quantità'}, {su:'m', d:'Margine e prezzo minimo'}, {su:'s', clic:1, d:'Salva'}]}},

    cicli:{titolo:'Cicli operativi', scopo:'La libreria dei cicli di lavoro (un file .md per ciclo nel companybrain, leggibile anche in Obsidian): fasi tipo e varianti con materiale, consumo e resa. Offerte e preventivi leggono da qui.',
      passi:['Cerca il ciclo o scorri le macrocategorie.', 'Apri il ciclo: fasi riordinabili, materiale, consumo e resa per fase, unità e stato.', '«⧉ Duplica come variante» per crearne una simile; «+ Nuovo ciclo» per partire da zero.', 'Ogni salvataggio alza la versione e conserva la precedente (ripristinabile).'],
      consigli:['I cicli «da verificare» vanno confermati con l’RC prima di usarli in un’offerta.'],
      demo:{el:[{id:'q', tipo:'campo', t:'Cerca ciclo'}, {id:'c', tipo:'riga', t:'Impermeabilizzazione con guaina · v3'}, {id:'f', tipo:'riga', t:'☑ Rimozione · ☑ Primer · ☐ Variante ardesiata'}, {id:'s', tipo:'btn', t:'💾 Salva (nuova versione)'}],
        passi:[{su:'q', scrivi:'guaina', d:'Cerca'}, {su:'c', clic:1, d:'Apri il ciclo'}, {su:'f', d:'Fasi tipo e varianti'}, {su:'s', clic:1, d:'Salva: la versione sale'}]}},

    voce:{titolo:'Voce di VgdV', scopo:'L’assistente che parla: legge mail e WhatsApp, fa il recap del buongiorno, di metà giornata e di chiusura, e su Telegram registra appuntamenti e note dopo la tua conferma.',
      passi:['Inserisci le chiavi (Groq per l’ascolto, Telegram per il bot) e abbina il bot con il codice.', 'Scegli voce, velocità (fino a 3,5×) e cosa mettere nei recap.', 'Su Telegram: /recap, /mail, /wa, /consiglio, /voce, oppure scrivi o detta un appuntamento: VgdV mostra il riepilogo e scrive solo dopo ✅ Conferma.', 'Senza ora, Telegram propone gli orari liberi del giorno e del giorno lavorativo dopo.', '«Parla con VgdV» in ufficio, dal Mac.'],
      consigli:['VgdV non invia mai nulla ai clienti.', 'Avvisi 30 e 5 minuti prima di ogni impegno, con chi, dove e l’ultima nota.'],
      demo:{el:[{id:'k', tipo:'box', t:'Groq ✓ · Telegram ✓'}, {id:'t', tipo:'riga', t:'«sopralluogo da Barone martedì alle 10»'}, {id:'c', tipo:'btn', t:'✅ Conferma'}],
        passi:[{su:'k', d:'Chiavi e bot abbinati'}, {su:'t', d:'Detti l’appuntamento su Telegram'}, {su:'c', clic:1, d:'Scrive in agenda solo dopo la conferma'}]}},

    funnel:{titolo:'Funnel (pagine per i clienti)', scopo:'Le pagine pubbliche in un posto solo: telefonate prenotabili, pagina dell’appuntamento, calendario della macchina e delle giornate di Tiziana.',
      passi:['Indirizzo pubblico, cuscinetto fra gli impegni e avvisi in alto.', 'Telefonate prenotabili: durata, giorni, anticipo e fasce; «Crea link» per il cliente, con il messaggio pronto; copia o disattiva i link.', 'Pagina dell’appuntamento: il cliente conferma, sceglie un altro orario fra 4 liberi o disdice con un motivo; ogni scelta arriva come avviso.', 'Calendario macchina: link, copia, rigenera e base della settimana; «🔓 Libera la macchina» per un giorno.', '«📘 Regole e istruzioni» per ogni funnel, modificabili.'],
      consigli:['La dashboard non è mai esposta: fuori si vedono solo queste pagine (porta 9960).'],
      demo:{el:[{id:'t', tipo:'tab', t:'Telefonate · Appuntamento · Macchina'}, {id:'l', tipo:'btn', t:'Crea link'}, {id:'r', tipo:'riga', t:'Studio Barone · link attivo · copia'}],
        passi:[{su:'t', clic:1, d:'Scegli il funnel'}, {su:'l', clic:1, d:'Crea il link'}, {su:'r', d:'Copialo nel messaggio'}]}},

    dotx:{titolo:'DOTX · Documenti Word', scopo:'Impagina un testo (incollato o da .docx, .pdf, .txt, .md) con un modello Word .dotx aziendale: copertina, intestazioni, stili e chiusura con i tuoi recapiti.',
      passi:['Trascina i modelli .dotx nella libreria (una volta sola).', 'Trascina uno o più documenti da trasportare: ne esce un Word per ciascuno.', 'Controlla titolo, destinatario e categoria; sommario e pagina per capitolo sono facoltativi.', 'I file creati si chiamano AAAA-MM-GG_dotx_titolo_destinatario.docx e vanno in Tools/modelli-word/creati/anno/mese.'],
      consigli:['Nel testo: # capitolo, ## titolo, - elenco, | tabella |, > riquadro, !! avviso, **grassetto**.'],
      demo:{el:[{id:'m', tipo:'sel', t:'Modello: EA relazione.dotx'}, {id:'d', tipo:'foto', t:'Trascina qui i documenti'}, {id:'c', tipo:'btn', t:'Crea i Word'}],
        passi:[{su:'m', clic:1, d:'Il modello'}, {su:'d', d:'I documenti da impaginare'}, {su:'c', clic:1, d:'Un Word per ciascuno'}]}},

    punti:{titolo:'Punti aperti VinS', scopo:'Una sola lista di tutto ciò che resta aperto sulla piattaforma: risposte da avere (RA, RC, azienda), cose da configurare, sviluppi, errori e miglioramenti.',
      passi:['Filtra per tipo: ❓ da definire, ⚙️ da configurare, 🛠 da fare, 🐞 errore, 💡 miglioramento.', 'Cambia lo stato: aperto, in lavorazione, chiuso.', 'Le segnalazioni arrivano anche dalle note vocali (Bug VinS, Idea VinS).'],
      consigli:['La copia leggibile è Tools/vins/PUNTI-APERTI-VINS.md: si riscrive da sola.'],
      demo:{el:[{id:'f', tipo:'tab', t:'❓ ⚙️ 🛠 🐞 💡'}, {id:'r', tipo:'riga', t:'❓ Soglie delle condizioni operative · RC'}, {id:'s', tipo:'sel', t:'Stato: in lavorazione'}],
        passi:[{su:'f', clic:1, d:'Il tipo'}, {su:'r', clic:1, d:'Apri il punto'}, {su:'s', clic:1, d:'Aggiorna lo stato'}]}},

    urgenti:{titolo:'Da telefonare', scopo:'La lista delle chiamate da fare subito, sopra clienti e possibili clienti, con telefono, nota e livello.',
      passi:['Il ⚡ (in elenchi, schede e mappa) mette o toglie una persona dalla lista.', 'Chiama nell’ordine: telefono, nota e livello sono sulla riga.', '«✓ Esito» registra la telefonata e la toglie dalla lista.', '«🧾 Raccogli le note → attività» trasforma le note delle telefonate in attività da fare.'],
      consigli:['Telefonate agli amministratori: 9:00–12:30, mai il lunedì.', 'Massimo 5 minuti a telefonata: piramide rovesciata.'],
      demo:{el:[{id:'r', tipo:'riga', t:'⚡ Studio Barone · 081… · richiamare per assemblea'}, {id:'e', tipo:'btn', t:'✓ Esito'}, {id:'c', tipo:'btn', t:'🧾 Raccogli le note → attività'}],
        passi:[{su:'r', d:'Chi chiamare'}, {su:'e', clic:1, d:'Registra l’esito'}, {su:'c', clic:1, d:'Le note diventano cose da fare'}]}},

    pianotc:{titolo:'Piano T.C.', scopo:'Il piano tecnico commerciale del modello aziendale (PianoTC.xlsm): obiettivi del mese, previsione del lunedì, consuntivo, fabbisogno per recuperare, rapporti del funnel e analisi credito.',
      passi:['In alto gli obiettivi del mese (la lavagna del lunedì), con mansionario e minimi del contratto tra parentesi.', 'Per ogni settimana: previsione del lunedì e consuntivo; il fabbisogno dice quanto serve a settimana per recuperare.', 'Il giovedì «🧭 È giovedì: compila il piano» apre la procedura guidata in 5 passi: numeri da verificare su Delta, è tutto registrato?, sei in linea?, resoconto e piano proposti, «⬇ Scarica PianoTC compilato (.xlsm)».', 'L’archivio conserva i piani scaricati e la fotografia dei numeri; «Andamento» mostra grafici, precisione delle previsioni e correttivi.'],
      consigli:['Piano di battaglia: giovedì entro le 17, caricato su Albert.', 'Le soglie della condizione operativa sono provvisorie: da confermare con l’RA.'],
      demo:{el:[{id:'o', tipo:'box', t:'Ottobre: 34 preventivi · 75 k€ venduto · 10 k€ incassato'}, {id:'s', tipo:'riga', t:'W41 · previsione 8 · fatto 6 · servono 9/sett.'}, {id:'g', tipo:'btn', t:'🧭 È giovedì: compila il piano'}, {id:'x', tipo:'btn', t:'⬇ Scarica PianoTC compilato (.xlsm)'}],
        passi:[{su:'o', d:'Gli obiettivi del mese'}, {su:'s', d:'Previsione, fatto e fabbisogno'}, {su:'g', clic:1, d:'Il giovedì, la procedura'}, {su:'x', clic:1, d:'Il modello compilato per gestionale'}]}},

    uso:{titolo:'Uso delle funzioni', scopo:'Il contatore d’uso: quante volte apri ogni pagina e premi ogni pulsante, e quali funzioni del server lavorano. Serve a decidere cosa tenere in vista e cosa togliere.',
      passi:['Scegli il periodo: 7, 14 o 30 giorni.', '«Più usate»: le pagine e i pulsanti che usi davvero.', '«Pagine mai aperte» e «Pulsanti mai premuti»: i candidati da nascondere o togliere.', '«Funzioni del server»: cosa lavora dietro le quinte.'],
      consigli:['Si contano solo i nomi delle funzioni, mai i dati dei clienti.', 'Decisione del 10/10/2026: niente si toglie prima di una settimana di dati (revisione il 17/10).'],
      demo:{el:[{id:'p', tipo:'sel', t:'Ultimi 7 giorni'}, {id:'u', tipo:'riga', t:'vista:clienti · 42'}, {id:'m', tipo:'riga', t:'Mai aperte: vista:funnel · vista:dotx'}],
        passi:[{su:'p', clic:1, d:'Il periodo'}, {su:'u', d:'Le più usate'}, {su:'m', d:'Le mai usate: candidate da togliere'}]}}
  },

  GENERICA:{titolo:'Manuale operativo', scopo:'Un capitolo del mansionario: leggilo e spunta la checklist.',
    passi:['Leggi il capitolo.', 'Spunta le voci della checklist.', 'Usa «Precedente» e «Successivo» per muoverti.'], consigli:[],
    demo:{el:[{id:'t', tipo:'box', t:'Capitolo'}, {id:'c', tipo:'riga', t:'☐ Voce della checklist'}, {id:'s', tipo:'btn', t:'Successivo →'}],
      passi:[{su:'t', d:'Leggi'}, {su:'c', clic:1, d:'Spunta'}, {su:'s', clic:1, d:'Avanti'}]}},

  sez(v){ return this.SEZ[v] || this.GENERICA; },

  // il pulsante in alto cambia nome con la pagina
  aggiorna(vista){
    this.vista = vista;
    const b = document.getElementById('aiuto-sez'); if(!b) return;
    b.innerHTML = '❓ Aiuto · ' + U.esc(this.sez(vista).titolo);
  },

  apri(scheda){
    this.scheda = scheda || 'guida';
    let m = document.getElementById('aiuto-modale');
    if(!m){ m = document.createElement('div'); m.id = 'aiuto-modale'; document.body.appendChild(m);
      m.addEventListener('click', e => { if(e.target === m) this.chiudi(); }); }
    const s = this.sez(this.vista), tour = s.tour && typeof Tour !== 'undefined' && Tour.GUIDE[s.tour];
    m.innerHTML = `<div class="aiuto-box">
      <div class="aiuto-testa"><h2>❓ ${U.esc(s.titolo)}</h2><button class="aiuto-x" onclick="Aiuto.chiudi()">×</button></div>
      <div class="aiuto-tab">${[['guida', '📖 Guida'], ['esempio', '▶ Esempio animato'], ['tutorial', '🎯 Tutorial']].map(([k, t]) =>
        `<button class="${this.scheda === k ? 'attivo' : ''}" onclick="Aiuto.apri('${k}')">${t}</button>`).join('')}</div>
      <div class="aiuto-corpo">${this['s_' + this.scheda](s, tour)}</div></div>`;
    clearInterval(this._timer);
    if(this.scheda === 'esempio') this.avviaDemo(s.demo);
  },
  chiudi(){ clearInterval(this._timer); const m = document.getElementById('aiuto-modale'); if(m) m.remove(); },

  s_guida(s){
    return `<p class="aiuto-scopo">${U.esc(s.scopo)}</p>
      <h4>Come si usa</h4><ol class="aiuto-passi">${s.passi.map(p => '<li>' + U.esc(p) + '</li>').join('')}</ol>
      ${s.consigli.length ? '<h4>Regole e consigli</h4><ul class="aiuto-consigli">' + s.consigli.map(p => '<li>' + U.esc(p) + '</li>').join('') + '</ul>' : ''}
      <div class="aiuto-piede"><button class="b" onclick="Aiuto.apri('esempio')">▶ Guarda l’esempio</button></div>`;
  },

  s_esempio(s){
    const d = s.demo;
    return `<p class="aiuto-nota">Una copia semplificata della pagina: il cursore mostra cosa si fa, in ordine. Non tocca i tuoi dati.</p>
      <div class="demo-scena" id="demo-scena">
        ${d.el.map(e => `<div class="demo-el demo-${e.tipo}" data-id="${e.id}"><span class="demo-t">${U.esc(e.t)}</span><span class="demo-scritto"></span></div>`).join('')}
        <div class="demo-cursore" id="demo-cursore"></div>
      </div>
      <div class="demo-didascalia"><span id="demo-n"></span> <b id="demo-d"></b></div>
      <div class="demo-punti">${d.passi.map((p, i) => `<i data-i="${i}"></i>`).join('')}</div>`;
  },

  s_tutorial(s, tour){
    if(!tour) return `<p class="aiuto-nota">Per questa sezione non c’è ancora un tutorial sulla pagina vera: segui la <b>Guida</b> e l’<b>Esempio animato</b>.</p>
      <div class="aiuto-piede"><button class="b" onclick="Tour.apriElenco();Aiuto.chiudi()">Tutte le guide</button></div>`;
    return `<p class="aiuto-scopo">«${U.esc(tour.titolo)}» · ${U.esc(tour.durata || '')}</p>
      <p class="aiuto-nota">La guida si sovrappone alla pagina vera e illumina un elemento alla volta. Non salva nulla.</p>
      <div class="aiuto-piede"><button class="b primario" onclick="Aiuto.chiudi();Tour.avvia('${s.tour}')">🎯 Avvia il tutorial</button></div>`;
  },

  // il cursore si sposta con una transizione CSS; clic e scrittura sono animazioni CSS
  avviaDemo(d){
    let i = 0;
    const passo = () => {
      const sc = document.getElementById('demo-scena'); if(!sc){ clearInterval(this._timer); return; }
      const p = d.passi[i % d.passi.length];
      if(i % d.passi.length === 0) sc.querySelectorAll('.demo-scritto').forEach(x => { x.textContent = ''; x.parentNode.classList.remove('scritto'); });
      sc.querySelectorAll('.demo-el').forEach(x => x.classList.remove('attivo', 'clic'));
      const el = sc.querySelector(`[data-id="${p.su}"]`), cur = document.getElementById('demo-cursore');
      const r = el.getBoundingClientRect(), rs = sc.getBoundingClientRect();
      cur.style.transform = `translate(${r.left - rs.left + Math.min(r.width - 20, 60)}px, ${r.top - rs.top + r.height / 2}px)`;
      setTimeout(() => {
        el.classList.add('attivo');
        if(p.clic){ el.classList.add('clic'); cur.classList.remove('premi'); void cur.offsetWidth; cur.classList.add('premi'); }
        if(p.scrivi){ const w = el.querySelector('.demo-scritto'); w.textContent = p.scrivi; w.style.setProperty('--n', p.scrivi.length);
          el.classList.remove('scritto'); void el.offsetWidth; el.classList.add('scritto'); }
      }, 650);
      document.getElementById('demo-n').textContent = (i % d.passi.length + 1) + '/' + d.passi.length;
      document.getElementById('demo-d').textContent = p.d;
      document.querySelectorAll('.demo-punti i').forEach((x, k) => x.classList.toggle('on', k === i % d.passi.length));
      i++;
    };
    setTimeout(passo, 100);
    this._timer = setInterval(passo, 2600);
  }
};
