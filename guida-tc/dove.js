/* «Dove lo trovo?» — dentro ? Guide: scrivi cosa vuoi fare e la dashboard ti dice dove
   andare. Confronta la domanda con un elenco curato di funzioni, con le guide passo
   passo, con le sezioni del menu e con i capitoli del manuale; se non basta, passa la
   domanda a VgdV. Tutto in locale, nessuna chiamata a un LLM finché non lo chiedi. */

const Dove = {
  // q: parole con cui la si cerca · t: cosa fai · dove: il percorso · vai: come arrivarci
  VOCI:[
    {q:'aprire scheda cliente anagrafica dati telefono', t:'Aprire la scheda di un cliente', dove:'Clienti → clic sul nome del cliente', vista:'clienti'},
    {q:'cambiare stato cliente potenziale contattato incontrato attivo inattivo interessato', t:'Cambiare lo stato di un cliente', dove:'Clienti → clic sull’etichetta dello stato (Potenziale, Contattato…)', vista:'clienti'},
    {q:'ultima comunicazione quando sentito cliente', t:'Vedere quando hai sentito un cliente l’ultima volta', dove:'Clienti → sotto l’etichetta dello stato (💬 data · giorni fa)', vista:'clienti'},
    {q:'nuovo cliente aggiungere inserire amministratore privato', t:'Aggiungere un cliente', dove:'Clienti → + Nuovo cliente', vista:'clienti'},
    {q:'importare lista clienti excel crm', t:'Importare la lista clienti dell’azienda', dove:'Clienti → Importa lista base', vista:'clienti'},
    {q:'fabbricato condominio palazzo scheda tecnica materiali parti', t:'Scheda tecnica del fabbricato', dove:'Clienti → scheda cliente → Fabbricati → 🏢 Scheda', vista:'clienti'},
    {q:'aggiungere fabbricato condominio amministrato proprieta', t:'Aggiungere un fabbricato a un cliente', dove:'Clienti → scheda cliente → Fabbricati → + Fabbricato', vista:'clienti'},
    {q:'criticita problemi lavori da fare stima urgenza sicurezza', t:'Segnare criticità e lavori da fare', dove:'Scheda fabbricato → Criticità', vista:'clienti'},
    {q:'manutenzioni scadenze reti linea vita guaina pulizia grondaie', t:'Manutenzioni e scadenze del fabbricato', dove:'Scheda fabbricato → Manutenzioni e scadenze', vista:'clienti'},
    {q:'lavori fatti garanzia storico impresa', t:'Registrare i lavori già fatti', dove:'Scheda fabbricato → Lavori fatti', vista:'clienti'},
    {q:'anni amministratore gestisce da quando gestione', t:'Da quanti anni l’amministratore gestisce il condominio', dove:'Scheda fabbricato → Gestione', vista:'clienti'},
    {q:'foto sopralluogo rilievo street view satellite earth caricare', t:'Foto e rilievo del fabbricato', dove:'Scheda cliente → 📷 Foto e rilievo (anche dalla chat WhatsApp con te stesso)', vista:'clienti'},
    {q:'intervista domande appuntamento sopralluogo guidato note vocali dettare registrare trascrivere', t:'Intervista guidata con note vocali', dove:'Scheda cliente → 🎤 Intervista · Scheda fabbricato → 🎤 Sopralluogo guidato', vista:'clienti'},
    {q:'nota vocale registrare audio sopralluogo incontro appuntamento trascrizione appunti ricordare vocale whatsapp', t:'Note vocali: registrare e trascrivere', dove:'Menu → 🎙 Note vocali (anche dalla scheda cliente e dalla scheda fabbricato)', vista:'vocali'},
    {q:'modificare domande schede intervista versione md', t:'Cambiare le domande delle schede', dove:'File guida-tc/schede/*.md: alza versione, data «aggiornata» e registro (istruzioni in schede/LEGGIMI.md)'},
    {q:'nota incontro diario recap telefonata scrivere', t:'Scrivere una nota dopo un incontro', dove:'Scheda cliente → Diario → + Nota', vista:'clienti', guida:'note'},
    {q:'whatsapp messaggio scrivere cliente appuntamento', t:'Scrivere su WhatsApp a un cliente', dove:'Scheda cliente → Scrivi su WhatsApp', vista:'clienti'},
    {q:'mappa giro percorso itinerario zona posizione', t:'Mappa e giro della giornata', dove:'Clienti → Mappa', vista:'clienti', guida:'mappa'},
    {q:'appuntamento impegno agenda fissare calendario', t:'Fissare un appuntamento', dove:'Agenda → + Impegno', vista:'agenda', guida:'agenda'},
    {q:'bozze recap solleciti approvare inviare da inviare', t:'Bozze da approvare (recap, solleciti)', dove:'Agenda → ✉️ Da inviare', vista:'agenda'},
    {q:'mappa possibili clienti studi zona vicini giro appuntamenti localizzare', t:'Mappa dei possibili clienti', dove:'Possibili clienti → 🗺 Mappa (pallini per fase, Vicini, giro)', vista:'prospetti', azione:() => Prospetti.cambiaVista('mappa')},
    {q:'possibili clienti prospect telefonate esiti lista', t:'Possibili clienti e telefonate', dove:'Possibili clienti', vista:'prospetti', guida:'prospetti'},
    {q:'collegare whatsapp qr numero mail casella', t:'Collegare WhatsApp o la mail', dove:'Pulsanti 📱 WhatsApp e ✉️ Mail in alto', vista:'comunicazioni', guida:'comunicazioni'},
    {q:'fatture pagamenti solleciti scadenze incassi', t:'Fatture e solleciti', dove:'Pagamenti', vista:'pagamenti', guida:'pagamenti'},
    {q:'proposta commerciale preventivo offerta', t:'Preparare una proposta commerciale', dove:'Proposte commerciali → Nuova proposta', vista:'proposte'},
    {q:'locandina volantino materiale promozionale avviso', t:'Locandine e volantini', dove:'Materiale promozionale', vista:'locandine'},
    {q:'sottoprodotti settimana obiettivi numeri telefonate su nuovi', t:'Sottoprodotti e numeri della settimana', dove:'Dashboard · oppure il pulsante ▽ in basso', vista:'dashboard', guida:'dashboard'},
    {q:'preventivo listino sconto scontistica giorni lavoro affiliazione trimestre', t:'Preventivi e scontistica a giorni', dove:'Menu → Preventivi e listini (regole in listini/scontistica-giorni.md)', vista:'preventivi'},
    {q:'recap settimana riassunto attivita svolte sottoprodotti venduti', t:'Recap della settimana', dove:'Menu → Recap settimana (modello in recap/recap-settimana.md)', vista:'recap'},
    {q:'piano di battaglia giovedi venerdi rc albert pianotc xlsm', t:'Il piano di battaglia del giovedì (entro le 17, su gestionale)', dove:'Piano T.C. → «🧭 È giovedì: compila il piano» → «⬇ Scarica PianoTC compilato»', vista:'pianotc'},
    {q:'piramide fase approccio indagine telefonata 5 minuti timer', t:'Piramide rovesciata e telefonata di 5 minuti', dove:'Tasto ＋ in basso a destra → 🔺 Piramide', azione:() => Piramide.commuta(), guida:'piramide'},
    {q:'assistente domanda mansionario supervisore vgdv', t:'Chiedere a VgdV', dove:'Tasto ＋ in basso a destra → 💬 VgdV (o ⌘K)', azione:() => Assistente.commuta(true), guida:'vgdv'},
    {q:'chiavi api motori llm gemini openrouter nvidia modello impostazioni', t:'Motori LLM e chiavi API', dove:'Indicatore 🧠 in alto a destra oppure ⚙ Impostazioni', vista:'impostazioni'},
    {q:'versione storico modifiche changelog', t:'Storico delle versioni', dove:'Clic sul numero di versione in alto', azione:() => Versioni.apri()},
    {q:'documenti archivio cartelle file pratiche', t:'Documenti e archivio', dove:'Documenti · Archivio', vista:'archivio'},
    {q:'chiudi nota call to action esito follow up recap cliente dopo telefonata incontro', t:'Chiudere una nota: agenda, promemoria e messaggi in un colpo', dove:'Note vocali → apri la nota → «✅ Chiudi la nota»', vista:'vocali'},
    {q:'non risponde richiamare telefonata senza risposta', t:'Segnare «non risponde» e il richiamo', dove:'Clienti → scheda → Appunto veloce → «📵 Non risponde · richiamare»', vista:'clienti'},
    {q:'appunto veloce lista di lavoro spunta ricontattare', t:'Lavorare una lista: appunto veloce e spunta', dove:'Clienti → filtro «Lista di lavoro» → «📝 Appunto» sulla riga', vista:'clienti'},
    {q:'semaforo cliente rosso giallo verde chi chiamare', t:'Il semaforo dei clienti', dove:'Clienti → filtro Semaforo (🎨 nella scheda per cambiarlo a mano)', vista:'clienti'},
    {q:'livello cliente partner fedele promettente freddo punteggio', t:'I livelli dei clienti (1–6)', dove:'Clienti → badge del livello, filtro «Livello ≥»', vista:'clienti'},
    {q:'posizione mappa percorso indirizzo localizzato cliente', t:'Posizione e percorso di un cliente', dove:'Clienti → scheda → 📍 Posizione', vista:'clienti'},
    {q:'crea cliente albert nuovo soggetto anagrafica edac', t:'Creare il cliente su gestionale', dove:'Clienti → scheda → «🆕 Crea su gestionale (EDAC)», oppure Da caricare su gestionale → «🆕 Crea cliente»', vista:'clienti'},
    {q:'accorcia nota albert 128 caratteri', t:'Accorciare la nota per gestionale', dove:'Da caricare su gestionale → «✂ Accorcia»', vista:'albert'},
    {q:'modifica attivita albert dati cliente tipo soggetto struttura religiosa', t:'Correggere attività e dati del cliente prima di gestionale', dove:'Da caricare su gestionale → ✏️ → «Dati del cliente»', vista:'albert'},
    {q:'sopralluogo parti fabbricato facciata cortile copertura misure priorita', t:'Le parti del fabbricato nel sopralluogo', dove:'Sopralluoghi → apri → «Parti del fabbricato»', vista:'sopralluoghi'},
    {q:'verbale mcom2 m-com-2 approva sopralluogo', t:'Il verbale M-COM-2 (prima dell’offerta)', dove:'Sopralluoghi → «📄 Verbale M-COM-2» → «✔ Approva il verbale»', vista:'sopralluoghi'},
    {q:'offerta mcom4 m-com-4 preventivo word genera comunque', t:'Generare l’offerta M-COM-4 in Word', dove:'Sopralluoghi → «➡ Preventivo» → Genera (anche «⚠ Genera comunque»)', vista:'sopralluoghi'},
    {q:'altri lavori fuori catalogo voce libera preventivo', t:'Aggiungere lavori fuori catalogo', dove:'Sopralluoghi → «➡ Preventivo» → «➕ Altri lavori»', vista:'sopralluoghi'},
    {q:'costi resa margine mlc 55 prezzo minimo sconto massimo compenso', t:'Costi, resa e margine di una lavorazione (riservato)', dove:'Costi e resa, oppure nel preventivo del sopralluogo il riquadro «💶 Costi e resa»', vista:'costi'},
    {q:'cicli operativi fasi lavorazione materiale consumo resa', t:'La libreria dei cicli operativi', dove:'Cicli operativi', vista:'cicli'},
    {q:'listino prezzi lavorazioni xlsx catalogo', t:'Il listino delle lavorazioni', dove:'Costi e resa (legge il tuo listino xlsx) · Preventivi e listini → Listino e regole', vista:'costi'},
    {q:'companybrain brain grafo file archiviare classificare ingresso', t:'Archiviare un documento nel companybrain', dove:'Trascina il file sul riquadro «📥 Companybrain» a sinistra → Brain → «🏷 Da approvare»', vista:'brain'},
    {q:'word dotx impaginare documento modello aziendale', t:'Impaginare un documento con il modello Word', dove:'DOTX · Documenti Word', vista:'dotx'},
    {q:'rubrica contatti telefono google importare vcf ea vgdv', t:'La rubrica del telefono (EA e VgdV)', dove:'Rubrica → «📥 Importa contatti o pacchetto EA»', vista:'rubrica'},
    {q:'bigliettino biglietto da visita foto contatto', t:'Salvare un bigliettino da visita', dove:'Bigliettini → rubrica', vista:'bigliettini'},
    {q:'telegram voce vgdv recap buongiorno vocale bot', t:'VgdV a voce e su Telegram', dove:'Voce di VgdV', vista:'voce'},
    {q:'link prenotare telefonata cliente funnel pagina appuntamento', t:'Far prenotare una telefonata al cliente', dove:'Funnel → Telefonate prenotabili → «Crea link» (o dalla scheda cliente «📞 Link per fissare una telefonata»)', vista:'funnel'},
    {q:'macchina tiziana calendario auto disponibilita', t:'Il calendario della macchina e delle giornate di Tiziana', dove:'Funnel → Calendario macchina', vista:'funnel'},
    {q:'conferma appuntamento cliente chiedi conferma partecipanti', t:'Chiedere la conferma di un appuntamento', dove:'Agenda → apri l’impegno → «Chiedi la conferma»', vista:'agenda'},
    {q:'scheda grafica whatsapp immagine logo foto messaggio', t:'Mandare un messaggio con la scheda grafica', dove:'Messaggi o Comunicazioni → «🖼 Invia con scheda»', vista:'messaggi'},
    {q:'report lunedi relazione riunione pratiche passa non passa fattibilita storico piani inviati import xlsm', t:'Relazione del lunedì e storico dei piani', dove:'Numeri → Report del lunedì · Piano T.C. → Storico per settimana', vista:'reportlunedi'},
    {q:'obiettivi mese previsione consuntivo fabbisogno andamento', t:'Obiettivi del mese e andamento', dove:'Piano T.C.', vista:'pianotc'},
    {q:'uso funzioni contatore statistiche pagine mai usate', t:'Quali funzioni usi davvero', dove:'Uso delle funzioni', vista:'uso'},
    {q:'versione registro log novita cosa e cambiato', t:'Le novità e il registro delle versioni', dove:'Clic sul numero di versione in alto: ogni voce ha «Apri» e «❓ Guida»', azione:() => Versioni.apri()},
    {q:'manuale mansionario capitolo leggere', t:'Leggere il manuale', dove:'Menu a sinistra → Manuale operativo, oppure chiedi a VgdV (la casella del menu cerca gli strumenti)'}
  ],
  VUOTE:new Set('come dove cosa fare faccio posso devo voglio trovo trova vedere della delle degli dello nella nelle negli sulla sulle con per una uno che non piu gli lei suo sua mio mia'.split(' ')),

  norm(s){ return (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9 ]/g, ' '); },
  parole(s){ return this.norm(s).split(/\s+/).filter(w => w.length >= 3 && !this.VUOTE.has(w)); },
  // radice di 5 lettere: «fabbricati» trova «fabbricato», «sollecito» trova «solleciti»
  punti(parole, testo){
    const t = ' ' + this.norm(testo) + ' ';
    return parole.reduce((n, w) => n + (t.includes(' ' + w.slice(0, Math.max(4, Math.min(5, w.length)))) ? 1 : 0), 0);
  },

  cerca(q){
    const el = document.getElementById('dove-ris');
    if(!el) return;
    const p = this.parole(q);
    if(!p.length){ el.innerHTML = ''; return; }
    const soglia = Math.max(1, Math.ceil(p.length / 2));
    const voci = this.VOCI.map(v => ({v, n:this.punti(p, v.q + ' ' + v.t)})).filter(x => x.n >= soglia).sort((a, b) => b.n - a.n).slice(0, 4);
    const guide = Object.entries(Tour.GUIDE).map(([id, g]) => ({id, g, n:this.punti(p, g.titolo + ' ' + g.passi.map(x => x.titolo + ' ' + spoglia(x.testo || '')).join(' '))}))
      .filter(x => x.n >= soglia).sort((a, b) => b.n - a.n).slice(0, 2);
    const capitoli = (typeof INDICE_TESTO !== 'undefined' ? INDICE_TESTO : []).map((c, i) => ({c, i, n:this.punti(p, c.titolo + ' ' + c.testo)}))
      .filter(x => x.n >= soglia).sort((a, b) => b.n - a.n).slice(0, 3);
    this.ultime = voci.map(x => x.v);
    el.innerHTML = (voci.length ? '<div class="dove-gruppo">Nella dashboard</div>' + voci.map((x, k) => `<div class="dove-voce">
        <div><b>${U.esc(x.v.t)}</b><small>${U.esc(x.v.dove)}</small></div>
        <span>${x.v.vista || x.v.azione ? `<button class="b primario piccolo" onclick="Dove.vai(${k})">Vai</button>` : ''}
          ${x.v.guida && Tour.GUIDE[x.v.guida] ? `<button class="b piccolo" onclick="chiudiModale();Tour.avvia('${x.v.guida}')">Guida</button>` : ''}</span></div>`).join('') : '')
      + (guide.length ? '<div class="dove-gruppo">Guide passo passo</div>' + guide.map(x => `<div class="dove-voce"><div><b>${U.esc(x.g.titolo)}</b><small>${x.g.passi.length} passi · ${x.g.durata}</small></div>
        <button class="b piccolo" onclick="chiudiModale();Tour.avvia('${x.id}')">Avvia</button></div>`).join('') : '')
      + (capitoli.length ? '<div class="dove-gruppo">Nel manuale</div>' + capitoli.map(x => `<div class="dove-voce"><div><b>${x.i + 1}. ${U.esc(x.c.titolo)}</b></div>
        <button class="b piccolo" onclick="chiudiModale();vaiA('${x.c.id}')">Apri</button></div>`).join('') : '')
      + `<div class="dove-vgdv">${voci.length || guide.length || capitoli.length ? 'Non è quello che cercavi?' : 'Non trovo niente con queste parole.'}
        <button class="b giallo piccolo" onclick="Dove.chiedi()">Chiedi a VgdV</button></div>`;
  },

  vai(k){
    const v = this.ultime[k];
    if(!v) return;
    chiudiModale();
    if(v.vista) vaiA(v.vista);
    if(v.azione) setTimeout(v.azione, v.vista ? 300 : 0);
  },

  chiedi(){
    const q = (document.getElementById('dove-q') || {}).value || '';
    chiudiModale();
    Assistente.commuta(true);
    setTimeout(() => {
      const t = document.getElementById('assist-dom');
      if(t){ t.value = 'Dove trovo nella dashboard come ' + q.trim() + '?'; t.focus(); }
    }, 150);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .dove-box{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:12px;margin:10px 0 16px}
  .dove-box input{width:100%;box-sizing:border-box;font-size:16px;padding:10px 12px}
  .dove-gruppo{margin:12px 0 4px;font-size:11.5px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;color:var(--tenue)}
  .dove-voce{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:7px 0;border-bottom:1px solid var(--bordo)}
  .dove-voce small{display:block;color:var(--tenue);font-size:12.5px;margin-top:2px}
  .dove-voce span{display:flex;gap:6px;flex-shrink:0}
  .dove-vgdv{margin-top:10px;font-size:13px;color:var(--tenue);display:flex;gap:8px;align-items:center;flex-wrap:wrap}`;
  document.head.appendChild(st);
})();
