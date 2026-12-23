/* VinS Realized v0.1.0 — Pipeline dei Comuni, Formazione, Affiancamento, Materiale.
   Dati in dati/realized-<pipeline|formazione|affiancamento>.json (API /api/realized/dati). Enti da Indice PA (IPA). */
const Realized = {
  FASI: [['da_contattare', 'Da contattare'], ['contattato', 'Contattato (PEC/telefono)'], ['incontro', 'Incontro fissato/fatto'],
         ['documenti', 'Documenti ricevuti'], ['analisi', 'Analisi presentata'], ['atto', 'Atto in corso'], ['attivo', 'Cliente attivo'], ['scartato', 'Non interessato']],
  RUOLI: ['Sindaco', 'Assessore bilancio/LL.PP.', 'Responsabile Area tecnica', 'Responsabile Servizio finanziario', 'Segretario comunale', 'RUP / referente utenze', 'Altro'],
  enti: [], P: {}, F: {percorsi:[], iscritti:[], sessioni:[]}, A: {uscite:[]},

  async carica(){
    const [e, p, f, a] = await Promise.all([API.get('/prospetti'), API.get('/realized/dati?f=pipeline'), API.get('/realized/dati?f=formazione'), API.get('/realized/dati?f=affiancamento')]);
    this.enti = ((e && (e.prospetti || e)) || []).filter(x => x && (x.listaId || '').startsWith('ls-comuni-'));
    this.P = p && !p.errore ? p : {}; this.F = Object.assign({percorsi:[], iscritti:[], sessioni:[]}, f || {}); this.A = Object.assign({uscite:[]}, a || {});
    if(!this.F.percorsi.length) this.F.percorsi = this.percorsiBase();
  },
  salva(f, dati){ return API.post('/realized/dati', {f, dati}); },
  stato(id){ return this.P[id] || {fase:'da_contattare', persone:[], note:'', prossima:''}; },
  esc(s){ return U.esc(s == null ? '' : String(s)); },

  /* ---------------- PIPELINE ---------------- */
  pipeline(){
    setTimeout(async () => { await this.carica(); this.disegnaPipe(); }, 30);
    FiltroRegioni.hook = () => this.disegnaPipe();
    return `<h1>Pipeline Comuni · Campania, Basilicata, Molise, Calabria, Puglia, Lazio e Abruzzo</h1>${FiltroRegioni.barra()}
      <p class="occhiello">I Comuni di Campania, Basilicata, Molise, Calabria, Puglia, Lazio e Abruzzo dall’Indice PA (PEC, sindaco, sito). Sposta ogni Comune tra le fasi, segna le persone da incontrare e la prossima azione.
      Ordine consigliato: <b>PEC di presentazione → telefonata all’ufficio → incontro con tecnico + ragioneria → documenti → analisi → atto</b>.</p>
      <div class="azioni"><label>Provincia <select id="rz-pr" onchange="Realized.disegnaPipe()"><option value="">Tutte</option>
        ${FiltroRegioni.opzioni().map(([p]) => `<option>${p}</option>`).join('')}</select></label>
        <label>Cerca <input id="rz-q" oninput="Realized.disegnaPipe()" placeholder="Comune…"></label></div>
      <div id="rz-kpi" class="rz-kpi"></div><div id="rz-pipe">Carico…</div>`;
  },
  disegnaPipe(){
    const el = document.getElementById('rz-pipe'); if(!el) return;
    const pr = (document.getElementById('rz-pr') || {}).value, q = ((document.getElementById('rz-q') || {}).value || '').toLowerCase();
    const vis = this.enti.filter(e => FiltroRegioni.ok(e.zona) && (!pr || e.zona === pr) && (!q || e.nome.toLowerCase().includes(q)));
    const per = Object.fromEntries(this.FASI.map(([k]) => [k, []])); vis.forEach(e => per[this.stato(e.id).fase].push(e));
    document.getElementById('rz-kpi').innerHTML = [['Comuni', vis.length], ['Contattati', vis.length - per.da_contattare.length - per.scartato.length],
      ['Incontri', per.incontro.length + per.documenti.length + per.analisi.length + per.atto.length + per.attivo.length], ['Clienti attivi', per.attivo.length]]
      .map(([t, n]) => `<div><b>${n}</b><small>${t}</small></div>`).join('');
    el.innerHTML = `<div class="rz-col">${this.FASI.map(([k, t]) => `<div class="colonna"><h3>${t} · ${per[k].length}</h3>
      ${per[k].slice(0, k === 'da_contattare' ? 40 : 200).map(e => `<div class="rz-carta"><b>${this.esc(e.nome.replace('Comune di ', ''))}</b> <small>(${e.zona})</small>
        <br><small>${this.esc((e.extra || {}).titoloResponsabile || '')}: ${this.esc((e.extra || {}).responsabile || '')}</small>
        ${this.stato(e.id).prossima ? `<br><small>⏰ ${this.esc(this.stato(e.id).prossima)}</small>` : ''}
        <div class="azioni" style="margin-top:4px"><button class="b piccolo" onclick="Realized.scheda('${e.id}')">Apri</button></div></div>`).join('')}
      ${k === 'da_contattare' && per[k].length > 40 ? `<small class="cl-origine">… e altri ${per[k].length - 40}: usa provincia o cerca</small>` : ''}</div>`).join('')}</div>`;
  },
  scheda(id){
    const e = this.enti.find(x => x.id === id), s = JSON.parse(JSON.stringify(this.stato(id))), x = e.extra || {};
    modale(`<h2>${this.esc(e.nome)} <small>(${e.zona})</small></h2>
      <p class="cl-origine">${this.esc(e.indirizzo)} ${this.esc(e.cap)} · PEC <b>${this.esc(x.pec)}</b> ${e.email ? '· mail ' + this.esc(e.email) : ''}
        ${e.sito ? `· <a href="${/^http/.test(e.sito) ? '' : 'https://'}${this.esc(e.sito)}" target="_blank">sito</a>` : ''} · ${this.esc(x.titoloResponsabile)}: <b>${this.esc(x.responsabile)}</b> · cod. IPA ${this.esc(x.codiceIPA)}</p>
      <label>Fase <select id="rz-f">${this.FASI.map(([k, t]) => `<option value="${k}" ${s.fase === k ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
      <label>Prossima azione <input id="rz-pa" value="${this.esc(s.prossima)}" placeholder="es. 20/11 telefonare ufficio tecnico" style="width:100%"></label>
      <h3>Persone da incontrare</h3><div id="rz-pers">${(s.persone || []).map((p, i) => this.rigaPersona(p, i)).join('')}</div>
      <button class="b piccolo" onclick="document.getElementById('rz-pers').insertAdjacentHTML('beforeend', Realized.rigaPersona({}, Date.now()))">+ Persona</button>
      <label>Note (fornitore attuale, scadenza contratto, n. POD, Consip…) <textarea id="rz-no" style="width:100%;height:90px">${this.esc(s.note)}</textarea></label>
      <div class="azioni"><button class="b primario" onclick="Realized.salvaScheda('${id}')">Salva</button>
        <a class="b fantasma" href="https://www.google.com/search?q=${encodeURIComponent(e.nome + ' ufficio tecnico telefono responsabile')}" target="_blank">🔎 Cerca contatti uffici</a>
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  rigaPersona(p, i){
    return `<div class="azioni rz-p"><select data-k="ruolo">${this.RUOLI.map(r => `<option ${p.ruolo === r ? 'selected' : ''}>${r}</option>`).join('')}</select>
      <input data-k="nome" value="${this.esc(p.nome)}" placeholder="Nome e cognome"><input data-k="tel" value="${this.esc(p.tel)}" placeholder="Telefono ufficio">
      <input data-k="mail" value="${this.esc(p.mail)}" placeholder="Mail istituzionale"></div>`;
  },
  async salvaScheda(id){
    const persone = [...document.querySelectorAll('#rz-pers .rz-p')].map(r => Object.fromEntries([...r.querySelectorAll('[data-k]')].map(x => [x.dataset.k, x.value.trim()]))).filter(p => p.nome || p.tel || p.mail);
    const prima = this.stato(id).fase, fase = document.getElementById('rz-f').value;
    this.P[id] = {...this.stato(id), fase, prossima:document.getElementById('rz-pa').value.trim(), note:document.getElementById('rz-no').value, persone,
      storia:[...(this.stato(id).storia || []), ...(prima !== fase ? [{data:new Date().toISOString().slice(0, 10), da:prima, a:fase}] : [])]};
    await this.salva('pipeline', this.P); chiudiModale(); avviso('Comune aggiornato', 'ok'); this.disegnaPipe();
  },

  /* ---------------- FORMAZIONE ---------------- */
  percorsiBase(){
    return [{id:'tc', titolo:'Tecnico commerciale Realized · base', moduli:['Realized e il metodo in 5 fasi', 'Come funziona un Comune: organi, atti, bilancio, capitoli', 'La bolletta elettrica: POD, potenza, componenti, IVA',
      'Regole d’acquisto della PA: Consip, MePA, codice dei contratti [contenuti da validare con Realized]', 'Telefonata e PEC al Comune: script', 'Incontro con tecnico e ragioneria: la presentazione',
      'Obiezioni: «abbiamo già Consip», «non abbiamo tempo», «c’è un contratto in corso»', 'Dopo la firma: audit semestrale, back office, report']},
      {id:'uffici', titolo:'Uffici del Comune · usare il servizio', moduli:['Come leggere il Bill Audit semestrale', 'Come richiedere la modulistica (attivazioni, volture, potenza…)', 'Fatture per capitoli di bilancio: cosa fa Realized e cosa resta all’ufficio']}];
  },
  formazione(){
    setTimeout(async () => { await this.carica(); this.disegnaForm(); }, 30);
    return `<h1>Formazione</h1><p class="occhiello">Percorsi per i <b>nuovi tecnici commerciali</b> e per gli <b>uffici dei Comuni</b> clienti: iscritti, moduli completati, sessioni con presenze.</p>
      <div class="azioni"><button class="b primario" onclick="Realized.nuovoIscritto()">+ Iscritto</button><button class="b" onclick="Realized.nuovaSessione()">+ Sessione</button></div><div id="rz-form">Carico…</div>`;
  },
  disegnaForm(){
    const el = document.getElementById('rz-form'); if(!el) return; const F = this.F;
    el.innerHTML = F.percorsi.map(p => `<h2>${this.esc(p.titolo)}</h2><ol>${p.moduli.map(m => `<li>${this.esc(m)}</li>`).join('')}</ol>
      <table style="width:100%"><tr><th align="left">Iscritto</th><th align="left">Tipo</th><th>Avanzamento</th><th></th></tr>
      ${F.iscritti.filter(i => i.percorso === p.id).map(i => `<tr><td>${this.esc(i.nome)}</td><td>${this.esc(i.tipo)}</td>
        <td>${p.moduli.map((m, k) => `<label title="${this.esc(m)}"><input type="checkbox" ${(i.fatti || []).includes(k) ? 'checked' : ''} onchange="Realized.spunta('${i.id}',${k},this.checked)">${k + 1}</label>`).join(' ')}
        · <b>${(i.fatti || []).length}/${p.moduli.length}</b></td><td><button class="b piccolo fantasma" onclick="Realized.togliIscritto('${i.id}')">✕</button></td></tr>`).join('') || '<tr><td colspan="4" class="cl-origine">Nessun iscritto</td></tr>'}</table>`).join('')
      + `<h2>Sessioni</h2>${F.sessioni.length ? `<table style="width:100%"><tr><th align="left">Data</th><th align="left">Tema</th><th align="left">Dove / Ente</th><th align="left">Presenti</th></tr>
        ${F.sessioni.slice().sort((a, b) => b.data.localeCompare(a.data)).map(s => `<tr><td>${this.esc(s.data)}</td><td>${this.esc(s.tema)}</td><td>${this.esc(s.dove)}</td><td>${this.esc(s.presenti)}</td></tr>`).join('')}</table>` : '<div class="vuoto-msg">Nessuna sessione registrata.</div>'}`;
  },
  async nuovoIscritto(){
    const nome = prompt('Nome dell’iscritto (TC interno o funzionario del Comune):'); if(!nome) return;
    const uff = confirm('È un funzionario di un Comune? (OK = sì, Annulla = tecnico commerciale interno)');
    this.F.iscritti.push({id:'is' + Date.now(), nome, tipo:uff ? 'Ufficio comunale' : 'TC interno', percorso:uff ? 'uffici' : 'tc', fatti:[]});
    await this.salva('formazione', this.F); this.disegnaForm();
  },
  async spunta(id, k, on){ const i = this.F.iscritti.find(x => x.id === id); i.fatti = (i.fatti || []).filter(x => x !== k).concat(on ? [k] : []); await this.salva('formazione', this.F); this.disegnaForm(); },
  async togliIscritto(id){ if(!confirm('Togliere l’iscritto?')) return; this.F.iscritti = this.F.iscritti.filter(x => x.id !== id); await this.salva('formazione', this.F); this.disegnaForm(); },
  async nuovaSessione(){
    const data = prompt('Data (AAAA-MM-GG):', new Date().toISOString().slice(0, 10)); if(!data) return;
    const tema = prompt('Tema / modulo:') || '', dove = prompt('Dove o Ente:') || '', presenti = prompt('Presenti (nomi separati da virgola):') || '';
    this.F.sessioni.push({data, tema, dove, presenti}); await this.salva('formazione', this.F); this.disegnaForm();
  },

  /* ---------------- AFFIANCAMENTO ---------------- */
  GRIGLIA: ['Preparazione sul Comune', 'Apertura e presentazione', 'Ascolto e domande', 'Chiarezza su metodo e costi', 'Gestione obiezioni', 'Chiusura e prossimo passo'],
  affiancamento(){
    setTimeout(async () => { await this.carica(); this.disegnaAff(); }, 30);
    return `<h1>Affiancamento</h1><p class="occhiello">Uscite in coppia <b>senior + junior</b> presso i Comuni: chi, dove, esito e valutazione del junior (1–5) su ${this.GRIGLIA.length} voci.</p>
      <div class="azioni"><button class="b primario" onclick="Realized.nuovaUscita()">+ Uscita in affiancamento</button></div><div id="rz-aff">Carico…</div>`;
  },
  disegnaAff(){
    const el = document.getElementById('rz-aff'); if(!el) return; const U2 = this.A.uscite.slice().sort((a, b) => b.data.localeCompare(a.data));
    const per = {}; U2.forEach(u => { (per[u.junior] = per[u.junior] || []).push(u); });
    el.innerHTML = (Object.keys(per).length ? `<h2>Progressi per junior</h2><div class="rz-kpi">${Object.entries(per).map(([j, l]) => {
      const v = l.flatMap(u => Object.values(u.voti || {})).map(Number).filter(Boolean); return `<div><b>${v.length ? (v.reduce((a, b) => a + b, 0) / v.length).toFixed(1) : '—'}</b><small>${this.esc(j)} · ${l.length} uscite</small></div>`; }).join('')}</div>` : '')
      + (U2.length ? `<table style="width:100%"><tr><th align="left">Data</th><th align="left">Comune</th><th align="left">Senior → Junior</th><th align="left">Esito</th>${this.GRIGLIA.map((g, i) => `<th title="${g}">${i + 1}</th>`).join('')}</tr>
        ${U2.map(u => `<tr><td>${this.esc(u.data)}</td><td>${this.esc(u.ente)}</td><td>${this.esc(u.senior)} → ${this.esc(u.junior)}</td><td>${this.esc(u.esito)}</td>${this.GRIGLIA.map((g, i) => `<td align="center">${this.esc((u.voti || {})[i] || '')}</td>`).join('')}</tr>`).join('')}</table>
        <p class="cl-origine">${this.GRIGLIA.map((g, i) => (i + 1) + ' = ' + g).join(' · ')}</p>` : '<div class="vuoto-msg">Nessuna uscita registrata.</div>');
  },
  nuovaUscita(){
    modale(`<h2>Uscita in affiancamento</h2><div class="azioni"><label>Data <input id="ra-d" type="date" value="${new Date().toISOString().slice(0, 10)}"></label>
      <label>Comune <input id="ra-e" list="ra-el" placeholder="Comune di…"><datalist id="ra-el">${this.enti.map(e => `<option>${this.esc(e.nome)}</option>`).join('')}</datalist></label></div>
      <div class="azioni"><label>Senior <input id="ra-s" value="Vincenzo Vignola"></label><label>Junior <input id="ra-j"></label><label>Esito <input id="ra-x" placeholder="es. documenti promessi entro 30/11"></label></div>
      <h3>Valutazione del junior (1–5)</h3>${this.GRIGLIA.map((g, i) => `<label style="display:block">${g} <select data-v="${i}"><option></option>${[1, 2, 3, 4, 5].map(n => `<option>${n}</option>`).join('')}</select></label>`).join('')}
      <label>Note per il junior <textarea id="ra-n" style="width:100%;height:70px"></textarea></label>
      <div class="azioni"><button class="b primario" onclick="Realized.salvaUscita()">Salva</button><button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
  },
  async salvaUscita(){
    const v = {}; document.querySelectorAll('[data-v]').forEach(s => { if(s.value) v[s.dataset.v] = s.value; });
    const g = id => document.getElementById(id).value.trim();
    this.A.uscite.push({data:g('ra-d'), ente:g('ra-e'), senior:g('ra-s'), junior:g('ra-j') || '—', esito:g('ra-x'), note:g('ra-n'), voti:v});
    await this.salva('affiancamento', this.A); chiudiModale(); this.disegnaAff();
  },

  /* ---------------- MATERIALE ---------------- */
  materiale(){
    API.get('/realized/materiale').then(d => {
      const el = document.getElementById('rz-mat'); if(!el) return;
      const f = (d.file || []);
      el.innerHTML = f.length ? `<table style="width:100%">${f.map(n => `<tr><td>${this.esc(n)}</td><td>
        <a class="b piccolo" href="/api/realized/materiale/file?n=${encodeURIComponent(n)}" target="_blank">Apri</a>
        <button class="b piccolo fantasma" onclick="API.post('/realized/materiale/apri',{n:'${this.esc(n)}'})">Apri sul Mac</button></td></tr>`).join('')}</table>` : '<div class="vuoto-msg">Nessun file.</div>';
    });
    return `<h1>Materiale Realized</h1><p class="occhiello">Presentazione, speech di prova, guida a chi chiedere di parlare: tutto intestato a Realized S.r.l. con i recapiti del sito.</p>
      <div class="azioni"><button class="b fantasma" onclick="API.post('/realized/materiale/apri',{finder:1})">📁 Cartella</button></div><div id="rz-mat">Carico…</div>`;
  },
};
