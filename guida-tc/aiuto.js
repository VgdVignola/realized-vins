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
  SEZ:{   // v2.49.2 (20/12/2026): guide riscritte per Realized PA; v2.52.0 (21/12/2026): guide per tutte le voci del menu
    oggi:{titolo:'Oggi', scopo:'La pagina da cui parte la giornata: impegni di oggi, chiamate, messaggi da mandare e cose arretrate.',
      passi:['In alto gli impegni di oggi: chiudili con l’esito quando li hai fatti.', 'Sotto trovi i Comuni del mese con un’azione per oggi e i contratti in scadenza, con il numero da chiamare e quanto è solida la data.', '«＋ Attività» registra una telefonata o un incontro con un Comune una volta sola: finisce nel diario e propone il prossimo passo.'],
      consigli:['Sotto Oggi trovi Agenda e Diario; nel Diario ci sono le schede Note vocali e Messaggi del giorno.'], tour:'primi'},
    progetti:{titolo:'Altri progetti', scopo:'I collegamenti ai server degli altri tuoi progetti.', passi:['Scrivi il nome e l’indirizzo, oppure solo la porta.', 'Il collegamento compare nel menu e si apre in una scheda nuova.'], consigli:['La porta da sola si apre sullo stesso PC che ospita VinS.']},
    agenda:{titolo:'Agenda', scopo:'Il calendario degli impegni con i Comuni: incontri, telefonate, scadenze, con conferme e promemoria.',
      passi:['«+ Impegno»: data, ora, Comune o referente collegato.', '«Chiedi la conferma» manda il messaggio con il link al calendario; lo stato diventa in attesa, confermato, da spostare o disdetto.', 'I promemoria si preparano da soli come bozze in Messaggi → Da inviare.'],
      consigli:['Nessun messaggio parte da solo: approvi sempre tu.', 'Gli uffici dei Comuni si chiamano nei giorni feriali in orario d’ufficio.'], tour:'agenda'},
    messaggi:{titolo:'Messaggi', scopo:'Tutto quello che c’è da mandare ai Comuni in un posto: promemoria degli appuntamenti e bozze da approvare.',
      passi:['In alto i promemoria WhatsApp: apri, invia, poi «Segna inviato».', 'Sotto le bozze: correggi il testo o il recapito e approva.', 'La barra «Tono» sopra ogni testo cambia il registro.'],
      consigli:['Ai Comuni nulla parte senza il tuo ok.', 'Mai promettere cifre di risparmio nei testi.'], tour:'toni'},
    comunicazioni:{titolo:'Comunicazioni e canali', scopo:'I canali collegati (WhatsApp, mail) e le conversazioni con i referenti dei Comuni, con il QR WhatsApp.',
      passi:['I pallini dicono se WhatsApp e mail sono collegati.', 'Le conversazioni sono raggruppate per contatto.', '📲 QR WhatsApp: presentazione automatica e contatti arrivati dal biglietto o dal badge.'],
      consigli:['Chi scrive dal QR finisce in agenda come richiamata il giorno feriale dopo.'], tour:'toni'},
    mappacomuni:{titolo:'Mappa dei Comuni', scopo:'Tutti i Comuni sulla mappa, con punteggio, come comprano l’energia e a che punto sei.',
      passi:['Accendi e spegni regioni e province con il filtro.', 'Clic su un Comune: scheda, ultima azione, note.', '«Vicini» e «Giro» per organizzare la giornata tra Comuni vicini.'],
      consigli:['La legenda spiega colori e dimensioni dei pallini.'], tour:'comuni'},
    rubricacomuni:{titolo:'Elenco Comuni', scopo:'I Comuni a cascata: provincia, Comune, organi e uffici, persone, con il fascicolo di ogni Comune.',
      passi:['Scegli la provincia e il Comune.', 'Apri organi (sindaco, giunta) e uffici (ragioneria, ufficio tecnico) per vedere referenti e recapiti.', 'Dal fascicolo: dati energia, pagamenti pubblicati, atti, diario.'],
      consigli:['I recapiti arrivano dalle fonti pubbliche: verificali prima di scrivere.'], tour:'comuni'},
    comunimese:{titolo:'Comuni del mese', scopo:'I Comuni assegnati questo mese, con la fase, la prossima azione e il referente.', passi:['Avanza la fase quando un passo è fatto.', 'Se ti fermi, scrivi il motivo dello stop.'], consigli:[]},
    pipeline:{titolo:'Pipeline Comuni', scopo:'A che punto è ogni Comune nel percorso con Realized PA.', passi:['Ogni colonna è una fase.', 'Sposta il Comune quando cambia fase.'], consigli:[]},
    mancanti:{titolo:'Dati mancanti', scopo:'Per ogni Comune cosa non è stato trovato nelle fonti e come trovarlo.', passi:['Filtra per regione o provincia.', 'Apri il Comune per vedere le fonti da controllare.'], consigli:[]},
    monitoraggio:{titolo:'Monitoraggio dati', scopo:'Freschezza e copertura delle fonti (SIOPE, ANAC, albi, siti dei Comuni).', passi:['Ogni riga è una fonte con l’ultimo aggiornamento.', 'Il rosso indica una fonte ferma da troppo.'], consigli:[]},
    energia:{titolo:'Energia e gare', scopo:'Gli strumenti sull’energia dei Comuni: fatture e confronto offerte, radar gare, moduli fornitori, Excel dei Comuni.',
      passi:['Fatture e confronto offerte: carica le bollette, controlla l’estrazione, crea il modulo EE e il confronto.', 'Radar gare: avvisi, adesioni Consip e scadenze dei contratti.', 'Moduli fornitori: compila i moduli per un Comune.'],
      consigli:['Mai promettere cifre di risparmio: il confronto mostra i dati.'], tour:'energia'},
    modulifornitori:{titolo:'Moduli fornitori', scopo:'La compilazione dei moduli dei fornitori di energia per un Comune.', passi:['Scegli il Comune e il modulo.', 'Controlla i dati proposti e scarica il file.'], consigli:['I moduli restano bozze: niente parte verso i fornitori.']},
    chiedi:{titolo:'Chiedi', scopo:'Il posto unico per le domande: energia nei Comuni, norme e sentenze, oppure come si usa VinS.', passi:['In alto scegli dove cercare la risposta.', 'Scrivi la domanda.', 'Leggi la risposta con le fonti citate.'], consigli:['Controlla sempre la fonte prima di usarla con un Comune.']},
    normativa:{titolo:'Normativa', scopo:'Le fonti: leggi, delibere ARERA, sentenze, pareri, con ricerca nei testi.', passi:['Cerca per parola o per riferimento.', 'Apri il testo e cita il brano.'], consigli:[]},
    mansionario:{titolo:'Mansionario', scopo:'Le procedure di lavoro di Realized PA, sezione per sezione, con glossario, appunti e versioni.', passi:['Apri una sezione dalla mappa.', 'Modifica il testo o aggiungi un appunto.', 'Il glossario raccoglie i termini da usare con i Comuni.'], consigli:[]},
    materiale:{titolo:'Materiale Realized', scopo:'Presentazioni e schede di Realized PA da mandare ai Comuni.', passi:['Apri o scarica il file.', 'Mandalo da Messaggi o dal QR WhatsApp.'], consigli:[]},
    diariorealized:{titolo:'Diario Realized', scopo:'Gli appunti della giornata, le azioni e il recap.', passi:['Scrivi o detta l’appunto.', 'Sposta le azioni in agenda.', 'A fine giornata il recap.'], consigli:[]},
    vocali:{titolo:'Note vocali', scopo:'Appunti parlati di incontri e telefonate con i Comuni, trascritti e trasformati in azioni.', passi:['Registra o carica un audio.', 'Controlla la trascrizione.', '«Chiudi la nota»: appuntamenti, promemoria e messaggi in un colpo.'], consigli:[]},
    'com-giorno':{titolo:'Comunicazioni del giorno', scopo:'Tutti i messaggi, le mail e le note di una giornata con i Comuni, in ordine di ora.', passi:['Con le frecce cambi giorno.', 'I filtri in alto mostrano un solo canale alla volta.', 'Apri una riga per leggere tutto e collegarla al Comune.'], consigli:['Utile a fine giornata per controllare che a ogni contatto segua un passo in agenda.']},
    mansionariobacheca:{titolo:'Mansionario · Bacheca', scopo:'Le sezioni del mansionario come schede, raggruppate per stato del lavoro.', passi:['Ogni colonna raccoglie le sezioni nello stesso stato.', 'Apri una scheda per leggerla o modificarla.'], consigli:[]},
    mansionarioglossario:{titolo:'Mansionario · Glossario', scopo:'I termini tecnici da usare con i Comuni, con livello e definizione; in testa quelli per la presentazione.', passi:['Cerca il termine.', 'Le voci senza definizione sono contate in alto: completale.', 'Per aggiungere un termine scrivi la riga nel glossario.'], consigli:['«Presentazione» come definizione è un segnaposto da completare.']},
    mansionarioappunti:{titolo:'Mansionario · Appunti e idee', scopo:'Il blocco note unico di VinS: idee, appunti di lavoro, cose da sistemare nel mansionario.', passi:['Scrivi l’appunto e salva.', 'Quando un appunto diventa una regola, spostalo nella sezione giusta del mansionario.'], consigli:['È l’unico blocco note: la vecchia pagina «Note di lavoro» non c’è più.']},
    mansionariofonti:{titolo:'Mansionario · Fonti', scopo:'Le norme e i documenti citati nelle procedure del mansionario.', passi:['Apri la fonte per leggerla.', 'Controlla che il riferimento sia ancora in vigore.'], consigli:[]},
    mansionarioversioni:{titolo:'Mansionario · Versioni', scopo:'Le copie salvate del mansionario e le differenze tra una versione e l’altra.', passi:['Scegli una versione.', 'Guarda le righe cambiate.'], consigli:['Le versioni si aggiungono, non si cancellano.']},
    formazione:{titolo:'Formazione', scopo:'I percorsi di formazione dei collaboratori, le sessioni fatte e chi le ha seguite.', passi:['Leggi i moduli di ogni percorso.', 'Registra una sessione: data, tema, ente, presenti.', 'Spunta i moduli completati da ogni iscritto.'], consigli:[]},
    affiancamento:{titolo:'Affiancamento', scopo:'Le uscite dai Comuni fatte insieme a un collaboratore junior, con la sua valutazione.', passi:['«Uscita in affiancamento»: data, Comune, junior.', 'Dai un voto da 1 a 5 per ogni voce della griglia.', 'In alto i progressi di ogni junior.'], consigli:[]},
    stampabili:{titolo:'Modelli stampabili', scopo:'I modelli pronti da stampare o da salvare in PDF.', passi:['Cerca il modello.', 'Aprilo e stampalo o salvalo in PDF.'], consigli:['Prima di consegnarlo a un Comune controlla che il testo parli di energia e non di vecchi servizi.']},
    salute:{titolo:'Salute e regole', scopo:'Il semaforo dei servizi di VinS e le regole di lavoro.', passi:['Verde: tutto bene. Giallo o rosso: leggi il motivo.', '«↻ Ricontrolla» rifà il controllo.'], consigli:['Se una porta resta rossa dopo 10 minuti, guarda il registro degli aggiornamenti sul server.']},
    manutenzione:{titolo:'Manutenzione file', scopo:'Le copie e i file vecchi da riordinare sul server.', passi:['Guarda quanto spazio occupano le copie.', 'Riordina: le copie vanno in _backup.'], consigli:['Il backup cifrato dei dati su Google Drive gira da solo ogni giorno (dalla v2.51).']},
    impostazioni:{titolo:'Impostazioni', scopo:'Chiavi API, motori LLM, collegamenti, salute del server, manutenzione e backup.', passi:['Chiavi e motori: quale LLM usa VinS.', 'Collegamenti: WhatsApp, mail, bot Telegram.', 'Salute: il semaforo dei servizi.', 'Il backup cifrato dei dati va su Google Drive ogni giorno da solo.'], consigli:[]},
    collegamenti:{titolo:'Collegamenti', scopo:'Numeri WhatsApp, caselle mail e bot Telegram del progetto, con i codici per i collaboratori.', passi:['Collega WhatsApp con il QR.', 'Il bot Telegram: codici per amministratore e consulenti.'], consigli:['Il bot gira in un posto solo.']},
    uso:{titolo:'Uso delle funzioni', scopo:'Quali pagine e pulsanti usi davvero, per decidere cosa semplificare.', passi:['Le pagine più aperte in alto.', 'In fondo quelle mai usate.'], consigli:[]}
  },

  GENERICA:{titolo:'Questa pagina', scopo:'Per questa pagina non c’è ancora una guida. Usa «Cerca uno strumento…» a sinistra o chiedi a VgdV.',
    passi:['Scrivi nel Cerca cosa vuoi fare.', 'Oppure apri VgdV dal tasto ＋.'], consigli:[],
    demo:{el:[{id:'t', tipo:'box', t:'Capitolo'}, {id:'c', tipo:'riga', t:'☐ Voce della checklist'}, {id:'s', tipo:'btn', t:'Successivo →'}],
      passi:[{su:'t', d:'Leggi'}, {su:'c', clic:1, d:'Spunta'}, {su:'s', clic:1, d:'Avanti'}]}},

  sez(v){   // v2.49.2: le guide nuove hanno un esempio semplice fatto dai passi
    const s = this.SEZ[v]; if(!s) return this.GENERICA;
    if(!s.demo) s.demo = {el:s.passi.map((p, i) => ({id:'p' + i, tipo:'box', t:p})), passi:s.passi.map((p, i) => ({su:'p' + i, d:'Passo ' + (i + 1)}))};
    return s;
  },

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
