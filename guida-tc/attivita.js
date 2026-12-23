/* ＋ Attività — v2 fase 2 (punto 2), v3.50.0 (19/10/2026) con messaggi e revisione LLM.
   Un solo modo per registrare quello che hai fatto: telefonata, incontro, sopralluogo, WhatsApp, mail.
   Una sola volta, e da qui va ovunque: nota nella scheda del cliente (diario), sottoprodotti della
   settimana, prossimo passo in Agenda (e quindi Google Calendar) e «Da caricare su gestionale».
   v3.50.0:
   - WhatsApp e Mail preparano davvero il messaggio: recapito scelto, oggetto, testo, tono. Al «Salva» il
     messaggio va in «Messaggi › Da inviare» come BOZZA: non parte mai da solo.
   - Incontro con dove, chi c'era, obiezioni e, dopo il salvataggio, la proposta del messaggio di riepilogo.
   - Telefonata senza risposta: proposta di un WhatsApp.
   - «✨ Rivedi con l'LLM» sul messaggio e sulla nota: prima/dopo affiancati, «Usa · Usa e modifico · Tieni la mia».
     Il modello si sceglie fra quelli configurati (Gemini, Nemotron…); nome, telefoni e mail del cliente
     escono dal Mac come segnaposto. Le correzioni restano in dati/stile-correzioni.json e insegnano lo stile. */
const Attivita = {
  TIPI: {telefonata:'📞 Telefonata', incontro:'🤝 Incontro', sopralluogo:'🏢 Visita tecnica', whatsapp:'💬 WhatsApp', mail:'✉️ Mail'},
  // sottoprodotti proposti per tipo (si possono cambiare prima di salvare)
  SP: {telefonata:['telefonateNuovi'], incontro:['incontriNuovi'], sopralluogo:['ispezioni'], whatsapp:[], mail:[]},
  ICONE_TONO: {formale:'🎩', consuetudine:'🤝', tu:'👋', amico:'🍻', famiglia:'🏠'},
  tipo: 'telefonata', cid: '', modelli: null, toni: null,
  rev: {},          // ultima proposta dell'LLM per campo: {msg:{proposta, scelta}, nota:{...}}

  notaMax(){ return ((window.REGOLE_VINS || {}).albert || {}).nota_max || 128; },
  v(id){ return (document.getElementById(id) || {}).value || ''; },
  cliente(){
    const nome = this.v('at-cli').trim();
    return STATO.clienti.find(x => x.id === this.cid && x.nome === nome) || STATO.clienti.find(x => x.nome === nome) || null;
  },
  isMsg(){ return this.tipo === 'whatsapp' || this.tipo === 'mail'; },

  async prepara(){
    if(!this.modelli){ try { this.modelli = await API.get('/attivita/modelli'); } catch(e){ this.modelli = {modelli:[]}; } }
    if(!this.toni){ try { this.toni = (await API.get('/toni-messaggi')).toni; } catch(e){ this.toni = {}; } }
  },
  modelloScelto(){
    try { return localStorage.getItem('vins_at_modello') || ''; } catch(e){ return ''; }
  },

  async apri(cid, tipo, pre){
    await this.prepara();
    this.cid = cid || ''; this.tipo = tipo || 'telefonata'; this.rev = {};
    const c = cid ? STATO.clienti.find(x => x.id === cid) : null;
    const ora = new Date().toTimeString().slice(0, 5);
    const ms = this.modelloScelto();
    const opzMod = '<option value="">automatico</option>' + ((this.modelli || {}).modelli || []).map(m =>
      `<option value="${U.esc(m.provider + '|' + m.id)}" ${ms === m.provider + '|' + m.id ? 'selected' : ''}>${U.esc(m.nome)}</option>`).join('');
    modale(`<h2>＋ Attività</h2>
      <div class="at-tipi">${Object.entries(this.TIPI).map(([k, n]) =>
        `<button class="b ${k === this.tipo ? 'primario' : ''}" data-t="${k}" onclick="Attivita.scegliTipo('${k}')">${n}</button>`).join('')}</div>
      <div class="campo"><label>Con chi</label>
        <input id="at-cli" list="at-clienti" value="${U.esc(c ? c.nome : '')}" placeholder="Scrivi il nome del cliente…" autocomplete="off" onchange="Attivita.cambiaCliente()">
        <datalist id="at-clienti">${STATO.clienti.slice(0, 3000).map(x => `<option value="${U.esc(x.nome)}">`).join('')}</datalist></div>
      <div class="griglia g3">
        <div class="campo"><label>Data</label><input type="date" id="at-data" value="${U.oggi()}" oninput="Attivita.anteprima()"></div>
        <div class="campo"><label>Ora</label><input type="time" id="at-ora" value="${ora}" oninput="Attivita.anteprima()"></div>
        <div class="campo" id="at-esito-c"><label>Esito</label><select id="at-esito" onchange="Attivita.cambiaEsito()"><option value="">—</option>
          <option value="appuntamento">📅 Appuntamento preso</option>
          ${Object.entries(Clienti.ESITI_TEL).map(([k, n]) => `<option value="${k}">${n}</option>`).join('')}</select></div>
      </div>

      <div id="at-app" class="at-blocco at-app" style="display:none">
        <div class="griglia g4">
          <div class="campo"><label>📅 Appuntamento per</label><select id="at-app-tipo"><option value="incontro">🤝 Incontro</option><option value="sopralluogo">🏢 Visita tecnica</option></select></div>
          <div class="campo"><label>Giorno</label><input type="date" id="at-app-data" oninput="Attivita.anteprima()"></div>
          <div class="campo"><label>Ora</label><input type="time" id="at-app-ora" oninput="Attivita.anteprima()"></div>
          <div class="campo"><label>Durata (min)</label><input type="number" id="at-app-dur" value="60" min="15" step="15"></div>
        </div>
        <div class="campo"><label>Dove</label><input id="at-app-luogo" placeholder="indirizzo dello studio o del palazzo"></div>
        <small class="cl-origine">Al «Salva»: telefonata + appuntamento evento in agenda con recap e promemoria.</small>
      </div>

      <div id="at-incontro" class="at-blocco">
        <div class="griglia g2">
          <div class="campo"><label>Dove</label><input id="at-dove" placeholder="es. studio, via Toledo 100"></div>
          <div class="campo"><label>Chi c'era</label><input id="at-chi" placeholder="es. amministratore, consigliere Rossi"></div>
        </div>
        <div class="campo"><label>Obiezioni o dubbi emersi</label><input id="at-obiez" placeholder="es. prezzo, tempi dell'assemblea"></div>
      </div>

      <div id="at-msg-c" class="at-blocco">
        <div class="griglia g2">
          <div class="campo"><label>A quale recapito</label><select id="at-dest"></select></div>
          <div class="campo" id="at-ogg-c"><label>Oggetto</label><input id="at-ogg" placeholder="es. Presentazione Realized S.r.l."></div>
        </div>
        <div class="campo"><label>Messaggio <small class="cl-origine">(diventa una bozza in «Messaggi › Da inviare»: parte solo con il tuo ok)</small></label>
          <div class="at-toni" id="at-toni"></div>
          <textarea id="at-msg" rows="6" placeholder="Scrivi il messaggio anche di fretta: poi «✨ Rivedi con l'LLM»"></textarea>
          <div class="at-llm"><button type="button" class="b" onclick="Attivita.rivedi('msg')">✨ Rivedi con l'LLM</button></div>
          <div id="at-rev-msg"></div></div>
      </div>

      <div class="campo"><label id="at-testo-et">Cosa è successo</label>
        <textarea id="at-testo" rows="2" oninput="Attivita.anteprima()" placeholder="es. parlato con la segretaria, inviare presentazione, richiamare giovedì"></textarea>
        <div class="at-llm"><button type="button" class="b" onclick="Attivita.rivedi('nota')">✨ Rivedi la nota</button>
          <small id="at-conta" class="cl-origine"></small></div>
        <div id="at-rev-nota"></div></div>
      <div class="campo"><label>Sottoprodotti della settimana</label><div class="nt-scelte" id="at-sp">${Object.entries(REGOLE.obiettivi).map(([k, o]) =>
        `<label class="interruttore"><input type="checkbox" class="at-sp" value="${k}"> ${o.nome}</label>`).join('')}</div></div>
      <div class="campo"><label>Prossimo passo (facoltativo: va in Agenda)</label>
        <div class="griglia g3"><input id="at-pp" placeholder="es. Richiamare per fissare sopralluogo">
          <input type="date" id="at-pp-data"><input type="time" id="at-pp-ora"></div></div>
      <div class="at-piede"><label class="cl-origine">Modello LLM <select id="at-mod" onchange="try{localStorage.setItem('vins_at_modello', this.value)}catch(e){}">${opzMod}</select></label>
        <small class="cl-origine">nome, telefoni e mail del cliente escono come segnaposto</small></div>
      <div class="azioni"><button class="b primario" id="at-salva" onclick="Attivita.salva()">Salva</button>
        <button class="b" onclick="chiudiModale()">Annulla</button></div>`);
    this.scegliTipo(this.tipo);
    if(pre){
      if(pre.msg) document.getElementById('at-msg').value = pre.msg;
      if(pre.oggetto) document.getElementById('at-ogg').value = pre.oggetto;
      if(pre.nota) document.getElementById('at-testo').value = pre.nota;
      this.anteprima();
    }
    setTimeout(() => document.getElementById(!c ? 'at-cli' : this.isMsg() ? 'at-msg' : 'at-testo')?.focus(), 60);
  },

  cambiaEsito(){
    const app = this.tipo === 'telefonata' && this.v('at-esito') === 'appuntamento';
    const b = document.getElementById('at-app'); if(b) b.style.display = app ? '' : 'none';
    if(app){
      const c = this.cliente(), l = document.getElementById('at-app-luogo');
      if(l && !l.value && c) l.value = c.indirizzo || '';
      document.querySelectorAll('.at-sp').forEach(x => { if(x.value === 'appuntamentiNuovi' || x.value === 'telefonateNuovi') x.checked = true; });
    }
    this.anteprima();
  },
  // recapiti e tono del cliente scelto
  cambiaCliente(){
    const c = this.cliente(), sel = document.getElementById('at-dest'); if(!sel) return;
    const f = (c && c.fidelizzazione && c.fidelizzazione.recapiti) || {};
    const lista = (a, k) => Array.isArray(a) ? a.map(x => typeof x === 'string' ? x : (x || {})[k]) : [];
    const tel = [...new Set([f.whatsapp, c && c.telefono].concat(lista(c && c.telefoni, 'numero')).filter(x => typeof x === 'string' && x))];
    const mail = [...new Set([f.email, c && c.email, f.mailing].concat(lista(c && c.emails, 'email')).filter(x => typeof x === 'string' && x))];
    const elenco = this.tipo === 'mail' ? mail : tel;
    sel.innerHTML = elenco.length ? elenco.map(x => `<option>${U.esc(x)}</option>`).join('')
      : `<option value="">${c ? 'nessun recapito in scheda' : 'scegli prima il cliente'}</option>`;
    const box = document.getElementById('at-toni'); if(box) delete box.dataset.scelto;
    this.montaToni(c);
  },
  tonoBase(c){
    if(c && c.tono) return c.tono;
    return c && ['amministratore', 'avvocato', 'tecnico'].includes(c.ruolo) ? 'formale' : 'consuetudine';
  },
  montaToni(c){
    const box = document.getElementById('at-toni'); if(!box) return;
    const sc = box.dataset.scelto || this.tonoBase(c);
    box.dataset.scelto = sc;
    box.innerHTML = '<span class="cl-origine">Tono:</span>' + Object.entries(this.toni || {}).map(([k, n]) =>
      `<button type="button" class="tono-b ${k === sc ? 'si' : ''}" data-k="${k}" onclick="Attivita.scegliTono('${k}')">${this.ICONE_TONO[k] || ''} ${U.esc(n)}</button>`).join('')
      + (c ? `<small class="cl-origine"> · ${c.tono ? 'tono di base della scheda' : 'proposto dal ruolo'}: lo cambi con un clic</small>` : '');
  },
  scegliTono(k){
    const box = document.getElementById('at-toni'); box.dataset.scelto = k; this.montaToni(this.cliente());
  },

  scegliTipo(t){
    this.tipo = t;
    document.querySelectorAll('.at-tipi .b').forEach(b => b.classList.toggle('primario', b.dataset.t === t));
    const vis = (id, si) => { const e = document.getElementById(id); if(e) e.style.display = si ? '' : 'none'; };
    const e = document.getElementById('at-esito-c'); if(e) e.style.visibility = t === 'telefonata' ? '' : 'hidden';
    vis('at-incontro', t === 'incontro'); vis('at-msg-c', this.isMsg()); vis('at-ogg-c', t === 'mail');
    vis('at-app', t === 'telefonata' && this.v('at-esito') === 'appuntamento');
    const et = document.getElementById('at-testo-et');
    if(et) et.textContent = this.isMsg() ? 'Nota per il diario (se resta vuota la scrivo io dal messaggio)' : 'Cosa è successo';
    document.querySelectorAll('.at-sp').forEach(x => x.checked = (this.SP[t] || []).includes(x.value));
    this.cambiaCliente();
    this.anteprima();
  },

  // la nota del diario per i messaggi, se non scritta a mano
  notaMessaggio(){
    const m = this.v('at-msg').replace(/\s+/g, ' ').trim(), og = this.v('at-ogg').trim();
    return (this.tipo === 'mail' ? 'Mail preparata' + (og ? ' «' + og + '»' : '') : 'WhatsApp preparato') + ': ' + m;
  },
  corpoNota(){
    const t = this.v('at-testo').trim();
    if(t || !this.isMsg()) return t;
    return this.v('at-msg').trim() ? this.notaMessaggio() : '';
  },
  // la nota come comparirà su gestionale, con il limite delle REGOLE (accorciata se scritta da VinS)
  notaAlbert(accorcia){
    const d = this.v('at-data'), q = d ? d.split('-').reverse().join('/') : '';
    const es = this.tipo === 'telefonata' && this.v('at-esito') ? 'Esito: ' + (this.v('at-esito') === 'appuntamento' ? 'appuntamento preso' : (Clienti.ESITI_TEL[this.v('at-esito')] || '').toLowerCase()) : '';
    let corpo = [es, this.corpoNota()].filter(Boolean).join(' · ');
    const testa = q + (this.v('at-ora') ? ' ore ' + this.v('at-ora') : '');
    if(accorcia){
      const spazio = this.notaMax() - testa.length - 3;
      if(corpo.length > spazio) corpo = corpo.slice(0, Math.max(0, spazio - 1)) + '…';
    }
    return testa + (corpo ? ' - ' + corpo : '');
  },
  anteprima(){
    const el = document.getElementById('at-conta'); if(!el) return;
    const auto = this.isMsg() && !this.v('at-testo').trim();
    const n = this.notaAlbert(auto), max = this.notaMax();
    el.textContent = 'Nota nel diario: «' + n + '»' + (auto ? ' (presa dal messaggio)' : '');
    el.classList.toggle('ab-conta', true); el.classList.remove('oltre');
  },

  /* ✨ revisione con l'LLM: campo 'msg' (messaggio) o 'nota' */
  async rivedi(campo){
    const c = this.cliente();
    const ta = document.getElementById(campo === 'msg' ? 'at-msg' : 'at-testo');
    const testo = ta.value.trim();
    if(!testo) return avviso('Scrivi prima il testo, anche di fretta', 'err');
    const box = document.getElementById('at-rev-' + campo);
    box.innerHTML = '<div class="at-rev"><span class="cl-origine">✨ Rivedo con l\'LLM…</span></div>';
    const [provider, modello] = (this.v('at-mod') || '|').split('|');
    const dati = {campo: campo === 'msg' ? 'messaggio' : 'nota', testo, clienteId: c ? c.id : '', tipo: this.tipo,
      canale: this.tipo === 'mail' ? 'mail' : 'whatsapp', provider, modello,
      tono: (document.getElementById('at-toni') || {dataset:{}}).dataset.scelto || '',
      max: this.notaMax() - 20};
    let r;
    try { r = await API.post('/attivita/rivedi', dati); } catch(e){ r = {errore: 'Server non raggiungibile'}; }
    if(r.errore){ box.innerHTML = ''; return avviso(r.errore, 'err'); }
    this.rev[campo] = {proposta: r.testo, prima: testo, oggetto: r.oggetto || '', prossimo: r.prossimo, tono: r.tono, scelta: ''};
    const pp = r.prossimo && r.prossimo.testo ? `<div class="cl-origine">Prossimo passo proposto: <b>${U.esc(r.prossimo.testo)}</b>${r.prossimo.data ? ' · ' + U.esc(r.prossimo.data.split('-').reverse().join('/')) : ''}${r.prossimo.ora ? ' ' + U.esc(r.prossimo.ora) : ''}</div>` : '';
    box.innerHTML = `<div class="at-rev">
      <div class="at-due"><div><b>Il tuo testo</b><pre>${U.esc(testo)}</pre></div>
        <div><b>Proposta${r.modello ? ' · ' + U.esc(r.modello) : ''}</b>${r.oggetto ? `<div class="cl-origine">Oggetto: ${U.esc(r.oggetto)}</div>` : ''}<pre>${U.esc(r.testo)}</pre></div></div>
      ${(r.avvisi || []).length ? '<ul class="at-avvisi">' + r.avvisi.map(a => `<li>${U.esc(a)}</li>`).join('') + '</ul>' : ''}
      ${pp}${r.riserva ? `<div class="cl-origine">${U.esc(r.riserva)}</div>` : ''}
      <div class="azioni"><button type="button" class="b primario" onclick="Attivita.usa('${campo}')">Usa questa</button>
        <button type="button" class="b" onclick="Attivita.usa('${campo}', true)">Usa e modifico</button>
        <button type="button" class="b" onclick="Attivita.tieni('${campo}')">Tieni la mia</button></div></div>`;
  },
  usa(campo, modifico){
    const r = this.rev[campo]; if(!r) return;
    const ta = document.getElementById(campo === 'msg' ? 'at-msg' : 'at-testo');
    ta.value = r.proposta; r.scelta = modifico ? 'modificata' : 'usata';
    if(campo === 'msg' && r.oggetto && !this.v('at-ogg').trim()) document.getElementById('at-ogg').value = r.oggetto;
    if(campo === 'nota' && r.prossimo && r.prossimo.testo && !this.v('at-pp').trim()){
      document.getElementById('at-pp').value = r.prossimo.testo;
      if(r.prossimo.data) document.getElementById('at-pp-data').value = r.prossimo.data;
      if(r.prossimo.ora) document.getElementById('at-pp-ora').value = r.prossimo.ora;
    }
    document.getElementById('at-rev-' + campo).innerHTML = '';
    this.anteprima();
    if(modifico) ta.focus();
  },
  tieni(campo){
    const r = this.rev[campo]; if(r) r.scelta = 'tenuta';
    document.getElementById('at-rev-' + campo).innerHTML = '';
  },
  // VinS impara: proposta dell'LLM -> testo che hai davvero salvato
  impara(campo, finale){
    const r = this.rev[campo]; if(!r || !r.scelta) return;
    API.post('/attivita/impara', {campo: campo === 'msg' ? 'messaggio' : 'nota', canale: this.tipo === 'mail' ? 'mail' : 'whatsapp',
      tono: r.tono, proposta: r.proposta, finale, scelta: r.scelta}).catch(() => {});
  },

  async salva(){
    const v = id => this.v(id);
    const c = this.cliente();
    if(!c) return avviso('Scegli il cliente dall’elenco (o crealo prima in Clienti)', 'err');
    const msg = v('at-msg').trim();
    if(this.isMsg()){
      if(!msg) return avviso('Scrivi il messaggio', 'err');
      if(!v('at-dest')) return avviso('Nessun recapito: aggiungilo nella scheda del cliente', 'err');
    } else if(!v('at-testo').trim() && !v('at-esito')) return avviso('Scrivi cosa è successo', 'err');
    const auto = this.isMsg() && !v('at-testo').trim();
    const isApp = this.tipo === 'telefonata' && v('at-esito') === 'appuntamento';
    if(isApp && (!v('at-app-data') || !v('at-app-ora'))) return avviso('Indica giorno e ora dell’appuntamento', 'err');
    const bt = document.getElementById('at-salva'); if(bt) bt.disabled = true;
    // 1) il messaggio diventa una bozza da approvare
    let bozza = null;
    if(this.isMsg()){
      const r = await API.post('/bozze/nuova', {clienteId: c.id, canale: this.tipo === 'mail' ? 'email' : 'whatsapp',
        destinatario: v('at-dest'), oggetto: v('at-ogg').trim(), testo: msg, momento: '＋ Attività · ' + (this.tipo === 'mail' ? 'mail' : 'WhatsApp')});
      if(r.errore){ if(bt) bt.disabled = false; return avviso(r.errore, 'err'); }
      bozza = r.bozza;
      this.impara('msg', msg);
    }
    this.impara('nota', v('at-testo').trim());
    // 2) la nota nel diario del cliente
    const sp = [...document.querySelectorAll('.at-sp:checked')].map(x => x.value);
    const azioni = v('at-pp').trim() ? [{id:U.id(), testo:v('at-pp').trim(), data:v('at-pp-data') || U.oggi(), ora:v('at-pp-ora'), fatto:false}] : [];
    const extra = this.tipo === 'incontro' ? [v('at-dove') && 'Dove: ' + v('at-dove'), v('at-chi') && 'Presenti: ' + v('at-chi'), v('at-obiez') && 'Obiezioni: ' + v('at-obiez')].filter(Boolean).join(' · ') : '';
    let testoNota = auto ? this.notaAlbert(true).replace(/^[^-]*- /, '') : v('at-testo').trim();
    if(extra) testoNota = [testoNota, extra].filter(Boolean).join('\n');
    c.seguiti = c.seguiti || [];
    const n = {id:U.id(), creato:new Date().toISOString(), data:v('at-data') || U.oggi(), ora:v('at-ora'), durata:0,
      tipo:this.tipo, esito:this.tipo === 'telefonata' ? v('at-esito') : '',
      argomenti:[], testo:testoNota, azioni, fasePiramide:'', sottoprodotti:sp, modificato:new Date().toISOString(), daAttivita:true};
    if(this.tipo === 'incontro') Object.assign(n, {dove:v('at-dove'), presenti:v('at-chi'), obiezioni:v('at-obiez')});
    let appVoce = null;
    if(isApp){
      const tipoA = v('at-app-tipo'), luogo = v('at-app-luogo').trim();
      n.esito = 'parlato';
      n.appuntamento = {tipo:tipoA, data:v('at-app-data'), ora:v('at-app-ora'), luogo, stato:'preso'};
      appVoce = {id:'app-' + U.id(), t:(tipoA === 'sopralluogo' ? '🏢 Visita tecnica — ' : '🤝 Incontro — ') + c.nome + (luogo ? ' · ' + luogo.split(',')[0] : ''),
        area:'Commerciale', q:1, tipo:'una', data:v('at-app-data'), ora:v('at-app-ora'), durata:Number(v('at-app-dur')) || 60, avviso:30,
        nota:'Appuntamento preso al telefono il ' + (v('at-data') || U.oggi()).split('-').reverse().join('/') + (c.telefono ? ' · ' + c.telefono : ''),
        indirizzo:luogo, clienteId:c.id, origine:{clienteId:c.id, notaId:n.id},
        appuntamento:{stato:'preso', presoIl:v('at-data') || U.oggi(), notaId:n.id, tipo:tipoA}};
      n.appuntamento.agendaId = appVoce.id;
    }
    if(bozza) n.messaggio = {bozzaId:bozza.id, canale:bozza.canale, destinatario:bozza.destinatario, oggetto:bozza.oggetto || '', testo:msg};
    // un messaggio entra nel diario e in «Da caricare su gestionale» quando lo approvi e parte (Fonte: Messaggi inviati):
    // qui la nota si scrive solo se serve per il prossimo passo o i sottoprodotti, per non averla due volte su gestionale
    const serveNota = !bozza || azioni.length || sp.length;
    if(serveNota){
      if(bozza) n.albertDaMessaggio = true;
      c.seguiti.push(n);
      const rs = await API.post('/clienti', {clienti: STATO.clienti});
      if(rs && rs.errore) avviso('Nota non salvata: ' + rs.errore, 'err');
    }
    // v2.57.0: se il contatto è un Comune, la telefonata lo fa avanzare e fissa il prossimo richiamo
    let passo = '';
    if(this.tipo === 'telefonata' && v('at-esito')){
      const rt = await API.post('/telefonata', {clienteId:c.id, esito:v('at-esito'), testo:testoNota, luogo:isApp ? v('at-app-luogo').trim() : '',
        quando:isApp ? v('at-app-data') : v('at-pp').trim() ? v('at-pp-data') : '', ora:isApp ? v('at-app-ora') : v('at-pp').trim() ? v('at-pp-ora') : ''}).catch(e => ({errore:String(e)}));
      if(rt && rt.errore) avviso('Telefonata registrata, ma il Comune non è avanzato: ' + rt.errore, 'err'); else if(rt && rt.riassunto) passo = ' · ' + rt.riassunto;
    }
    if(sp.length) await Clienti.aggiornaContatori(null, {sett:U.settimana(n.data), sp});
    const inAgenda = azioni.length ? await Clienti.sincronizzaAgenda(c) : false;
    if(appVoce){ const ra = await API.post('/agenda', {parziale:true, voci:{nuove:[appVoce]}}); if(ra && ra.errore) avviso('Evento non creato: ' + ra.errore, 'err'); }
    if(appVoce) setTimeout(() => WaEvento.proponi({clienteId:c.id, tipo:appVoce.appuntamento.tipo, data:appVoce.data, ora:appVoce.ora, durata:appVoce.durata, luogo:appVoce.indirizzo}), 600);
    const tipo = this.tipo;
    chiudiModale();
    avviso('Registrata: ' + c.nome + passo + (bozza ? ' · bozza in «Messaggi › Da inviare»: approvala per inviarla' : '') + (sp.length ? ' · sottoprodotti' : '') + (inAgenda ? ' · prossimo passo in agenda' : '') + (appVoce ? ' · 📅 appuntamento in agenda' : ''), 'ok');
    if(typeof Albert !== 'undefined' && Albert.aggiornaBadge) Albert.aggiornaBadge();
    if(typeof vistaCorrente !== 'undefined' && vistaCorrente === 'oggi') vaiA('oggi');
    // 3) il passo successivo proposto (sempre bozza: niente parte da solo)
    const nomeB = (c.rivolgersi || c.nome || '').trim();     // v3.67.0
    if(tipo === 'telefonata' && ['non_risponde', 'segreteria'].includes(n.esito) && confirm('Non ha risposto: prepari un WhatsApp per ' + c.nome + '?'))
      setTimeout(() => this.apri(c.id, 'whatsapp', {msg: 'Buongiorno ' + nomeB + ', sono Vincenzo Vignola di Realized S.r.l.. L\'ho cercata poco fa al telefono: quando posso richiamarla?'}), 200);
    else if(tipo === 'incontro' && confirm('Prepari il messaggio di ringraziamento e riepilogo dell\'incontro?'))
      setTimeout(() => this.apri(c.id, 'whatsapp', {msg: 'Buongiorno ' + nomeB + ', grazie per l\'incontro di oggi. Come ci siamo detti: ' + (testoNota || '') + '\nResto a disposizione.'}), 200);
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `.at-tipi{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 12px}
  .at-blocco{border-left:3px solid var(--bordo);padding-left:10px;margin:4px 0 8px}
  .at-toni{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0 6px}
  .at-toni .tono-b{border:1px solid var(--bordo);background:#fff;border-radius:999px;padding:3px 10px;font-size:12.5px;cursor:pointer}
  .at-toni .tono-b.si{background:var(--blu,#1e3a8a);color:#fff;border-color:var(--blu,#1e3a8a)}
  .at-llm{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:6px}
  .at-rev{border:1px solid var(--bordo);border-radius:10px;padding:10px;margin-top:8px;background:#fafbff}
  .at-due{display:grid;grid-template-columns:1fr 1fr;gap:10px}
  .at-due pre{white-space:pre-wrap;font:inherit;font-size:13px;margin:4px 0;background:#fff;border:1px solid var(--bordo);border-radius:8px;padding:8px;max-height:220px;overflow:auto}
  .at-avvisi{margin:6px 0;padding-left:18px;font-size:12.5px;color:#92400e}
  .at-piede{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:6px 0}
  @media(max-width:640px){.at-due{grid-template-columns:1fr}}`;
  document.head.appendChild(st);
})();

/* v3.61.0 — evento WhatsApp (📎 → Evento) al cliente dopo aver fissato un appuntamento: parte solo con il tuo clic */
const WaEvento = {
  iso(data, ora, piuMin){
    const d = new Date(data + 'T' + (ora || '09:00') + ':00'); d.setMinutes(d.getMinutes() + (piuMin || 0));
    const off = -d.getTimezoneOffset(), z = (off >= 0 ? '+' : '-') + String(Math.floor(Math.abs(off) / 60)).padStart(2, '0') + ':' + String(Math.abs(off) % 60).padStart(2, '0');
    const p = n => String(n).padStart(2, '0');
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + 'T' + p(d.getHours()) + ':' + p(d.getMinutes()) + ':00' + z;
  },
  proponi(o){   // o: {clienteId, tipo:'incontro'|'sopralluogo'|'call', data, ora, durata, luogo, note}
    const c = STATO.clienti.find(x => x.id === o.clienteId); if(!c) return;
    const nomi = {incontro:'Incontro', sopralluogo:'Visita tecnica', call:'Telefonata'};
    const nome = (nomi[o.tipo] || 'Appuntamento') + ' con l’Arch. Vincenzo Vignola · Realized S.r.l.';
    const luogo = o.tipo === 'call' ? 'Telefonata · [cellulare]' : (o.luogo || c.indirizzo || '');
    const desc = (o.tipo === 'call' ? 'La chiamo io all’orario indicato.' : o.tipo === 'sopralluogo' ? 'Visita tecnica in Comune.' : 'Ci vediamo all’orario indicato.')
      + (o.note ? '\n' + o.note : '') + '\nArch. Vincenzo Vignola · 348 541 1306';
    modale(`<h3>📅 Mando l'evento su WhatsApp a ${U.esc(c.nome)}?</h3>
      <p class="cl-origine">Come «📎 → Evento» sul telefono: il cliente lo vede in chat e lo aggiunge al suo calendario. Parte dal 348 al ${U.esc(c.telefono || '—')}.</p>
      <div class="campo"><label>Titolo</label><input id="we-nome" value="${U.esc(nome)}" style="width:100%"></div>
      <div class="griglia g3"><div class="campo"><label>Giorno</label><input type="date" id="we-data" value="${U.esc(o.data)}"></div>
        <div class="campo"><label>Ora</label><input type="time" id="we-ora" value="${U.esc(o.ora || '')}"></div>
        <div class="campo"><label>Durata (min)</label><input type="number" id="we-dur" value="${o.durata || 60}"></div></div>
      <div class="campo"><label>Luogo</label><input id="we-luogo" value="${U.esc(luogo)}" style="width:100%"></div>
      <div class="campo"><label>Descrizione</label><textarea id="we-desc" rows="3" style="width:100%">${U.esc(desc)}</textarea></div>
      <div class="azioni"><button class="b primario" onclick="WaEvento.invia('${c.id}')">📅 Invia l'evento</button><button class="b" onclick="chiudiModale()">Non mandare</button></div>`);
  },
  async invia(cid){
    const v = id => (document.getElementById(id) || {}).value || '';
    if(!v('we-data') || !v('we-ora')) return avviso('Giorno e ora', 'err');
    const r = await API.post('/wa/evento', {clienteId:cid, nome:v('we-nome'), descrizione:v('we-desc'), luogo:v('we-luogo'),
      inizio:this.iso(v('we-data'), v('we-ora')), fine:this.iso(v('we-data'), v('we-ora'), +v('we-dur') || 60)});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('📅 Evento inviato su WhatsApp', 'ok');
  }
};
