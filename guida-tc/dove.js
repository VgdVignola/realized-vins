/* «Dove lo trovo?» — dentro ? Guide: scrivi cosa vuoi fare e la dashboard ti dice dove
   andare. Confronta la domanda con un elenco curato di funzioni, con le guide passo
   passo, con le sezioni del menu e con i capitoli del manuale; se non basta, passa la
   domanda a VgdV. Tutto in locale, nessuna chiamata a un LLM finché non lo chiedi. */

const Dove = {
  // q: parole con cui la si cerca · t: cosa fai · dove: il percorso · vai: come arrivarci
  // v2.49.2 (20/12/2026): elenco riscritto per Realized PA (Comuni ed energia); tolte le voci dell'edilizia
  VOCI:[
    {q:'mappa comuni zona provincia vicini giro punteggio', t:'Vedere i Comuni sulla mappa', dove:'Comuni → Mappa ed elenco', vista:'mappacomuni'},
    {q:'scheda comune fascicolo sindaco giunta uffici ragioneria ufficio tecnico responsabile contatti pec', t:'Aprire la scheda di un Comune (organi, uffici, persone)', dove:'Comuni → Mappa ed elenco → Elenco → clic sul Comune', vista:'rubricacomuni'},
    {q:'vicini giro giornata percorso comuni da visitare', t:'Preparare il giro della giornata tra Comuni vicini', dove:'Comuni → Mappa ed elenco → clic sul Comune → Vicini e Giro', vista:'mappacomuni'},
    {q:'comuni del mese assegnati fasi prossima azione stop', t:'I Comuni assegnati del mese e la prossima azione', dove:'Comuni → Percorso', vista:'comunimese'},
    {q:'telefonare chiamare richiamare elenco telefonate comune', t:'Chi chiamare oggi', dove:'Comuni → Percorso', vista:'comunimese'},
    {q:'pipeline stato comune trattativa avanzamento', t:'A che punto è ogni Comune', dove:'Comuni → Percorso → Tutti i Comuni per fase', vista:'pipeline'},
    {q:'dati mancanti fonti cosa manca monitoraggio freschezza', t:'Cosa manca nei dati dei Comuni', dove:'Impostazioni → Stato', vista:'mancanti'},
    {q:'excel xlsx comuni regione scaricare file settimana', t:'Scaricare l’Excel dei Comuni per regione', dove:'Excel dei Comuni, nel menu a sinistra (oppure /excel/)'},
    {q:'fatture bollette pod caricare estrarre modulo ee confronto offerte report', t:'Caricare le bollette e fare il confronto offerte', dove:'Energia → Fatture e confronto offerte (oppure /fatture/)', vista:'energia'},
    {q:'gare bandi avvisi consip adesione convenzione scadenza contratto radar', t:'Gare, adesioni Consip e scadenze dei contratti', dove:'Radar gare, nel menu a sinistra (oppure /radar/)'},
    {q:'moduli fornitori compilare cambio fornitore', t:'Compilare i moduli dei fornitori per un Comune', dove:'Energia → Moduli fornitori', vista:'modulifornitori'},
    {q:'domanda energia pa luce gas illuminazione pubblica norme risposta fonti', t:'Fare una domanda sull’energia nella PA', dove:'Sapere → Chiedi e normativa', vista:'chiedi'},
    {q:'normativa leggi delibere arera sentenze codice appalti cercare testo', t:'Cercare nelle leggi e nelle delibere', dove:'Sapere → Chiedi e normativa → Leggi e delibere', vista:'normativa'},
    {q:'mansionario procedure come si fa glossario termini', t:'Mansionario e glossario', dove:'Sapere → Mansionario', vista:'mansionario'},
    {q:'materiale realized presentazione pdf schede formazione affiancamento', t:'Materiale Realized, formazione e affiancamento', dove:'Sapere → Materiali e formazione', vista:'materiale'},
    {q:'appuntamento impegno fissare calendario agenda', t:'Fissare un appuntamento con un Comune', dove:'Oggi → Agenda → + Impegno', vista:'agenda'},
    {q:'conferma appuntamento promemoria whatsapp', t:'Chiedere la conferma di un appuntamento', dove:'Agenda → apri l’impegno → «Chiedi la conferma»', vista:'agenda'},
    {q:'diario appunti giornata recap note', t:'Scrivere gli appunti della giornata', dove:'Oggi → Diario', vista:'diariorealized'},
    {q:'nota vocale registrare trascrivere vocale', t:'Note vocali: registrare e trascrivere', dove:'Oggi → Diario → Note vocali', vista:'vocali'},
    {q:'messaggi da inviare bozze approvare whatsapp mail', t:'Messaggi e bozze da approvare', dove:'Messaggi → Da inviare', vista:'messaggi'},
    {q:'collegare whatsapp mail telegram bot qr canali', t:'Collegare WhatsApp, mail e bot Telegram', dove:'Impostazioni → Chiavi e collegamenti → Bot, WhatsApp e mail', vista:'collegamenti'},
    {q:'qr whatsapp biglietto badge presentazione contatti', t:'QR WhatsApp e contatti arrivati dal QR', dove:'Messaggi → Conversazioni e canali → 📲 QR WhatsApp', vista:'comunicazioni'},
    {q:'assistente domanda vgdv chiedere', t:'Chiedere a VgdV', dove:'Tasto ＋ in basso a destra → 💬 VgdV (o ⌘K)', azione:() => Assistente.commuta(true), guida:'vgdv'},
    {q:'llm motori chiavi api gemini nvidia openrouter', t:'Motori LLM e chiavi API', dove:'Indicatore 🧠 in alto a destra oppure ⚙ Impostazioni', vista:'impostazioni'},
    {q:'versione novita registro cambiato', t:'Le novità e il registro delle versioni', dove:'Clic sul numero di versione in alto', azione:() => Versioni.apri()},
    {q:'uso funzioni statistiche usate', t:'Quali funzioni usi davvero', dove:'Impostazioni → Stato → Uso delle funzioni', vista:'uso'},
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
