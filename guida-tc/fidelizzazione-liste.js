/* 📋 Liste di fidelizzazione — v3.17.0 (14/10/2026, decisioni di Vincenzo).
   12 liste: tipo (🏢 Amministratori · 🏠 Privati · 📐 Tecnici e professionisti) × canale (WhatsApp · Mail ·
   Mailing list marketing · Recall). Le liste sono un filtro sui clienti (c.fidelizzazione), non un archivio a parte.
   Regole: si entra in lista SOLO con il consenso (data e modo); senza consenso il contatto resta «in attesa».
   Tre modi per aggiungere: 🔎 cerca un cliente · ⚡ inserimento rapido (nome + cellulare o mail, diventa cliente
   con controllo doppioni) · 📥 in blocco (elenco incollato, con anteprima). Uscita: «STOP» su WhatsApp la gestisce
   il server (controlla_diniego → diniego_imposta). Ogni cambio lascia una nota nel diario del contatto. */

const FidListe = {
  sel:null, modo:'cerca', cerca:'', blocco:'', anteprima:null,
  TIPI:{amministratori:['🏢', 'Amministratori'], privati:['🏠', 'Privati'], tecnici:['📐', 'Tecnici e professionisti']},
  CANALI:{whatsapp:['📱', 'WhatsApp'], email:['✉️', 'Mail'], mailing:['📨', 'Mailing list marketing'], recall:['📞', 'Recall telefonico'], telegram:['✈️', 'Telegram']},

  tipoDi(c){ const f = c.fidelizzazione || {}; return f.gruppo === 'tecnici' ? 'tecnici' : Fidelizzazione.ramoDi(c); },
  stato(c, k){       // 'dentro' | 'attesa' | 'pausa' | ''
    const f = c.fidelizzazione || {};
    if((f.pausa || {})[k]) return 'pausa';
    const cs = (f.consensi || {})[k];
    if((f.canali || {})[k] && cs && cs.scade && cs.scade < U.oggi()) return 'attesa';   // v3.17.2: consenso scaduto (24 mesi) = da rinnovare
    if((f.canali || {})[k] && cs) return 'dentro';
    if((f.inAttesa || {})[k]) return 'attesa';
    return '';
  },
  membri(tipo, k){ return (STATO.clienti || []).filter(c => this.tipoDi(c) === tipo && this.stato(c, k)); },
  cifre(s){ return String(s || '').replace(/\D/g, ''); },
  cellulare(t){       // +39 3xx…: true se è un cellulare italiano
    let d = this.cifre(t); if(d.startsWith('0039')) d = d.slice(4); if(d.startsWith('39') && d.length > 10) d = d.slice(2);
    return /^3\d{8,9}$/.test(d) ? '+39' + d : '';
  },
  mailOk(m){ return /^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i.test(m || ''); },
  pec(m){ return /@(pec\.|legalmail|postacert|cert\.)|\.pec\./i.test(m || ''); },
  /* v3.15.3 — recapito scelto per canale (f.recapiti[k]): fra i numeri e le mail della scheda, o uno nuovo */
  perTel(k){ return k !== 'email' && k !== 'mailing'; },
  opzioni(c, k){
    const v = this.perTel(k) ? [c.telefono].concat((c.telefoni || []).map(x => x.numero)) : [c.email, c.emailPec];
    const sc = ((c.fidelizzazione || {}).recapiti || {})[k]; if(sc) v.unshift(sc);
    const vis = new Set(); return v.map(x => (x || '').trim()).filter(x => x && !vis.has(this.perTel(k) ? this.cifre(x).slice(-9) || x : x.toLowerCase()) && vis.add(this.perTel(k) ? this.cifre(x).slice(-9) || x : x.toLowerCase()));
  },
  recapito(c, k){ return ((c.fidelizzazione || {}).recapiti || {})[k] || (this.opzioni(c, k).find(x => this.valido(x, k)) || this.opzioni(c, k)[0] || ''); },
  valido(x, k){
    if(k === 'whatsapp') return !!this.cellulare(x);
    if(k === 'telegram') return /^@\w{4,}$/.test(x) || !!this.cifre(x);
    if(k === 'recall') return !!this.cifre(x);
    return this.mailOk(x) && !this.pec(x);
  },
  idoneo(c, k){ return this.valido(this.recapito(c, k), k); },
  selRecapito(c, k, id, cambia){
    const o = this.opzioni(c, k), cur = this.recapito(c, k);
    return `<select ${id ? `id="${id}"` : ''} style="max-width:220px" ${cambia ? `onchange="FidListe.cambiaRecapito('${c.id}','${k}',this)"` : ''}>
      ${o.map(x => `<option ${x === cur ? 'selected' : ''} value="${U.esc(x)}">${U.esc(x)}${this.valido(x, k) ? '' : ' ⚠'}</option>`).join('')}
      <option value="__altro">✎ altro ${this.perTel(k) ? 'numero' + (k === 'telegram' ? ' o @utente' : '') : 'indirizzo'}…</option></select>`;
  },
  _leggiRecapito(sel, k){
    if(!sel) return null;
    if(sel.value !== '__altro') return sel.value;
    const x = (prompt(this.perTel(k) ? (k === 'telegram' ? 'Numero o @utente Telegram' : 'Numero di telefono') : 'Indirizzo mail') || '').trim();
    if(!x) return null;
    if(!this.valido(x, k)){ avviso('Recapito non valido per ' + this.CANALI[k][1], 'err'); return null; }
    return x;
  },
  async cambiaRecapito(id, k, sel){
    const x = this._leggiRecapito(sel, k), [c, f] = this._f(id); if(!x || !c) return vaiA('fidelizzazione');
    f.recapiti = Object.assign({}, f.recapiti, {[k]:x});
    if(this.perTel(k) && !this.opzioni(Object.assign({}, c, {fidelizzazione:{}}), k).some(y => this.cifre(y).slice(-9) === this.cifre(x).slice(-9)) && !/^@/.test(x))
      (c.telefoni = c.telefoni || []).push({numero:x, tipo:'altro', nota:'da Fidelizzazione'});
    if(!this.perTel(k) && !c.email) c.email = x;
    this._nota(c, 'Recapito per ' + this.CANALI[k][1] + ': ' + x);
    await this._salva('Recapito aggiornato');
  },

  async render(schede){
    if(!(STATO.clienti || []).length){ try { STATO.clienti = (await API.get('/clienti')).clienti || []; } catch(e){} }
    const griglia = `<table class="tab fl-griglia"><thead><tr><th></th>${Object.values(this.CANALI).map(([i, n]) => `<th>${i} ${n}</th>`).join('')}</tr></thead>
      <tbody>${Object.entries(this.TIPI).map(([t, [it, nt]]) => `<tr><th style="text-align:left">${it} ${nt}</th>${Object.keys(this.CANALI).map(k => {
        const m = this.membri(t, k), d = m.filter(c => this.stato(c, k) === 'dentro').length, a = m.length - d, on = this.sel && this.sel[0] === t && this.sel[1] === k;
        return `<td style="text-align:center;cursor:pointer;${on ? 'background:#001F52;color:#fff' : ''}" onclick="FidListe.sel=['${t}','${k}'];vaiA('fidelizzazione')">
          <b style="font-size:1.3em">${d}</b>${a ? `<br><small>+${a} in attesa/pausa</small>` : ''}</td>`; }).join('')}</tr>`).join('')}</tbody></table>`;
    return `${schede}<section class="scheda"><h2>📋 Liste di fidelizzazione</h2>
      <p class="cl-origine">Si entra in una lista solo con il consenso (data e modo). Chi risponde «STOP» su WhatsApp esce da solo. Clic su una casella per vedere la lista.</p>
      <div class="azioni"><button class="b primario" onclick="FidListe.outlook()" title="CSV per Outlook › Contatti › Importa: tutti gli iscritti con consenso, con categorie per lista">⬇ Esporta per Outlook (newsletter)</button>
        <label class="cl-origine"><input type="checkbox" id="fl-ol-attesa"> includi anche «in attesa di consenso» (categoria a parte, da non usare per l'invio)</label>
        <label class="cl-origine"><input type="checkbox" id="fl-ol-nuovi" checked> <b>solo i nuovi</b> (mai esportati): Outlook non riconosce i contatti già presenti e li raddoppierebbe</label></div>
      ${griglia}</section>${await this.campagna()}${this.scadenze()}${this.sel ? this.lista() : ''}${this.tutti()}${this.daContattare()}${this.aggiungi()}`;
  },

  /* v3.17.2 — 📝 da contattare per il consenso: contattati e non contrari, senza consenso valido (o in scadenza entro 30 giorni).
     Il consenso si registra caricando la scheda M-PRIV-01 firmata: resta archiviata e ogni consenso vi fa riferimento. */
  RE_NO:/non (è |e )?interessat|non vuole|non ricontatt|non richiamare|cancellare|disattivat|inesistent|non (è|e') più amministrat|deceduto|numero errato/i,
  consensoValido(c){ const cs = (c.fidelizzazione || {}).consensi || {}, tra30 = Clienti.piuGiorni ? Clienti.piuGiorni(30) : U.oggi();
    return Object.values(cs).some(x => x && (!x.scade || x.scade > tra30)); },
  candidati(){
    return (STATO.clienti || []).filter(c => ((c.seguiti || []).length || Object.keys(c.contattati || {}).length) && !c.cestino && !c.fuoriTarget
      && !(c.nienteInformative || {}).attivo && !(c.fidelizzazione || {}).esclusoConsenso && !this.RE_NO.test((c.seguiti || []).map(n => n.testo || '').join(' ')) && !this.consensoValido(c))
      .sort((a, b) => (+!!Object.keys((b.fidelizzazione || {}).inAttesa || {}).length - +!!Object.keys((a.fidelizzazione || {}).inAttesa || {}).length) || (a.nome || '').localeCompare(b.nome || ''));
  },
  daContattare(){
    const el = this.candidati(); if(!el.length) return '';
    const ult = c => (c.seguiti || []).map(n => n.data || '').sort().pop() || '';
    return `<section class="scheda"><div class="azioni"><h2 style="margin:0">📝 Da contattare per il consenso <small>(${el.length})</small></h2><span style="flex:1"></span>
        <button class="b piccolo giallo" onclick="FidListe.firmaTelefono('')" title="Contatto nuovo: compila e firma sul telefono, la scheda cliente nasce alla firma">📱 Nuovo contatto: M-PRIV-01 sul telefono</button>
        <a class="b piccolo" href="/api/privacy/vuota" target="_blank">🖨 Scheda M-PRIV-01 vuota</a></div>
      <p class="cl-origine">Già contattati, non contrari, senza consenso valido. Fai firmare la scheda, poi <b>📎 Carica firmata</b>: viene archiviata e i consensi spuntati entrano nelle liste per 24 mesi, con il riferimento alla scheda.</p>
      <table class="tab"><thead><tr><th>Contatto</th><th>Cellulare</th><th>Mail</th><th>Ultimo contatto</th><th>Stato</th><th></th></tr></thead><tbody>
      ${el.map(c => { const f = c.fidelizzazione || {}, sc = Object.values(f.consensi || {}).find(x => x && x.scade);
        return `<tr><td><a onclick="Clienti.apri('${c.id}')">${U.esc(c.nome || '—')}</a></td><td><small>${U.esc(this.cellulare(c.telefono) || c.telefono || '—')}</small></td>
          <td><small>${U.esc(c.email || '—')}</small></td><td><small>${U.data(ult(c))}</small></td>
          <td><small>${sc ? '⌛ scade il ' + U.data(sc.scade) : Object.keys(f.inAttesa || {}).length ? '⏳ in attesa' : 'da chiedere'}</small></td>
          <td style="white-space:nowrap"><button class="b piccolo giallo" onclick="FidListe.aggiungiInvio('${c.id}')" title="Ha detto sì a voce o per messaggio: lo metto subito nelle liste per l'invio">➕ Aggiungi all'invio</button>
            <button class="b piccolo" onclick="FidListe.firmaTelefono('${c.id}')" title="La scheda M-PRIV-01 da firmare col dito sul telefono o tablet (QR)">📱 Firma sul telefono</button>
            <button class="b piccolo primario" onclick="FidListe.caricaScheda('${c.id}')">📎 Carica firmata</button>
            <button class="b piccolo fantasma" title="Togli da questo elenco (non va contattato per il consenso)" onclick="FidListe.togliDaContattare('${c.id}')">✕ Togli</button></td></tr>`; }).join('')}</tbody></table></section>`;
  },
  /* v3.17.5 — ➕ aggiunta all'invio con consenso verbale (telefono, di persona, messaggio): 24 mesi, scheda M-PRIV-01 da far firmare */
  /* v3.17.8 — ✕ togli da tutte le liste (resta traccia nella scheda e nel diario) e 🧹 pulizia doppioni */
  _togli(c, motivo){
    const f = c.fidelizzazione = Object.assign({}, c.fidelizzazione), ks = Object.keys(f.canali || {}).filter(k => f.canali[k]);
    f.canali = {}; f.inAttesa = {}; f.attiva = false;
    f.uscite = (f.uscite || []).concat(ks.map(k => ({canale:k, il:U.oggi(), motivo})));
    f.esclusoConsenso = {il:U.oggi(), motivo};
    this._nota(c, 'Tolto da tutte le liste di invio (' + (ks.map(k => (this.CANALI[k] || [, k])[1]).join(', ') || '—') + '): ' + motivo);
  },
  async togliTutto(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const m = prompt('Togliere ' + c.nome + ' da tutte le liste di invio?\nMotivo:', 'non vuole essere contattata/o'); if(m === null) return;
    this._togli(c, m.trim() || 'tolto a mano');
    await this._salva(c.nome + ' tolto dalle liste');
  },
  async doppioni(){
    const el = (STATO.clienti || []).filter(c => Object.keys(this.CANALI).some(k => this.stato(c, k)) && !(c.prova || (c.fidelizzazione || {}).prova));
    const chiavi = c => [this.cifre(this.recapito(c, 'whatsapp') || c.telefono).slice(-9), (this.recapito(c, 'email') || c.email || '').toLowerCase()].filter(x => x && x.length > 5);
    const gruppi = [], visto = new Set();
    el.forEach(c => { if(visto.has(c.id)) return;
      const g = el.filter(x => x.id === c.id || chiavi(x).some(k => chiavi(c).includes(k)));
      if(g.length > 1){ g.forEach(x => visto.add(x.id)); gruppi.push(g); } });
    if(!gruppi.length) return avviso('Nessun doppione tra gli iscritti ✓', 'ok');
    const peso = c => (c.seguiti || []).length * 10 + Object.keys((c.fidelizzazione || {}).consensi || {}).length;
    const piano = gruppi.map(g => { const o = g.slice().sort((a, b) => peso(b) - peso(a)); return {tieni:o[0], via:o.slice(1)}; });
    if(!confirm('Doppioni trovati (stesso cellulare o mail):\n\n' + piano.map(p => '✓ tengo ' + p.tieni.nome + '\n   ✕ tolgo ' + p.via.map(x => x.nome).join(', ')).join('\n') +
      '\n\nLe schede tolte restano in Clienti, solo fuori dalle liste. Procedo?')) return;
    piano.forEach(p => p.via.forEach(c => this._togli(c, 'doppione di ' + p.tieni.nome)));
    await this._salva('🧹 ' + piano.reduce((n, p) => n + p.via.length, 0) + ' doppioni tolti dalle liste');
  },
  /* v3.5 — firma digitale: QR/link alla scheda M-PRIV-01 da firmare col dito; alla firma consensi e ricevuta si archiviano da soli */
  async firmaTelefono(id){
    const r = await API.post('/privacy/link', {clienteId:id}); if(r.errore) return avviso(r.errore, 'err');
    modale(`<h3>📱 Firma sul telefono · ${U.esc(r.nome)}</h3>
      <p class="cl-origine">Inquadra il QR con il telefono (Pixel, collegato a Tailscale): il cliente compila la M-PRIV-01 (🎤 microfono della tastiera per scrivere a voce), sceglie i consensi e firma. Alla firma VinS crea il PDF, registra i consensi e, se è un contatto nuovo, crea la scheda. Senza rete la scheda resta sul telefono e parte quando torna la connessione. Il link vale 7 giorni e una sola firma.</p>
      ${r.firmaTc ? '' : `<div class="box giallo">✍️ La tua firma di TC non è ancora salvata: apri <a href="${U.esc(r.url.split('/api/')[0])}/api/privacy/pagina?tc=1" target="_blank">questa pagina</a> sul telefono e firmala una volta.</div>`}
      <div style="width:220px;margin:8px auto">${r.qr}</div>
      <p style="word-break:break-all"><small>${U.esc(r.url)}</small></p>
      <div class="azioni"><button class="b" onclick="navigator.clipboard.writeText('${U.esc(r.url)}');avviso('Link copiato','ok')">📋 Copia link</button>
        <a class="b" href="${U.esc(r.url).replace('100.123.10.71', '127.0.0.1')}" target="_blank">🖥 Apri qui</a>
        <button class="b fantasma" onclick="chiudiModale();vaiA('fidelizzazione')">Chiudi</button></div>`);
  },
  async togliDaContattare(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const m = prompt('Togliere ' + c.nome + ' da «Da contattare per il consenso»?\nMotivo (facoltativo, es. non interessato, doppione, non è amministratore):', 'non vuole essere contattata/o');
    if(m === null) return;
    const f = c.fidelizzazione = Object.assign({}, c.fidelizzazione);
    f.esclusoConsenso = {il:U.oggi(), motivo:m.trim()};
    this._nota(c, 'Tolto da «Da contattare per il consenso»' + (m.trim() ? ': ' + m.trim() : ''));
    await this._salva(c.nome + ' tolto dall\'elenco');
  },
  aggiungiInvio(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const K = {email:'✉️ Mail', mailing:'📨 Mailing list (newsletter)', whatsapp:'📱 WhatsApp', telegram:'✈️ Telegram', recall:'📞 Telefonate'};
    modale(`<h3>➕ Aggiungi all'invio · ${U.esc(c.nome)}</h3>
      <div class="griglia g2"><div class="campo"><label>Cellulare</label><input id="ai-tel" value="${U.esc(this.cellulare(c.telefono) || c.telefono || '')}"></div>
        <div class="campo"><label>Mail</label><input id="ai-mail" value="${U.esc(c.email || '')}"></div></div>
      ${Object.entries(K).map(([k, n]) => `<label style="display:inline-block;margin-right:12px"><input type="checkbox" class="ai-k" value="${k}" ${['email', 'mailing', 'whatsapp'].includes(k) ? 'checked' : ''}> ${n}</label>`).join('')}
      <div class="griglia g2" style="margin-top:8px"><div class="campo"><label>Consenso dato</label><select id="ai-modo">${Fidelizzazione.MODI_CONSENSO.concat(['indicato da Vincenzo']).map(m => `<option>${m}</option>`).join('')}</select></div>
        <div class="campo"><label>Il</label><input type="date" id="ai-il" value="${U.oggi()}"></div></div>
      <p class="cl-origine">Valido 24 mesi. Resta «scheda da firmare» finché non carichi la M-PRIV-01 firmata.</p>
      <div class="azioni"><button class="b primario" onclick="FidListe.confermaInvio('${id}')">Aggiungi</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },
  async confermaInvio(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const g = x => (document.getElementById(x) || {}).value || '', ks = [...document.querySelectorAll('.ai-k:checked')].map(x => x.value);
    const tel = g('ai-tel').trim(), mail = g('ai-mail').trim(), modo = g('ai-modo'), il = g('ai-il') || U.oggi();
    if(!ks.length) return avviso('Scegli almeno un canale', 'err');
    if(ks.some(k => k === 'email' || k === 'mailing') && (!this.mailOk(mail) || this.pec(mail))) return avviso('Serve una mail valida (non PEC)', 'err');
    if(ks.includes('whatsapp') && !this.cellulare(tel)) return avviso('Per WhatsApp serve un cellulare (+39 3…)', 'err');
    if(mail) c.email = mail;
    if(tel && this.cifre(tel).slice(-9) !== this.cifre(c.telefono).slice(-9)){ (c.telefoni = c.telefoni || []).unshift({numero:this.cellulare(tel) || tel, tipo:'cellulare'}); c.telefono = this.cellulare(tel) || tel; }
    const f = c.fidelizzazione = Object.assign({}, c.fidelizzazione), d = new Date(il + 'T12:00:00'); d.setDate(d.getDate() + 730);
    ['canali', 'consensi', 'recapiti', 'inAttesa', 'pausa'].forEach(k => f[k] = Object.assign({}, f[k]));
    ks.forEach(k => { f.canali[k] = true; f.consensi[k] = {il, modo, scade:d.toISOString().slice(0, 10), nota:'consenso verbale · scheda M-PRIV-01 da far firmare'};
      f.recapiti[k] = this.perTel(k) ? (this.cellulare(c.telefono) || c.telefono) : c.email; delete f.inAttesa[k]; delete f.pausa[k]; });
    if(!f.ramo && !f.gruppo) f.ramo = Fidelizzazione.ramoDi(c); f.livello = f.livello || (ks.includes('mailing') ? 'mailing' : 'fidelizzato'); f.dal = f.dal || il;
    Fidelizzazione.applica(c, {});
    this._nota(c, 'Aggiunto all\'invio (' + ks.map(k => (this.CANALI[k] || [, k])[1]).join(', ') + '): consenso ' + modo + ' il ' + U.data(il) + ', valido 24 mesi · scheda da far firmare');
    chiudiModale();
    await this._salva('➕ ' + c.nome + ' aggiunto all\'invio');
  },
  caricaScheda(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const K = {email:'✉️ Mail (comunicazioni commerciali)', newsletter:'📰 Newsletter ed eventi', whatsapp:'📱 Cellulare: WhatsApp', recall:'📞 Cellulare: telefonate', telegram:'✈️ Telegram'};
    modale(`<h3>📎 Scheda privacy firmata · ${U.esc(c.nome)}</h3>
      <p class="cl-origine">Modello M-PRIV-01 v1.2.0. Spunta solo i consensi segnati «SÌ» sulla scheda. Validità 24 mesi.</p>
      <div class="campo"><label>Foto o PDF della scheda firmata</label><input type="file" id="pr-file" accept="image/*,application/pdf"></div>
      <div class="campo"><label>Data della firma</label><input type="date" id="pr-il" value="${U.oggi()}"></div>
      ${Object.entries(K).map(([k, n]) => `<label style="display:block"><input type="checkbox" class="pr-k" value="${k}"> ${n}</label>`).join('')}
      <div class="azioni"><button class="b primario" onclick="FidListe.inviaScheda('${id}')">Archivia e registra i consensi</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },
  async inviaScheda(id){
    const f = (document.getElementById('pr-file').files || [])[0]; if(!f) return avviso('Allega la scheda firmata', 'err');
    const sel = [...document.querySelectorAll('.pr-k:checked')].map(x => x.value);
    const canali = sel.flatMap(k => k === 'email' ? ['email', 'mailing'] : k === 'newsletter' ? ['newsletter', 'mailing'] : [k]).filter((x, i, a) => a.indexOf(x) === i);
    const no = [...document.querySelectorAll('.pr-k:not(:checked)')].map(x => x.value);
    const dati = await new Promise(ok => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(f); });
    const r = await API.post('/privacy/archivia', {clienteId:id, canali, no, il:document.getElementById('pr-il').value, mime:f.type, dati});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    STATO.clienti = (await API.get('/clienti')).clienti || STATO.clienti;   // il server ha scritto la scheda: ricarico
    avviso('📎 Scheda archiviata · ' + (canali.length ? canali.length + ' consensi validi fino al ' + U.data(r.scade) : 'nessun consenso dato'), 'ok');
    vaiA('fidelizzazione');
  },
  /* v3.17.4 — dati modificabili dalle liste: tipologia del contatto, cellulare e mail (scritti anche nella scheda del cliente) */
  PROFESSIONI:{amministratore:'Amministratore', tecnico:'Tecnico', architetto:'Architetto', ingegnere:'Ingegnere', geometra:'Geometra',
               avvocato:'Avvocato', commercialista:'Commercialista', privato:'Privato', condominio:'Condominio', azienda:'Azienda / impresa', altro:'Altro'},
  professione(c){ return c.professione && this.PROFESSIONI[c.professione] ? c.professione
    : ({amministratore:'amministratore', condominio:'condominio', privato:'privato', tecnico:'tecnico', avvocato:'avvocato', azienda:'azienda'}[c.tipoSoggetto || c.ruolo] || 'altro'); },
  async modifica(id, campo, v){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const f = c.fidelizzazione = Object.assign({}, c.fidelizzazione); f.recapiti = Object.assign({}, f.recapiti); v = (v || '').trim();
    if(campo === 'tipo'){
      c.professione = v;
      c.tipoSoggetto = ['amministratore', 'avvocato', 'tecnico', 'privato'].includes(v) ? v : ['architetto', 'ingegnere', 'geometra'].includes(v) ? 'tecnico' : 'altro';
      if(v === 'amministratore' || v === 'condominio'){ delete f.gruppo; f.ramo = 'amministratori'; }
      else if(v === 'privato'){ delete f.gruppo; f.ramo = 'privati'; }
      else f.gruppo = 'tecnici';
      this._nota(c, 'Tipologia del contatto: ' + this.PROFESSIONI[v]);
    } else if(campo === 'cellulare'){
      const n = this.cellulare(v) || v; if(!this.cifre(n)) return avviso('Numero non valido', 'err');
      if(c.telefono && this.cifre(c.telefono).slice(-9) !== this.cifre(n).slice(-9) && !(c.telefoni || []).some(x => this.cifre(x.numero).slice(-9) === this.cifre(c.telefono).slice(-9)))
        (c.telefoni = c.telefoni || []).push({numero:c.telefono, tipo:'altro', nota:'numero precedente'});
      if(!(c.telefoni || []).some(x => this.cifre(x.numero).slice(-9) === this.cifre(n).slice(-9))) (c.telefoni = c.telefoni || []).unshift({numero:n, tipo:this.cellulare(n) ? 'cellulare' : 'altro'});
      c.telefono = n; ['whatsapp', 'telegram', 'recall'].forEach(k => { if(f.recapiti[k] || (f.canali || {})[k]) f.recapiti[k] = n; });
      this._nota(c, 'Cellulare per le liste: ' + n);
    } else if(campo === 'mail'){
      if(!this.mailOk(v) || this.pec(v)) return avviso('Mail non valida (la PEC non va nelle liste)', 'err');
      c.email = v; ['email', 'mailing'].forEach(k => { f.recapiti[k] = v; });
      this._nota(c, 'Mail per le liste: ' + v);
    }
    await this._salva('Dati aggiornati: ' + (c.nome || ''));
  },
  /* v3.18.0 — 📣 Campagna WhatsApp (strada A): gruppo → testo → destinatari → 🧪 prova solo al TEST o ▶ approva e avvia.
     Invio in fila dal server (45–90 s, 9–19 lun–ven, max 30 al giorno). {nome} = nome nel saluto. */
  camp:{gruppi:['amministratori'], titolo:'', testi:null, comp:{titolo:'', punti:['', '', ''], offerta:'', invito:'Vuole un sopralluogo gratuito? Mi risponda *SÌ*.'}, immagine:'', allega:true},
  TESTI_BASE:{
    amministratori:'Buongiorno{nome}, con le prime piogge aumentano i distacchi da cornicioni e frontalini.\n🧗 Messa in sicurezza su fune, *senza ponteggi*, in pochi giorni.\n🐦 Ottobre: −10% su dissuasori e pulizia dal guano (intervento ordinario, senza delibera).\n💶 Lavori a rate a tasso 0 per il condominio.\nVuole un sopralluogo gratuito? Mi risponda *SÌ*.\n\n— *Arch. Vincenzo Vignola*\nin collaborazione con Realized S.r.l.\n📞 [cellulare]\n✉️ vgdvignola@gmail.com\n\n_Per non ricevere altri messaggi risponda NO._',
    tecnici:'Buongiorno{nome}, lavoriamo in quota *senza ponteggi*: rilievi, ispezioni e interventi per i suoi cantieri e i suoi clienti.\n🏛️ Restauri su edifici vincolati con Realized Restauri (SOA OG2 e OS2A).\n🤝 Sopralluogo congiunto gratuito sul suo prossimo intervento.\nLe interessa? Mi risponda *SÌ* e la richiamo.\n\n— *Arch. Vincenzo Vignola*\nin collaborazione con Realized S.r.l.\n📞 [cellulare]\n✉️ vgdvignola@gmail.com\n\n_Per non ricevere altri messaggi risponda NO._',
    privati:'Buongiorno{nome}, prima delle piogge conviene controllare balconi, terrazzi e grondaie di casa.\n🍂 Ottobre: −10% sulla pulizia di grondaie e pluviali.\n💶 Lavori subito, *prima rata a lavori finiti*.\nVuole un sopralluogo gratuito? Mi risponda *SÌ*.\n\n— *Arch. Vincenzo Vignola*\nin collaborazione con Realized S.r.l.\n📞 [cellulare]\n✉️ vgdvignola@gmail.com\n\n_Per non ricevere altri messaggi risponda NO._'},
  GRUPPI_CAMP:{amministratori:'🏢 Amministratori', tecnici:'📐 Tecnici', privati:'🏠 Privati'},
  async campagna(){
    const k = this.camp; k.testi = k.testi || Object.assign({}, this.TESTI_BASE);
    let st = {}, dest = []; try { st = await API.get('/campagna-wa'); dest = (await API.post('/campagna-wa/destinatari', {gruppi:k.gruppi})).destinatari || []; } catch(e){}
    const a = st.attiva, ult = (st.storico || []).slice(-1)[0];
    const riep = c => { const q = c.coda || [], n = s => q.filter(x => x.stato === s).length, e = c.esiti || {};
      return `${c.test ? '🧪 PROVA · ' : ''}<b>${U.esc(c.titolo)}</b> · ${n('inviato')} inviati · ${n('in_coda')} in coda · ${n('errore')} errori · ${c.stato}`
        + (e.risposte !== undefined ? ` · 💬 ${e.risposte} risposte · ✅ ${e.si} SÌ · ❌ ${e.no} NO · 📞 ${e.richiami} richiami` : ''); };
    let cal = []; try { cal = (await API.get('/campagne-calendario')).voci || []; } catch(e){}
    const cp = k.comp;
    return `<section class="scheda"><h2>📣 Campagna WhatsApp</h2>
      <p class="cl-origine">Un messaggio per contatto dal 348 541 1306, in fila (ogni 45–90 s, 9–19 lun–ven, max ${st.max || 30} al giorno · oggi ${st.inviatiOggi || 0}). Solo iscritti con consenso WhatsApp. <b>{nome}</b> = nome nel saluto.</p>
      ${a ? `<div class="box giallo">▶ In corso: ${riep(a)} <button class="b piccolo" onclick="FidListe.campFerma()">⏹ Ferma</button> <button class="b piccolo fantasma" onclick="vaiA('fidelizzazione')">↻</button></div>`
          : ult ? `<p class="cl-origine">Ultima: ${riep(ult)}</p>` : ''}
      ${(st.storico || []).length > 1 ? `<details><summary class="cl-origine" style="cursor:pointer">📊 Risultati delle ultime campagne</summary>${(st.storico || []).slice(-8).reverse().map(c => '<p class="cl-origine">' + U.data((c.avviata || '').slice(0, 10)) + ' · ' + riep(c) + '</p>').join('')}</details>` : ''}
      ${cal.length ? `<details ${cal.length ? '' : ''}><summary style="cursor:pointer;font-weight:600">📅 Prossime uscite (${cal.length})</summary>
        <table class="tab">${cal.map(v => `<tr><td>${U.data(v.data)}</td><td>${v.tipo === 'newsletter' ? '📰' : '🎉'} ${U.esc(v.titolo)}${v.ramo ? ' <small>(' + U.esc(v.ramo) + ')</small>' : ''}<br><small>${U.esc(v.servizio || '')}</small></td>
          <td><button class="b piccolo" onclick="FidListe.prepara(${U.esc(JSON.stringify(JSON.stringify(v)))})">✍️ Prepara</button></td></tr>`).join('')}</table></details>` : ''}
      <div class="scheda" style="background:#FFFBE0"><b>✍️ Scrivi una volta, tre canali</b> <small class="cl-origine">WhatsApp per gruppo + copertina · mail .eml per Outlook · testo per Telegram</small>
        <div class="campo"><label>Titolo del messaggio</label><input id="cp-tit" value="${U.esc(cp.titolo)}" placeholder="Prima delle piogge, il palazzo è pronto?"></div>
        ${[0, 1, 2].map(i => `<div class="campo"><label>Punto ${i + 1} (con emoji)</label><input class="cp-p" value="${U.esc(cp.punti[i] || '')}" placeholder="🧗 messa in sicurezza su fune, senza ponteggi"></div>`).join('')}
        <div class="campo"><label>Offerta del mese (facoltativa)</label><input id="cp-off" value="${U.esc(cp.offerta)}" placeholder="🏷️ Ottobre: −10% su dissuasori e pulizia dal guano"></div>
        <div class="campo"><label>Invito</label><input id="cp-inv" value="${U.esc(cp.invito)}"></div>
        <div class="azioni"><button class="b primario" onclick="FidListe.componi()">✍️ Componi i testi per i gruppi</button>
          <button class="b" onclick="FidListe.genCopertina(this)">🖼 Genera copertina</button>
          <button class="b" onclick="FidListe.eml()">⬇ Mail per Outlook (.eml)</button>
          <button class="b" onclick="FidListe.telegram()">📋 Copia per Telegram</button></div>
        ${k.immagine ? `<div style="display:flex;gap:10px;align-items:flex-start"><img src="/api/copertina/file?p=${encodeURIComponent(k.immagine)}" style="width:180px;border-radius:8px;border:1px solid #ddd">
          <label><input type="checkbox" ${k.allega ? 'checked' : ''} onchange="FidListe.camp.allega=this.checked"> allega la copertina ai messaggi WhatsApp</label></div>` : ''}</div>
      <div class="campo"><label>Titolo (per te)</label><input id="cw-tit" value="${U.esc(k.titolo || 'Ottobre 2026 · prime piogge')}" oninput="FidListe.camp.titolo=this.value"></div>
      <div class="azioni">${Object.entries(this.GRUPPI_CAMP).map(([g, n]) => `<label style="margin-right:12px"><input type="checkbox" ${k.gruppi.includes(g) ? 'checked' : ''}
        onchange="FidListe.camp.gruppi=[...document.querySelectorAll('.cw-g:checked')].map(x=>x.value);FidListe._salvaTesti();vaiA('fidelizzazione')" class="cw-g" value="${g}"> ${n}</label>`).join('')}</div>
      ${k.gruppi.map(g => `<div class="campo"><label>${this.GRUPPI_CAMP[g]} · testo</label><textarea class="cw-t" data-g="${g}" rows="8" style="width:100%" oninput="FidListe.camp.testi['${g}']=this.value">${U.esc(k.testi[g])}</textarea></div>`).join('')}
      <p class="cl-origine"><b>Destinatari veri: ${dest.length}</b>${dest.length ? ' · ' + dest.map(x => U.esc(x.nome)).join(', ') : ''}</p>
      <div class="azioni"><button class="b giallo" onclick="FidListe.campAvvia(true)" ${a ? 'disabled' : ''}>🧪 Invia solo al TEST (377 961 0657)</button>
        <button class="b primario" onclick="FidListe.campAvvia(false)" ${a || !dest.length ? 'disabled' : ''}>▶ Approva e avvia (${dest.length})</button></div></section>`;
  },
  _leggiComp(){ const g = id => (document.getElementById(id) || {}).value || '', c = this.camp.comp;
    if(!document.getElementById('cp-tit')) return c;
    c.titolo = g('cp-tit').trim(); c.punti = [...document.querySelectorAll('.cp-p')].map(x => x.value.trim()); c.offerta = g('cp-off').trim(); c.invito = g('cp-inv').trim(); return c; },
  testoComp(c){ return `*${c.titolo}*\n\nBuongiorno{nome},\n${c.punti.filter(Boolean).map(p => '- ' + p).join('\n')}${c.offerta ? '\n\n> ' + c.offerta : ''}${c.invito ? '\n\n👉 ' + c.invito : ''}` + (typeof FIRMA_WA !== 'undefined' ? FIRMA_WA : ''); },
  componi(){
    const c = this._leggiComp(); if(!c.titolo) return avviso('Scrivi almeno il titolo', 'err');
    this._salvaTesti(); this.camp.gruppi.forEach(g => { this.camp.testi[g] = this.testoComp(c); });
    if(!this.camp.titolo) this.camp.titolo = c.titolo;
    avviso('✍️ Testi composti per ' + this.camp.gruppi.length + ' gruppi: correggili se serve', 'ok'); vaiA('fidelizzazione');
  },
  async genCopertina(bt){
    const c = this._leggiComp(); if(!c.titolo) return avviso('Scrivi il titolo', 'err');
    bt.disabled = true; bt.textContent = '🖼 Genero…';
    const r = await API.post('/copertina', {titolo:c.titolo, punti:c.punti, offerta:c.offerta.replace(/\*/g, ''), invito:c.invito.replace(/\*/g, ''), occhiello:' · ' + new Date().toLocaleDateString('it-IT', {month:'long', year:'numeric'})});
    bt.disabled = false; bt.textContent = '🖼 Genera copertina';
    if(r.errore) return avviso(r.errore, 'err');
    this._salvaTesti(); this.camp.immagine = r.file; vaiA('fidelizzazione');
  },
  async eml(){
    const c = this._leggiComp(); if(!c.titolo) return avviso('Scrivi il titolo', 'err');
    const res = await fetch('/api/campagna-wa/eml', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({titolo:c.titolo, punti:c.punti.map(p => p.replace(/\*/g, '')), offerta:c.offerta.replace(/\*/g, ''), invito:c.invito.replace(/\*/g, ''), immagine:this.camp.immagine})});
    const a = document.createElement('a'); a.href = URL.createObjectURL(await res.blob()); a.download = U.oggi() + '_campagna_' + (c.titolo || 'mail').slice(0, 30).replace(/[^\w]+/g, '-') + '_da-inviare.eml'; a.click();
    avviso('⬇ Mail pronta: doppio clic → Outlook → Inoltra, CCN e Invia', 'ok');
  },
  async telegram(){
    const c = this._leggiComp(); const t = this.testoComp(c).replace('{nome}', '').replace('Buongiorno,', 'Buongiorno a tutti,');
    try { await navigator.clipboard.writeText(t); avviso('📋 Testo per il canale Telegram copiato', 'ok'); } catch(e){ prompt('Copia il testo:', t); }
  },
  prepara(js){
    const v = JSON.parse(js), c = this.camp.comp;
    c.titolo = v.tipo === 'newsletter' ? 'Novità di ' + new Date(v.data).toLocaleDateString('it-IT', {day:'2-digit', month:'long'}) : v.titolo;
    if(v.servizio) c.punti = ['🧗 ' + v.servizio, c.punti[1] || '', c.punti[2] || ''];
    if(v.ramo) this.camp.gruppi = [v.ramo === 'privati' ? 'privati' : 'amministratori'];
    this.camp.titolo = v.titolo + ' · ' + U.data(v.data); vaiA('fidelizzazione');
  },
  _salvaTesti(){ document.querySelectorAll('.cw-t').forEach(t => { this.camp.testi[t.dataset.g] = t.value; }); },
  async campAvvia(test){
    this._salvaTesti(); const k = this.camp;
    if(!k.gruppi.length) return avviso('Scegli almeno un gruppo', 'err');
    const msg = test ? 'Invio di PROVA: ' + k.gruppi.length + ' messaggi (uno per gruppo) SOLO al 377 961 0657. Procedo?'
                     : 'Avvio la campagna «' + (k.titolo || '') + '» ai destinatari dei gruppi ' + k.gruppi.join(', ') + '.\nPartono in fila dal 348 541 1306. Confermi?';
    if(!confirm(msg)) return;
    const r = await API.post('/campagna-wa/avvia', {gruppi:k.gruppi, testi:k.testi, test, titolo:k.titolo || 'Campagna WhatsApp', immagine:k.allega ? k.immagine : ''});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(test ? '🧪 Prova avviata: guarda il telefono del 377' : '▶ Campagna avviata', 'ok');
    vaiA('fidelizzazione');
  },
  async campFerma(){ if(!confirm('Fermare la campagna? I messaggi già inviati restano.')) return; await API.post('/campagna-wa/ferma', {}); vaiA('fidelizzazione'); },
  /* v3.5 — ⌛ consensi in scadenza nei prossimi 60 giorni (o scaduti): da rinnovare con la scheda o a voce */
  scadenze(){
    const oggi = U.oggi(), d = new Date(); d.setDate(d.getDate() + 60); const lim = d.toISOString().slice(0, 10);
    const el = (STATO.clienti || []).filter(c => !c.prova).map(c => [c, Object.entries((c.fidelizzazione || {}).consensi || {}).filter(([, x]) => x && x.scade && x.scade <= lim)])
      .filter(([, l]) => l.length);
    if(!el.length) return '';
    return `<section class="scheda"><h2>⌛ Consensi in scadenza <small>(${el.length})</small></h2>
      <p class="cl-origine">Scadono entro 60 giorni o sono già scaduti: chiedi il rinnovo (scheda M-PRIV-01 o a voce) e registralo con «➕ Aggiungi all'invio».</p>
      <table class="tab">${el.map(([c, l]) => `<tr><td><a onclick="Clienti.apri('${c.id}')">${U.esc(c.nome)}</a></td>
        <td><small>${l.map(([k, x]) => (this.CANALI[k] || [, k])[1] + ': ' + (x.scade < oggi ? '⚠ scaduto ' : '') + U.data(x.scade)).join(' · ')}</small></td>
        <td><button class="b piccolo" onclick="FidListe.aggiungiInvio('${c.id}')">🔁 Rinnova</button></td></tr>`).join('')}</table></section>`;
  },
  /* v3.17.3 — 👥 tutti gli iscritti in un elenco solo: canali con stato, recapiti, consenso e scheda */
  tutti(){
    const ST = {dentro:'✅', attesa:'⏳', pausa:'⏸'}, oggi = U.oggi();
    const el = (STATO.clienti || []).filter(c => Object.keys(this.CANALI).some(k => this.stato(c, k))).sort((a, b) => (a.nome || '').localeCompare(b.nome || ''));
    return `<section class="scheda"><div class="azioni"><h2 style="margin:0">👥 Tutti gli iscritti <small>(${el.length})</small></h2><span style="flex:1"></span>
        <button class="b piccolo" onclick="FidListe.doppioni()" title="Stesso cellulare o stessa mail: tiene la scheda con più note, toglie le altre dalle liste">🧹 Pulisci doppioni</button>
        <button class="b piccolo" onclick="FidListe.outlook()">⬇ Esporta per Outlook</button></div>
      ${el.length ? `<table class="tab"><thead><tr><th>Contatto</th><th>Tipo</th>${Object.values(this.CANALI).map(([i, n]) => `<th title="${n}">${i}</th>`).join('')}<th>Cellulare</th><th>Mail</th><th>Consenso fino al</th><th>Scheda</th><th></th></tr></thead><tbody>
      ${el.map(c => { const cs = Object.values((c.fidelizzazione || {}).consensi || {}).filter(Boolean), sc = cs.map(x => x.scade).filter(Boolean).sort()[0], sch = cs.find(x => x.scheda);
        return `<tr><td><a onclick="Clienti.apri('${c.id}')"><b>${U.esc(c.nome || '—')}</b></a></td>
          <td><select style="min-width:135px" onchange="FidListe.modifica('${c.id}','tipo',this.value)" title="Tipologia del contatto">${Object.entries(this.PROFESSIONI).map(([k, n]) => `<option value="${k}" ${this.professione(c) === k ? 'selected' : ''}>${n}</option>`).join('')}</select></td>
          ${Object.keys(this.CANALI).map(k => `<td style="text-align:center;cursor:pointer" title="${this.CANALI[k][1]}: apri la lista" onclick="FidListe.sel=['${this.tipoDi(c)}','${k}'];vaiA('fidelizzazione')">${ST[this.stato(c, k)] || ''}</td>`).join('')}
          <td><input value="${U.esc(this.recapito(c, 'whatsapp') || c.telefono || '')}" style="width:140px" placeholder="+39 3…" onchange="FidListe.modifica('${c.id}','cellulare',this.value)"></td>
          <td><input value="${U.esc(this.recapito(c, 'email') || c.email || '')}" style="width:210px" placeholder="nome@dominio.it" onchange="FidListe.modifica('${c.id}','mail',this.value)"></td>
          <td><small>${sc ? (sc < oggi ? '⚠ scaduto ' : '') + U.data(sc) : '—'}</small></td>
          <td>${sch ? `<a href="/api/privacy/file?p=${encodeURIComponent(sch.scheda)}" target="_blank">📎</a>` : '<small>da firmare</small>'}</td>
          <td><button class="b piccolo fantasma" title="Togli da tutte le liste di invio" onclick="FidListe.togliTutto('${c.id}')">✕ Togli</button></td></tr>`; }).join('')}</tbody></table>
        <p class="cl-origine">✅ in lista · ⏳ in attesa o consenso scaduto · ⏸ in pausa · clic su una casella per aprire quella lista</p>`
      : '<div class="vuoto-msg">Nessun iscritto: aggiungili qui sotto.</div>'}</section>`;
  },
  lista(){
    const [t, k] = this.sel, m = this.membri(t, k).sort((a, b) => (a.nome || '').localeCompare(b.nome || ''));
    const nome = this.TIPI[t].join(' ') + ' · ' + this.CANALI[k].join(' ');
    const ST = {dentro:['✅', 'in lista'], attesa:['⏳', 'in attesa di consenso'], pausa:['⏸', 'in pausa']};
    return `<section class="scheda"><div class="azioni"><h2 style="margin:0">${nome} <small>(${m.length})</small></h2><span style="flex:1"></span>
        <button class="b piccolo" onclick="FidListe.esporta()">⬇ Esporta (Excel)</button></div>
      ${m.length ? `<table class="tab"><thead><tr><th>Contatto</th><th>Recapito</th><th>Stato</th><th>Consenso</th><th>Livello</th><th></th></tr></thead><tbody>
      ${m.map(c => { const f = c.fidelizzazione || {}, s = this.stato(c, k), cs = (f.consensi || {})[k];
        return `<tr><td><a onclick="Clienti.apri('${c.id}')">${U.esc(c.nome || '—')}</a></td>
          <td>${this.selRecapito(c, k, '', true)}${this.idoneo(c, k) ? '' : ' <b style="color:#b91c1c">⚠</b>'}</td>
          <td>${ST[s][0]} ${ST[s][1]}</td><td><small>${cs ? U.esc(cs.modo) + ' · ' + U.data(cs.il) + (cs.scade ? '<br>valido fino al ' + U.data(cs.scade) : '') : '—'}</small>
            ${cs && cs.scheda ? `<a href="/api/privacy/file?p=${encodeURIComponent(cs.scheda)}" target="_blank" title="Scheda firmata archiviata">📎 scheda</a>` : ''}</td>
          <td><small>${(Fidelizzazione.LIVELLI[Fidelizzazione.livelloDi(c)] || ['', ''])[1]}</small></td>
          <td style="white-space:nowrap">${s === 'attesa' ? `<button class="b piccolo primario" onclick="FidListe.consenso('${c.id}')">✓ Consenso</button>
              <button class="b piccolo" title="Prepara in «Da inviare» il WhatsApp per chiedere il consenso" onclick="FidListe.chiedi('${c.id}')">💬 Chiedi</button>` : ''}
            ${s === 'dentro' ? `<button class="b piccolo" onclick="FidListe.pausa('${c.id}', true)">⏸</button>` : ''}
            ${s === 'pausa' ? `<button class="b piccolo" onclick="FidListe.pausa('${c.id}', false)">▶</button>` : ''}
            <button class="b piccolo fantasma" title="Togli dalla lista" onclick="FidListe.togli('${c.id}')">✕</button></td></tr>`; }).join('')}</tbody></table>`
        : '<div class="vuoto-msg">Lista vuota: aggiungi qualcuno qui sotto.</div>'}</section>`;
  },

  aggiungi(){
    const tab = (k, n) => `<button class="b piccolo ${this.modo === k ? 'primario' : ''}" onclick="FidListe.modo='${k}';vaiA('fidelizzazione')">${n}</button>`;
    const [t, k] = this.sel || ['amministratori', 'whatsapp'];
    const dove = `<div class="griglia g2" style="margin:6px 0">
      <label>Lista <select id="fl-tipo">${Object.entries(this.TIPI).map(([x, [i, n]]) => `<option value="${x}" ${x === t ? 'selected' : ''}>${i} ${n}</option>`).join('')}</select>
</label><div><b>Canali</b> ${Object.entries(this.CANALI).map(([x, [i, n]]) => `<label style="white-space:nowrap;margin-right:8px"><input type="checkbox" class="fl-k" value="${x}" ${x === k ? 'checked' : ''}> ${i} ${n}</label>`).join('')}</div>
      <label><input type="checkbox" id="fl-ok" checked> Consenso raccolto: <select id="fl-modo">${Fidelizzazione.MODI_CONSENSO.map(m => `<option>${m}</option>`).join('')}</select>
        il <input type="date" id="fl-data" value="${U.oggi()}"></label></div>
      <small class="cl-origine">Senza la spunta del consenso il contatto entra «in attesa» e non riceve niente finché non lo confermi.</small>`;
    let corpo = '';
    if(this.modo === 'cerca'){
      const q = this.cerca.trim().toLowerCase(), qd = this.cifre(q);
      const ris = q.length < 3 ? [] : (STATO.clienti || []).filter(c => (c.nome || '').toLowerCase().includes(q) || (c.email || '').toLowerCase().includes(q)
        || (qd.length >= 5 && this.cifre(c.telefono).includes(qd))).slice(0, 15);
      corpo = `<input type="search" id="fl-q" value="${U.esc(this.cerca)}" placeholder="nome, telefono o mail (almeno 3 caratteri)" style="width:100%"
          oninput="FidListe.cerca=this.value;clearTimeout(FidListe._t);FidListe._t=setTimeout(()=>{vaiA('fidelizzazione').then(()=>{const e=document.getElementById('fl-q');if(e){e.focus();e.setSelectionRange(e.value.length,e.value.length)}})},350)">
        ${ris.map(c => `<div class="azioni" style="border-bottom:1px solid #E3E7EF;padding:4px 0"><span style="flex:1"><b>${U.esc(c.nome || '—')}</b>
          <small> · ${this.TIPI[this.tipoDi(c)][1]}</small></span>
          <span style="display:flex;gap:4px;flex-wrap:wrap"><small>📱</small>${this.selRecapito(c, 'whatsapp', 'fl-rt-' + c.id)}<small>✉️</small>${this.selRecapito(c, 'email', 'fl-rm-' + c.id)}</span>
          <button class="b piccolo primario" onclick="FidListe.metti(['${c.id}'], true)">＋ Aggiungi</button></div>`).join('')}
        ${q.length >= 3 && !ris.length ? '<p class="cl-origine">Nessun risultato: usa ⚡ Inserimento rapido.</p>' : ''}`;
    } else if(this.modo === 'rapido'){
      corpo = `<div class="griglia g2"><div class="campo"><label>Nome e cognome (o studio)</label><input id="fl-nome"></div>
        <div class="campo"><label>Cellulare WhatsApp</label><input id="fl-tel" placeholder="+39 3…"></div>
        <div class="campo"><label>Mail</label><input id="fl-mail" type="email"></div>
        <div class="campo"><label>Note (dove vi siete conosciuti)</label><input id="fl-nota"></div></div>
        <button class="b primario" onclick="FidListe.rapido()">⚡ Aggiungi</button>
        <small class="cl-origine"> Diventa un cliente in VinS (fonte «Fidelizzazione · inserimento rapido»). Se numero o mail esistono già, uso quel contatto.</small>`;
    } else {
      corpo = `<textarea id="fl-blocco" rows="6" style="width:100%" placeholder="Una riga per contatto: nome; telefono; mail&#10;Studio Rossi; 3331234567; info@studiorossi.it">${U.esc(this.blocco)}</textarea>
        <div class="azioni"><button class="b" onclick="FidListe.blocco=document.getElementById('fl-blocco').value;FidListe.prova()">👁 Anteprima</button>
        ${this.anteprima ? `<button class="b primario" onclick="FidListe.confermaBlocco()">✓ Aggiungi ${this.anteprima.filter(r => !r.err).length} contatti</button>` : ''}</div>
        ${this.anteprima ? `<table class="tab"><tr><th>Riga</th><th>Esito</th></tr>${this.anteprima.map(r => `<tr><td><small>${U.esc(r.riga)}</small></td>
          <td>${r.err ? '⚠ ' + U.esc(r.err) : r.c ? '↺ già in VinS: ' + U.esc(r.c.nome) : '＋ nuovo contatto'}</td></tr>`).join('')}</table>` : ''}`;
    }
    return `<section class="scheda"><h2>➕ Aggiungi alle liste</h2><div class="azioni">${tab('cerca', '🔎 Cerca un cliente')}${tab('rapido', '⚡ Inserimento rapido')}${tab('blocco', '📥 In blocco')}</div>
      ${dove}${corpo}</section>`;
  },

  /* v3.53.3 — aggiungere alle liste i clienti selezionati (tabella Clienti o cruscotto Fidelizzazione) */
  inLista(ids){
    ids = [...new Set(ids || [])].filter(id => STATO.clienti.find(c => c.id === id));
    if(!ids.length) return avviso('Seleziona almeno un cliente', 'err');
    this._ids = ids;
    const conMail = ids.filter(id => this.idoneo(STATO.clienti.find(c => c.id === id), 'mailing')).length;
    modale(`<h3>📋 Aggiungi ${ids.length} client${ids.length === 1 ? 'e' : 'i'} alle liste</h3>
      <div class="campo"><label>Lista</label><select id="fli-tipo"><option value="auto">secondo il tipo di ciascuno (amministratori, privati, tecnici)</option>
        ${Object.entries(this.TIPI).map(([x, [i, n]]) => `<option value="${x}">${i} tutti in ${n}</option>`).join('')}</select></div>
      <div class="campo"><label>Canali</label>${Object.entries(this.CANALI).map(([x, [i, n]]) => `<label style="white-space:nowrap;margin-right:10px"><input type="checkbox" class="fli-k" value="${x}" ${x === 'mailing' ? 'checked' : ''}> ${i} ${n}</label>`).join('')}</div>
      <div class="campo"><label><input type="checkbox" id="fli-ok"> Consenso raccolto</label>
        <select id="fli-modo">${Fidelizzazione.MODI_CONSENSO.map(m => `<option>${m}</option>`).join('')}</select> il <input type="date" id="fli-data" value="${U.oggi()}"></div>
      <p class="cl-origine">Mailing list: ${conMail} su ${ids.length} hanno una mail valida (le PEC sono escluse). Senza la spunta del consenso entrano «in attesa» e non ricevono niente finché non lo confermi.</p>
      <div class="azioni"><button class="b primario" onclick="FidListe.confermaInLista()">＋ Aggiungi</button><button class="b" onclick="chiudiModale()">Annulla</button></div>`);
  },
  async confermaInLista(){
    const g = id => document.getElementById(id) || {};
    const ks = [...document.querySelectorAll('.fli-k:checked')].map(x => x.value);
    if(!ks.length) return avviso('Spunta almeno un canale', 'err');
    const base = {ok:g('fli-ok').checked, modo:g('fli-modo').value, il:g('fli-data').value || U.oggi()}, tipoSc = g('fli-tipo').value;
    let n = 0; const scartati = [];
    for(const id of this._ids || []){
      const c = STATO.clienti.find(x => x.id === id); if(!c) continue;
      const tipo = tipoSc === 'auto' ? this.tipoDi(c) : tipoSc;
      for(const k of ks){
        if(!this.idoneo(c, k)){ scartati.push(c.nome + ' (' + this.CANALI[k][1] + ')'); continue; }
        const f = c.fidelizzazione = Object.assign({}, c.fidelizzazione);
        f.recapiti = Object.assign({}, f.recapiti, {[k]:this.recapito(c, k)});
        this._iscrivi(c, Object.assign({}, base, {tipo, k})); n++;
      }
    }
    chiudiModale();
    if(scartati.length) avviso('Senza recapito valido: ' + scartati.slice(0, 8).join(', ') + (scartati.length > 8 ? '…' : ''), 'err');
    if(!n) return;
    const r = await API.post('/clienti', {clienti:STATO.clienti});
    if(r && r.errore) return avviso(r.errore, 'err');
    avviso(n + ' iscrizion' + (n > 1 ? 'i' : 'e') + (base.ok ? '' : ' in attesa di consenso') + ' · ' + ks.map(k => this.CANALI[k][1]).join(', '), 'ok');
    if(typeof SelezioneEA !== 'undefined') SelezioneEA.svuota();
    if(base.ok) setTimeout(() => { if(confirm('Prepari ora il benvenuto (WhatsApp + 3 mail) per i nuovi iscritti?')) vaiA('pianocom'); }, 400);
  },

  _dove(){ const g = id => (document.getElementById(id) || {}); return {tipo:g('fl-tipo').value, ks:[...document.querySelectorAll('.fl-k:checked')].map(x => x.value), ok:g('fl-ok').checked, modo:g('fl-modo').value, il:g('fl-data').value || U.oggi()}; },
  _nota(c, testo){
    const ora = new Date();
    (c.seguiti = c.seguiti || []).push({id:U.id(), creato:ora.toISOString(), data:U.oggi(), ora:ora.toTimeString().slice(0, 5), durata:0, tipo:'nota',
      esito:'', argomenti:[], testo:'📋 ' + testo, azioni:[], fasePiramide:'', sottoprodotti:[], modificato:ora.toISOString()});
    c.modificato = ora.toISOString();
  },
  _iscrivi(c, d){   // d.k = un canale
    const f = Object.assign({}, c.fidelizzazione);
    if(d.tipo === 'tecnici') f.gruppo = 'tecnici'; else { delete f.gruppo; f.ramo = d.tipo; }
    f.canali = Object.assign({}, f.canali); f.consensi = Object.assign({}, f.consensi); f.inAttesa = Object.assign({}, f.inAttesa); f.pausa = Object.assign({}, f.pausa);
    if(d.ok){ f.canali[d.k] = true; f.consensi[d.k] = {il:d.il, modo:d.modo}; delete f.inAttesa[d.k]; }
    else f.inAttesa[d.k] = U.oggi();
    delete f.pausa[d.k];
    if(!f.livello) f.livello = d.k === 'mailing' ? 'mailing' : 'fidelizzato';
    f.dal = f.dal || U.oggi();
    c.fidelizzazione = f;
    Fidelizzazione.applica(c, {});                      // riallinea attiva/canale per il server
    this._nota(c, (d.ok ? 'Aggiunto' : 'In attesa di consenso') + ' alla lista ' + this.CANALI[d.k][1] + ' · ' + this.TIPI[d.tipo][1]
      + (d.ok ? ' (consenso ' + d.modo + ' il ' + U.data(d.il) + ')' : ''));
  },
  async _salva(msg){
    const r = await API.post('/clienti', {clienti:STATO.clienti});
    if(r && r.errore) return avviso(r.errore, 'err');
    avviso(msg, 'ok'); vaiA('fidelizzazione');
  },
  async metti(ids, scelti){
    const d = this._dove(); let n = 0, scartati = [];
    if(!d.ks.length) return avviso('Spunta almeno un canale', 'err');
    for(const id of ids){ const c = STATO.clienti.find(x => x.id === id); if(!c) continue;
      if(scelti){   // recapiti scelti nella ricerca
        const t = this._leggiRecapito(document.getElementById('fl-rt-' + id), 'recall'), m = this._leggiRecapito(document.getElementById('fl-rm-' + id), 'email');
        const f = c.fidelizzazione = Object.assign({}, c.fidelizzazione); f.recapiti = Object.assign({}, f.recapiti);
        d.ks.forEach(k => { const x = this.perTel(k) ? t : m; if(x) f.recapiti[k] = x; });
      }
      for(const k of d.ks){
        if(!this.idoneo(c, k)){ scartati.push(c.nome + ' (' + this.CANALI[k][1] + ')'); continue; }
        const f = c.fidelizzazione = Object.assign({}, c.fidelizzazione);
        f.recapiti = Object.assign({}, f.recapiti, {[k]:this.recapito(c, k)});
        this._iscrivi(c, Object.assign({}, d, {k})); n++;
      }
    }
    if(scartati.length) avviso('Senza recapito valido: ' + scartati.join(', '), 'err');
    if(n){ this.sel = [d.tipo, d.ks[0]]; await this._salva(n + ' iscrizion' + (n > 1 ? 'i' : 'e') + ' · ' + this.TIPI[d.tipo][1] + ' · ' + d.ks.map(k => this.CANALI[k][1]).join(', ')); }
  },
  _esistente(tel, mail){
    const t9 = this.cifre(tel).slice(-9), m = (mail || '').trim().toLowerCase();
    return (STATO.clienti || []).find(c => (t9.length === 9 && [c.telefono].concat((c.telefoni || []).map(x => x.numero)).some(x => this.cifre(x).slice(-9) === t9))
      || (m && (c.email || '').toLowerCase() === m));
  },
  _nuovo(nome, tel, mail, nota){
    const c = {id:'cl-fd' + Math.random().toString(36).slice(2, 10), nome:nome.trim(), telefono:this.cellulare(tel) || (tel || '').trim(),
      telefoni:tel ? [{numero:this.cellulare(tel) || tel.trim(), tipo:this.cellulare(tel) ? 'cellulare' : 'altro'}] : [], email:(mail || '').trim(),
      fonte:'Fidelizzazione · inserimento rapido', creato:U.oggi(), note:nota || '', seguiti:[], delibere:[], avvisi:[]};
    STATO.clienti.push(c); return c;
  },
  async rapido(){
    const v = id => ((document.getElementById(id) || {}).value || '').trim();
    const nome = v('fl-nome'), tel = v('fl-tel'), mail = v('fl-mail'), d = this._dove();
    if(!nome) return avviso('Scrivi il nome', 'err');
    if(!tel && !mail) return avviso('Serve il cellulare WhatsApp o la mail', 'err');
    if(tel && !this.cellulare(tel) && d.ks.includes('whatsapp')) return avviso('Il numero non sembra un cellulare (+39 3…)', 'err');
    if(mail && !this.mailOk(mail)) return avviso('Mail non valida', 'err');
    let c = this._esistente(tel, mail);
    if(c && !confirm('Esiste già «' + c.nome + '» con questo recapito: lo aggiungo alla lista?')) return;
    if(!c) c = this._nuovo(nome, tel, mail, v('fl-nota'));
    return this.metti([c.id]);
  },
  prova(){
    this.anteprima = this.blocco.split('\n').map(x => x.trim()).filter(Boolean).map(riga => {
      const [nome, tel, mail] = riga.split(/[;\t]/).map(x => (x || '').trim());
      if(!nome) return {riga, err:'nome mancante'};
      if(!tel && !mail) return {riga, err:'né telefono né mail'};
      if(mail && !this.mailOk(mail)) return {riga, err:'mail non valida'};
      return {riga, nome, tel, mail, c:this._esistente(tel, mail)};
    });
    vaiA('fidelizzazione');
  },
  async confermaBlocco(){
    const ids = (this.anteprima || []).filter(r => !r.err).map(r => (r.c || this._esistente(r.tel, r.mail) || this._nuovo(r.nome, r.tel, r.mail, 'da elenco')).id);
    this.anteprima = null; this.blocco = '';
    return this.metti(ids);
  },
  _f(id){ const c = STATO.clienti.find(x => x.id === id); return c ? [c, c.fidelizzazione = Object.assign({}, c.fidelizzazione)] : [null, null]; },
  async consenso(id){
    const [c, f] = this._f(id), [t, k] = this.sel; if(!c) return;
    const modo = prompt('Come ha dato il consenso? (' + Fidelizzazione.MODI_CONSENSO.join(' / ') + ')', 'al telefono'); if(!modo) return;
    this._iscrivi(c, {tipo:t, k, ok:true, modo, il:U.oggi()});
    await this._salva('Consenso registrato: ' + c.nome + ' è in lista');
  },
  async pausa(id, on){
    const [c, f] = this._f(id), k = this.sel[1]; if(!c) return;
    f.pausa = Object.assign({}, f.pausa); if(on) f.pausa[k] = U.oggi(); else delete f.pausa[k];
    this._nota(c, (on ? 'In pausa' : 'Riattivato') + ' nella lista ' + this.CANALI[k][1]);
    await this._salva(on ? 'In pausa' : 'Riattivato');
  },
  async togli(id){
    const [c, f] = this._f(id), k = this.sel[1]; if(!c || !confirm('Togliere ' + c.nome + ' dalla lista ' + this.CANALI[k][1] + '?')) return;
    f.canali = Object.assign({}, f.canali, {[k]:false}); f.inAttesa = Object.assign({}, f.inAttesa); delete f.inAttesa[k];
    (f.uscite = f.uscite || []).push({canale:k, il:U.oggi(), motivo:'tolto a mano'});
    Fidelizzazione.applica(c, {});
    this._nota(c, 'Tolto dalla lista ' + this.CANALI[k][1]);
    await this._salva('Tolto dalla lista');
  },
  async chiedi(id){
    const c = STATO.clienti.find(x => x.id === id); if(!c) return;
    const testo = 'Buongiorno' + (c.nome ? ' ' + c.nome.split(' ')[0] : '') + ', sono Vincenzo Vignola di Realized S.r.l.. '
      + 'Posso inviarle una o due volte al mese aggiornamenti su lavori, manutenzione e finanziamenti? Se va bene risponda SÌ; '
      + 'potrà smettere in qualsiasi momento scrivendo STOP.';
    const r = await API.post('/bozze/nuova', {clienteId:id, testo});
    avviso(r.errore ? r.errore : 'Richiesta di consenso pronta in «Da inviare»: approvala tu', r.errore ? 'err' : 'ok');
  },
  /* v3.17.1 — CSV nel formato di importazione di Outlook: Contatti › Importa › file CSV.
     Categorie: «Newsletter Realized» (mail con consenso) + tipo e canali; chi è in attesa va in «Consenso da chiedere». */
  outlook(){
    const attesa = (document.getElementById('fl-ol-attesa') || {}).checked, righe = [], esportati = [];
    const nuovi = (document.getElementById('fl-ol-nuovi') || {checked:true}).checked;   // v3.17.9: niente doppioni in Outlook
    (STATO.clienti || []).forEach(c => {
      const ks = Object.keys(this.CANALI).filter(k => this.stato(c, k) === 'dentro'), wait = Object.keys(this.CANALI).filter(k => this.stato(c, k) === 'attesa');
      if(!ks.length && !(attesa && wait.length)) return;
      const mail = ['email', 'mailing'].map(k => ks.includes(k) || (attesa && wait.includes(k)) ? this.recapito(c, k) : '').find(x => this.mailOk(x) && !this.pec(x)) || (this.mailOk(c.email) && !this.pec(c.email) ? c.email : '');
      if(!mail && !ks.some(k => this.perTel(k))) return;
      if(nuovi && (c.fidelizzazione || {}).outlookIl) return;
      esportati.push(c);
      const nome = (c.nome || '').trim(), sp = nome.split(/\s+/), cs = (c.fidelizzazione || {}).consensi || {};
      const cat = [ks.some(k => k === 'email' || k === 'mailing') ? 'Newsletter Realized' : '', ks.length ? '' : 'Consenso da chiedere',
                   this.TIPI[this.tipoDi(c)][1]].concat(ks.map(k => this.CANALI[k][1])).filter(Boolean).join(';');
      righe.push([sp.length > 1 ? sp.slice(0, -1).join(' ') : '', sp.slice(-1)[0] || nome, c.studio || '', c.ruolo || '', mail,
        this.recapito(c, 'whatsapp') || this.cellulare(c.telefono) || '', c.telefono || '', c.citta || '', cat,
        'VinS · consensi: ' + (Object.entries(cs).map(([k, v]) => k + ' ' + v.il + ' (' + v.modo + ')').join(', ') || 'nessuno') + (this.recapito(c, 'telegram') ? ' · Telegram: ' + this.recapito(c, 'telegram') : '')]);
    });
    if(!righe.length) return avviso(nuovi ? 'Nessun contatto nuovo da esportare: in Outlook ci sono già tutti ✓' : 'Nessun iscritto con consenso da esportare', nuovi ? 'ok' : 'err');
    const H = ['First Name', 'Last Name', 'Company', 'Job Title', 'E-mail Address', 'Mobile Phone', 'Business Phone', 'Business City', 'Categories', 'Notes'];
    const csv = '\ufeff' + [H].concat(righe).map(r => r.map(x => '"' + String(x || '').replace(/"/g, '""') + '"').join(',')).join('\r\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], {type:'text/csv'}));
    a.download = U.oggi() + '_vins_contatti-outlook-newsletter.csv'; a.click();
    esportati.forEach(c => { c.fidelizzazione = Object.assign({}, c.fidelizzazione, {outlookIl:U.oggi()}); });
    API.post('/clienti', {clienti:STATO.clienti}).catch(() => {});
    avviso('⬇ ' + righe.length + (nuovi ? ' contatti nuovi' : ' contatti (tutti)') + ' per Outlook: Contatti › Importa › scegli il file', 'ok');
  },
  esporta(){
    const [t, k] = this.sel, m = this.membri(t, k);
    const righe = [['Nome', 'Telefono', 'Mail', 'Stato', 'Consenso modo', 'Consenso data', 'Livello']].concat(m.map(c => {
      const cs = ((c.fidelizzazione || {}).consensi || {})[k] || {};
      return [c.nome, this.perTel(k) ? this.recapito(c, k) : c.telefono, this.perTel(k) ? c.email : this.recapito(c, k), this.stato(c, k), cs.modo || '', cs.il || '', Fidelizzazione.livelloDi(c)]; }));
    const csv = '﻿' + righe.map(r => r.map(x => '"' + String(x || '').replace(/"/g, '""') + '"').join(';')).join('\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([csv], {type:'text/csv'}));
    a.download = U.oggi() + '_vins_lista-' + t + '-' + k + '.csv'; a.click();
  },
};
