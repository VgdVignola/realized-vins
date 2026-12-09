/* Agenda VinS Realized — le attività del tecnico commerciale Realized verso i Comuni della Campania,
   nella matrice urgente/importante. Calcolate il 17/11/2026 dal metodo Realized e dallo speech di prova
   (companybrain/08_Materiale). Orari pensati sugli uffici comunali: mattina; pomeriggio solo mar e gio.
   Obiettivi settimanali [DA CONCORDARE con Realized]. Dati in dati/agenda.json. */

const AG_INIZIO = '2026-11-17', AG_FINE = '2027-06-30';
const AG_GG   = ['Dom','Lun','Mar','Mer','Gio','Ven','Sab'];
const AG_MESI = ['gen','feb','mar','apr','mag','giu','lug','ago','set','ott','nov','dic'];
const AG_MESI_LUNGHI = ['Gennaio','Febbraio','Marzo','Aprile','Maggio','Giugno','Luglio','Agosto','Settembre','Ottobre','Novembre','Dicembre'];
const AG_QN = {1:'Fai subito', 2:'Pianifica', 3:'Delega / raggruppa', 4:'Elimina'};
const AG_QD = {1:'Urgente e importante', 2:'Importante, non urgente',
               3:'Urgente, non importante', 4:'Né urgente né importante'};
const AG_AREE = ['Commerciale','Uffici comunali','Back office Realized','Formazione','Affiancamento','Amministrazione'];
const AG_LS = 'vins-realized-agenda-v1';
const EMAIL_VGDV = 'vgdvignola@gmail.com';

const agSett = (t,area,q,giorni,ora,durata,avviso,nota) =>
  ({t,area,q,tipo:'settimanale',giorni,ora,durata,avviso,nota,dal:AG_INIZIO,al:AG_FINE});
const agMese = (t,area,q,giorno,ora,durata,avviso,nota) =>
  ({t,area,q,tipo:'mensile',giorno,ora,durata,avviso,nota,dal:AG_INIZIO,al:AG_FINE});
const agUna  = (t,area,q,data,ora,durata,avviso,nota) =>
  ({t,area,q,tipo:'una',data,ora,durata,avviso,nota});

const AGENDA_CATALOGO = [
  // Settimana tipo
  agSett('Pianificazione: Pipeline Comuni e prossime azioni','Commerciale',1,[1,2,3,4,5],'08:45',30,5,'Pipeline Comuni › prossima azione di ogni scheda'),
  agSett('PEC di presentazione a 10 Comuni (una provincia per volta)','Commerciale',2,[1],'09:15',60,10,'Presentazione Realized in allegato · PEC dell’Ente nella scheda'),
  agSett('PEC di presentazione a 10 Comuni (una provincia per volta)','Commerciale',2,[3],'15:00',60,10,'Presentazione Realized in allegato · PEC dell’Ente nella scheda'),
  agSett('📞 Telefonate a uffici tecnici e ragionerie','Uffici comunali',1,[2,4],'09:30',150,10,'Speech di prova § 3–4 · prima il Responsabile tecnico'),
  agSett('📞 Richiami dopo la PEC (7 giorni)','Uffici comunali',2,[1],'10:30',90,10,'Chi ha ricevuto la PEC la settimana prima'),
  agSett('🤝 Incontri nei Comuni (tecnico + ragioneria)','Uffici comunali',1,[3,5],'10:00',180,30,'Scaletta 20 minuti · presentazione stampata · richiesta documenti'),
  agSett('Invio presentazione e richiesta documenti entro 24 ore','Commerciale',1,[2,4],'15:00',45,10,'Elenco utenze, ultime fatture, storico consumi'),
  agSett('Documenti ricevuti → analisi con il back office Realized','Back office Realized',2,[4],'16:00',60,10,'Pipeline › fase «Documenti ricevuti»'),
  agSett('Report settimanale a Realized','Amministrazione',2,[5],'15:00',30,10,'Numeri: PEC, telefonate, incontri, documenti, analisi [formato DA CONCORDARE]'),
  agSett('🎓 Studio di un modulo di formazione','Formazione',2,[2],'16:00',60,10,'Formazione › percorso Tecnico commerciale Realized'),
  // Mese
  agMese('Piano del mese: province e Comuni da aprire','Commerciale',2,1,'09:00',60,10,'Una provincia per volta: NA → CE → SA → AV → BN'),
  agMese('Clienti attivi: audit semestrali in scadenza e richieste di back office','Back office Realized',2,15,'15:00',60,10,'Pipeline › fase «Cliente attivo»'),
  agMese('🤝 Uscita in affiancamento (quando c’è un junior)','Affiancamento',3,20,'10:00',180,30,'Affiancamento › nuova uscita e valutazione'),
  // Una tantum
  agUna('Incontro con Realized: punti da chiarire prima di partire','Amministrazione',1,'2026-11-19','10:00',60,60,'Compenso e trasparenza, Consip, forma dell’incarico, Comuni già clienti, referenze, modulo documenti'),
  agUna('Prima tornata PEC: Comuni della provincia di Napoli','Commerciale',1,'2026-11-23','09:15',90,10,'92 Comuni · in lotti da 10'),
];

/* Obiettivi settimanali proposti [DA CONCORDARE con Realized] */
const AG_KPI = ['PEC inviate','Telefonate','Incontri','Documenti ricevuti','Analisi presentate'];
const AG_PERIODI = [];

const Agenda = {
  /* v3.50.2 — stampa del mese con i tipi scelti (ricordati sul dispositivo) */
  TIPI_STAMPA: ['telefonata', 'incontro', 'sopralluogo', 'preventivo', 'riunione', 'altro'],
  tipiStampa(){ try { const v = JSON.parse(localStorage.getItem('vins_ag_tipi_stampa') || 'null'); return Array.isArray(v) ? v : this.TIPI_STAMPA; } catch(e){ return this.TIPI_STAMPA; } },
  salvaTipiStampa(){ const v = [...document.querySelectorAll('.ag-st-t:checked')].map(x => x.value); try { localStorage.setItem('vins_ag_tipi_stampa', JSON.stringify(v)); } catch(e){} },
  stampaMese(){
    const v = [...document.querySelectorAll('.ag-st-t:checked')].map(x => x.value);
    if(!v.length) return avviso('Scegli almeno un tipo da stampare', 'err');
    const tutti = v.length === this.TIPI_STAMPA.length;
    window.open('/api/agenda/stampa?m=' + document.getElementById('ag-st-mese').value + (tutti ? '' : '&tipi=' + v.join(',')), '_blank');
  },
  /* v3.64.7 — 🖨 programma della settimana prossima: calendario (tipi scelti) + pianificati di Numeri → A4 */
  tipoVoce(t){
    t = t || '';
    if(/^📞|chiamar|richiam|telefon|recall/i.test(t)) return 'telefonata';
    if(/^🏢|sopralluog/i.test(t)) return 'sopralluogo';
    if(/preventiv/i.test(t)) return 'preventivo';
    if(/^🤝|incontr|appuntament|caff/i.test(t)) return 'incontro';
    if(/riunion|corso|formazion|⭐|piano di battaglia/i.test(t)) return 'riunione';
    return 'altro';
  },
  async stampaSettimana(){
    const tipi = [...document.querySelectorAll('.ag-st-t:checked')].map(x => x.value);
    if(!tipi.length) return avviso('Scegli almeno un tipo da stampare', 'err');
    await this.carica();
    const lun = this.piu(this.lunedi(new Date()), 7), giorni = [...Array(7)].map((_, i) => this.piu(lun, i));
    const dal = this.ymd(giorni[0]), al = this.ymd(giorni[6]);
    const S = await API.get('/settimane').catch(() => null);
    const fatte = this.dati.fatte || {};
    const esc = U.esc, gg = s => s ? s.slice(8, 10) + '/' + s.slice(5, 7) : '—';
    // impegni fissi d'area (AGENTS.md § 6): riunione del lunedì, verifica del mercoledì, piano del giovedì
    const fissi = {1: [['09:00', '⭐ Riunione di gruppo: numeri e piano di battaglia (9:00–11:00)', 'riunione']],
                   3: [['16:30', '⭐ Verifica di metà settimana con l’RC Barbiero (16:30–18:00)', 'riunione']],
                   4: [['17:00', '⭐ Piano di battaglia su gestionale entro le 17:00', 'riunione']]};
    const NOME = {telefonata:'📞', incontro:'🤝', sopralluogo:'🏢', preventivo:'📄', riunione:'⭐', altro:'•'};
    const voci = (this.dati.voci || []).filter(v => (v.tipo || 'una') === 'una' && v.data >= dal && v.data <= al && !fatte[v.id + '|' + v.data]);
    const giorno = d => {
      const k = this.ymd(d);
      let r = voci.filter(v => v.data === k).map(v => [v.ora || '', v.t, this.tipoVoce(v.t), v.nota || '', v.indirizzo || '']);
      (fissi[d.getDay()] || []).forEach(f => { if(!r.some(x => /riunione|verifica|piano di battaglia/i.test(x[1]) && x[0] === f[0])) r.push([f[0], f[1], f[2], '', '']); });
      r = r.filter(x => tipi.includes(x[2])).sort((a, b) => (a[0] || '99').localeCompare(b[0] || '99'));
      return `<section class="g"><h3>${esc(this.breve(d))}${d.getDay() === 1 ? ' <small>· niente telefonate agli amministratori</small>' : ''}</h3>
        ${r.length ? `<table>${r.map(x => `<tr><td class="o">${esc(x[0] || '—')}</td><td class="i">${NOME[x[2]]}</td><td><b>${esc(x[1].replace(/^[📞🤝🏢⭐]\s*/u, ''))}</b>${x[4] ? `<br><small>📍 ${esc(x[4])}</small>` : ''}${x[3] ? `<br><small>${esc(x[3].slice(0, 140))}</small>` : ''}</td><td class="c">☐</td></tr>`).join('')}</table>` : '<p class="v">—</p>'}</section>`;
    };
    let num = '';
    if(S && !S.errore){
      const cw = S.settimane.find(w => w.corrente), pw = S.settimane[S.settimane.indexOf(cw) + 1];
      const prev = k => [cw, pw].flatMap(w => w ? w.previsti[k] || [] : []);
      const lista = (tit, v) => `<h4>${tit} (${v.length})</h4>${v.length ? `<ul>${v.map(x => `<li>${x.data ? gg(x.data) + (x.ora ? ' ' + esc(x.ora) : '') + ' · ' : ''}<b>${esc(x.contatto || '—')}</b>${x.referente ? ' · ' + esc(x.referente) : ''}${x.luogo ? ' · 📍 ' + esc(x.luogo) : ''}${x.stato ? ' <small>(' + esc(x.stato.slice(0, 70)) + ')</small>' : ''}</li>`).join('')}</ul>` : '<p class="v">—</p>'}`;
      const pot = S.daFissare.telefonate || [], gruppi = {};
      pot.forEach(x => { gruppi[x.lista || 'Altro'] = (gruppi[x.lista || 'Altro'] || 0) + 1; });
      num = `<section class="n"><h2>📊 Dai Numeri: pianificati fino al ${gg(pw ? pw.al : al)}</h2>
        <div class="col">${lista('🤝 Incontri e appuntamenti', prev('incontri'))}${lista('🏛 Documenti richiesti', prev('sopralluoghi'))}</div>
        <div class="col">${lista('📄 Preventivi', prev('preventivi'))}
          <h4>📞 Telefonate</h4><p>Pianificate in agenda: <b>${prev('telefonate').length}</b> · Da intercettare: ${Object.entries(gruppi).map(([g, n]) => esc(g) + ' <b>' + n + '</b>').join(' · ')}</p>
          ${lista('🗓 Incontri da fissare', S.daFissare.incontri || [])}</div></section>`;
    }
    const css = `@page{size:A4;margin:12mm}body{font:11px/1.35 -apple-system,Helvetica,Arial,sans-serif;color:#111}h1{font-size:17px;margin:0 0 2px;color:#001F52}
      .sub{color:#555;margin:0 0 8px}.g{border:1px solid #cbd5e1;border-radius:6px;padding:4px 8px;margin:0 0 6px;break-inside:avoid}.g h3{margin:2px 0 4px;font-size:12.5px;color:#001F52}
      table{width:100%;border-collapse:collapse}td{padding:2px 4px;vertical-align:top;border-top:1px solid #eef2f7}td.o{width:42px;font-weight:700}td.i{width:16px}td.c{width:14px;font-size:14px}
      .v{color:#999;margin:2px 0}.n{break-before:page}.n h2{font-size:15px;color:#001F52}.col{display:inline-block;width:49%;vertical-align:top}h4{margin:8px 0 3px;font-size:12px}ul{margin:0;padding-left:16px}small{color:#555}`;
    const html = `<!doctype html><html><head><meta charset="utf-8"><title>Programma ${gg(dal)}–${gg(al)}</title><style>${css}</style></head><body>
      <h1>Programma della settimana · ${esc(this.breve(giorni[0]))} → ${esc(this.breve(giorni[6]))}</h1>
      <p class="sub">Arch. Vincenzo Vignola · TC Realized S.r.l.  · stampato il ${new Date().toLocaleDateString('it-IT')} · tipi: ${tipi.map(t => NOME[t]).join(' ')}</p>
      ${giorni.map(giorno).join('')}${num}<script>setTimeout(() => print(), 400)<\/script></body></html>`;
    const w = window.open('', '_blank');
    if(!w) return avviso('Il browser ha bloccato la finestra di stampa: consenti i pop-up', 'err');
    w.document.write(html); w.document.close();
  },
  dati:null, vista:'calendario', ampiezza:'giorno', calScala:'settimana', giorno:null, inModifica:null,
  serverOk:true, timer:null,

  /* --------------------------------------------------------- date locali */
  ymd(d){ return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') +
                 '-' + String(d.getDate()).padStart(2,'0'); },
  daYmd(s){ const [a,m,g] = s.split('-').map(Number); return new Date(a, m-1, g); },
  piu(d,n){ const x = new Date(d); x.setDate(x.getDate() + n); return x; },
  lunedi(d){ return this.piu(d, -((d.getDay() + 6) % 7)); },
  breve(d){ return AG_GG[d.getDay()] + ' ' + d.getDate() + ' ' + AG_MESI[d.getMonth()]; },
  qDa(imp, urg){ return imp && urg ? 1 : imp ? 2 : urg ? 3 : 4; },

  /* ------------------------------------------------------------- dati */
  async carica(){
    if(this.dati) return;
    let d = null;
    if(STATO.online){
      // {} = server aggiornato ma agenda mai salvata; errore o 404 = server vecchio
      try { d = await API.get('/agenda'); } catch(e){ d = null; }
      if(!d || d.errore){ this.serverOk = false; d = null; }
    } else this.serverOk = false;
    if(!d || !d.voci){
      try { d = JSON.parse(localStorage.getItem(AG_LS)); } catch(e){}
    }
    if(!d || !d.voci)
      d = {voci: AGENDA_CATALOGO.map((v,i) => Object.assign({id:'s' + i}, v)),
           fatte:{}, kpi:{}, avvisati:{}};
    d.fatte = d.fatte || {}; d.kpi = d.kpi || {}; d.avvisati = d.avvisati || {};
    d.disattivate = d.disattivate || {};   // chiave occorrenza -> data: spuntata OFF, non conta più (badge, promemoria, matrice)
    d.chiusure = d.chiusure || {};   // chiave occorrenza -> {esito, nota, il, titolo, q, area, data, ora}
    d.luoghi = d.luoghi || [];       // {id, nome, tipo, indirizzo, lat, lng, placeId, maps} da Google Maps
    this.dati = d;
    this._caricato = new Date(Date.now() - 5000 - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 19);   // v3.38.0: ora locale, vedi /api/agenda
  },

  /* v3.39.0 — foto del foglio agenda compilato a penna → esiti in VinS */
  async leggiFoglio(inp){
    const f = inp.files[0]; if(!f) return;
    avviso('📷 Leggo il foglio…', 'info');
    const dati = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(f); });
    const r = await API.post('/agenda/leggi-foglio', {m:document.getElementById('ag-st-mese').value, mime:f.type || 'image/jpeg', dati}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    avviso('✓ Foglio letto: ' + r.fatte + ' impegni segnati fatti, ' + r.note + ' esiti scritti nelle schede' + (r.numeriErrati.length ? ' · numero errato: ' + r.numeriErrati.join(', ') + ' (valuta il cestino)' : ''), 'ok');
    await this.carica(); this.ridisegna && this.ridisegna();
  },
  async salva(){
    try { localStorage.setItem(AG_LS, JSON.stringify(this.dati)); } catch(e){}
    if(!STATO.online || !this.serverOk) return;
    try {
      const r = await API.post('/agenda', Object.assign({}, this.dati, {_caricato:this._caricato || ''}));
      if(r && r.errore) throw new Error(r.errore);
    } catch(e){
      this.serverOk = false;
      avviso('Agenda salvata solo nel browser: riavvia server.py per salvarla in dati/', 'err');
      return;
    }
    this.programmaSincronizzazione();
  },

  /* --------------------------------------------- Calendar e Tasks (Composio) */
  programmaSincronizzazione(){
    clearTimeout(this._tSync);
    this._tSync = setTimeout(() => this.sincronizzaGoogle(true), 1800);
  },

  async sincronizzaGoogle(silenzioso){
    // le sincronizzazioni durano decine di secondi: due in corso insieme creerebbero
    // eventi/task doppi su Google. Se una è già in corso, questa aspetta e basta.
    if(this._syncInCorso){ this._syncRichiesta = true; return; }
    this._syncInCorso = true;
    try { await this._sincronizzaGoogleOra(silenzioso); }
    finally {
      this._syncInCorso = false;
      if(this._syncRichiesta){ this._syncRichiesta = false; this.programmaSincronizzazione(); }
    }
  },

  async _sincronizzaGoogleOra(silenzioso){
    // v1.110.0: passa dal giro unico «Sync G» (posta + Calendar + Tasks), che aspetta invece di dare «già in corso»
    const st = await SyncG.avviaEAttendi();
    const u = st && st.ultimo;
    if(u && (!silenzioso || !u.ok)){
      const msg = ['calendar', 'tasks'].map(k => SyncG.riga(k, (u.esiti || {})[k])).filter(Boolean).join(' · ');
      if(msg) avviso(msg, u.ok ? 'ok' : 'err');
    }
    // il server scrive googleEventId/googleTaskId dentro dati/agenda.json: li recupero
    try {
      const fresco = await API.get('/agenda');
      if(fresco && fresco.voci) this.dati = Object.assign({}, this.dati, fresco);
    } catch(e){}
    if(this.vista === 'agenda' || document.getElementById('contenuto')) this.ridisegna();
  },

  async _syncUno(rotta, etichetta){
    try {
      const r = await API.post(rotta, {});
      if(r.errore) return {etichetta, errore:true, testo:'errore — ' + r.errore};
      const bit = [];
      if(r.creati) bit.push(r.creati + ' creati');
      if(r.aggiornati) bit.push(r.aggiornati + ' aggiornati');
      if(r.eliminati) bit.push(r.eliminati + ' eliminati');
      return {etichetta, testo: bit.join(', ') || 'già aggiornato', errore: (r.errori || []).length > 0};
    } catch(e){ return {etichetta, errore:true, testo:'server non raggiungibile'}; }
  },

  /* -------------------------------------------------------- recap serale */
  testoRecap(){
    const domani = this.piu(new Date(), 1);
    const tutte = this.del(domani);
    const conOra = tutte.filter(o => o.v.ora).sort((a,b) => a.v.ora.localeCompare(b.v.ora));
    const righe = conOra.map(o => {
      const l = this.luogoDi(o.v);
      return '• ' + o.v.ora + '–' + this.hhmm(this.minuti(o.v.ora) + (o.v.durata || 30)) +
        '  [Q' + this.qDi(o) + '] ' + o.v.t + (l ? '  — ' + l.nome + ' (' + l.indirizzo + ')' : '') +
        (o.v.nota ? '\n  nota: ' + o.v.nota : '');
    });
    const senzaOra = tutte.filter(o => !o.v.ora).map(o => '• ' + o.v.t);
    const arr = this.arretrati().length;
    const pag = this.pagDel(domani).map(p => '• ' + p.t + (p.dett ? ' — ' + p.dett : ''));
    const ric = this.ricDel(domani).map(e => '• ' + Ricorrenze.testo(e));
    return 'Recap di domani — ' + this.breve(domani) + '\n\n' +
      (righe.length ? righe.join('\n') : 'Nessun impegno con orario.') +
      (senzaOra.length ? '\n\nSenza orario:\n' + senzaOra.join('\n') : '') +
      (ric.length ? '\n\nRicorrenze (fai gli auguri):\n' + ric.join('\n') : '') +
      (pag.length ? '\n\nPagamenti:\n' + pag.join('\n') : '') +
      (arr ? '\n\n⚠️ ' + arr + ' attività arretrate da chiudere: apri Agenda → Arretrati.' : '');
  },

  async inviaRecap(silenzioso){
    const domani = this.piu(new Date(), 1);
    await Promise.all([this.caricaPag(), this.caricaRic()]);
    const r = await API.post('/gmail/recap', {oggetto:'Agenda TC — domani ' + this.breve(domani), corpo:this.testoRecap()});
    if(!silenzioso || r.errore)
      avviso(r.errore ? 'Recap non inviato: ' + r.errore : 'Recap inviato a ' + EMAIL_VGDV, r.errore ? 'err' : 'ok');
  },

  /* ------------------------------------------------- conferma via email */
  apriConferma(id){
    const v = this.dati.voci.find(x => x.id === id);
    if(!v) return;
    const l = this.luogoDi(v);
    const testo = 'Gentile Amministratore,\n\ncome da accordi confermo l’appuntamento' +
      (v.tipo === 'una' ? ' del ' + U.data(v.data) : '') + (v.ora ? ' alle ore ' + v.ora : '') +
      (l ? ' presso ' + l.indirizzo : '') + '.\n\nResto a disposizione per qualsiasi chiarimento.\n\nCordiali saluti';
    modale(`<h3>Messaggio di conferma</h3>
      <div class="griglia">
        <div class="campo"><label>Email destinatario</label><input type="email" id="cf-dest" placeholder="nome@studio.it"></div>
        <div class="campo"><label>Oggetto</label><input type="text" id="cf-ogg" value="Conferma appuntamento — ${U.esc(v.t)}"></div>
        <div class="campo"><label>Testo</label><textarea id="cf-corpo" style="min-height:160px">${U.esc(testo)}</textarea></div>
      </div>
      <p class="aiuto">Nessun invio è automatico: scegli tu se creare solo la bozza in Gmail o inviare subito.</p>
      <div class="azioni">
        <button class="b" onclick="Agenda.confermaAzione('bozza')">Crea bozza in Gmail</button>
        <button class="b primario" onclick="Agenda.confermaAzione('invia')">Invia ora</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button>
      </div>`);
  },

  async confermaAzione(tipo){
    const dest = document.getElementById('cf-dest').value.trim();
    if(!dest) return avviso('Scrivi l’email del destinatario', 'err');
    const corpo = {destinatario:dest, oggetto:document.getElementById('cf-ogg').value.trim(),
                   corpo:document.getElementById('cf-corpo').value};
    const r = await API.post(tipo === 'invia' ? '/gmail/invia-cliente' : '/gmail/bozza-cliente', corpo);
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso(tipo === 'invia' ? 'Messaggio inviato a ' + dest : 'Bozza creata in Gmail', 'ok');
  },

  async ridisegna(){
    document.getElementById('contenuto').innerHTML = await this.render();
    if(this.spAperto){ await this.spCarica(); this.spDisegna(); }
  },

  /* ------------------------------------------------------- ricorrenze */
  cade(v, d, tutte){
    if(v.attiva === false && !tutte) return false;      // serie disattivata
    const s = this.ymd(d);
    if(v.tipo === 'una') return v.data === s;
    if((v.dal && s < v.dal) || (v.al && s > v.al)) return false;
    if(v.tipo === 'settimanale') return (v.giorni || []).includes(d.getDay());
    if(v.tipo === 'mensile')
      return v.giorno === 'ultimo' ? this.piu(d,1).getDate() === 1
                                   : d.getDate() === Number(v.giorno);
    return false;
  },
  /* v1.137.0 — le fasce (natura «fascia»: blocchi incontri, sopralluoghi, preventivi, telefonate, mail) non sono attività:
     restano fuori da Matrice, Giornata, arretrati e Google; il calendario le chiede con fasce=true e le disegna come sfondo */
  del(d, tutte, fasce){
    return this.dati.voci.filter(v => this.cade(v, d, tutte) && (fasce || v.natura !== 'fascia'))
      .map(v => ({v, d, chiave: v.id + '|' + this.ymd(d)}))
      .filter(o => tutte || !this.dati.disattivate[o.chiave])
      .sort((a,b) => (a.v.ora || '99').localeCompare(b.v.ora || '99'));
  },
  /* impegni singoli non chiusi entro la data: salgono in Q1 */
  slittati(){
    const oggi = this.ymd(new Date());
    return this.dati.voci
      .filter(v => v.tipo === 'una' && v.data < oggi && !this.chiusa(v.id + '|' + v.data))
      .map(v => ({v, d: this.daYmd(v.data), chiave: v.id + '|' + v.data, slittato:true}));
  },
  giorni(){
    const g = this.giorno || new Date();
    if((this.vista === 'matrice' && this.ampiezza === 'giorno') || this.vista === 'giornata' ||
       (this.vista === 'calendario' && this.calScala === 'giorno')) return [new Date(g)];
    const l = this.lunedi(g);
    return [0,1,2,3,4,5,6].map(i => this.piu(l, i));
  },

  /* ------------------------------------------------------------ render */
  async render(){
    await this.carica();
    await Promise.all([this.caricaPag(), this.caricaRic()]);
    if(['matrice', 'giornata'].includes(this.vista)) await this.caricaAvanzamento();
    if(this.vista === 'settimanaTipo') await SettimanaTipo.carica();
    const giorniVista = this.giorni(), dataVista = giorniVista[Math.min(3, giorniVista.length - 1)] || new Date();
    const giornata = ['giornata', 'calendario'].includes(this.vista) ? await this.caricaGiornata(this.ymd(dataVista)) : null;
    const nArr = this.arretrati().length;
    const nPag = this.pagDel(new Date()).length;
    const nRic = this.ricDel(new Date()).filter(e => !e.fatto).length;
    const schede = [['matrice','Matrice'],['giornata','📋 Giornata'],['calendario','Calendario'],['settimana','Settimana'],['settimanaTipo','🗓 Settimana tipo'],
                    ['pagamenti','€ Pagamenti' + (nPag ? ' (' + nPag + ')' : '')],
                    ['inviare','✉️ Da inviare' + (typeof Bozze !== 'undefined' && Bozze.n ? ' (' + Bozze.n + ')' : '')],
                    ['ricorrenze','🎂 Ricorrenze' + (nRic ? ' (' + nRic + ')' : '')],
                    ['arretrati','Arretrati' + (nArr ? ' (' + nArr + ')' : '')],
                    ['archivio','Archivio'], ['mappa','Mappa'],
                    ['catalogo','Attività'],['obiettivi','Obiettivi'],['guida','Guida']];
    const corpo = {matrice:() => this.frecce(this.vMatrice()), settimana:() => this.frecce(this.vSettimana()),
                   arretrati:() => this.vArretrati(), archivio:() => this.vArchivio(),
                   mappa:() => this.vMappa(), calendario:() => this.frecce(this.vCalendario()) + this.pannelloGiornata(dataVista, giornata),
                   giornata:() => this.frecce(this.barraData() + this.slotGiornoHtml(this.giorni()[0]) + this.comunicazioniHtml(this.giorni()[0]) + `<div class="ag-giorno-griglia">${this.vCalendario(true)}</div>` + this.avanzamentoHtml() + this.pannelloGiornata(this.giorni()[0], giornata)),
                   catalogo:() => this.vCatalogo(), obiettivi:() => this.vObiettivi(),
                   guida:() => this.vGuida(), pagamenti:() => this.vPagamenti(),
                   ricorrenze:() => Ricorrenze.corpo(), inviare:() => Bozze.corpo(),
                   settimanaTipo:() => SettimanaTipo.corpo()}[this.vista]();
    const avvisoArr = nArr && this.vista !== 'arretrati'
      ? `<div class="box giallo"><div class="tit">${nArr} attività arretrate</div>
          <p>Scadute e non chiuse. Vanno completate, riprogrammate o archiviate con una nota.
          <button class="b piccolo" style="margin-left:8px" onclick="Agenda.vai('arretrati')">Gestisci gli arretrati</button></p></div>`
      : '';
    return `
      <h1>Agenda</h1>
      <div class="azioni" style="margin:4px 0 8px">
        <input type="month" id="ag-st-mese" value="${new Date().toISOString().slice(0, 7)}" style="max-width:170px">
        <button class="b giallo" onclick="Agenda.stampaMese()" title="A4 verticale fronte/retro: il mese con gli impegni presi e, sul retro, i dettagli di incontri e telefonate">🖨 Stampa il mese</button>
        <button class="b giallo" onclick="Agenda.stampaSettimana()" title="A4: la settimana prossima giorno per giorno (tipi scelti sotto) + i pianificati dai Numeri: incontri, documenti, preventivi, telefonate">🖨 Programma settimana prossima</button>
        <label class="b" style="cursor:pointer" title="Foto del retro compilato a penna: VinS segna gli impegni fatti e scrive gli esiti nelle schede dei clienti">📷 Leggi il foglio compilato
          <input type="file" accept="image/*,application/pdf" capture="environment" style="display:none" onchange="Agenda.leggiFoglio(this)"></label></div>
      <div class="azioni ag-st-tipi" style="margin:0 0 8px;gap:10px"><small class="cl-origine">Da stampare:</small>
        ${[['telefonata','📞 Telefonate'],['incontro','🤝 Incontri'],['sopralluogo','🏛 Analisi e documenti'],['preventivo','📄 Analisi presentate'],['riunione','⭐ Riunioni e corsi'],['altro','• Altro']].map(([k, n]) =>
          `<label class="interruttore"><input type="checkbox" class="ag-st-t" value="${k}" ${Agenda.tipiStampa().includes(k) ? 'checked' : ''} onchange="Agenda.salvaTipiStampa()"> ${n}</label>`).join('')}</div>
      <p class="occhiello">Le attività del tecnico commerciale Realized nella matrice
        urgente / importante: cosa fare subito, cosa pianificare, cosa raggruppare, cosa togliere.</p>
      ${this.serverOk ? '' : `<div class="box giallo"><div class="tit">Salvataggio nel browser</div>
        <p>Il backend non conosce ancora <code>/api/agenda</code>: riavvia <code>server.py</code>
        e l’agenda verrà salvata in <code>dati/agenda.json</code>.</p></div>`}
      <div class="azioni ag-schede">
        ${schede.map(([k,n]) => `<button class="b ${this.vista===k?'primario':''}"
          onclick="Agenda.vai('${k}')">${n}</button>`).join('')}
        <span style="flex:1"></span>
        <button class="b giallo" onclick="Agenda.editor()">+ Impegno</button>
        <button class="b giallo" onclick="Conflitti.trovaData()" title="Al telefono con il cliente: le date libere da proporre">📅 Trova data</button>
        <button class="b" onclick="Agenda.notifiche()" title="Avvisi sul Mac finché la dashboard è aperta">🔔 Promemoria</button>
        <button class="b" onclick="Agenda.esportaIcs()" title="Importa il file in Google Calendar per avere gli avvisi anche sul telefono">Esporta per Google Calendar</button>
        <button class="b" onclick="Agenda.sincronizzaGoogle(false)" title="Crea/aggiorna gli eventi su Google Calendar e i task su Google Tasks (account vgdvignola)">↻ Sincronizza con Google</button>
        <button class="b" onclick="Agenda.mailRA()" title="Bozza della mail al Responsabile d'Area: risultati, obiettivi, correttivi">✉️ Mail al RA</button>
        <button class="b" onclick="Agenda.inviaRecap(false)" title="Manda subito via mail il recap di domani a te stesso">✉️ Recap di domani</button>
      </div>
      ${typeof Conflitti !== 'undefined' ? Conflitti.banner() : ''}
      ${typeof CTA !== 'undefined' ? CTA.banner() : ''}
      ${avvisoArr}
      ${(() => { const ora = new Date(); let fatto = ''; try { fatto = localStorage.getItem('ag-fine-giornata') || ''; } catch(e){}
        return ora.getHours() >= 18 && fatto !== this.ymd(ora) && ora.getDay() % 6
          ? `<div class="box blu"><div class="tit">🌙 Sono le ${ora.getHours()}: recap della giornata</div>
              <p>Controlla cosa è stato fatto: il resto slitta a domani. <button class="b piccolo giallo" onclick="Agenda.fineGiornata()">Apri il recap</button></p></div>` : ''; })()}
      ${corpo}`;
  },

  barraData(){
    const ds = this.giorni();
    const mese = this.vista === 'calendario' && this.calScala === 'mese', g = this.giorno || new Date();
    const etichetta = mese ? AG_MESI_LUNGHI[g.getMonth()] + ' ' + g.getFullYear()
                    : ds.length === 1 ? this.breve(ds[0])
                                      : this.breve(ds[0]) + ' – ' + this.breve(ds[6]);
    return `<div class="ag-barra">
      <button class="b piccolo" onclick="Agenda.sposta(-1)">◀</button>
      <strong>${etichetta}</strong>
      <button class="b piccolo" onclick="Agenda.sposta(1)">▶</button>
      <button class="b piccolo fantasma" onclick="Agenda.sposta(0)">Oggi</button>
      <button class="b piccolo" onclick="Agenda.fineGiornata()" title="Le attività non fatte slittano al giorno dopo">🌙 Fine giornata</button>
      <button class="b piccolo giallo" onclick="Agenda.spApri()"
        title="I sottoprodotti prodotti nel giorno mostrato: telefonate, incontri, documenti, analisi…">
        ${this.spAperto ? '▼' : '▶'} Sottoprodotti svolti</button>
      ${this.vista === 'calendario' ? `<span class="ag-scala">${[['giorno','Giorno'],['settimana','Settimana'],['mese','Mese']].map(([k,n]) =>
        `<button class="b piccolo ${this.calScala === k ? 'primario' : ''}" onclick="Agenda.calScala='${k}';Agenda.ridisegna()">${n}</button>`).join('')}</span>` : ''}
      ${this.vista === 'matrice' ? `<select onchange="Agenda.ampiezza=this.value;Agenda.ridisegna()">
        <option value="giorno" ${this.ampiezza==='giorno'?'selected':''}>giorno</option>
        <option value="settimana" ${this.ampiezza==='settimana'?'selected':''}>settimana</option>
      </select>
      ${this.ampiezza === 'settimana' ? '' : `<select onchange="Agenda.impostaLayout(this.value)" title="Come mostrare i quadranti">
        <option value="griglia" ${this.layout()==='griglia'?'selected':''}>griglia 2×2</option>
        <option value="elenco" ${this.layout()==='elenco'?'selected':''}>elenco Q1 → Q4</option>
      </select>`}` : ''}</div>
      <div id="ag-sp">${this.spAperto ? this.spPannello() : ''}</div>`;
  },

  /* ------------------------- sottoprodotti svolti nel giorno mostrato -------
     L'agenda dice cosa c'era da fare; questo dice cosa ne e' uscito. Stessa
     raccolta della scheda «Da caricare su gestionale» (note clienti, possibili
     clienti, attivita' chiuse), ristretta ai giorni in vista e divisa per
     colore, cosi' la giornata si legge in un colpo d'occhio. */
  SP_COLORI:{
    telefonateNuovi:  {bg:'#2f6fd0', fg:'#fff', nome:'Telefonate su nuovi'},
    telefonateClienti:{bg:'#63a4e8', fg:'#08234a', nome:'Telefonate su clienti'},
    appuntamentiNuovi:{bg:'#d8850f', fg:'#fff', nome:'Appuntamenti presi'},
    incontriNuovi:    {bg:'#8e44ad', fg:'#fff', nome:'Incontri su nuovi'},
    incontriClienti:  {bg:'#bb8ed0', fg:'#2c1038', nome:'Incontri su clienti'},
    richieste:        {bg:'#159c62', fg:'#fff', nome:'Richieste ottenute'},
    ispezioni:        {bg:'#0e8a8a', fg:'#fff', nome:'Documenti e analisi'},
    preventivi:       {bg:'#c0392b', fg:'#fff', nome:'Preventivi consegnati'},
    chiusure:         {bg:'#F2E33C', fg:'#16233d', nome:'Chiusure'}
  },
  spAperto:false, spDati:null, spChiave:'',

  spPeriodo(){
    const g = this.giorni();
    return [this.ymd(g[0]), this.ymd(g[g.length - 1])];
  },

  async spApri(){
    this.spAperto = !this.spAperto;
    if(!this.spAperto){ this.spDisegna(); return; }
    await this.spCarica();
    this.spDisegna();
  },

  async spCarica(){
    const [dal, al] = this.spPeriodo();
    if(this.spChiave === dal + '|' + al && this.spDati) return;
    try {
      this.spDati = await API.get('/albert/sottoprodotti?dal=' + dal + '&al=' + al);
      this.spChiave = dal + '|' + al;
    } catch(e){ this.spDati = {errore:'Server non raggiungibile'}; }
  },

  spDisegna(){
    const el = document.getElementById('ag-sp');
    if(el) el.innerHTML = this.spAperto ? this.spPannello() : '';
    const b = document.querySelector('.ag-barra .b.giallo');
    if(b) b.innerHTML = (this.spAperto ? '▼' : '▶') + ' Sottoprodotti svolti';
  },

  spPannello(){
    const d = this.spDati;
    if(!d) return '<div class="ag-sp-pan">Carico…</div>';
    if(d.errore) return '<div class="ag-sp-pan">' + U.esc(d.errore) + '</div>';
    const [dal, al] = this.spPeriodo();
    const eventi = d.eventi || [];
    const conte = {};
    eventi.forEach(e => (e.sottoprodotti || []).forEach(k => {
      conte[k] = (conte[k] || 0) + ((e.conteggi || {})[k] || 1);
    }));
    const chiavi = Object.keys(this.SP_COLORI).filter(k => conte[k]);
    const totale = chiavi.reduce((n, k) => n + conte[k], 0);
    return `<div class="ag-sp-pan">
      <div class="ag-sp-testa">
        <strong>Sottoprodotti svolti</strong>
        <span class="cl-origine">${dal === al ? U.data(dal) : U.data(dal) + ' – ' + U.data(al)}
          · ${totale || 'nessuno'}${totale ? ' in totale' : ''}</span>
        <span style="flex:1"></span>
        <button class="b piccolo fantasma" onclick="vaiA('albert')">Vai a «Da caricare su gestionale» →</button>
      </div>
      ${totale ? `<div class="ag-sp-pills">${chiavi.map(k => {
        const c = this.SP_COLORI[k];
        return `<span class="ag-sp-pill" style="background:${c.bg};color:${c.fg}">${U.esc(c.nome)} <b>${conte[k]}</b></span>`;
      }).join('')}</div>
      <ul class="ag-sp-righe">${eventi.filter(e => (e.sottoprodotti || []).length).map(e => {
        const k = e.sottoprodotti[0], c = this.SP_COLORI[k] || {bg:'var(--bordo)', fg:'var(--testo)'};
        return `<li><i class="ag-sp-punto" style="background:${c.bg}"></i>
          <span class="ag-sp-quando">${U.data(e.data)}${e.ora ? ' ' + U.esc(e.ora) : ''}</span>
          <b>${U.esc(e.soggetto)}</b>
          <span class="ag-sp-tag" style="background:${c.bg};color:${c.fg}">${U.esc((this.SP_COLORI[k] || {}).nome || k)}</span>
          ${e.caricato ? '<small>✓ su gestionale</small>' : '<small class="ag-sp-da">da caricare</small>'}</li>`;
      }).join('')}</ul>`
      : '<p class="rc-vuoto">Nessun sottoprodotto registrato in questo periodo.</p>'}</div>`;
  },

  layout(){
    try { return localStorage.getItem(AG_LS + '-layout') || 'griglia'; } catch(e){ return 'griglia'; }
  },
  impostaLayout(v){
    try { localStorage.setItem(AG_LS + '-layout', v); } catch(e){}
    this.ridisegna();
  },

  voce(o, conData){
    const q = this.qDi(o), ch = this.dati.chiusure[o.chiave];
    const fatta = !!this.dati.fatte[o.chiave] || !!ch;
    return `<div class="ag-voce q${q} ${fatta ? 'fatta' : ''}" draggable="true"
        ondragstart="event.dataTransfer.setData('text','${o.v.id}')">
      <input type="checkbox" ${fatta ? 'checked' : ''} ${ch ? 'disabled' : ''}
        onchange="Agenda.segna('${o.chiave}',this.checked)">
      <div class="corpo" onclick="Agenda.editor('${o.v.id}')">${U.esc(o.v.t)}
        <small>${conData ? this.breve(o.d) + ' · ' : ''}${o.v.ora || ''}${o.v.durata ? ' · ' + o.v.durata + '′' : ''}
          <span class="tag neutro">${U.esc(o.v.area)}</span>
          ${this.linkLuogo(o.v)}
          ${o.slittato ? '<span class="tag inattivo">slittato</span>' : ''}
          ${ch ? this.tagEsito(ch.esito) : this.tagScadenza(o.v)}
          ${o.v.tipo !== 'una' ? '<span title="ricorrente">↻</span>' : ''}</small>
      </div>
      ${ch ? '' : `<button class="b fantasma piccolo" title="Chiudi con esito e nota"
        onclick="event.stopPropagation();Agenda.chiudi('${o.chiave}')">Chiudi</button>`}</div>`;
  },

  vMatrice(){
    if(this.ampiezza === 'settimana') return this.vColonne();
    let occ = this.giorni().flatMap(d => this.del(d));
    const oggi = this.ymd(new Date());
    if(this.giorni().some(d => this.ymd(d) === oggi)) occ = this.slittati().concat(occ);
    const per = {1:[],2:[],3:[],4:[]}, perPag = {1:[],2:[],3:[],4:[]};
    occ.forEach(o => per[this.qDi(o)].push(o));
    this.giorni().flatMap(d => this.pagDel(d)).forEach(p => perPag[p.q].push(p));
    const ricTutte = this.giorni().flatMap(d => this.ricDel(d));   // auguri: urgenti (oggi) e importanti
    return this.barraData() + this.avanzamentoHtml() + `<div class="ag-matrice ${this.layout() === 'elenco' ? 'elenco' : ''}" onwheel="Agenda.gestisciSwipe(event)">${[1,2,3,4].map(q => `
      <section class="ag-q q${q}" ondragover="event.preventDefault()"
          ondrop="Agenda.lascia(event,${q})">
        <h3>Q${q} — ${AG_QN[q]}</h3><div class="sotto">${AG_QD[q]} · ${per[q].length + perPag[q].length + (q === 1 ? ricTutte.length : 0)}</div>
        ${(per[q].map(o => this.voce(o, this.ampiezza !== 'giorno')).join('') +
           perPag[q].map(p => this.vocePag(p, this.ampiezza !== 'giorno')).join('') +
           (q === 1 ? ricTutte.map(e => Ricorrenze.riga(e, this.ampiezza !== 'giorno')).join('') : '')) ||
          '<div class="sotto" style="padding:10px 0">Niente qui.</div>'}
      </section>`).join('')}${this.quadranteSeguiti()}</div>
      <p style="color:var(--tenue);font-size:13px">Trascina un’attività in un altro quadrante per
        cambiarle priorità. Gli impegni singoli non chiusi entro la data salgono in Q1 come «slittati».
        Guida al metodo: <code>Hermes/Realized S.r.l./Tools/agenda/GUIDA-METODO-EISENHOWER.md</code></p>`;
  },

  /* v1.137.0 — quadrante «🎯 Seguiti»: cose a cui dare un seguito preciso, con scadenza ma senza orario.
     Fonti: azioni aperte sulle schede clienti (note, prossimo passo dopo l'incontro), incontri senza prossimo passo.
     «Programma» propone la fascia giusta e apre l'impegno; «Fatto» chiude l'azione sulla scheda. */
  seguiti(){
    const oggi = this.ymd(new Date()), out = [];
    (STATO.clienti || []).forEach(c => (typeof Clienti !== 'undefined' ? Clienti.azioniNote(c) : []).forEach(a => {
      if(a.fatto || !a.testo) return;
      const gia = this.dati.voci.some(v => v.origine && v.origine.azioneId === a.id);
      if(!gia) out.push({tipo:'azione', c, a, scad:a.data || '', testo:a.testo});
    }));
    if(typeof CTA !== 'undefined' && CTA.d) CTA.d.incontri.filter(i => i.stato === 'manca').forEach(i =>
      out.push({tipo:'cta', i, scad:oggi, testo:'Prossimo passo dopo l’incontro del ' + U.data(i.data), cliente:i.cliente}));
    return out.sort((x, y) => (x.scad || '9').localeCompare(y.scad || '9'));
  },
  quadranteSeguiti(){
    if(typeof CTA !== 'undefined' && !CTA.d && !this._ctaInCarico){
      this._ctaInCarico = true;
      CTA.carica().then(() => { const el = document.getElementById('ag-seguiti'); if(el) el.outerHTML = this.quadranteSeguiti(); });
    }
    const oggi = this.ymd(new Date()), x = this.seguiti();
    return `<section class="ag-q ag-seguiti" id="ag-seguiti"><h3>🎯 Seguiti</h3>
      <div class="sotto">Da dare un seguito preciso · ${x.length}</div>
      ${x.map((s, k) => `<div class="ag-voce ${s.scad && s.scad < oggi ? 'q1' : 'q2'}"><div class="corpo">
          ${U.esc(s.testo)} — <b>${U.esc(s.c ? s.c.nome : s.cliente || '')}</b>
          <small>${s.scad ? (s.scad < oggi ? '⚠️ scaduto il ' : 'entro il ') + U.data(s.scad) : 'senza scadenza'}</small></div>
          ${s.tipo === 'cta' ? `<button class="b piccolo giallo" onclick="CTA.apri('${U.esc(s.i.chiave)}')">Prossimo passo →</button>`
            : `<button class="b piccolo giallo" onclick="Agenda.programmaSeguito(${k})">Programma</button>
               <button class="b piccolo" onclick="Agenda.notaSeguito(${k})" title="Scrivi com'è andata: VinS chiude l'azione e prepara la prossima">📝 Nota</button>
               <button class="b fantasma piccolo" onclick="Agenda.seguitoFatto(${k})">Fatto</button>`}</div>`).join('')
        || '<div class="sotto" style="padding:10px 0">Nessun seguito aperto.</div>'}
    </section>`;
  },
  FASCIA_PER:[[/sopralluog/i, 'sopralluoghi'], [/preventiv|offert/i, 'preventivi'], [/incontr|appuntam|riunion/i, 'incontri'],
              [/chiam|telefon|richiam|nominativ/i, 'telefonate'], [/mail|messagg|whatsapp|invia/i, 'mail']],
  /* primo posto libero nella fascia del tipo giusto, da oggi in avanti */
  propostaFascia(testo){
    const tipo = (this.FASCIA_PER.find(([re]) => re.test(testo)) || [null, 'incontri'])[1];
    const adesso = new Date(), mOra = adesso.getHours() * 60 + adesso.getMinutes();
    for(let i = 0; i < 15; i++){
      const d = this.piu(adesso, i);
      const ev = this.del(d, false, true).filter(o => o.v.ora).map(o => { const s = this.minuti(o.v.ora);
        return {o, s, e: s + Math.max(15, o.v.durata || 30), k: this.tipoCal(o.v)}; });
      for(const f of ev.filter(x => x.k === 'slot' && x.o.v.fascia === tipo)){
        if(i === 0 && f.e <= mOra + 30) continue;
        const occupati = ev.filter(e => e.k !== 'slot' && e.s < f.e && e.e > f.s);
        if(occupati.length >= (f.o.v.capienza || 99)) continue;
        let t = Math.max(f.s, i === 0 ? Math.ceil(mOra / 15) * 15 : f.s);
        occupati.sort((a, b) => a.s - b.s).forEach(e => { if(e.s <= t && e.e > t) t = e.e; });
        if(t + 30 <= f.e) return {data:this.ymd(d), ora:this.hhmm(t), fascia:tipo};
      }
    }
    return {data:this.ymd(this.piu(adesso, 1)), ora:'', fascia:tipo};
  },
  programmaSeguito(k){
    const s = this.seguiti()[k]; if(!s) return;
    const p = this.propostaFascia(s.testo);
    this.editor(undefined, '', p.data, p.ora);
    setTimeout(() => {
      const t = document.getElementById('ag-t'); if(t) t.value = s.testo + ' — ' + s.c.nome;
      const cl = document.getElementById('ag-cliente'); if(cl) cl.value = s.c.id;
      avviso('Proposta nella fascia «' + p.fascia + '»' + (p.ora ? ': ' + U.data(p.data) + ' alle ' + p.ora : '') + '. Controlla e salva', 'ok');
    }, 50);
  },
  /* v1.138.0 — nota libera sul seguito: l'LLM la interpreta (esito, riassunto, prossima azione con data/ora), tu confermi */
  notaSeguito(k){
    const s = this.seguiti()[k]; if(!s) return;
    this._ns = s;
    modale(`<h3>📝 Com'è andata? · ${U.esc(s.c.nome)}</h3>
      <p class="cl-origine">${U.esc(s.testo)}${s.scad ? ' · scadenza ' + U.data(s.scad) : ''}</p>
      <textarea id="ns-nota" style="width:100%;min-height:90px" placeholder="es. Ha risposto la segretaria: l'amministratore è in ferie, richiamare giovedì dopo le 11"></textarea>
      <div class="azioni"><button class="b primario" onclick="Agenda.interpretaNota()">Interpreta →</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>
      <div id="ns-prop"></div>`);
    setTimeout(() => document.getElementById('ns-nota').focus(), 50);
  },
  async interpretaNota(){
    const s = this._ns, nota = document.getElementById('ns-nota').value.trim();
    if(!nota) return avviso('Scrivi la nota', 'err');
    const el = document.getElementById('ns-prop'); el.innerHTML = '<p class="cl-origine">Interpreto…</p>';
    const r = await API.post('/seguiti/interpreta', {nota, cliente:s.c.nome, azione:s.testo, scadenza:s.scad});
    if(r.errore){ el.innerHTML = ''; return avviso(r.errore, 'err'); }
    this._nsR = r; const p = r.prossima || {};
    el.innerHTML = `<div class="box blu"><b>Esito:</b> ${U.esc(r.esito || '')} — ${U.esc(r.riassunto || '')}
        ${r.avviso ? '<br><small>⚠️ ' + U.esc(r.avviso) + '</small>' : ''}${r.ai ? '<br><small>interpretazione di ' + U.esc(r.ai) + '</small>' : ''}</div>
      <label class="interruttore"><input type="checkbox" id="ns-chiudi" ${r.chiudi !== false ? 'checked' : ''}><span>Chiudi l’azione attuale</span></label>
      <div class="griglia g2" style="margin-top:8px">
        <div class="campo"><label>Prossima azione (vuoto = nessuna)</label><input id="ns-pt" value="${U.esc(p.testo || '')}"></div>
        <div class="campo"><label>Quando</label><div style="display:flex;gap:6px"><input type="date" id="ns-pd" value="${U.esc(p.data || '')}">
          <input type="time" id="ns-po" value="${U.esc(p.ora || '')}"></div></div></div>
      <label class="interruttore"><input type="checkbox" id="ns-agenda" ${p.ora ? 'checked' : ''}><span>Mettila anche in agenda (se c’è l’ora; senza ora resta nei Seguiti)</span></label>
      ${r.contatti && (r.contatti.telefono || r.contatti.email) ? `<p class="cl-origine">📇 Recapiti citati: ${U.esc([r.contatti.telefono, r.contatti.email].filter(Boolean).join(' · '))}
        <button class="b piccolo" onclick="Clienti.recapiti('${s.c.id}')">Aggiungili alla scheda</button></p>` : ''}
      <div class="azioni"><button class="b primario" onclick="Agenda.confermaNota()">✔ Conferma</button></div>`;
  },
  async confermaNota(){
    const s = this._ns, r = this._nsR, v = id => (document.getElementById(id) || {}).value || '';
    const chiudi = document.getElementById('ns-chiudi').checked, pt = v('ns-pt').trim(), pd = v('ns-pd'), po = v('ns-po');
    const nota = document.getElementById('ns-nota').value.trim();
    const n = (s.c.seguiti || []).find(x => x.id === s.a.notaId);
    const a = n && (n.azioni || []).find(x => x.id === s.a.id);
    if(chiudi){ if(a){ a.fatto = true; a.fattoIl = U.oggi(); a.esito = r.esito || ''; a.nota = nota; } else if(n){ n.fatto = true; n.fattoIl = U.oggi(); } }
    const nuova = pt ? {id:U.id(), testo:pt, data:pd || '', ora:po || '', fatto:false} : null;
    s.c.seguiti = s.c.seguiti || [];
    s.c.seguiti.push({id:U.id(), creato:new Date().toISOString(), data:U.oggi(), ora:new Date().toTimeString().slice(0, 5), durata:0,
      tipo:'nota', esito:r.esito || '', argomenti:[], sottoprodotti:[], modificato:new Date().toISOString(),
      testo:'📝 ' + (r.riassunto || nota) + '\nSeguito: ' + s.testo + '\nNota: ' + nota, azioni: nuova ? [nuova] : []});
    await API.post('/clienti', {clienti:STATO.clienti});
    if(nuova && document.getElementById('ns-agenda').checked && pd && po){
      this.dati.voci.push({id:'seg-' + U.id(), t:pt + ' — ' + s.c.nome, area:'Commerciale', q:2, tipo:'una', data:pd, ora:po,
        durata:30, avviso:30, clienteId:s.c.id, nota:nota, origine:{azioneId:nuova.id, clienteId:s.c.id}});
      await this.salva();
    }
    chiudiModale();
    avviso((chiudi ? 'Azione chiusa' : 'Nota salvata') + (nuova ? ' · prossima: ' + pt + (pd ? ' il ' + U.data(pd) : '') : ''), 'ok');
    this.ridisegna();
  },

  async seguitoFatto(k){
    const s = this.seguiti()[k]; if(!s) return;
    const n = (s.c.seguiti || []).find(x => x.id === s.a.notaId);
    const a = n && (n.azioni || []).find(x => x.id === s.a.id);
    if(a){ a.fatto = true; a.fattoIl = U.oggi(); } else if(n){ n.fatto = true; n.fattoIl = U.oggi(); }
    await API.post('/clienti', {clienti:STATO.clienti});
    avviso('Seguito chiuso', 'ok'); this.ridisegna();
  },

  /* v1.137.0 — recap di fine giornata: le attività di oggi non fatte slittano al prossimo giorno lavorativo */
  fineGiornata(){
    const d = this.vista === 'giornata' && this.giorno ? this.giorno : new Date(), g = this.ymd(d);
    const aperte = this.del(d).filter(o => !this.chiusa(o.chiave));
    const azioni = (STATO.clienti || []).flatMap(c => (typeof Clienti !== 'undefined' ? Clienti.azioniNote(c) : [])
      .filter(a => a.data === g && !a.fatto).map(a => ({c, a})));
    let dom = this.piu(d, 1); while(dom.getDay() === 0 || dom.getDay() === 6) dom = this.piu(dom, 1);
    this._fg = {g, dom:this.ymd(dom), aperte, azioni};
    const scelta = (k, def) => `<select data-fg="${k}">
        <option value="slitta" ${def === 'slitta' ? 'selected' : ''}>↪ slitta a ${this.breve(dom)}</option>
        <option value="fatto">✔ fatta</option><option value="salta" ${def === 'salta' ? 'selected' : ''}>✕ non serve</option></select>`;
    modale(`<h3>🌙 Recap di fine giornata · ${this.breve(d)}</h3>
      <p class="cl-origine">Le attività non fatte slittano al prossimo giorno lavorativo. Le routine si ripetono comunque: di norma si saltano.</p>
      ${aperte.length || azioni.length ? `<table class="tabdati"><tbody>
        ${aperte.map((o, i) => `<tr><td>${o.v.ora || ''}</td><td>${U.esc(o.v.t)}${o.v.tipo !== 'una' ? ' <small>↻ routine</small>' : ''}</td>
          <td>${scelta('v' + i, o.v.tipo === 'una' ? 'slitta' : 'salta')}</td></tr>`).join('')}
        ${azioni.map(({c, a}, i) => `<tr><td>🎯</td><td>${U.esc(a.testo)} — ${U.esc(c.nome)}</td><td>${scelta('a' + i, 'slitta')}</td></tr>`).join('')}
        </tbody></table>` : '<p>Tutto fatto: niente da spostare. 👏</p>'}
      <div class="azioni"><button class="b primario" onclick="Agenda.applicaFineGiornata()">Conferma</button>
        <button class="b" onclick="chiudiModale();NoteVocali.nuova({})">🎙 Nota vocale di recap</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },
  async applicaFineGiornata(){
    const f = this._fg, val = k => (document.querySelector('[data-fg="' + k + '"]') || {}).value;
    let sl = 0, fa = 0, cambiCl = false;
    f.aperte.forEach((o, i) => {
      const s = val('v' + i);
      if(s === 'fatto'){ this.dati.fatte[o.chiave] = U.oggi(); fa++; return; }
      if(s === 'slitta'){
        sl++;
        if(o.v.tipo === 'una'){ o.v.data = f.dom; o.v.nota = (o.v.nota ? o.v.nota + ' · ' : '') + 'Slittata dal ' + U.data(f.g); return; }
        const copia = Object.assign({}, o.v, {id:U.id(), tipo:'una', data:f.dom, giorni:[],
          nota:(o.v.nota ? o.v.nota + ' · ' : '') + 'Slittata dal ' + U.data(f.g)});
        delete copia.googleEventId; delete copia.googleFirma; delete copia.googleTaskId; delete copia.googleTaskFirma;
        this.dati.voci.push(copia);
      }
      this.dati.chiusure[o.chiave] = {esito: s === 'slitta' ? 'riprogrammato' : 'saltato',
        nota: s === 'slitta' ? 'slittata a ' + U.data(f.dom) + ' (recap di fine giornata)' : 'non serve (recap di fine giornata)',
        il:U.oggi(), titolo:o.v.t, q:o.v.q, area:o.v.area, data:f.g, ora:o.v.ora || '', sottoprodotti:{}, settimana:U.settimana(this.daYmd(f.g))};
    });
    f.azioni.forEach(({c, a}, i) => {
      const s = val('a' + i), n = (c.seguiti || []).find(x => x.id === a.notaId);
      const x = n && (n.azioni || []).find(y => y.id === a.id);
      if(!x) return;
      if(s === 'slitta'){ x.data = f.dom; sl++; } else { x.fatto = true; x.fattoIl = U.oggi(); fa++; }
      cambiCl = true;
    });
    await this.salva();
    if(cambiCl) await API.post('/clienti', {clienti:STATO.clienti});
    try { localStorage.setItem('ag-fine-giornata', f.g); } catch(e){}
    chiudiModale(); avviso(sl + ' slittate a ' + U.data(f.dom) + ' · ' + fa + ' fatte', 'ok'); this.ridisegna();
  },

  /* matrice in modalità settimana: una colonna per giorno, dentro Q1 → Q4 */
  vColonne(){
    const oggi = this.ymd(new Date());
    return this.barraData() + `<div class="ag-colonne" onwheel="Agenda.gestisciSwipe(event)">${this.giorni().map(d => {
      let occ = this.del(d);
      if(this.ymd(d) === oggi) occ = this.slittati().concat(occ);
      const qDi = o => this.qDi(o), pag = this.pagDel(d), ric = this.ricDel(d);
      return `<div class="ag-giorno ${this.ymd(d) === oggi ? 'oggi' : ''}"><h4>${this.breve(d)}</h4>
        ${[1,2,3,4].map(q => {
          const qui = occ.filter(o => qDi(o) === q), pq = pag.filter(p => p.q === q), rq = q === 1 ? ric : [];
          return qui.length || pq.length || rq.length ? `<div class="ag-qmini q${q}">Q${q} · ${AG_QN[q]}</div>` +
            rq.map(e => Ricorrenze.riga(e, false)).join('') +
            qui.map(o => this.voce(o, false)).join('') + pq.map(p => this.vocePag(p, false)).join('') : '';
        }).join('') || '<div class="sotto" style="padding:8px 0;color:var(--tenue);font-size:12px">Libero</div>'}
      </div>`;
    }).join('')}</div>`;
  },

  /* ------------------------------------------------ arretrati e archivio */
  chiusa(chiave){ return !!(this.dati.fatte[chiave] || this.dati.chiusure[chiave]); },

  /* occorrenze scadute (fino a ieri) non fatte e non chiuse, dalla data di inizio */
  arretrati(){
    const ieri = this.piu(new Date(), -1), out = [];
    for(let d = this.daYmd(AG_INIZIO); d <= ieri; d = this.piu(d, 1))
      this.del(d).forEach(o => { if(!this.chiusa(o.chiave)) out.push(o); });
    // pianificate più avanti ma con la data limite già superata
    const oggi = this.ymd(new Date());
    this.dati.voci.forEach(v => {
      if(v.tipo !== 'una' || !v.scadenza || v.scadenza >= oggi || v.data < oggi) return;
      const chiave = v.id + '|' + v.data;
      if(!this.chiusa(chiave)) out.push({v, d:this.daYmd(v.data), chiave, oltreLimite:true});
    });
    return out.sort((a,b) => a.v.q - b.v.q || b.d - a.d);
  },

  /* -------------------------------------- luogo nell'editor, da Google Maps */
  AG_TIPI_LUOGO:[['luogo','Altro luogo'],['condominio','Condominio'],['studio','Studio amministratore'],
                 ['sede','Sede'],['casa','Casa']],
  _tLuogo:null, _qLuogo:'', _risLuogo:[],

  cercaLuogo(testo){
    clearTimeout(this._tLuogo);
    const q = (testo || '').trim(), box = document.getElementById('ag-luogo-ris');
    this._qLuogo = q;
    if(!box) return;
    if(q.length < 3){ box.innerHTML = ''; return; }
    const basso = q.toLowerCase();
    const miei = this.dati.luoghi.filter(l =>
      (l.nome + ' ' + l.indirizzo).toLowerCase().includes(basso)).slice(0, 5);
    const rigaMio = l => `<div class="r" onclick="Agenda.scegliLuogo('m','${l.id}')">📍 <b>${U.esc(l.nome)}</b>
      <small>${U.esc(l.indirizzo)}</small></div>`;
    const testaMiei = miei.length ? '<div class="h">I tuoi luoghi</div>' + miei.map(rigaMio).join('') : '';
    box.innerHTML = testaMiei + '<div class="h">Google Maps</div><div class="attesa"><span class="filo"></span> cerco…</div>';
    this._tLuogo = setTimeout(async () => {
      let r;
      try { r = await API.get('/luoghi/cerca?q=' + encodeURIComponent(q)); }
      catch(e){ r = {errore:'backend non raggiungibile'}; }
      if(this._qLuogo !== q || !document.getElementById('ag-luogo-ris')) return;   // risposta vecchia
      const mieiPid = new Set(this.dati.luoghi.map(l => l.placeId));
      this._risLuogo = (r.luoghi || []).filter(x => !mieiPid.has(x.placeId));
      const google = r.errore
        ? `<div class="attesa" style="color:var(--err)">${U.esc(r.errore)}</div>`
        : (this._risLuogo.map((x, i) => `<div class="r" onclick="Agenda.scegliLuogo('g',${i})">
            <b>${U.esc(x.nome)}</b><small>${U.esc(x.indirizzo)}</small></div>`).join('') ||
           '<div class="attesa">Nessun risultato: aggiungi il comune o il numero civico.</div>');
      box.innerHTML = testaMiei + '<div class="h">Google Maps' +
        (r.motore ? ' · <span style="font-weight:500;text-transform:none">' + U.esc(r.motore) + '</span>' : '') +
        '</div>' + google;
    }, 450);
  },

  scegliLuogo(tipo, x){
    let id = x;
    if(tipo === 'g'){
      const r = this._risLuogo[x];
      if(!r) return;
      const gia = this.dati.luoghi.find(l => l.placeId && l.placeId === r.placeId);
      if(gia) id = gia.id;
      else {
        id = 'pl-' + (r.placeId ? r.placeId.slice(-12) : U.id());
        this.dati.luoghi.push({id, nome:r.nome, tipo:'luogo', indirizzo:r.indirizzo,
          lat:r.lat, lng:r.lng, placeId:r.placeId, maps:r.maps});
      }
    }
    document.getElementById('ag-luogo').value = id;
    document.getElementById('ag-luogo-q').value = '';
    document.getElementById('ag-luogo-ris').innerHTML = '';
    this.mostraLuogoScelto(id);
  },

  mostraLuogoScelto(id){
    const el = document.getElementById('ag-luogo-scelto'), q = document.getElementById('ag-luogo-q');
    if(!el) return;
    const l = id ? this.dati.luoghi.find(v => v.id === id) : null;
    if(!l){ el.innerHTML = ''; if(q) q.placeholder = 'Cerca su Google Maps: indirizzo e comune, condominio, studio…'; return; }
    const maps = l.maps || ('https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(l.indirizzo));
    el.innerHTML = `<div class="ag-luogo-chip">📍 <b>${U.esc(l.nome)}</b>
      <span style="color:var(--tenue)">${U.esc(l.indirizzo)}</span>
      <a href="${U.esc(maps)}" target="_blank" rel="noopener">Apri in Google Maps</a>
      <select title="Tipo di luogo" onchange="Agenda.tipoLuogo('${l.id}',this.value)">
        ${this.AG_TIPI_LUOGO.map(([k,n]) => `<option value="${k}" ${(l.tipo || 'luogo') === k ? 'selected' : ''}>${n}</option>`).join('')}
      </select>
      <button type="button" class="b fantasma piccolo" onclick="Agenda.togliLuogo()">Togli</button></div>
      <div class="azioni" style="margin:6px 0 4px">
        <button type="button" class="b piccolo" onclick="Agenda._origineTragitto=null;Agenda.calcolaTragittoEditor()">🚗 Calcola il tragitto</button>
        <button type="button" class="b piccolo fantasma" onclick="Agenda.usaPosizioneGps()">📍 Usa la mia posizione</button>
        <span id="ag-tra-esito" style="align-self:center;font-size:13.5px"></span>
      </div>`;
    if(q) q.placeholder = 'Cerca un altro luogo per cambiarlo…';
  },

  tipoLuogo(id, tipo){
    const l = this.dati.luoghi.find(v => v.id === id);
    if(l) l.tipo = tipo;
  },

  togliLuogo(){
    document.getElementById('ag-luogo').value = '';
    this.mostraLuogoScelto('');
  },

  /* ------------------------------------------------------------ luoghi */
  luogoDi(v){ return v && v.luogo ? this.dati.luoghi.find(l => l.id === v.luogo) : null; },
  linkLuogo(v){
    const l = this.luogoDi(v);
    if(!l) return '';
    return `<a class="ag-luogo" href="${U.esc(l.maps || ('https://www.google.com/maps/search/?api=1&query=' +
      encodeURIComponent(l.indirizzo)))}" target="_blank" rel="noopener"
      onclick="event.stopPropagation()" title="${U.esc(l.indirizzo)} — apri in Google Maps">📍 ${U.esc(l.nome)}</a>`;
  },

  /* ------------------------------------------------------- date limite */
  giorniAlla(scadenza){ return Math.round((this.daYmd(scadenza) - this.daYmd(this.ymd(new Date()))) / 864e5); },

  /* quadrante effettivo: slittati in Q1; entro 72 ore dalla data limite diventa urgente */
  qDi(o){
    if(o.slittato) return 1;
    const v = o.v;
    if(v.scadenza && !this.chiusa(o.chiave) && this.giorniAlla(v.scadenza) <= 3)
      return v.q <= 2 ? 1 : 3;
    return v.q;
  },

  tagScadenza(v){
    if(!v.scadenza) return '';
    const g = this.giorniAlla(v.scadenza), quando = U.data(v.scadenza);
    if(g < 0)  return '<span class="tag inattivo" title="Data limite superata">scaduta il ' + quando + '</span>';
    if(g === 0) return '<span class="tag inattivo">entro oggi</span>';
    if(g <= 3) return '<span class="tag semiattivo" title="Entro 72 ore: diventa urgente">entro ' + quando + ' · ' + g + ' gg</span>';
    return '<span class="tag neutro">entro ' + quando + '</span>';
  },

  tagEsito(e){
    const m = {fatto:['attivo','fatto'], 'non fatto':['inattivo','non fatto'],
               annullato:['potenziale','annullato'], riprogrammato:['semiattivo','riprogrammato']};
    const [c, n] = m[e] || ['neutro', e || 'fatto'];
    return '<span class="tag ' + c + '">' + n + '</span>';
  },

  vArretrati(){
    const arr = this.arretrati();
    if(!arr.length) return '<div class="vuoto-msg">Nessun arretrato: tutto quello che è scaduto è stato chiuso.</div>';
    const ricorrenti = arr.filter(o => o.v.tipo !== 'una').length;
    return `<p>Le attività scadute e non chiuse restano qui finché non decidi cosa farne:
        <strong>fatta</strong>, <strong>non fatta</strong>, <strong>annullata</strong> o
        <strong>riprogrammata</strong> a una nuova data. Chiuse, passano nell’Archivio con la nota.</p>
      ${ricorrenti ? `<div class="azioni"><button class="b" onclick="Agenda.archiviaRicorrenti()">
        Archivia come «non fatte» le ${ricorrenti} ricorrenti arretrate…</button></div>` : ''}
      <div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Q</th><th>Attività</th><th>Scaduta il</th><th>Area</th><th></th></tr></thead><tbody>
      ${arr.map(o => `<tr><td><span class="ag-pill q${o.v.q}">Q${o.v.q}</span></td>
        <td>${U.esc(o.v.t)} ${o.v.tipo !== 'una' ? '<span title="ricorrente">↻</span>' : ''}</td>
        <td>${this.breve(o.d)}${o.v.ora ? ' · ' + o.v.ora : ''}</td>
        <td>${U.esc(o.v.area)}</td>
        <td style="white-space:nowrap">
          <button class="b piccolo" onclick="Agenda.segna('${o.chiave}',true)">Fatta</button>
          <button class="b piccolo primario" onclick="Agenda.chiudi('${o.chiave}')">Chiudi con nota…</button></td>
      </tr>`).join('')}</tbody></table></div>`;
  },

  /* l'archivio: chiusure con nota + completamenti rapidi */
  voceArchivio(){
    const out = Object.entries(this.dati.chiusure).map(([k, c]) => Object.assign({chiave:k}, c));
    Object.keys(this.dati.fatte).forEach(k => {
      if(this.dati.chiusure[k]) return;
      const [id, data] = k.split('|'), v = this.dati.voci.find(x => x.id === id);
      out.push({chiave:k, esito:'fatto', nota:'', il:this.dati.fatte[k] === 1 ? data : this.dati.fatte[k],
                titolo: v ? v.t : '(attività eliminata)', q: v ? v.q : 4, area: v ? v.area : '',
                data, ora: v ? v.ora : ''});
    });
    return out.sort((a,b) => (b.data || '').localeCompare(a.data || '') || a.q - b.q);
  },

  cercaArch:'', esitoArch:'',
  vArchivio(){
    const q = this.cercaArch.toLowerCase();
    const righe = this.voceArchivio().filter(r =>
      (!this.esitoArch || r.esito === this.esitoArch) &&
      (!q || [r.titolo, r.nota, r.area].join(' ').toLowerCase().includes(q)));
    return `<div class="griglia g3">
        <div class="campo"><label>Cerca</label><input type="text" value="${U.esc(this.cercaArch)}"
          placeholder="attività, nota, area…" onchange="Agenda.cercaArch=this.value;Agenda.ridisegna()"></div>
        <div class="campo"><label>Esito</label><select onchange="Agenda.esitoArch=this.value;Agenda.ridisegna()">
          ${['','fatto','non fatto','annullato','riprogrammato'].map(e =>
            `<option value="${e}" ${this.esitoArch===e?'selected':''}>${e || 'tutti'}</option>`).join('')}</select></div>
        <div class="campo"><label>Totale</label><div style="padding:9px 0;font-weight:700;color:var(--blu)">${righe.length} attività</div></div>
      </div>
      ${righe.length ? `<div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Data</th><th>Q</th><th>Attività</th><th>Esito</th><th>Nota di chiusura</th><th>Chiusa il</th><th></th>
        </tr></thead><tbody>${righe.map(r => `<tr>
          <td style="white-space:nowrap">${r.data ? this.breve(this.daYmd(r.data)) : '—'}${r.ora ? ' · ' + r.ora : ''}</td>
          <td><span class="ag-pill q${r.q}">Q${r.q}</span></td>
          <td>${U.esc(r.titolo)}<br><small style="color:var(--tenue)">${U.esc(r.area || '')}</small></td>
          <td>${this.tagEsito(r.esito)}</td>
          <td><small>${U.esc(r.nota || '')}</small></td>
          <td style="white-space:nowrap"><small>${r.il ? U.data(r.il) : ''}</small></td>
          <td><button class="b piccolo fantasma" onclick="Agenda.riapri('${r.chiave}')">Riapri</button></td>
        </tr>`).join('')}</tbody></table></div>`
      : '<div class="vuoto-msg">L’archivio è vuoto: le attività chiuse con esito e nota finiscono qui.</div>'}`;
  },

  /* sottoprodotti proposti dal titolo dell'attivita': "Blocco sopralluoghi (2)" → 2 ispezioni */
  suggerisciSp(t){
    t = (t || '').toLowerCase();
    const n = (t.match(/\((\d+)\)/) || [])[1], q = n ? Number(n) : 1, s = {};
    if(/sopralluog|ispezion/.test(t)) s.ispezioni = q;
    if(/preventiv/.test(t) && !/recall|recupero/.test(t)) s.preventivi = q;
    if(/incontr/.test(t)) s.incontriNuovi = q;
    return s;
  },

  chiudi(chiave){
    const [id, data] = chiave.split('|'), v = this.dati.voci.find(x => x.id === id);
    if(!v) return;
    const sugg = this.suggerisciSp(v.t);
    modale(`<h3>Chiudi l’attività</h3>
      <p><strong>${U.esc(v.t)}</strong><br><span style="color:var(--tenue)">${this.breve(this.daYmd(data))}${v.ora ? ' · ' + v.ora : ''}</span></p>
      <div class="griglia">
        <div class="campo"><label>Esito</label><select id="ch-esito" onchange="document.getElementById('ch-nuova').style.display=this.value==='riprogrammato'?'':'none';document.getElementById('ch-sp').style.display=this.value==='fatto'?'':'none'">
          <option value="fatto">Fatta</option><option value="non fatto">Non fatta</option>
          <option value="annullato">Annullata</option><option value="riprogrammato">Riprogrammata a un’altra data</option></select></div>
        <div class="griglia g2" id="ch-nuova" style="display:none">
          <div class="campo"><label>Nuova data</label><input type="date" id="ch-data" value="${this.ymd(new Date())}"></div>
          <div class="campo"><label>Ora</label><input type="text" id="ch-ora" value="${v.ora || '09:00'}"></div>
        </div>
        <div class="campo"><label>Nota di chiusura</label>
          <textarea id="ch-nota" style="min-height:80px" placeholder="Cosa è successo, perché, cosa resta da fare"></textarea></div>
        <div class="campo" id="ch-sp"><label>Sottoprodotti ottenuti <small>(si sommano alla settimana dell’attività; 0 se nessuno)</small></label>
          <div class="ch-sp">${Object.entries(REGOLE.obiettivi).map(([k, o]) => `<label>${o.nome}
            <input type="number" min="0" max="60" data-chsp="${k}" value="${sugg[k] || 0}"></label>`).join('')}</div></div>
      </div>
      <div class="azioni">
        <button class="b primario" onclick="Agenda.salvaChiusura('${chiave}')">Chiudi e archivia</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },

  salvaChiusura(chiave){
    const [id, data] = chiave.split('|'), v = this.dati.voci.find(x => x.id === id);
    const esito = document.getElementById('ch-esito').value;
    const nota = document.getElementById('ch-nota').value.trim();
    if(esito !== 'fatto' && !nota) return avviso('Scrivi una nota: perché non è stata fatta?', 'err');
    let aggiunta = '';
    if(esito === 'riprogrammato'){
      const nd = document.getElementById('ch-data').value, no = document.getElementById('ch-ora').value.trim();
      if(!nd) return avviso('Scegli la nuova data', 'err');
      this.dati.voci.push(Object.assign({}, v, {id:U.id(), tipo:'una', data:nd, ora:no,
        giorni:[], nota:(v.nota ? v.nota + ' · ' : '') + 'Riprogrammata dal ' + U.data(data) + (nota ? ': ' + nota : '')}));
      aggiunta = ' → ' + U.data(nd);
    }
    const sottoprodotti = {};
    if(esito === 'fatto') document.querySelectorAll('[data-chsp]').forEach(i => {
      const n = Math.max(0, Number(i.value) || 0);
      if(n) sottoprodotti[i.dataset.chsp] = n;
    });
    const settimana = U.settimana(this.daYmd(data));
    this.dati.chiusure[chiave] = {esito, nota: nota + aggiunta, il:U.oggi(), titolo:v.t, q:v.q,
                                  area:v.area, data, ora:v.ora || '', sottoprodotti, settimana};
    this.contaSp(settimana, sottoprodotti, +1);
    if(esito === 'fatto') this.dati.fatte[chiave] = U.oggi();
    chiudiModale(); this.salva(); this.ridisegna();
    avviso('Attività chiusa e archiviata' + aggiunta, 'ok');
  },

  riapri(chiave){
    if(!confirm('Riaprire l’attività? Torna tra gli arretrati se è già scaduta.')) return;
    const ch = this.dati.chiusure[chiave];
    if(ch && ch.sottoprodotti && ch.settimana) this.contaSp(ch.settimana, ch.sottoprodotti, -1);
    delete this.dati.chiusure[chiave]; delete this.dati.fatte[chiave];
    this.salva(); this.ridisegna();
  },

  /* somma (o toglie, alla riapertura) i sottoprodotti di un'attivita' chiusa */
  contaSp(settimana, sp, segno){
    const k = Object.keys(sp || {});
    if(!k.length) return;
    const s = STATO.attivita.settimane[settimana] = STATO.attivita.settimane[settimana] || {};
    k.forEach(x => s[x] = Math.max(0, (Number(s[x]) || 0) + segno * sp[x]));
    API.post('/attivita', STATO.attivita);
    avviso(segno > 0 ? 'Sottoprodotti aggiunti alla settimana ' + settimana : 'Sottoprodotti tolti dalla settimana ' + settimana, 'ok');
  },

  archiviaRicorrenti(){
    const nota = prompt('Nota di chiusura per tutte le ricorrenti arretrate (obbligatoria):',
                        'Blocco ricorrente non svolto');
    if(nota === null) return;
    if(!nota.trim()) return avviso('Serve una nota', 'err');
    let n = 0;
    this.arretrati().filter(o => o.v.tipo !== 'una').forEach(o => {
      this.dati.chiusure[o.chiave] = {esito:'non fatto', nota:nota.trim(), il:U.oggi(), titolo:o.v.t,
        q:o.v.q, area:o.v.area, data:this.ymd(o.d), ora:o.v.ora || ''};
      n++;
    });
    this.salva(); this.ridisegna();
    avviso(n + ' ricorrenti archiviate come non fatte', 'ok');
  },

  /* -------------------------------------------------- vista calendario */
  // griglia 08:00–20:00; fasce di lavoro lun–ven 9:30–13:30 e 15:00–18:00
  CAL:{INI:480, FIN:1200, PPM:1.6, ORARI:[['09:30','13:30'],['15:00','18:00']]},
  calWeekend:false,

  minuti(s){ const [h, m] = String(s).split(':').map(Number); return h * 60 + (m || 0); },
  hhmm(x){ return String(Math.floor(x / 60)).padStart(2,'0') + ':' + String(x % 60).padStart(2,'0'); },

  /* v1.133.0 — tipo di evento nel calendario:
     «app» = appuntamento, incontro o sopralluogo fissato (blu, testo bianco);
     «slot» = blocco della settimana tipo riservato a incontri/sopralluoghi, libero per prendere appuntamenti */
  STRISCIA: 22,   // v1.164.0: % di colonna a destra per i blocchi (linee verticali); a sinistra gli appuntamenti
  tipoCal(v){
    const t = v.t || '';
    if(v.natura === 'fascia') return 'slot';
    if(/^blocco\b/i.test(t) && /incontr|sopralluog|appuntam/i.test(t)) return 'slot';
    if(v.tipo === 'una' && /appuntam|incontr|sopralluog/i.test(t) && !/^(telefonat|albert|recupero)/i.test(t)) return 'app';
    return '';
  },
  // v3.15.1 — incontri con persone (non telefonate, sopralluoghi, routine): colore proprio nel calendario
  eIncontro(v){
    const t = v.t || '';
    return /\bincontr/i.test(t) && !/^(blocco|telefonat|chiam|richiam|recall|albert)/i.test(t) && !/sopralluog|📞|☎/i.test(t);
  },
  // intervalli liberi (in minuti) dentro le fasce di lavoro, tolti tutti gli impegni con orario
  postiFascia(x, ev){
    const cap = x.o.v.capienza, n = ev.filter(e => e.k === 'app' && e.s < x.e && e.e > x.s).length;
    if(!cap) return n ? n + ' fissat' + (n === 1 ? 'o' : 'i') : 'disponibile';
    return n >= cap ? 'piena (' + n + '/' + cap + ')' : (cap - n) + ' post' + (cap - n === 1 ? 'o' : 'i') + ' liber' + (cap - n === 1 ? 'o' : 'i') + ' su ' + cap;
  },
  liberi(lav, ev){
    const unione = [];
    ev.slice().sort((a,b) => a.s - b.s).forEach(x => {
      const u = unione[unione.length - 1];
      if(u && x.s <= u[1]) u[1] = Math.max(u[1], x.e); else unione.push([x.s, x.e]);
    });
    const out = [];
    lav.forEach(([a,b]) => {
      let c = this.minuti(a); const f = this.minuti(b);
      unione.forEach(([p,q]) => { if(q > c && p < f){ if(p > c) out.push([c, p]); c = Math.max(c, q); } });
      if(f > c) out.push([c, f]);
    });
    return out.filter(([a,b]) => b - a >= 15);
  },

  /* v1.133.0 — Giornata: spazi liberi (verdi) e fasce riservate a incontri/sopralluoghi (tratteggiate), clic = nuovo impegno */
  slotGiornoHtml(d){
    const lav = d.getDay() >= 1 && d.getDay() <= 5 ? this.CAL.ORARI : [];
    const tutti = this.del(d, false, true).filter(o => o.v.ora).map(o => {
      const s = this.minuti(o.v.ora);
      return {o, s, e: s + Math.max(15, o.v.durata || 30), k: this.tipoCal(o.v)};
    });
    const lib = this.liberi(lav, tutti), slot = tutti.filter(x => x.k === 'slot').sort((a,b) => a.s - b.s);
    const app = tutti.filter(x => x.k === 'app').sort((a,b) => a.s - b.s);
    const g = this.ymd(d), tot = lib.reduce((t,[a,b]) => t + b - a, 0);
    if(!lav.length && !app.length) return '';
    return `<div class="ag-slot-giorno">
      <b>Spazi per appuntamenti${lav.length ? ' · libero ' + Math.floor(tot / 60) + 'h' + String(tot % 60).padStart(2, '0') : ''}</b>
      ${app.map(x => `<span class="ag-sg app" onclick="Agenda.editor('${x.o.v.id}')" title="${U.esc(x.o.v.t)}">${this.hhmm(x.s)} ${U.esc(x.o.v.t.replace(/^appuntamento\s*[—-]\s*/i, ''))}</span>`).join('')}
      ${slot.map(x => `<span class="ag-sg slot" onclick="Agenda.editor(undefined,'','${g}','${this.hhmm(x.s)}')" title="Fascia riservata: clic per fissare un appuntamento">${this.hhmm(x.s)}–${this.hhmm(x.e)} ${U.esc(x.o.v.t.replace(/^blocco\s*/i, ''))}</span>`).join('')}
      ${lib.map(([a,b]) => `<span class="ag-sg lib" onclick="Agenda.editor(undefined,'','${g}','${this.hhmm(a)}')" title="Libero: clic per fissare un impegno">libero ${this.hhmm(a)}–${this.hhmm(b)}</span>`).join('')}
      ${lav.length && !lib.length && !slot.length ? '<span class="ag-sg pieno">giornata piena</span>' : ''}
    </div>`;
  },

  /* v1.136.0 — comunicazioni del giorno come attività: promemoria e recap degli appuntamenti, pagamenti e solleciti,
     ringraziamenti per i pagamenti, avvisi interni del credito (ufficio crediti a 30 gg, compenso a 60 gg) */
  COM_ICONE:{appuntamento:'📅', pagamento:'💶', ricevuta:'🙏', credito:'⏳'},
  comunicazioniHtml(d){
    const g = this.ymd(d);
    setTimeout(async () => {
      const el = document.getElementById('ag-com-giorno'); if(!el) return;
      let r; try { r = await API.get('/comunicazioni-giorno?dal=' + g + '&al=' + g); } catch(e){ return; }
      const x = (r.comunicazioni || []).filter(c => c.data === g);
      const dove = {comunicazioni:"vaiA('comunicazioni')", pagamenti:"Pagamenti.vista='panoramica';vaiA('pagamenti')", inviare:"Agenda.vai('inviare')"};
      el.innerHTML = x.length ? `<div class="box ${x.some(c => c.stato === 'da_inviare') ? 'verde' : 'blu'}">
          <div class="tit">✉️ Comunicazioni da fare · ${x.filter(c => c.stato === 'da_inviare').length} da inviare · ${x.filter(c => c.stato !== 'da_inviare').length} programmate</div>
          ${x.map(c => `<div class="ag-com-riga st-${c.stato} ${c.tono ? 'tono-' + c.tono : ''}" onclick="${dove[c.dove] || ''}">
            <span>${this.COM_ICONE[c.tipo] || '•'} ${c.ora ? '<b>' + U.esc(c.ora) + '</b> ' : ''}${U.esc(c.testo)}</span>
            <small>${c.stato === 'da_inviare' ? 'da inviare' : c.tipo === 'credito' ? 'da fare' : 'programmata'}</small></div>`).join('')}
        </div>` : '';
    }, 0);
    return '<div id="ag-com-giorno"></div>';
  },
  async caricaComunicazioniCalendario(giorni){
    if(!giorni.length) return;
    let r; try { r = await API.get('/comunicazioni-giorno?dal=' + giorni[0] + '&al=' + giorni[giorni.length - 1]); } catch(e){ return; }
    giorni.forEach(g => {
      const el = document.getElementById('ag-com-' + g); if(!el) return;
      const x = (r.comunicazioni || []).filter(c => c.data === g);
      const n = x.filter(c => c.stato === 'da_inviare').length;
      el.innerHTML = x.length ? `<span class="${n ? 'da' : ''}" title="${U.esc(x.map(c => (this.COM_ICONE[c.tipo] || '•') + ' ' + c.testo).join('\n'))}"
        onclick="Agenda.vista='giornata';Agenda.giorno=Agenda.daYmd('${g}');Agenda.ridisegna()">✉️ ${x.length} comunicazion${x.length === 1 ? 'e' : 'i'}${n ? ' · ' + n + ' da inviare' : ''}</span>` : '';
    });
  },

  /* v3.50.3 — mostra / nascondi nel calendario: ogni tipo di attività si accende e si spegne (ricordato sul dispositivo) */
  CAL_TIPI: [['appuntamento','📅 Appuntamenti'], ['telefonata','📞 Telefonate'], ['incontro','🤝 Incontri'], ['sopralluogo','🏛 Analisi e documenti'], ['preventivo','📄 Analisi presentate'],
             ['riunione','⭐ Riunioni e corsi'], ['routine','🔁 Routine (controlli, gestionale)'], ['fascia','🟨 Fasce e slot'], ['altro','• Altro'],
             ['comunicazione','✉️ Comunicazioni'], ['pagamento','€ Pagamenti'], ['ricorrenza','🎂 Ricorrenze']],
  calNascosti(){ if(!this._calNasc){ try { this._calNasc = new Set(JSON.parse(localStorage.getItem('vins_cal_nascosti') || '[]')); } catch(e){ this._calNasc = new Set(); } } return this._calNasc; },
  calMostra(k){ return !this.calNascosti().has(k); },
  calTipo(v){
    const t = (v.t || '').toLowerCase().trim();
    if(v.appuntamento && !['svolto'].includes(v.appuntamento.stato)) return 'appuntamento';
    if(v.natura === 'fascia' || this.tipoCal(v) === 'slot' || t.startsWith('🟨')) return 'fascia';
    if(/controllo fatture|albert:|nota vocale|slot mail|verifica dati|^🚗|macchina a mia/.test(t)) return 'routine';
    if(t.startsWith('🤝') || /^(incontro|appuntamento in|appuntamento presso)/.test(t)) return 'incontro';
    if(t.startsWith('🏢') || /^(sopralluogo|effettuare il sopralluogo)/.test(t)) return 'sopralluogo';
    if(/^📞|telefon|richiam|recall|chiamar|contattar|fissare appuntamento/.test(t)) return 'telefonata';
    if(/incontr/.test(t)) return 'incontro';
    if(/sopralluog/.test(t)) return 'sopralluogo';
    if(/preventiv|offert|📄/.test(t)) return 'preventivo';
    if(/riunion|corso|piano di battaglia|report/.test(t)) return 'riunione';
    return 'altro';
  },
  /* v3.51.0 — appuntamento preso (arancione tratteggiato), confermato (pieno), saltato (grigio barrato) */
  classeApp(o){
    const ap = o.v.appuntamento; if(!ap) return '';
    if(ap.stato === 'saltato') return 'saltato';
    if(ap.stato === 'svolto') return '';
    const conf = ap.stato === 'confermato' || ((this.dati.confermeClienti || {})[o.v.id + '|' + (o.chiave || '').split('|').pop()] || '') === 'confermato';
    return 'appt' + (conf ? ' conf' : '');
  },
  async statoApp(id, stato){
    const v = (this.dati.voci || []).find(x => x.id === id); if(!v) return;
    const ap = Object.assign({}, v.appuntamento || {}, {stato, il: U.oggi()});
    let campi = {appuntamento: ap};
    if(stato === 'spostato'){
      const d = prompt('Nuova data (gg/mm/aaaa)', ''); if(!d) return;
      const o = prompt('Nuova ora (hh:mm)', v.ora || ''); const [g, m, a] = d.split('/');
      ap.storia = (ap.storia || []).concat([{da: v.data + ' ' + (v.ora || ''), il: U.oggi()}]); ap.stato = 'preso';
      campi = {appuntamento: ap, data: a + '-' + m.padStart(2, '0') + '-' + g.padStart(2, '0'), ora: o || v.ora,
               t: v.t.replace(/^(🤝|🏢)( ↪)?/, '$1 ↪')};
    }
    if(stato === 'saltato'){ const mo = prompt('Perché è saltato?', 'disdetto dal cliente'); if(mo === null) return; ap.motivo = mo; }
    await API.post('/agenda', {parziale:true, voci:{modifiche:[{id, campi}]}});
    Object.assign(v, campi);
    if(stato === 'svolto' && v.clienteId && typeof Attivita !== 'undefined')
      setTimeout(() => Attivita.apri(v.clienteId, /^🏢/.test(v.t) ? 'sopralluogo' : 'incontro'), 300);   // registra l'incontro svolto
    avviso('Appuntamento: ' + ({preso:'spostato', confermato:'confermato', svolto:'svolto', saltato:'saltato'}[ap.stato] || ap.stato), 'ok');
    if(stato === 'saltato' && v.clienteId && confirm('Metto un richiamo per ri-fissarlo tra 2 giorni lavorativi?'))
      await API.post('/agenda', {parziale:true, voci:{nuove:[{id:'ric-' + id + '-' + Date.now(), t:'📞 Richiamare per ri-fissare — ' + v.t.replace(/^\S+\s*(Incontro|Sopralluogo)\s*—\s*/, ''),
        area:'Commerciale', q:1, tipo:'una', data:this.ymd(this.piu(new Date(), 2)), ora:'10:00', durata:15, avviso:15,
        nota:'Appuntamento saltato: ' + (ap.motivo || ''), clienteId:v.clienteId, origine:{clienteId:v.clienteId}}]}});
    this.ridisegna();
  },
  calVisibile(v){ return this.calMostra(this.calTipo(v)); },
  calCambia(k, si){
    const n = this.calNascosti(); si ? n.delete(k) : n.add(k);
    try { localStorage.setItem('vins_cal_nascosti', JSON.stringify([...n])); } catch(e){}
    this.ridisegna();
  },
  calTutti(si){ this.CAL_TIPI.forEach(([k]) => si ? this.calNascosti().delete(k) : this.calNascosti().add(k));
    try { localStorage.setItem('vins_cal_nascosti', JSON.stringify([...this.calNascosti()])); } catch(e){} this.ridisegna(); },
  calFiltri(){
    const n = this.calNascosti().size;
    return `<div class="ag-cal-filtri"><small class="cl-origine">Mostra:</small>
      ${this.CAL_TIPI.map(([k, nome]) => `<label class="ag-cal-f ${this.calMostra(k) ? 'si' : ''}"><input type="checkbox" ${this.calMostra(k) ? 'checked' : ''}
        onchange="Agenda.calCambia('${k}', this.checked)"> ${nome}</label>`).join('')}
      ${n ? `<button class="b piccolo" onclick="Agenda.calTutti(true)">Mostra tutto (${n} nascost${n === 1 ? 'o' : 'i'})</button>` : `<button class="b piccolo" onclick="Agenda.calTutti(false)">Nascondi tutto</button>`}</div>`;
  },

  vCalendario(soloGriglia){
    if(this.calScala === 'mese' && !soloGriglia) return this.vMese();
    const C = this.CAL, H = (C.FIN - C.INI) * C.PPM, oggi = this.ymd(new Date());
    const giorni = this.giorni().filter((d, i, tutti) => tutti.length === 1 || this.calWeekend || (d.getDay() >= 1 && d.getDay() <= 5));
    const capacita = C.ORARI.reduce((t,[a,b]) => t + this.minuti(b) - this.minuti(a), 0);
    const y = m => ((Math.min(Math.max(m, C.INI), C.FIN) - C.INI) * C.PPM).toFixed(1);

    const col = giorni.map(d => {
      const lav = d.getDay() >= 1 && d.getDay() <= 5 ? C.ORARI : [];
      const tutte = this.del(d, false, true).filter(o => this.calVisibile(o.v));
      const tutti = tutte.filter(o => o.v.ora).map(o => {
        const s = this.minuti(o.v.ora);
        return {o, s, e: s + Math.max(15, o.v.durata || 30), k: this.tipoCal(o.v)};
      }).sort((a,b) => a.s - b.s || b.e - a.e);
      const slot = tutti.filter(x => x.k === 'slot'), ev = tutti.filter(x => x.k !== 'slot');
      // sovrapposizioni: gruppi di eventi che si toccano, poi corsie affiancate
      const gruppi = []; let cur = [], fine = -1;
      ev.forEach(x => {
        if(cur.length && x.s >= fine){ gruppi.push(cur); cur = []; fine = -1; }
        cur.push(x); fine = Math.max(fine, x.e);
      });
      if(cur.length) gruppi.push(cur);
      gruppi.forEach(g => {
        const corsie = [];
        g.forEach(x => {
          let i = corsie.findIndex(f => f <= x.s);
          if(i < 0){ i = corsie.length; corsie.push(0); }
          corsie[i] = x.e; x.corsia = i;
        });
        g.forEach(x => x.n = corsie.length);
      });
      // tempo occupato dentro le fasce di lavoro (unione degli intervalli)
      const unione = [];
      ev.forEach(x => {
        const u = unione[unione.length - 1];
        if(u && x.s <= u[1]) u[1] = Math.max(u[1], x.e); else unione.push([x.s, x.e]);
      });
      const occupato = lav.reduce((t,[a,b]) => t + unione.reduce((s,[p,q]) =>
        s + Math.max(0, Math.min(q, this.minuti(b)) - Math.max(p, this.minuti(a))), 0), 0);
      const pct = lav.length ? Math.round(occupato / capacita * 100) : 0;
      const ora = new Date(), mOra = ora.getHours() * 60 + ora.getMinutes();
      return {d, lav, ev, slot, liberi: this.liberi(lav, tutti), occupato, pct, senzaOra: tutte.filter(o => !o.v.ora), pag: this.pagDel(d), ric: this.ricDel(d),
        linea: this.ymd(d) === oggi && mOra >= C.INI && mOra <= C.FIN ? y(mOra) : null};
    });

    const ore = []; for(let h = C.INI / 60; h <= C.FIN / 60; h++) ore.push(h);
    const griglia = '52px repeat(' + giorni.length + ', minmax(' + (giorni.length === 1 ? 300 : 120) + 'px, 1fr))';
    setTimeout(() => this.caricaTragittiCalendario(giorni.map(d => this.ymd(d))), 0);
    if(this.calMostra('comunicazione')) setTimeout(() => this.caricaComunicazioniCalendario(giorni.map(d => this.ymd(d))), 0);
    return (soloGriglia ? '' : this.barraData()) + `
      <div class="ag-cal-barra">
        <span><i class="ag-cal-leg"></i> Aperto: lun–ven ${C.ORARI.map(([a,b]) => a + '–' + b).join(' · ')}</span>
        <label><input type="checkbox" ${this.calWeekend ? 'checked' : ''}
          onchange="Agenda.calWeekend=this.checked;Agenda.ridisegna()"> mostra sabato e domenica</label>
        <span><i class="ag-cal-leg appt"></i> 📅 appuntamenti presi</span> <span><i class="ag-cal-leg inc"></i> incontri</span> <span><i class="ag-cal-leg app"></i> documenti e analisi</span>
        <span><i class="ag-cal-leg slot"></i> fascia riservata, disponibile</span>
        <span><i class="ag-cal-leg lib"></i> libero</span>
        <span style="color:var(--tenue)">Clic su uno spazio libero per fissare un impegno a quell’ora.</span>
      </div>
      ${this.calFiltri()}
      <div class="ag-cal" onwheel="Agenda.gestisciSwipe(event)">
        <div class="ag-cal-testa" style="grid-template-columns:${griglia}"><div></div>
          ${col.map(c => `<div class="g ${this.ymd(c.d) === oggi ? 'oggi' : ''}">
            ${AG_GG[c.d.getDay()].toUpperCase()}<b>${c.d.getDate()}</b>
            ${c.lav.length ? `<div class="ag-cal-cap" title="Tempo occupato nelle fasce di lavoro">
              <div class="t"><div style="width:${Math.min(100, c.pct)}%" class="${c.pct > 100 ? 'oltre' : c.pct >= 85 ? 'pieno' : ''}"></div></div>
              ${c.occupato}′ / ${capacita}′</div>` : ''}
            <div class="ag-cal-tra" id="ag-tra-${this.ymd(c.d)}"></div>
            <div class="ag-com-chip" id="ag-com-${this.ymd(c.d)}"></div>
            ${c.senzaOra.map(o => `<div class="ag-cal-tutto q${this.qDi(o)}" onclick="Agenda.editor('${o.v.id}')">${U.esc(o.v.t)}</div>`).join('')}
            ${this.calMostra('ricorrenza') ? c.ric.map(e => this.chipRic(e)).join('') : ''}
            ${this.calMostra('pagamento') ? c.pag.map(p => this.chipPag(p)).join('') : ''}
          </div>`).join('')}
        </div>
        <div class="ag-cal-corpo" style="grid-template-columns:${griglia};height:${H}px">
          <div class="ag-cal-ore">${ore.map(h => `<span style="top:${y(h * 60)}px">${String(h).padStart(2,'0')}:00</span>`).join('')}</div>
          ${col.map(c => `<div class="ag-cal-col" style="background-size:100% ${60 * C.PPM}px"
              onclick="Agenda.nuovoDaCalendario(event,'${this.ymd(c.d)}')">
            ${c.lav.map(([a,b]) => `<div class="ag-cal-aperto" style="top:${y(this.minuti(a))}px;height:${(this.minuti(b) - this.minuti(a)) * C.PPM}px"></div>`).join('')}
            ${c.liberi.map(([a,b]) => `<div class="ag-cal-libero" style="top:${y(a)}px;height:${(b - a) * C.PPM - 2}px;right:calc(${this.STRISCIA}% + 2px)"
                onclick="event.stopPropagation();Agenda.editor(undefined,'','${this.ymd(c.d)}','${this.hhmm(a)}')"
                title="Libero ${this.hhmm(a)}–${this.hhmm(b)}: clic per fissare un appuntamento">libero ${this.hhmm(a)}–${this.hhmm(b)}</div>`).join('')}
            ${c.slot.map(x => { const posti = this.postiFascia(x, c.ev), h = Math.max(16, (Math.min(x.e, C.FIN) - Math.max(x.s, C.INI)) * C.PPM - 2);
              return `<div class="ag-cal-blocco ${/piena/.test(posti) ? 'pieno' : ''}" style="top:${y(x.s)}px;height:${h}px;width:calc(${this.STRISCIA}% - 3px)"
                onclick="event.stopPropagation();Agenda.editor(undefined,'','${this.ymd(c.d)}','${this.hhmm(x.s)}')"
                title="${U.esc(x.o.v.t)} ${this.hhmm(x.s)}–${this.hhmm(x.e)} · ${posti}: clic per fissare un appuntamento">
                <span>${U.esc(x.o.v.t.replace(/\s*\(\d+\)$/, '').replace(/^blocco\s+/i, ''))} · ${posti}</span></div>`; }).join('')}
            ${c.ev.map(x => {
              const q = this.qDi(x.o), fatta = this.chiusa(x.o.chiave), l = this.luogoDi(x.o.v);
              const h = Math.max(16, (Math.min(x.e, C.FIN) - Math.max(x.s, C.INI)) * C.PPM - 2), L = 100 - this.STRISCIA;
              return `<div class="ag-cal-ev q${q} ${x.k === 'app' ? 'app' : ''} ${this.eIncontro(x.o.v) ? 'inc' : ''} ${this.classeApp(x.o)} ${fatta ? 'fatta' : ''} ${h < 34 ? 'corto' : ''}"
                style="top:${y(x.s)}px;height:${h}px;--h:${h}px;
                       left:calc(${x.corsia / x.n * L}% + 2px);width:calc(${L / x.n}% - 4px)"
                title="${U.esc(x.o.v.t)} · ${this.hhmm(x.s)}–${this.hhmm(x.e)}${l ? ' · ' + U.esc(l.nome) : ''}"
                onclick="event.stopPropagation();Agenda.editor('${x.o.v.id}')">
                <b>${this.hhmm(x.s)}${h < 34 ? '' : '–' + this.hhmm(x.e)}</b> ${x.o.v.confermaDal ? ({confermato:'✅', da_spostare:'🔁', disdetta:'❌', scelta:'🔁', annullato:'❌'}[((this.dati.confermeClienti || {})[x.o.v.id + '|' + x.o.chiave.split('|').pop()] || '')] || '⏳') + ' ' : ''}${U.esc(x.o.v.t)}${l && h >= 34 ? '<br>📍 ' + U.esc(l.nome) : ''}</div>`;
            }).join('')}
            ${c.linea !== null ? `<div class="ag-cal-ora" style="top:${c.linea}px"></div>` : ''}
          </div>`).join('')}
        </div>
      </div>`;
  },

  /* v1.133.0 — mese: per ogni giorno gli appuntamenti fissati (blu), le fasce riservate e il tempo libero */
  vMese(){
    const C = this.CAL, g = this.giorno || new Date(), oggi = this.ymd(new Date());
    const primo = new Date(g.getFullYear(), g.getMonth(), 1), ini = this.lunedi(primo);
    const ultimo = new Date(g.getFullYear(), g.getMonth() + 1, 0);
    const celle = [];
    for(let d = ini; d <= ultimo || celle.length % 7; d = this.piu(d, 1)) celle.push(d);
    const durata = m => m >= 60 ? Math.floor(m / 60) + 'h' + (m % 60 ? String(m % 60).padStart(2, '0') : '') : m + '′';
    return this.barraData() + `
      <div class="ag-cal-barra">
        <span><i class="ag-cal-leg inc"></i> incontri</span> <span><i class="ag-cal-leg app"></i> appuntamenti, sopralluoghi</span>
        <span><i class="ag-cal-leg slot"></i> fascia riservata</span>
        <span><i class="ag-cal-leg lib"></i> ore libere nelle fasce di lavoro</span>
        <span style="color:var(--tenue)">Clic su un giorno per aprirlo.</span></div>
      ${this.calFiltri()}
      <div class="ag-mese" onwheel="Agenda.gestisciSwipe(event)">
        ${['Lun','Mar','Mer','Gio','Ven','Sab','Dom'].map(n => `<div class="ag-mese-t">${n}</div>`).join('')}
        ${celle.map(d => {
          const lav = d.getDay() >= 1 && d.getDay() <= 5 ? C.ORARI : [];
          const tutti = this.del(d, false, true).filter(o => o.v.ora && this.calVisibile(o.v)).map(o => {
            const s = this.minuti(o.v.ora);
            return {o, s, e: s + Math.max(15, o.v.durata || 30), k: this.tipoCal(o.v)};
          }).sort((a,b) => a.s - b.s);
          const app = tutti.filter(x => x.k === 'app'), slot = tutti.filter(x => x.k === 'slot');
          const altri = tutti.length - app.length - slot.length;
          const lib = this.liberi(lav, tutti).reduce((t,[a,b]) => t + b - a, 0);
          return `<div class="ag-mese-g ${d.getMonth() !== g.getMonth() ? 'fuori' : ''} ${this.ymd(d) === oggi ? 'oggi' : ''} ${lav.length ? '' : 'festa'}"
              onclick="Agenda.calScala='giorno';Agenda.giorno=Agenda.daYmd('${this.ymd(d)}');Agenda.ridisegna()">
            <b>${d.getDate()}</b>
            ${app.map(x => `<div class="ag-mese-app" title="${U.esc(x.o.v.t)}">${this.hhmm(x.s)} ${U.esc(x.o.v.t.replace(/^appuntamento\s*[—-]\s*/i, ''))}</div>`).join('')}
            ${slot.map(x => `<div class="ag-mese-slot">${this.hhmm(x.s)} ${U.esc(x.o.v.t.replace(/^blocco\s*/i, ''))}</div>`).join('')}
            ${altri ? `<div class="ag-mese-altri">+${altri} impegn${altri === 1 ? 'o' : 'i'}</div>` : ''}
            ${lav.length ? `<div class="ag-mese-lib ${lib ? '' : 'pieno'}">${lib ? 'libero ' + durata(lib) : 'pieno'}</div>` : ''}
          </div>`;
        }).join('')}
      </div>`;
  },

  nuovoDaCalendario(ev, data){
    if(ev.target.closest('.ag-cal-ev')) return;
    const C = this.CAL, r = ev.currentTarget.getBoundingClientRect();
    const m = C.INI + Math.round((ev.clientY - r.top) / C.PPM / 15) * 15;
    this.editor(undefined, '', data, this.hhmm(Math.max(C.INI, Math.min(C.FIN - 15, m))));
  },

  /* ------------------------------------------------------- tragitti */
  async caricaTragittiCalendario(giorniIso){
    for(const g of giorniIso){
      const el = document.getElementById('ag-tra-' + g);
      if(!el) continue;
      const conLuogo = this.del(this.daYmd(g)).filter(o => o.v.ora && o.v.luogo);
      if(conLuogo.length < 2){ el.innerHTML = ''; continue; }
      el.innerHTML = '<span class="ag-tra-voce">…</span>';
      let r;
      try { r = await API.get('/percorsi/giornata?data=' + g + '&modo=DRIVE'); }
      catch(e){ el.innerHTML = ''; continue; }
      if(!document.getElementById('ag-tra-' + g)) continue;   // hai cambiato vista nel frattempo
      if(!r || !r.tragitti || !r.tragitti.length){ el.innerHTML = ''; continue; }
      el.innerHTML = r.tragitti.map(t => t.errore
        ? `<span class="ag-tra-err" title="Percorso non trovato">${U.esc(t.da)} → ${U.esc(t.a)}: n/d</span>`
        : `<span class="ag-tra-voce" title="${t.km} km${t.tempoReale ? ' · tempo reale' : ' · stima (traffico non prevedibile per questa data)'}">
             🚗 ${t.minuti}′ ${U.esc(t.da)} → ${U.esc(t.a)}${!t.tempoReale ? ' ~' : ''}</span>`
      ).join('');
    }
  },

  /* origine automatica per il tragitto: l'ultima tappa con luogo prima di
     questa nella stessa giornata, altrimenti il primo luogo di tipo "casa" */
  trovaOrigineTragitto(vCorrente){
    if(vCorrente.tipo === 'una' && vCorrente.data){
      const prima = this.del(this.daYmd(vCorrente.data))
        .filter(o => o.v.id !== vCorrente.id && o.v.ora && o.v.luogo && o.v.ora < (vCorrente.ora || '99:99'))
        .sort((a, b) => b.v.ora.localeCompare(a.v.ora))[0];
      if(prima) return {id: prima.v.luogo, nome: this.luogoDi(prima.v).nome};
    }
    const casa = this.dati.luoghi.find(l => l.tipo === 'casa') || this.dati.luoghi.find(l => l.tipo === 'sede');
    return casa ? {id: casa.id, nome: casa.nome} : null;
  },

  async calcolaTragittoEditor(){
    const box = document.getElementById('ag-tra-esito');
    const luogoId = document.getElementById('ag-luogo').value;
    if(!luogoId) return;
    const x = this.inModifica || {};
    const origine = this._origineTragitto || this.trovaOrigineTragitto(
      Object.assign({}, x, {data: document.getElementById('ag-data') ? document.getElementById('ag-data').value : x.data,
                             ora: document.getElementById('ag-ora').value}));
    if(!origine){
      box.innerHTML = '<span class="aiuto">Nessun punto di partenza noto: aggiungi «Casa» tra i tuoi luoghi, o usa la posizione.</span>';
      return;
    }
    box.innerHTML = '<span class="filo"></span> calcolo…';
    const data = document.getElementById('ag-data') ? document.getElementById('ag-data').value : '';
    const ora = document.getElementById('ag-ora').value;
    const origineParam = typeof origine.id === 'object' ? 'gps:' + origine.id.lat + ',' + origine.id.lng : origine.id;
    const q = new URLSearchParams({origine: origineParam, destinazione: luogoId, modo: 'DRIVE', data, ora});
    let r; try { r = await API.get('/percorsi/calcola?' + q.toString()); } catch(e){ r = {errore: 'server non raggiungibile'}; }
    if(r.errore){ box.innerHTML = '<span style="color:var(--err)">' + U.esc(r.errore) + '</span>'; return; }
    box.innerHTML = `Da <strong>${U.esc(origine.nome)}</strong>: 🚗 <strong>${r.minuti}′</strong> · ${r.km} km` +
      (r.tempoReale ? ' <span class="tag attivo">tempo reale</span>'
                    : ' <span class="tag semiattivo">stima</span>');
  },

  usaPosizioneGps(){
    if(!navigator.geolocation) return avviso('Il browser non supporta la posizione', 'err');
    avviso('Cerco la tua posizione…');
    navigator.geolocation.getCurrentPosition(pos => {
      this._origineTragitto = {id: {lat: pos.coords.latitude, lng: pos.coords.longitude}, nome: 'la tua posizione'};
      this.calcolaTragittoEditor();
    }, () => avviso('Posizione non disponibile: controlla i permessi del browser', 'err'), {timeout: 8000});
  },

  /* ------------------------------------------------------------- mappa */
  mpLuoghi:true, mpStudi:true, studi:null, mappa:null, _ch:undefined, gmFallito:false,
  AG_COLORI:{casa:'#0A2A66', sede:'#d8a70f', condominio:'#c0392b', studio:'#159c62', luogo:'#5b6880'},

  vMappa(){
    setTimeout(() => this.disegnaMappa(), 0);
    const leg = [['casa','Casa'],['sede','Sedi'],['condominio','Condomini'],['studio','Studi amministratori'],['luogo','Altri luoghi']];
    return `<div class="ag-mappa-barra">
        <label><input type="checkbox" ${this.mpLuoghi ? 'checked' : ''}
          onchange="Agenda.mpLuoghi=this.checked;Agenda.disegnaMappa()"> I miei luoghi (${this.dati.luoghi.length})</label>
        <label><input type="checkbox" ${this.mpStudi ? 'checked' : ''}
          onchange="Agenda.mpStudi=this.checked;Agenda.disegnaMappa()"> Studi di amministratori trovati su Google Maps</label>
        <span id="mp-stato" style="color:var(--tenue);font-size:13px"></span>
      </div>
      <div id="ag-mappa" class="ag-mappa"></div>
      <div class="ag-legenda">${leg.map(([k,n]) => `<span><i style="background:${this.AG_COLORI[k]}"></i>${n}</span>`).join('')}</div>
      <p style="color:var(--tenue);font-size:13px">Clic su un punto: indirizzo, telefono, link a Google Maps.
        Dagli studi trovati su Maps puoi salvarli tra i tuoi luoghi o creare subito un impegno lì.
        I clienti e i condomini compariranno qui quando avranno il loro luogo.</p>`;
  },

  caricaRisorsa(tipo, url){
    return new Promise((ok, ko) => {
      const el = document.createElement(tipo === 'css' ? 'link' : 'script');
      if(tipo === 'css'){ el.rel = 'stylesheet'; el.href = url; ok(); }
      else { el.src = url; el.onload = ok; el.onerror = ko; }
      document.head.appendChild(el);
    });
  },
  async caricaLeaflet(){
    if(window.L) return;
    await this.caricaRisorsa('css', 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css');
    await this.caricaRisorsa('js', 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js');
  },
  async chiaveGoogle(){
    if(this._ch === undefined){
      try { this._ch = (await API.get('/mappa/chiave')).chiave || ''; } catch(e){ this._ch = ''; }
    }
    return this._ch;
  },
  caricaGoogle(chiave){
    if(window.google && google.maps) return Promise.resolve();
    return new Promise(ok => {
      window.Agenda_gmPronto = () => ok();
      window.gm_authFailure = () => {
        Agenda.gmFallito = true;
        avviso('Google Maps ha rifiutato la chiave (API non abilitata o restrizioni errate): uso OpenStreetMap', 'err');
        Agenda.disegnaMappa();
      };
      const s = document.createElement('script');
      s.src = 'https://maps.googleapis.com/maps/api/js?key=' + encodeURIComponent(chiave) +
              '&callback=Agenda_gmPronto&loading=async&language=it&region=IT';
      s.async = true; s.onerror = () => { this.gmFallito = true; ok(); };
      document.head.appendChild(s);
    });
  },

  schedaPunto(p){
    const maps = p.maps || ('https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(p.indirizzo) +
                            (p.placeId ? '&query_place_id=' + encodeURIComponent(p.placeId) : ''));
    return `<div style="font-size:13px;line-height:1.45;max-width:260px">
      <strong>${U.esc(p.nome)}</strong><br>${U.esc(p.indirizzo || '')}
      ${p.telefono ? '<br>☎ ' + U.esc(p.telefono) : ''}
      ${p.quartiere ? '<br><span style="color:#5b6880">' + U.esc(p.quartiere) + '</span>' : ''}
      <br><a href="${U.esc(maps)}" target="_blank" rel="noopener">Apri in Google Maps</a>
      <div style="margin-top:6px;display:flex;gap:6px;flex-wrap:wrap">
        ${p.mio ? `<button class="b piccolo" onclick="Agenda.editor(undefined,'${p.id}')">+ Impegno qui</button>`
                : `<button class="b piccolo" onclick="Agenda.salvaLuogoDaMappa('${U.esc(p.placeId)}')">Salva tra i miei luoghi</button>`}
      </div></div>`;
  },

  async disegnaMappa(){
    const el = document.getElementById('ag-mappa');
    if(!el) return;
    const stato = document.getElementById('mp-stato');
    const punti = [];
    if(this.mpLuoghi) this.dati.luoghi.forEach(l => {
      if(l.lat != null) punti.push(Object.assign({}, l, {mio:true, tipo: this.AG_COLORI[l.tipo] ? l.tipo : 'luogo'}));
    });
    if(this.mpStudi){
      if(!this.studi){
        if(stato) stato.textContent = 'carico gli studi…';
        try { this.studi = (await API.get('/mappa/punti')).punti || []; } catch(e){ this.studi = []; }
      }
      const miei = new Set(this.dati.luoghi.map(l => l.placeId));
      this.studi.forEach(s => { if(!miei.has(s.placeId)) punti.push(Object.assign({}, s, {tipo:'studio'})); });
    }
    const chiave = await this.chiaveGoogle();
    let motore = 'OpenStreetMap';
    if(chiave && !this.gmFallito){
      await this.caricaGoogle(chiave);
      if(window.google && google.maps && !this.gmFallito){ this.mappaGoogle(el, punti); motore = 'Google Maps'; }
    }
    if(motore !== 'Google Maps'){
      try { await this.caricaLeaflet(); } catch(e){ el.innerHTML = '<div class="vuoto-msg">Mappa non caricata: serve la connessione a internet.</div>'; return; }
      this.mappaLeaflet(el, punti);
    }
    if(stato) stato.textContent = punti.length + ' punti · ' + motore +
      (motore === 'OpenStreetMap' ? ' (Google Maps si attiva con la chiave in Impostazioni)' : '');
  },

  mappaLeaflet(el, punti){
    if(this.mappa && this.mappa.remove) try { this.mappa.remove(); } catch(e){}
    el.innerHTML = '';
    const m = L.map(el).setView([40.85, 14.25], 12);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
      {maxZoom:19, attribution:'© OpenStreetMap'}).addTo(m);
    const g = L.featureGroup(punti.map(p => L.circleMarker([p.lat, p.lng], {
      radius: p.mio ? 9 : 6, color:'#fff', weight:2, fillColor:this.AG_COLORI[p.tipo], fillOpacity:.92
    }).bindPopup(this.schedaPunto(p)))).addTo(m);
    if(punti.length) m.fitBounds(g.getBounds().pad(0.08));
    this.mappa = m;
  },

  mappaGoogle(el, punti){
    el.innerHTML = '';
    const m = new google.maps.Map(el, {center:{lat:40.85, lng:14.25}, zoom:12,
      mapTypeControl:true, streetViewControl:true, fullscreenControl:true});
    const info = new google.maps.InfoWindow(), b = new google.maps.LatLngBounds();
    punti.forEach(p => {
      const mk = new google.maps.Marker({position:{lat:p.lat, lng:p.lng}, map:m, title:p.nome,
        icon:{path:google.maps.SymbolPath.CIRCLE, scale:p.mio ? 9 : 6, fillColor:this.AG_COLORI[p.tipo],
              fillOpacity:.95, strokeColor:'#fff', strokeWeight:2}});
      mk.addListener('click', () => { info.setContent(this.schedaPunto(p)); info.open({anchor:mk, map:m}); });
      b.extend(mk.getPosition());
    });
    if(punti.length) m.fitBounds(b);
    this.mappa = m;
  },

  salvaLuogoDaMappa(placeId){
    const s = (this.studi || []).find(x => x.placeId === placeId);
    if(!s || this.dati.luoghi.some(l => l.placeId === placeId)) return;
    this.dati.luoghi.push({id:'pl-' + placeId.slice(-12), nome:s.nome, tipo:'studio', indirizzo:s.indirizzo,
      lat:s.lat, lng:s.lng, placeId, maps:s.maps, telefono:s.telefono, quartiere:s.quartiere});
    this.salva(); this.disegnaMappa();
    avviso('«' + s.nome + '» salvato tra i tuoi luoghi', 'ok');
  },

  vSettimana(){
    const oggi = this.ymd(new Date());
    return this.barraData() + `<div class="ag-settimana" onwheel="Agenda.gestisciSwipe(event)">${this.giorni().map(d => `
      <div class="ag-giorno ${this.ymd(d) === oggi ? 'oggi' : ''}">
        <h4>${this.breve(d)}</h4>${this.ricDel(d).map(e => Ricorrenze.riga(e, false)).join('')}${this.del(d).map(o => this.voce(o, false)).join('')}${this.pagDel(d).map(p => this.vocePag(p, false)).join('')}</div>`).join('')}
      </div>`;
  },

  /* ------------------------------------------------ pagamenti in agenda */
  // Voci calcolate dalla sezione Pagamenti: non si salvano in agenda.json e non vanno
  // su Google Calendar. Si ricalcolano a ogni apertura, quindi sono sempre aggiornate.
  async caricaPag(){
    this.pag = [];
    if(!STATO.online) return;
    try {
      const s = await API.get('/pagamenti');
      if(s && s.contratti){ this.pagStato = s; this.pag = this.pagVoci(s); }
    } catch(e){}
  },

  pagVoci(s){
    const oggi = this.ymd(new Date()), out = [];
    const attivi = s.solleciti.filter(x => !x.blocco);
    const conSollecito = new Set(attivi.map(x => x.fatturaId));
    attivi.forEach(x => out.push({id:'ps-' + x.fatturaId, tipo:'sollecito', q:1,
      data: x.dovutoIl < oggi ? oggi : x.dovutoIl, fatturaId:x.fatturaId, contrattoId:x.contrattoId,
      auto: x.modo === 'automatico', t: x.n + '° sollecito (' + x.livello + ') — ' + x.cliente,
      dett: 'fattura n. ' + x.numero + ' · ' + U.euro(x.residuo) + (x.giorniRitardo ? ' · ' + x.giorniRitardo + ' gg di ritardo' : '')}));
    s.fatture.filter(f => f.stato !== 'pagata').forEach(f => {
      const scaduta = f.scadenza < oggi, promessaValida = f.promessa && f.promessa >= oggi;
      // una fattura scaduta compare una volta sola: come sollecito se ce n'è uno da fare,
      // come promessa (nel suo giorno) se il cliente ha promesso una data
      if(!scaduta || (!conSollecito.has(f.id) && !promessaValida))
        out.push({id:'pf-' + f.id, tipo:'scadenza', q: scaduta || f.stato === 'in_scadenza' ? 1 : 2,
          data: scaduta ? oggi : f.scadenza, fatturaId:f.id, contrattoId:f.contrattoId,
          t: (scaduta ? 'Fattura scaduta' : 'Scade la fattura') + ' n. ' + f.numero + ' — ' + f.cliente,
          dett: U.euro(f.residuo) + (scaduta ? ' · ' + f.giorniRitardo + ' gg' : '') + (f.stato === 'contestata' ? ' · contestata' : '')});
      if(f.promessa && f.promessa >= oggi)
        out.push({id:'pp-' + f.id, tipo:'promessa', q:1, data:f.promessa, fatturaId:f.id, contrattoId:f.contrattoId,
          t: 'Verifica il pagamento promesso — ' + f.cliente, dett: 'fattura n. ' + f.numero + ' · ' + U.euro(f.residuo)});
    });
    s.contratti.forEach(c => (c.rate || []).forEach(r => {
      if(r.stato === 'da_fatturare')
        out.push({id:'pr-' + r.id, tipo:'rata', q:2, data:oggi, contrattoId:c.id,
          t: 'Chiedi la fattura: ' + (r.descrizione || 'rata') + ' — ' + c.cliente, dett: U.euro(r.importoCalcolato)});
      else if(r.stato === 'futura' && r.dataPrevista)
        out.push({id:'pr-' + r.id, tipo:'rata', q:2, data:r.dataPrevista, contrattoId:c.id,
          t: 'Rata prevista: ' + (r.descrizione || 'rata') + ' — ' + c.cliente, dett: U.euro(r.importoCalcolato)});
    }));
    return out;
  },

  /* ricorrenze dei clienti (compleanni, onomastici): stesso principio, voci calcolate */
  async caricaRic(){ await Ricorrenze.carica(); },
  ricDel(d){ return Ricorrenze.eventi(d); },
  chipRic(e){
    return `<div class="ag-cal-tutto ag-ric ${e.fatto ? 'fatta' : ''}" title="${U.esc(Ricorrenze.testo(e))}"
      onclick="event.stopPropagation();Agenda.vai('ricorrenze')">${RIC_TIPI[e.tipo][0]} ${U.esc(e.nome)}</div>`;
  },

  pagDel(d){
    const s = this.ymd(d);
    return (this.pag || []).filter(p => p.data === s).sort((a, b) => a.q - b.q);
  },

  chipPag(p){
    return `<div class="ag-cal-tutto ag-pag" title="${U.esc(p.t + (p.dett ? ' · ' + p.dett : ''))}"
      onclick="event.stopPropagation();Agenda.apriPag('${p.id}')">€ ${U.esc(p.t)}</div>`;
  },

  vocePag(p, conData){
    const icona = {sollecito:'✉️', scadenza:'€', promessa:'🤝', rata:'🧾'}[p.tipo] || '€';
    return `<div class="ag-voce ag-pag q${p.q}">
      <span class="ag-pag-ico">${icona}</span>
      <div class="corpo" onclick="Agenda.apriPag('${p.id}')">${U.esc(p.t)}
        <small>${conData ? this.breve(this.daYmd(p.data)) + ' · ' : ''}${U.esc(p.dett || '')}
          <span class="tag neutro">pagamenti</span>${p.auto ? ' <span title="Parte da solo se gli invii automatici sono accesi">🤖</span>' : ''}</small>
      </div>
      ${p.tipo === 'sollecito' ? `<button class="b piccolo" onclick="Agenda.apriPag('${p.id}','sollecito')">Prepara</button>` :
        p.fatturaId ? `<button class="b fantasma piccolo" onclick="Agenda.apriPag('${p.id}','pagamento')">Pagamento</button>` : ''}
    </div>`;
  },

  apriPag(id, azione){
    const p = (this.pag || []).find(x => x.id === id);
    if(!p) return;
    Pagamenti.s = this.pagStato;
    if(azione === 'sollecito') return Pagamenti.modaleSollecito(p.fatturaId);
    if(azione === 'pagamento') return Pagamenti.modalePagamento(p.contrattoId, p.fatturaId);
    Pagamenti.apri(p.contrattoId);
  },

  vPagamenti(){
    if(!this.pagStato) return '<div class="vuoto-msg">La sezione Pagamenti non risponde: riavvia server.py.</div>';
    const oggi = new Date(), o = this.ymd(oggi), lim = this.ymd(this.piu(oggi, 30));
    const prossimi = this.pag.filter(p => p.data > o && p.data <= lim)
      .sort((a, b) => a.data.localeCompare(b.data) || a.q - b.q);
    const giorni = [...new Set(prossimi.map(p => p.data))];
    return `
      <p style="color:var(--tenue);font-size:14px;margin-top:0">Solleciti, scadenze, promesse e rate della sezione
        <a href="#" onclick="vaiA('pagamenti');return false">Pagamenti</a>. Compaiono anche nel calendario, nella
        matrice e nella settimana, accanto agli impegni dei sottoprodotti; si aggiornano da sole e non vanno su Google.</p>
      <h2>Oggi</h2>
      ${this.pagDel(oggi).map(p => this.vocePag(p, false)).join('') || '<div class="vuoto-msg">Niente da fare oggi sui pagamenti.</div>'}
      <h2>Prossimi 30 giorni</h2>
      ${giorni.map(g => `<h4 class="ag-pag-giorno">${this.breve(this.daYmd(g))}</h4>` +
        prossimi.filter(p => p.data === g).map(p => this.vocePag(p, false)).join('')).join('') ||
        '<div class="vuoto-msg">Nessuna scadenza nei prossimi 30 giorni.</div>'}`;
  },

  quando(v){
    if(v.tipo === 'una') return U.data(v.data) + (v.scadenza ? '<br><small>entro ' + U.data(v.scadenza) + '</small>' : '');
    if(v.tipo === 'settimanale') return 'ogni ' + (v.giorni || []).map(g => AG_GG[g]).join(', ');
    return 'ogni mese, giorno ' + v.giorno;
  },

  vCatalogo(){
    const righe = this.dati.voci.slice().sort((a,b) => a.q - b.q || a.area.localeCompare(b.area));
    return `<div class="azioni" style="margin-top:0">
        <strong style="align-self:center">${righe.length} attività</strong>
        <span style="flex:1"></span>
        <button class="b piccolo" onclick="Agenda.ricaricaCatalogo()">Ripristina le attività del mansionario</button>
      </div>
      <div class="tab-scroll"><table class="tabdati"><thead><tr>
        <th>Q</th><th>Attività</th><th>Area</th><th>Quando</th><th>Ora</th><th>Avviso</th>
      </tr></thead><tbody>${righe.map(v => `<tr style="cursor:pointer" onclick="Agenda.editor('${v.id}')">
        <td><span class="ag-pill q${v.q}">Q${v.q}</span></td>
        <td>${U.esc(v.t)}${v.nota ? '<br><small style="color:var(--tenue)">' + U.esc(v.nota) + '</small>' : ''}</td>
        <td>${U.esc(v.area)}</td><td>${this.quando(v)}</td><td>${v.ora || ''}</td>
        <td>${v.avviso ? v.avviso + '′' : ''}</td></tr>`).join('')}</tbody></table></div>`;
  },

  /* -------------------------------------------------------- guida visiva */
  // usa le stesse classi CSS della dashboard vera: non sono screenshot, sono
  // gli identici elementi che vedi nelle altre schede, per esempio.
  vGuida(){
    const sez = (tit, corpo) => `<h2 style="margin-top:34px">${tit}</h2>${corpo}`;
    return `
      <p class="occhiello">Come si usa l'Agenda, con esempi veri: ogni riquadro qui sotto è
      esattamente l'elemento che trovi nelle altre schede, non un disegno. Guida completa e
      testuale: <em>Note di lavoro → TUTORIAL-AGENDA.md</em>.</p>

      ${sez('1. I quattro quadranti', `
        <p>Ogni impegno ha due spunte — <strong>Importante</strong> e <strong>Urgente</strong> —
        e il quadrante si calcola da solo:</p>
        <div class="griglia g2" style="max-width:640px">
          <div class="scheda" style="border-left:4px solid var(--err)"><span class="ag-pill q1">Q1</span>
            <strong> Fai subito</strong><br><small style="color:var(--tenue)">Importante + Urgente — scade entro 72 ore</small></div>
          <div class="scheda" style="border-left:4px solid var(--ok)"><span class="ag-pill q2">Q2</span>
            <strong> Pianifica</strong><br><small style="color:var(--tenue)">Importante, non urgente — la maggior parte del lavoro</small></div>
          <div class="scheda" style="border-left:4px solid var(--att)"><span class="ag-pill q3">Q3</span>
            <strong> Delega / raggruppa</strong><br><small style="color:var(--tenue)">Urgente, non importante</small></div>
          <div class="scheda" style="border-left:4px solid var(--tenue)"><span class="ag-pill q4">Q4</span>
            <strong> Elimina</strong><br><small style="color:var(--tenue)">Né urgente né importante</small></div>
        </div>`)}

      ${sez('2. Come si legge una voce', `
        <p>Questa è una voce vera, con tutte le etichette che può avere:</p>
        <div style="max-width:520px">
          <div class="ag-voce q2">
            <input type="checkbox" disabled>
            <div class="corpo">Sopralluogo Cond. Via Toledo 12
              <small>11:00 · 30′ <span class="tag neutro">Cantiere</span>
                <a class="ag-luogo" href="#" onclick="return false">📍 Cond. Via Toledo 12</a>
                <span class="tag semiattivo">entro 13 set · 2 gg</span> <span title="ricorrente">↻</span></small>
            </div>
          </div>
        </div>
        <table class="tabdati" style="margin-top:10px;max-width:520px"><tbody>
          <tr><td><span class="tag neutro">Area</span></td><td>Commerciale, Incassi, Cantiere, Report…</td></tr>
          <tr><td><a class="ag-luogo" href="#" onclick="return false">📍 Nome</a></td><td>Il luogo, preso da Google Maps: clic per aprire il navigatore</td></tr>
          <tr><td><span class="tag semiattivo">entro… · N gg</span></td><td>La data limite: sotto le 72 ore diventa urgente da sola</td></tr>
          <tr><td>↻</td><td>Si ripete (ogni settimana o ogni mese)</td></tr>
        </tbody></table>`)}

      ${sez('3. Le viste', `
        <p><strong>Matrice</strong> — i quadranti, a griglia o in elenco:</p>
        <div class="ag-matrice" style="max-width:640px">
          <section class="ag-q q1" style="min-height:0"><h3>Q1 — Fai subito</h3><div class="sotto">esempio</div>
            <div class="ag-voce q1"><input type="checkbox" disabled><div class="corpo">Consegna preventivo</div></div></section>
          <section class="ag-q q2" style="min-height:0"><h3>Q2 — Pianifica</h3><div class="sotto">esempio</div>
            <div class="ag-voce q2"><input type="checkbox" disabled><div class="corpo">Blocco sopralluoghi</div></div></section>
        </div>
        <p style="margin-top:14px"><strong>Calendario</strong> — la settimana a orario, come Google Calendar,
        con le fasce di lavoro evidenziate e i tragitti tra le tappe:</p>
        <div style="position:relative;height:70px;max-width:300px;background:linear-gradient(rgba(21,156,98,.07) 0 100%);
             border:1px solid var(--bordo);border-radius:8px;overflow:hidden">
          <div class="ag-cal-ev q1" style="top:6px;left:4px;width:44%;height:26px">
            <b>09:30–10:30</b> Riunione</div>
          <div class="ag-cal-ev q2" style="top:38px;left:4px;width:44%;height:26px">
            <b>11:00–13:00</b> Sopralluoghi</div>
        </div>
        <div class="ag-cal-tra" style="margin-top:6px;max-width:300px">
          <span class="ag-tra-voce">🚗 14′ Riunione → Sopralluoghi</span></div>`)}

      ${sez('4. Arretrati, chiusura e archivio', `
        <p>Ogni attività scaduta e non chiusa si accumula da sola tra gli <strong>Arretrati</strong>.
        Si chiude sempre con un esito:</p>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <span class="tag attivo">fatto</span><span class="tag inattivo">non fatto</span>
          <span class="tag potenziale">annullato</span><span class="tag semiattivo">riprogrammato</span>
        </div>
        <p style="margin-top:8px">Fatto tranne <em>fatto</em>, la nota è <strong>obbligatoria</strong>:
        perché non è stata fatta? Tutto quello che chiudi finisce nell'<strong>Archivio</strong>, cercabile.</p>`)}

      ${sez('5. Luoghi, Mappa e tragitti', `
        <p>Nella scheda di un impegno il campo <strong>Luogo</strong> cerca direttamente su Google Maps:</p>
        <div class="ag-luogo-chip" style="max-width:480px">📍 <b>Cond. Via Toledo 12</b>
          <span style="color:var(--tenue)">Via Toledo, 12, 80134 Napoli NA</span>
          <a href="#" onclick="return false">Apri in Google Maps</a></div>
        <p style="margin-top:10px">Scelto, resta salvato e compare sulla <strong>Mappa</strong> con tutti gli
        altri luoghi e gli studi di amministratori già trovati. Il pulsante
        <span class="ag-pill q2" style="background:var(--blu)">🚗</span> <strong>Calcola il tragitto</strong>
        dà minuti e km dall'ultima tappa, dicendo sempre se è tempo reale o una stima.</p>`)}

      ${sez('6. Google Calendar, Tasks, Gmail e Drive', `
        <p>Con <strong>↻ Sincronizza con Google</strong> ogni impegno diventa un evento reale sul calendario
        <em>Realized S.r.l.</em> e un task nella lista omonima — o si aggiornano da soli dopo ogni salvataggio,
        se lasci attive le spunte in Impostazioni.</p>
        <div class="box blu"><p><strong>✉️ Recap di domani</strong> — manda via mail a te stesso il riepilogo
        della giornata dopo, in automatico dalle 19:30 se la dashboard resta aperta.<br>
        <strong>✉️ Messaggio di conferma</strong>, nella scheda dell'impegno — bozza o invio, sempre con un
        clic tuo: non parte mai nulla da solo verso un cliente.</p></div>`)}

      ${sez('7. Chiedere a VgdV', `
        <p>L'assistente (in basso a destra, o <code>⌘K</code>) ora legge anche l'Agenda vera — con Gemini
        come motore. Prova a chiedere:</p>
        <div class="griglia g2" style="max-width:640px">
          <div class="scheda">«Cosa ho in programma oggi?»</div>
          <div class="scheda">«Quante attività arretrate ho?»</div>
          <div class="scheda">«A che punto sono gli obiettivi del mese?»</div>
          <div class="scheda">«Aggiungimi un sopralluogo domani alle 10 in Via Chiaia 40»</div>
        </div>
        <p style="margin-top:10px">Per un nuovo impegno prepara solo una <strong>bozza</strong>: la vedi in
        chat con un pulsante «Apri e conferma nell'Agenda» — niente viene salvato senza che tu lo controlli
        e confermi tu stesso.</p>`)}
    `;
  },

  vObiettivi(){
    const oggi = U.oggi();
    return `<p>Allegato 2 del contratto: se nel periodo raggiungi tutti gli obiettivi, matura il fisso di
      <strong>1.000 € lordi</strong>. Inserisci i numeri reali man mano.</p>
      <div class="box giallo"><div class="tit">Da chiarire</div><p>Il contratto non dice se i numeri
      del Bimestre 1 valgono per l’intero bimestre o per ogni mese.</p></div>
      ${AG_PERIODI.map(p => {
        const sett = Math.max(1, Math.round((this.daYmd(p.al) - this.daYmd(p.dal)) / 6048e5));
        const inCorso = oggi >= p.dal && oggi <= p.al;
        return `<h3>${p.nome}${inCorso ? ' <span class="tag attivo">in corso</span>' : ''}</h3>
        <div class="tab-scroll"><table class="tabdati"><thead><tr><th>KPI</th><th class="num">Obiettivo</th>
          <th class="num">A settimana</th><th class="num">Fatto</th><th class="num">Mancano</th></tr></thead><tbody>
        ${AG_KPI.map((k,i) => {
          const fatto = Number((this.dati.kpi[p.k] || {})[i] || 0), manca = p.obiettivi[i] - fatto;
          const nn = this.kpiNomi(p, i);
          return `<tr><td>${k}${nn ? nn.riepilogo : ''}</td><td class="num">${p.obiettivi[i]}</td>
            <td class="num">${(p.obiettivi[i] / sett).toFixed(1)}</td>
            <td class="num"><input type="number" min="0" style="width:80px" value="${fatto || ''}"
              onchange="Agenda.kpi('${p.k}',${i},this.value)"></td>
            <td class="num">${manca > 0 ? '<span class="tag inattivo">' + manca + '</span>'
                                        : '<span class="tag attivo">✓</span>'}</td></tr>
            ${nn && nn.n ? `<tr class="ag-kpi-nomi"><td colspan="5"><details><summary>📋 ${nn.n} nomi registrati in VinS nel periodo${nn.n !== fatto ? ' (nella casella «Fatto» hai ' + fatto + ')' : ''}</summary>${nn.tabella}</details></td></tr>` : ''}`;
        }).join('')}</tbody></table></div>`;
      }).join('')}`;
  },

  /* v3.63.3 — i nomi dietro ogni KPI del periodo, presi da 📊 Settimane (fatti con data nel periodo) */
  kpiNomi(p, i){
    if(typeof Settimane === 'undefined') return null;
    if(!Settimane.d){
      if(!this._kpiCarico){ this._kpiCarico = true; API.get('/settimane').then(d => { Settimane.d = d; if(this.vista === 'obiettivi') this.ridisegna(); }); }
      return null;
    }
    const k = ['appuntamenti', 'incontri', 'richieste', 'sopralluoghi', 'preventivi'][i];
    const v = [];
    Settimane.d.settimane.forEach(w => (w.fatti[k] || []).forEach(x => { if(x && x.data && x.data >= p.dal && x.data <= p.al) v.push(x); }));
    return {n: v.length, riepilogo: '', tabella: v.length ? Settimane.tabella(v) : ''};
  },

  /* ----------------------------------------------------------- azioni */
  vai(v){ this.vista = v; this.ridisegna(); },
  /* v1.135.2 — ricerca nel cliente collegato: tutte le parole devono comparire (nome, studio, telefoni, email, città…) */
  filtraClienti(q){
    q = String(q || '').toLowerCase();
    const cifre = q.replace(/\D/g, ''), soloNumero = cifre.length >= 3 && !/[\p{L}]/u.test(q);
    const parole = soloNumero ? [] : q.replace(/[^\p{L}\p{N}@.+ ]/gu, ' ').split(/\s+/).filter(Boolean);
    const sel = document.getElementById('ag-cliente');
    let primo = null;
    [...sel.options].forEach(o => {
      if(!o.value) return;
      const ok = soloNumero ? o.dataset.chiavi.replace(/\D/g, '').includes(cifre)
               : parole.every(p => o.dataset.chiavi.includes(p) || o.dataset.chiavi.replace(/\s/g, '').includes(p));
      o.hidden = !ok;
      if(ok && !primo) primo = o;
    });
    if((parole.length || soloNumero) && primo && (!sel.selectedOptions[0] || sel.selectedOptions[0].hidden)) primo.selected = true;
  },
  sposta(n){
    const g = this.giorno || new Date();
    if(n !== 0 && this.vista === 'calendario' && this.calScala === 'mese'){
      this.giorno = new Date(g.getFullYear(), g.getMonth() + n, 1);
      return this.ridisegna();
    }
    const passo = this.vista === 'calendario' ? (this.calScala === 'giorno' ? 1 : 7)
                : (this.vista === 'settimana' || this.ampiezza === 'settimana') ? 7 : 1;
    this.giorno = n === 0 ? new Date() : this.piu(g, passo * n);
    this.ridisegna();
  },
  /* v1.133.0 — frecce ai lati del calendario: giorno, settimana o mese indietro/avanti (come ◀ ▶) */
  frecce(html){
    const cosa = this.vista === 'calendario' ? {giorno:'giorno', settimana:'settimana', mese:'mese'}[this.calScala]
               : this.vista === 'settimana' || this.ampiezza === 'settimana' ? 'settimana' : 'giorno';
    return `<div class="ag-nav">
      <button class="ag-freccia sx" onclick="Agenda.sposta(-1)" title="${cosa} precedente"><span>‹</span></button>
      <div class="ag-nav-c">${html}</div>
      <button class="ag-freccia dx" onclick="Agenda.sposta(1)" title="${cosa} successivo"><span>›</span></button></div>`;
  },

  /* swipe orizzontale a due dita sul trackpad: cambia giorno o settimana,
     come le frecce ◀ ▶. Solo se il gesto è chiaramente orizzontale, con un
     tempo minimo tra un cambio e l'altro perché un solo swipe genera molti
     eventi wheel in fila. */
  _swipeUltimo: 0,
  gestisciSwipe(ev){
    if(Math.abs(ev.deltaX) <= Math.abs(ev.deltaY) || Math.abs(ev.deltaX) < 12) return;
    ev.preventDefault();
    const ora = Date.now();
    if(ora - this._swipeUltimo < 450) return;
    this._swipeUltimo = ora;
    this.sposta(ev.deltaX > 0 ? 1 : -1);
  },
  /* ------------- avanzamento dei sottoprodotti: settimana (2 righe) e mese (1 riga) -------------
     Obiettivi settimanali del mansionario (10-10-10). Il mese è l'obiettivo settimanale
     ripartito sui giorni lavorativi. «Atteso a oggi» = quanto dovresti aver fatto a questo punto:
     sotto il 70% insisti, sopra il 110% puoi spostare energia altrove. */
  SP_BREVE:{telefonateNuovi:'Tel. nuovi', appuntamentiNuovi:'Appunt.', incontriNuovi:'Incontri nuovi', telefonateClienti:'Tel. clienti',
            incontriClienti:'Incontri clienti', richieste:'Richieste', ispezioni:'Sopralluoghi', preventivi:'Preventivi', chiusure:'Chiusure'},
  lavorativi(dal, al){ let n = 0; for(let d = new Date(dal); d <= al; d = this.piu(d, 1)) if(d.getDay() % 6) n++; return n; },
  async caricaAvanzamento(){
    const g = this.vista === 'matrice' && this.ampiezza === 'settimana' ? this.giorni()[3] : this.giorni()[0];
    const z = d => { const x = new Date(d); x.setHours(0, 0, 0, 0); return x; };
    const lun = z(this.lunedi(g)), dom = this.piu(lun, 6), mp = new Date(g.getFullYear(), g.getMonth(), 1), mu = new Date(g.getFullYear(), g.getMonth() + 1, 0);
    const dal = this.ymd(lun < mp ? lun : mp), al = this.ymd(dom > mu ? dom : mu);
    let eventi = [];
    try { eventi = (await API.get('/albert/sottoprodotti?dal=' + dal + '&al=' + al)).eventi || []; } catch(e){ this.avanz = null; return; }
    const conta = (a, b) => { const n = {}; eventi.forEach(e => { if(e.data >= this.ymd(a) && e.data <= this.ymd(b)) (e.sottoprodotti || []).forEach(k => n[k] = (n[k] || 0) + ((e.conteggi || {})[k] || 1)); }); return n; };
    const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
    const trasc = (a, b) => oggi < a ? 0 : this.lavorativi(a, oggi < b ? oggi : b);
    this.avanz = {lun, dom, mp, mu, sett:conta(lun, dom), mese:conta(mp, mu),
                  ts:trasc(lun, z(this.piu(lun, 4))), tm:trasc(mp, mu), totM:this.lavorativi(mp, mu)};
  },
  avanzamentoHtml(){
    const a = this.avanz;
    if(!a) return '';
    const ks = Object.keys(REGOLE.obiettivi), R = REGOLE.obiettivi;
    const stato = (p, atteso) => atteso <= 0 ? 'ok' : p / atteso < .7 ? 'no' : p / atteso > 1.1 ? 'su' : 'ok';
    const mesi = ['gennaio','febbraio','marzo','aprile','maggio','giugno','luglio','agosto','settembre','ottobre','novembre','dicembre'];
    const riga = (titolo, celle) => `<tr><th class="ag-av-t">${titolo}</th>${celle.join('')}</tr>`;
    const r1 = ks.map(k => { const p = a.sett[k] || 0, m = R[k].meta;
      return `<td><b>${p}</b><small> / ${m}</small><i class="ag-av-b"><u style="width:${Math.min(100, Math.round(100 * p / m))}%"></u></i></td>`; });
    const r2 = ks.map(k => { const p = a.sett[k] || 0, att = Math.round(R[k].meta * a.ts / 5), d = p - att, st = stato(p, R[k].meta * a.ts / 5);
      return `<td class="ag-av-${st}"><b>${d > 0 ? '+' : d < 0 ? '−' : ''}${Math.abs(d)}</b><small> atteso ${att}</small><span>${{no:'insisti', ok:'in linea', su:'avanti'}[st]}</span></td>`; });
    const r3 = ks.map(k => { const p = a.mese[k] || 0, mt = Math.round(R[k].meta * a.totM / 5), prev = a.tm ? Math.round(p / a.tm * a.totM) : 0, st = stato(p, mt * a.tm / a.totM);
      return `<td class="ag-av-${st}"><b>${p}</b><small> / ${mt}</small><span>a fine mese ~${prev}</span></td>`; });
    return `<div class="ag-av"><table><thead><tr><th></th>${ks.map(k => `<th style="border-top-color:${(this.SP_COLORI[k] || {}).bg || '#ccc'}">${this.SP_BREVE[k] || R[k].nome}</th>`).join('')}</tr></thead><tbody>
      ${riga('Settimana ' + this.breve(a.lun).replace(/^\S+ /, '') + '–' + this.breve(a.dom).replace(/^\S+ /, '') + '<small>prodotti / obiettivo</small>', r1)}
      ${riga('Ritmo<small>scarto sull’atteso a oggi</small>', r2)}
      ${riga('Mese di ' + mesi[a.mp.getMonth()] + '<small>fornito / stimato</small>', r3)}</tbody></table>
      <p class="cl-origine">Obiettivi settimanali del mansionario (10-10-10); il mese li ripartisce sui ${a.totM} giorni lavorativi.
        <span class="ag-av-no">Rosso</span> = sotto il 70% del ritmo atteso: insisti · <span class="ag-av-su">verde</span> = oltre il 110%: puoi spostare energia altrove. <a href="#" onclick="RevisioneSp.apri();return false">Rivedi le schede →</a></p></div>`;
  },

  /* ------------------------------------------- mail settimanale al RA (solo bozza) */
  async mailRA(sett){
    modale('<h3>✉️ Mail al Responsabile d’Area</h3><p class="cl-origine">Preparo la bozza…</p>');
    let r;
    try { r = await API.get('/mail-ra' + (sett ? '?sett=' + sett : '')); } catch(e){ return modale('<h3>Mail al RA</h3><p>Server non raggiungibile.</p>'); }
    if(r.errore) return modale('<h3>Mail al RA</h3><p>' + U.esc(r.errore) + '</p>');
    const ora = new Date(), iso = d => { const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())); const g = t.getUTCDay() || 7; t.setUTCDate(t.getUTCDate() + 4 - g);
      const a = new Date(Date.UTC(t.getUTCFullYear(), 0, 1)); return t.getUTCFullYear() + '-W' + String(Math.ceil(((t - a) / 864e5 + 1) / 7)).padStart(2, '0'); };
    const corr = iso(ora), prec = iso(this.piu(ora, -7));
    modale(`<h3>✉️ Mail al Responsabile d’Area</h3>
      <p class="cl-origine">È una bozza: non parte da sola. Modificala come vuoi, poi crea la bozza in Gmail o copia il testo.</p>
      ${(r.avvisi || []).map(x => `<div class="box giallo"><p>⚠ ${U.esc(x)}</p></div>`).join('')}
      <div class="griglia g2">
        <div class="campo"><label>Settimana</label><select onchange="Agenda.mailRA(this.value)">
          <option value="${corr}" ${r.settimana === corr ? 'selected' : ''}>in corso (${corr})</option>
          <option value="${prec}" ${r.settimana === prec ? 'selected' : ''}>scorsa (${prec})</option></select></div>
        <div class="campo"><label>Destinatario (RA)</label><input type="email" id="ra-dest" value="${U.esc(r.destinatario || '')}"></div></div>
      <div class="campo"><label>Oggetto</label><input type="text" id="ra-ogg" value="${U.esc(r.oggetto)}"></div>
      <div class="campo"><label>Testo</label><textarea id="ra-corpo" style="min-height:360px;font-family:ui-monospace,Menlo,monospace;font-size:13px">${U.esc(r.corpo)}</textarea></div>
      <div class="azioni"><button class="b primario" onclick="Agenda.bozzaRA()">Crea bozza in Gmail</button>
        <button class="b" onclick="navigator.clipboard.writeText(document.getElementById('ra-corpo').value).then(()=>avviso('Testo copiato','ok'))">Copia il testo</button>
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  async bozzaRA(){
    const r = await API.post('/mail-ra/bozza', {destinatario:document.getElementById('ra-dest').value, oggetto:document.getElementById('ra-ogg').value,
      corpo:document.getElementById('ra-corpo').value});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Bozza creata in Gmail (vgdvignola): controllala e inviala tu', 'ok');
  },

  /* ---------------------------------------- giornata: da fare + fatto */
  async caricaGiornata(giorno){
    let rep = null;
    try { rep = (await API.get('/report-giornaliero?data=' + giorno)).report; } catch(e){}
    return {giorno, rep};
  },
  attiva(chiave, si){
    if(si) delete this.dati.disattivate[chiave]; else this.dati.disattivate[chiave] = U.oggi();
    this.salva(); this.ridisegna();
  },
  attivaSerie(id){
    const v = this.dati.voci.find(x => x.id === id);
    if(!v) return;
    if(v.attiva === false) delete v.attiva; else v.attiva = false;
    this.salva(); this.ridisegna();
  },
  rigaGiornata(o){
    const ch = this.dati.chiusure[o.chiave], fatta = !!this.dati.fatte[o.chiave] || !!ch;
    const occOff = !!this.dati.disattivate[o.chiave], serieOff = o.v.attiva === false, spenta = occOff || serieOff;
    return `<div class="ag-voce q${this.qDi(o)} ${fatta ? 'fatta' : ''} ${spenta ? 'ag-spenta' : ''}">
      <label class="ag-att" title="Spunta = attiva; togli la spunta per non farla contare (badge, promemoria, matrice)">
        <input type="checkbox" ${spenta ? '' : 'checked'} ${serieOff ? 'disabled' : ''} onchange="Agenda.attiva('${o.chiave}', this.checked)"> <span>attiva</span></label>
      <div class="corpo" onclick="Agenda.editor('${o.v.id}')">${U.esc(o.v.t)}
        <small>${o.v.ora || 'senza orario'}${o.v.durata ? ' · ' + o.v.durata + '′' : ''}
          <span class="tag neutro">${U.esc(o.v.area || '')}</span>
          ${fatta ? '<span class="tag attivo">fatta</span>' : ''}${serieOff ? '<span class="tag inattivo">serie disattivata</span>' : occOff ? '<span class="tag inattivo">disattivata oggi</span>' : ''}
          ${o.v.tipo !== 'una' ? '<span title="ricorrente">↻</span>' : ''}</small></div>
      ${o.v.tipo !== 'una' ? `<button class="b fantasma piccolo" onclick="event.stopPropagation();Agenda.attivaSerie('${o.v.id}')"
        title="Vale per tutte le occorrenze future">${serieOff ? 'Riattiva la serie' : 'Disattiva la serie'}</button>` : ''}</div>`;
  },
  pannelloGiornata(d, g){
    const giorno = this.ymd(d);
    if(!g || g.giorno !== giorno) return '';
    const voci = this.del(d, true).map(o => this.rigaGiornata(o)).join('');
    // azioni "da fare" scritte nelle note dei clienti per quel giorno
    const azioni = (STATO.clienti || []).flatMap(c => (typeof Clienti !== 'undefined' ? Clienti.azioniNote(c) : [])
      .filter(a => a.data === giorno && !a.fatto).map(a => ({c, a})));
    const daFare = voci + azioni.map(({c, a}) => `<div class="ag-voce q2"><div class="corpo" onclick="vaiA('clienti');setTimeout(()=>Clienti.apri('${c.id}'),80)">${U.esc(a.testo || 'Seguito')} — <b>${U.esc(c.nome)}</b>
        <small>${a.ora || 'senza orario'} · dalle note del cliente</small></div></div>`).join('');
    const r = g.rep, sez = (t, righe) => righe && righe.length ? `<h4>${t} (${righe.length})</h4><ul class="ag-rep">${righe.join('')}</ul>` : '';
    const fatto = !r ? '<p class="sotto">Report non disponibile: riavvia il server.</p>' :
      sez('Chiamate e contatti', r.contatti.map(x => `<li>${x.ore} <b>${U.esc(x.tipo)}</b> — ${U.esc(x.cliente)}${x.esito ? ' · ' + U.esc(x.esito) : ''}${x.testo ? '<br><small>' + U.esc(x.testo.slice(0, 160)) + '</small>' : ''}</li>`)) +
      sez('Esiti sui possibili clienti', r.esitiProspetti.map(x => `<li>${U.esc(x.nome)} — ${U.esc(x.esito)}${x.nota ? ' · ' + U.esc(x.nota) : ''}</li>`)) +
      sez('Pianificazioni fatte in giornata', r.azioniProgrammate.map(x => `<li>${U.esc(x.cliente)} — ${U.esc(x.testo || 'seguito')}${x.data ? ' <small>per il ' + x.data + (x.ora ? ' ' + x.ora : '') + '</small>' : ''}</li>`)
        .concat(r.recapProgrammati.map(x => `<li>Recap: ${U.esc(x.titolo)} <small>per il ${x.perIl}${x.fatto ? ' · fatto' : ''}</small></li>`))) +
      sez('Messaggi inviati', r.messaggiInviati.map(x => `<li>${x.ore} ${U.esc(x.canale)} → ${U.esc(x.contatto)}</li>`)) +
      sez('Messaggi ricevuti', r.messaggiRicevuti.map(x => `<li>${x.ore} ${U.esc(x.canale)} da ${U.esc(x.contatto)}</li>`)) +
      sez('Impegni chiusi', r.agendaChiusa.map(x => `<li>${U.esc(x.titolo)} <small>(${U.esc(x.esito)})</small></li>`)) +
      sez('Nuovi clienti', r.clientiNuovi.map(x => `<li>${U.esc(x.nome)}</li>`)) ||
      '<p class="sotto">Nessuna attività registrata per questo giorno.</p>';
    return `<div class="ag-giornata"><section><h3>Da fare · ${this.breve(d)}</h3>
        <p class="sotto">Togli la spunta «attiva» per far sparire un'attività dai conteggi e dai promemoria. Si può riattivare in ogni momento.</p>
        ${daFare || '<div class="sotto">Niente in programma.</div>'}</section>
      <section><h3>Fatto · report del giorno</h3>${fatto}
        <p><button class="b piccolo" onclick="navigator.clipboard.writeText(document.querySelector('.ag-giornata section:last-child').innerText).then(()=>avviso('Report copiato','ok'))">Copia</button></p></section></div>`;
  },

  segna(chiave, si){
    if(si) this.dati.fatte[chiave] = U.oggi(); else delete this.dati.fatte[chiave];
    this.salva(); this.ridisegna();
  },
  lascia(ev, q){
    ev.preventDefault();
    const v = this.dati.voci.find(x => x.id === ev.dataTransfer.getData('text'));
    if(!v || v.q === q) return;
    v.q = q; this.salva(); this.ridisegna();
    avviso('Spostata in Q' + q + ' — ' + AG_QN[q], 'ok');
  },
  kpi(periodo, i, valore){
    (this.dati.kpi[periodo] = this.dati.kpi[periodo] || {})[i] = Number(valore) || 0;
    this.salva(); this.ridisegna();
  },
  ricaricaCatalogo(){
    if(!confirm('Aggiungo di nuovo le attività del mansionario che hai eliminato?')) return;
    AGENDA_CATALOGO.forEach((v,i) => {
      if(!this.dati.voci.some(x => x.id === 's' + i))
        this.dati.voci.push(Object.assign({id:'s' + i}, v));
    });
    this.salva(); this.ridisegna();
  },

  /* ----------------------------------------------------------- editor */
  editor(id, luogoPre, dataPre, oraPre){
    this._origineTragitto = null;
    const v = id ? this.dati.voci.find(x => x.id === id) : null;
    this.inModifica = v;
    const x = v || {t:'', area:'Commerciale', q:1, tipo:'una',
      data:dataPre || this.ymd(this.giorno || new Date()), ora:oraPre || '09:00', durata:60, avviso:15, nota:'',
      giorni:[], giorno:1, dal:AG_INIZIO, al:AG_FINE, luogo:luogoPre || ''};
    const imp = x.q <= 2, urg = x.q === 1 || x.q === 3;
    modale(`
      <h3>${v ? 'Modifica impegno' : 'Nuovo impegno'}</h3>
      ${v && v.appuntamento ? `<div class="box" style="border-left:4px solid #f97316;background:#fff7ed"><b>📅 Appuntamento · ${U.esc(v.appuntamento.stato || 'preso')}</b>
        ${v.appuntamento.presoIl ? ' · preso il ' + U.esc(v.appuntamento.presoIl.split('-').reverse().join('/')) : ''}${v.appuntamento.motivo ? ' · ' + U.esc(v.appuntamento.motivo) : ''}
        <div class="azioni" style="margin-top:6px">
          <button class="b piccolo" onclick="chiudiModale();Agenda.statoApp('${v.id}','confermato')">✅ Confermato</button>
          <button class="b piccolo primario" onclick="chiudiModale();Agenda.statoApp('${v.id}','svolto')">🤝 Svolto</button>
          <button class="b piccolo" onclick="chiudiModale();Agenda.statoApp('${v.id}','spostato')">🔁 Spostato</button>
          <button class="b piccolo" onclick="chiudiModale();Agenda.statoApp('${v.id}','saltato')">❌ Saltato</button>
          ${v.clienteId ? `<button class="b piccolo giallo" onclick="chiudiModale();WaEvento.proponi({clienteId:'${v.clienteId}', tipo:'${(v.appuntamento || {}).tipo || 'incontro'}', data:'${v.data}', ora:'${v.ora || ''}', durata:${v.durata || 60}, luogo:${JSON.stringify(v.indirizzo || '').replace(/"/g, '&quot;')}})">📅 Evento WhatsApp</button>` : ''}</div></div>` : ''}
      <div class="griglia">
        <div class="campo"><label>Titolo</label><input type="text" id="ag-t" value="${U.esc(x.t)}"></div>
        <div class="griglia g3">
          <div class="campo"><label>Area</label><select id="ag-area">${AG_AREE.map(a =>
            `<option ${a===x.area?'selected':''}>${a}</option>`).join('')}</select></div>
          <div class="campo"><label>Ripetizione</label><select id="ag-tipo" onchange="Agenda.campiTipo()">
            <option value="una" ${x.tipo==='una'?'selected':''}>Una volta</option>
            <option value="settimanale" ${x.tipo==='settimanale'?'selected':''}>Ogni settimana</option>
            <option value="mensile" ${x.tipo==='mensile'?'selected':''}>Ogni mese</option></select></div>
          <div class="campo"><label>Quadrante</label>
            <div class="ag-spunte">
              <label><input type="checkbox" id="ag-imp" ${imp?'checked':''} onchange="Agenda.campiTipo()"> Importante</label>
              <label><input type="checkbox" id="ag-urg" ${urg?'checked':''} onchange="Agenda.campiTipo()"> Urgente</label>
            </div><span class="aiuto" id="ag-qprev"></span></div>
        </div>
        <div class="griglia g2" id="ag-f-una">
          <div class="campo"><label>Data pianificata</label><input type="date" id="ag-data" value="${x.data || ''}"></div>
          <div class="campo"><label>Entro il (data limite)</label><input type="date" id="ag-scadenza" value="${x.scadenza || ''}">
            <span class="aiuto">facoltativa · a 72 ore dalla data limite l’impegno diventa urgente</span></div>
        </div>
        <div class="campo"><label>Tipo di attività <small>(per le sovrapposizioni)</small></label><select id="ag-blocco">
          <option value="">automatico: ${Conflitti.TIPI[Conflitti.tipo(Object.assign({}, x, {blocco:''}))]}</option>
          ${Object.entries(Conflitti.TIPI).map(([k, n]) => `<option value="${k}" ${x.blocco === k ? 'selected' : ''}>${n}</option>`).join('')}</select>
          <span class="aiuto">fisso: nulla sopra · contenitore: ospita gli appuntamenti · spostabile: si può spostare</span></div>
        <div class="campo" id="ag-f-sett"><label>Giorni</label><div class="ag-spunte">
          ${[1,2,3,4,5,6,0].map(g => `<label><input type="checkbox" data-ag-g="${g}"
            ${(x.giorni || []).includes(g) ? 'checked' : ''}> ${AG_GG[g]}</label>`).join('')}</div></div>
        <div class="campo" id="ag-f-mese"><label>Giorno del mese</label>
          <input type="text" id="ag-giorno" value="${x.giorno || 1}">
          <span class="aiuto">da 1 a 31, oppure «ultimo»</span></div>
        <div class="griglia g2" id="ag-f-periodo">
          <div class="campo"><label>Dal</label><input type="date" id="ag-dal" value="${x.dal || ''}"></div>
          <div class="campo"><label>Al</label><input type="date" id="ag-al" value="${x.al || ''}"></div>
        </div>
        <div class="griglia g3">
          <div class="campo"><label>Ora</label><input type="text" id="ag-ora" value="${x.ora || ''}" placeholder="09:00"></div>
          <div class="campo"><label>Durata (min)</label><input type="number" id="ag-durata" min="0" step="15" value="${x.durata || 0}"></div>
          <div class="campo"><label>Avviso (min prima)</label><input type="number" id="ag-avviso" min="0" step="5" value="${x.avviso || 0}"></div>
        </div>
        <div class="campo"><label>Luogo (Google Maps)</label>
          <input type="hidden" id="ag-luogo" value="${U.esc(x.luogo || '')}">
          <div id="ag-luogo-scelto"></div>
          <input type="text" id="ag-luogo-q" autocomplete="off"
            placeholder="Cerca su Google Maps: indirizzo e comune, condominio, studio…"
            oninput="Agenda.cercaLuogo(this.value)">
          <div id="ag-luogo-ris" class="ag-luogo-ris"></div>
          <span class="aiuto">Scrivi anche il comune (es. «Via Toledo 12 Napoli»). Il luogo si salva con
            coordinate e link Google Maps e resta disponibile per i prossimi impegni.</span></div>
        <div class="campo"><label>Cliente collegato (per il promemoria WhatsApp)</label>
          <input type="search" id="ag-cliente-cerca" placeholder="🔍 Cerca per nome, studio, telefono, email, città…"
            oninput="Agenda.filtraClienti(this.value)" style="margin-bottom:6px">
          <select id="ag-cliente" size="6"><option value="">— nessuno —</option>
            ${(STATO.clienti || []).slice().sort((a,b) => (a.nome || '').replace(/^[^\p{L}\p{N}]+/u, '').localeCompare((b.nome || '').replace(/^[^\p{L}\p{N}]+/u, ''), 'it', {sensitivity:'base'}))
              .map(c => `<option value="${U.esc(c.id)}" data-chiavi="${U.esc([c.nome, c.studio, c.telefono, ...(c.telefoni || []).map(t => t.numero), c.email, c.pec, c.citta, c.indirizzo, c.codiceCliente].filter(Boolean).join(' ').toLowerCase())}"
              ${(x.clienteId || (x.origine || {}).clienteId) === c.id ? 'selected' : ''}>${U.esc(c.nome)}${c.studio ? ' · ' + U.esc(c.studio) : ''}${c.citta ? ' · ' + U.esc(c.citta) : ''}</option>`).join('')}
          </select>
          <span class="aiuto">Clienti in ordine alfabetico; scrivi per filtrare (anche più parole). Con un cliente collegato
            i promemoria WhatsApp si preparano da soli in Comunicazioni, da inviare a mano.</span></div>
        <div class="campo"><label class="interruttore"><input type="checkbox" id="ag-conf" ${x.confermaDal || !this.inModifica ? 'checked' : ''}>
          <span>📨 Chiedi la conferma al cliente (messaggio subito con calendario e Maps, poi solleciti fino all’ok)</span></label></div>
        <div class="campo"><label>👥 Altri partecipanti (rubrica e clienti)</label>
          <div id="ag-part">${this.chipPart(x.partecipanti || [])}</div>
          <input type="search" id="ag-part-q" placeholder="🔍 Aggiungi una persona: nome, studio, numero…" oninput="Agenda.cercaPart(this.value)">
          <div id="ag-part-ris" class="ag-luogo-ris"></div>
          <label><input type="checkbox" id="ag-ccvis" ${x.ccVisibili === false ? '' : 'checked'}> Gli altri sanno chi è in copia</label></div>
        <div class="campo"><label>Note</label><textarea id="ag-nota" style="min-height:70px">${U.esc(x.nota || '')}</textarea></div>
      </div>
      <div class="azioni">
        <button class="b primario" onclick="Agenda.salvaEditor()">Salva</button>
        ${v ? `<a class="b" target="_blank" rel="noopener" href="${this.linkGoogle(v)}">Aggiungi a Google Calendar</a>
               <button class="b" onclick="Agenda.apriConferma('${v.id}')">✉️ Messaggio di conferma</button>
               <button class="b pericolo" onclick="Agenda.elimina()">Elimina</button>` : ''}
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button>
      </div>`);
    this.campiTipo();
    this.mostraLuogoScelto(x.luogo || '');
  },

  campiTipo(){
    const t = document.getElementById('ag-tipo').value;
    document.getElementById('ag-f-una').style.display  = t === 'una' ? '' : 'none';
    document.getElementById('ag-f-sett').style.display = t === 'settimanale' ? '' : 'none';
    document.getElementById('ag-f-mese').style.display = t === 'mensile' ? '' : 'none';
    document.getElementById('ag-f-periodo').style.display = t === 'una' ? 'none' : '';
    const q = this.qDa(document.getElementById('ag-imp').checked,
                       document.getElementById('ag-urg').checked);
    document.getElementById('ag-qprev').innerHTML =
      '<span class="ag-pill q' + q + '">Q' + q + '</span> ' + AG_QN[q];
  },

  /* v1.166.0 — partecipanti dalla rubrica (EA/VgdV) e dai clienti: partecipa o in copia */
  chipPart(lista){
    this._part = lista.map(p => Object.assign({}, p));
    return this._part.map((p, i) => `<span class="ag-luogo-chip" style="display:inline-flex;margin:2px">
      <span class="rb-sigla ${p.origine === 'VgdV' ? 'vgdv' : 'ea'}">${U.esc(p.origine || 'EA')}</span>&nbsp;<b>${U.esc(p.nome)}</b>&nbsp;
      <select onchange="Agenda._part[${i}].modo=this.value"><option value="partecipa" ${p.modo !== 'copia' ? 'selected' : ''}>partecipa</option>
        <option value="copia" ${p.modo === 'copia' ? 'selected' : ''}>in copia</option></select>
      <a href="#" onclick="Agenda._part.splice(${i},1);document.getElementById('ag-part').innerHTML=Agenda.chipPart(Agenda._part);return false">✕</a></span>`).join('') || '<small class="cl-origine">Nessuno</small>';
  },
  async cercaPart(q){
    q = (q || '').trim().toLowerCase(); const box = document.getElementById('ag-part-ris');
    if(q.length < 2){ box.innerHTML = ''; return; }
    if(!this._rub){ try { this._rub = (await API.get('/rubrica')).contatti || []; } catch(e){ this._rub = []; } }
    const pz = q.split(/\s+/), ok = t => pz.every(x => t.includes(x));
    const cl = (STATO.clienti || []).filter(c => ok([c.nome, c.studio, c.telefono, c.email].join(' ').toLowerCase())).slice(0, 5)
      .map(c => ({id:'c' + c.id, clienteId:c.id, nome:c.nome, telefono:c.telefono || ((c.telefoni || [])[0] || {}).numero || '', telefoni:c.telefoni || [], email:c.email || '', tono:c.tono || '', origine:'EA'}));
    const rb = this._rub.filter(c => ok([c.nome, c.cognome, c.azienda, ...(c.telefoni || []).map(t => t.numero.replace(/\s/g, '')), ...(c.email || [])].join(' ').toLowerCase())).slice(0, 8)
      .map(c => ({id:'r' + c.id, nome:[c.nome, c.cognome].filter(Boolean).join(' ') || c.azienda || '', telefono:((c.telefoni || [])[0] || {}).numero || '', telefoni:c.telefoni || [],
                  email:(c.email || [])[0] || '', tono:c.origine === 'VgdV' ? 'tu' : '', origine:c.origine}));
    this._risPart = cl.concat(rb);
    box.innerHTML = this._risPart.map((p, i) => `<div class="r" onclick="Agenda.aggPart(${i})"><b><span class="rb-sigla ${p.origine === 'VgdV' ? 'vgdv' : 'ea'}">${U.esc(p.origine)}</span> ${U.esc(p.nome)}</b>
      <small>${U.esc(p.telefono || p.email || 'senza recapiti')}${p.clienteId ? ' · cliente' : ''}</small></div>`).join('') || '<div class="attesa">Nessuno trovato in rubrica o tra i clienti</div>';
  },
  aggPart(i){
    const p = (this._risPart || [])[i]; if(!p) return;
    if(!this._part.some(x => x.id === p.id)) this._part.push(Object.assign({modo:'partecipa'}, p));
    document.getElementById('ag-part').innerHTML = this.chipPart(this._part);
    document.getElementById('ag-part-q').value = ''; document.getElementById('ag-part-ris').innerHTML = '';
  },

  async salvaEditor(){
    const val = id => document.getElementById(id).value;
    const t = val('ag-t').trim();
    if(!t) return avviso('Scrivi il titolo', 'err');
    const tipo = val('ag-tipo');
    const giorni = [...document.querySelectorAll('[data-ag-g]')]
      .filter(c => c.checked).map(c => Number(c.dataset.agG));
    if(tipo === 'settimanale' && !giorni.length) return avviso('Scegli almeno un giorno', 'err');
    if(tipo === 'una' && !val('ag-data')) return avviso('Scegli la data', 'err');
    const scadenza = tipo === 'una' ? val('ag-scadenza') : '';
    if(scadenza && val('ag-data') > scadenza)
      return avviso('La data pianificata è dopo la data limite: anticipala o sposta la data limite', 'err');
    const ora = val('ag-ora').trim();
    if(ora && !/^\d{1,2}:\d{2}$/.test(ora)) return avviso('Ora nel formato 09:00', 'err');
    const g = val('ag-giorno').trim().toLowerCase();
    const v0 = this.inModifica || {id: U.id()}, v = Object.assign({}, v0);
    Object.assign(v, {t, area: val('ag-area'), tipo,
      q: this.qDa(document.getElementById('ag-imp').checked, document.getElementById('ag-urg').checked),
      data: val('ag-data'), ora: ora ? ora.padStart(5, '0') : '',
      durata: Number(val('ag-durata')) || 0, avviso: Number(val('ag-avviso')) || 0,
      nota: val('ag-nota'), giorni, dal: val('ag-dal'), al: val('ag-al'), scadenza,
      luogo: val('ag-luogo'), clienteId: val('ag-cliente') || null,
      partecipanti: (this._part || []).slice(), ccVisibili: !!(document.getElementById('ag-ccvis') || {}).checked,
      giorno: g.startsWith('ult') ? 'ultimo' : Math.min(31, Math.max(1, Number(g) || 1))});
    // v1.166.0: conferma del cliente e domanda «altre persone?» (una volta per impegno nuovo)
    const conf = document.getElementById('ag-conf');
    if(conf && conf.checked && v.clienteId && tipo === 'una' && ora){ if(!v0.confermaDal) v.confermaDal = new Date().toISOString().slice(0, 16); }
    else delete v.confermaDal;
    if(!this.inModifica && tipo === 'una' && v.clienteId && !v.partecipanti.length && !this._chiestoPart){
      this._chiestoPart = true;
      const sop = /sopralluog/i.test(t);
      if(confirm('Vuoi aggiungere altre persone all’evento?' + (sop ? '\n\nMansionario: al sopralluogo conviene invitare l’amministratore o un consigliere di peso. È il caso?' : ''))){
        const q = document.getElementById('ag-part-q'); if(q) q.focus(); return;
      }
    }
    const bl = document.getElementById('ag-blocco');
    if(bl) { if(bl.value) v.blocco = bl.value; else delete v.blocco; }
    // v1.115.0: nessuna sovrapposizione, mai (si cambia orario o si sposta/cancella l'altro evento)
    const r = await Conflitti.verifica(v);
    if(!r.ok) return avviso(r.perche === 'doppione' ? 'Non aggiunto: l’impegno c’era già' : 'Non salvato: sovrapposizione da risolvere', 'err');
    Object.assign(v0, v);
    if(!this.inModifica) this.dati.voci.push(v0);
    this.inModifica = null; this._chiestoPart = false;
    chiudiModale(); await this.salva(); this.ridisegna();
    avviso('Impegno salvato in Q' + v0.q + ' · ' + (v0.data ? U.data(v0.data) + ' ' : '') + (v0.ora || ''), 'ok');
  },

  elimina(){
    if(!this.inModifica || !confirm('Eliminare «' + this.inModifica.t + '»?')) return;
    this.dati.voci = this.dati.voci.filter(v => v !== this.inModifica);
    chiudiModale(); this.salva(); this.ridisegna();
  },

  /* ------------------------------------------------------- promemoria */
  async avvia(){
    await this.carica();
    if(this.timer) return;
    this.timer = setInterval(() => this.controlla(), 30000);
    this.controlla();
  },
  async notifiche(){
    if(!('Notification' in window)) return avviso('Questo browser non supporta le notifiche', 'err');
    const p = await Notification.requestPermission();
    avviso(p === 'granted'
      ? 'Promemoria attivi finché la dashboard resta aperta. Per il telefono usa l’export per Google Calendar'
      : 'Notifiche non autorizzate: gli avvisi compariranno solo qui', p === 'granted' ? 'ok' : 'err');
  },
  controlla(){
    if(!this.dati) return;
    const ora = new Date(), oggi = this.ymd(ora);
    let cambiato = false;
    this.del(ora).forEach(o => {
      if(!o.v.ora || this.dati.fatte[o.chiave] || this.dati.avvisati[o.chiave]) return;
      const [h, m] = o.v.ora.split(':').map(Number);
      const alle = new Date(ora); alle.setHours(h, m, 0, 0);
      const mancano = (alle - ora) / 60000;
      if(mancano <= (o.v.avviso || 0) && mancano > -5){
        this.dati.avvisati[o.chiave] = 1; cambiato = true;
        const testo = 'Q' + o.v.q + ' · ' + o.v.ora + ' — ' + o.v.t;
        avviso('⏰ ' + testo);
        try { if(Notification.permission === 'granted') new Notification('Agenda TC', {body: testo}); }
        catch(e){}
      }
    });
    Object.keys(this.dati.avvisati).forEach(k => {
      if(k.split('|')[1] < oggi){ delete this.dati.avvisati[k]; cambiato = true; }
    });
    // data limite domani o oggi: un avviso al giorno per impegno
    this.dati.voci.forEach(v => {
      if(v.tipo !== 'una' || !v.scadenza || this.chiusa(v.id + '|' + v.data)) return;
      const g = this.giorniAlla(v.scadenza), k = 'lim:' + v.id + '|' + oggi;
      if(g < 0 || g > 1 || this.dati.avvisati[k]) return;
      this.dati.avvisati[k] = 1; cambiato = true;
      const testo = (g === 0 ? 'Scade OGGI: ' : 'Scade domani: ') + v.t;
      avviso('⏳ ' + testo, 'err');
      try { if(Notification.permission === 'granted') new Notification('Agenda TC — data limite', {body: testo}); }
      catch(e){}
    });
    // recap serale via mail: una volta al giorno, dalle 19:30, solo se la
    // dashboard resta aperta (non c'è un pianificatore lato server)
    const integ = (STATO.config && STATO.config.integrazioni) || {};
    if(integ.recapAuto !== false){
      const minutiOra = ora.getHours() * 60 + ora.getMinutes(), chiaveRecap = 'recap:' + oggi;
      if(minutiOra >= 19 * 60 + 30 && !this.dati.avvisati[chiaveRecap]){
        this.dati.avvisati[chiaveRecap] = 1; cambiato = true;
        this.inviaRecap(true);
      }
    }
    if(cambiato) this.salva();
  },

  /* ------------------------------------------------ Google Calendar */
  tsIcs(data, ora){ return data.replace(/-/g,'') + 'T' + (ora || '09:00').replace(':','') + '00'; },
  fine(v){
    const [h, m] = (v.ora || '09:00').split(':').map(Number);
    const x = h * 60 + m + (v.durata || 30);
    return String(Math.floor(x / 60) % 24).padStart(2,'0') + ':' + String(x % 60).padStart(2,'0');
  },
  primaData(v){
    if(v.tipo === 'una') return v.data;
    let d = this.daYmd(v.dal || AG_INIZIO);
    for(let i = 0; i < 400; i++, d = this.piu(d, 1)) if(this.cade(v, d)) return this.ymd(d);
    return v.dal || AG_INIZIO;
  },
  regola(v){
    const fino = (v.al || AG_FINE).replace(/-/g,'') + 'T235959Z';
    const CODICI = ['SU','MO','TU','WE','TH','FR','SA'];
    if(v.tipo === 'settimanale')
      return 'RRULE:FREQ=WEEKLY;BYDAY=' + v.giorni.map(g => CODICI[g]).join(',') + ';UNTIL=' + fino;
    if(v.tipo === 'mensile')
      return 'RRULE:FREQ=MONTHLY;BYMONTHDAY=' + (v.giorno === 'ultimo' ? -1 : v.giorno) + ';UNTIL=' + fino;
    return '';
  },
  linkGoogle(v){
    const d = this.primaData(v);
    const p = new URLSearchParams({action:'TEMPLATE', text:'[Q' + v.q + '] ' + v.t,
      dates: this.tsIcs(d, v.ora) + '/' + this.tsIcs(d, this.fine(v)), ctz:'Europe/Rome',
      details: AG_QD[v.q] + (v.nota ? ' — ' + v.nota : '')});
    const r = this.regola(v); if(r) p.set('recur', r);
    const l = this.luogoDi(v); if(l) p.set('location', l.indirizzo);
    return 'https://calendar.google.com/calendar/render?' + p.toString();
  },
  esportaIcs(){
    const sfuggi = s => String(s || '').replace(/[\\,;]/g, c => '\\' + c).replace(/\n/g, '\\n');
    const stamp = new Date().toISOString().replace(/[-:]/g,'').slice(0,15) + 'Z';
    const eventi = this.dati.voci
      .filter(v => v.tipo !== 'settimanale' || (v.giorni || []).length)
      .map(v => {
        const d = this.primaData(v);
        return ['BEGIN:VEVENT', 'UID:' + v.id + '@agenda-tc', 'DTSTAMP:' + stamp,
          'DTSTART;TZID=Europe/Rome:' + this.tsIcs(d, v.ora),
          'DTEND;TZID=Europe/Rome:' + this.tsIcs(d, this.fine(v)),
          this.regola(v), 'SUMMARY:' + sfuggi('[Q' + v.q + '] ' + v.t),
          'DESCRIPTION:' + sfuggi(AG_QD[v.q] + (v.nota ? ' — ' + v.nota : '')),
          'CATEGORIES:Q' + v.q + ',' + sfuggi(v.area),
          this.luogoDi(v) ? 'LOCATION:' + sfuggi(this.luogoDi(v).indirizzo) : '',
          ...(v.avviso ? ['BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + sfuggi(v.t),
                          'TRIGGER:-PT' + v.avviso + 'M', 'END:VALARM'] : []),
          'END:VEVENT'].filter(Boolean).join('\r\n');
      });
    U.scarica('agenda-tc.ics', ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Agenda TC//IT',
      'CALSCALE:GREGORIAN', 'X-WR-CALNAME:Agenda TC', ...eventi, 'END:VCALENDAR'].join('\r\n'),
      'text/calendar;charset=utf-8');
    avviso('File .ics scaricato: in Google Calendar › Impostazioni › Importa, meglio in un calendario dedicato', 'ok');
  }
};
