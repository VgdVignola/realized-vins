/* 📞 Da chiamare — v3.19.1 (18/10/2026, riordino deciso da Vincenzo).
   UNA pagina al posto di Telefonate Capasso, Da telefonare, Vergini e Da intercettare. Sei schede:
   Richiami (azioni con data, decisione in blocco) · Miei vergini (ricerca mia: clienti «mio» + Possibili clienti) ·
   Girati vergini (per collega) · Da ricontattare · Da intercettare · Solo mailing.
   Sfondo azzurro = Comune di Napoli, giallo = fuori Napoli; ordine per zona; esito in un tocco. */

const DaChiamare = {
  scheda:'richiami', collega:'', prosp:[], sel:new Set(), perGiorno:false, alGiorno:25,
  SCHEDE:{subito:'⚡ Subito', richiami:'🔁 Richiami', miei:'👤 Miei vergini', girati:'🤝 Girati vergini', ricontattare:'↩ Da ricontattare', intercettare:'🎯 Da intercettare', mailing:'📧 Solo mailing'},
  napoli(x){ return /^\s*napoli\s*$/i.test(x.citta || '') || (!x.citta && /\bnapoli\b/i.test(x.indirizzo || '')); },
  tel(x){ return x.telefono || ((x.telefoni || [])[0] || {}).numero || ''; },
  ordina(a, b){ return (this.napoli(b) - this.napoli(a)) || (a.citta || '').localeCompare(b.citta || '') || (a.cap || '').localeCompare(b.cap || '') || (a.indirizzo || '').localeCompare(b.indirizzo || ''); },
  vergine(c){ return typeof Clienti !== 'undefined' && Clienti.vergine(c) && this.tel(c) && !c.prova; },
  morto(c){ return c.cestino || c.fuoriTarget || c.palazzo || c.prova; },

  richiami(){
    const out = [];
    (STATO.clienti || []).forEach(c => (c.seguiti || []).forEach(n => (n.azioni || []).forEach(a => {
      if(!a.fatto && a.data && (a.testo || '').trim()) out.push({c, n, a});
    })));
    return out.sort((x, y) => (x.a.data + (x.a.ora || '')).localeCompare(y.a.data + (y.a.ora || '')));
  },
  elenco(){
    const cl = (STATO.clienti || []).filter(c => !this.morto(c));
    if(this.scheda === 'miei') return cl.filter(c => (c.proprieta || 'mio') === 'mio' && this.vergine(c))
      .concat(this.prosp.filter(p => ['da_contattare', 'in_contatto'].includes(p.fase) && p.telefono && !p.tentativi).map(p => Object.assign({_prosp:true}, p)));
    if(this.scheda === 'girati') return cl.filter(c => (c.proprieta || '').startsWith('girato:') && this.vergine(c) && (!this.collega || c.proprieta === 'girato:' + this.collega));
    if(this.scheda === 'ricontattare') return cl.filter(c => { const s = (c.seguiti || []).slice().sort((a, b) => (a.data || '').localeCompare(b.data || '')).pop();
      return s && ['non_risponde', 'segreteria', 'parlato'].includes(s.esito) && !(c.seguiti || []).some(n => (n.azioni || []).some(a => !a.fatto && a.data)) && !c.intercettare && !c.soloMailing && this.tel(c); });
    if(this.scheda === 'intercettare') return (STATO.clienti || []).filter(c => c.intercettare && !c.cestino);
    if(this.scheda === 'mailing') return (STATO.clienti || []).filter(c => c.soloMailing && !c.cestino);
    return [];
  },

  async render(){
    if(!(STATO.clienti || []).length) STATO.clienti = (await API.get('/clienti')).clienti || [];
    if(typeof Urgenti !== 'undefined' && !Urgenti.voci.length) await Urgenti.carica();
    try { this.prosp = ((await API.get('/prospetti')).prospetti || []); } catch(e){ this.prosp = []; }
    const conta = k => { const s = this.scheda; this.scheda = k; const n = k === 'subito' ? ((typeof Urgenti !== 'undefined' && Urgenti.voci) || []).length : k === 'richiami' ? this.richiami().length : this.elenco().length; this.scheda = s; return n; };
    const tabs = Object.entries(this.SCHEDE).map(([k, n]) => `<button class="b ${this.scheda === k ? 'primario' : ''}" onclick="DaChiamare.scheda='${k}';DaChiamare.sel.clear();vaiA('dachiamare')">${n} <b>${conta(k)}</b></button>`).join('');
    return `<style>.dc-na td{background:#DDEEFF}.dc-fu td{background:#FFF4B8}.dc td{padding:5px 7px;border-bottom:1px solid #fff;vertical-align:top}
      @media print{#sidebar,.barra-alta,.no-stampa{display:none!important}.dc-na td,.dc-fu td{-webkit-print-color-adjust:exact;print-color-adjust:exact}}</style>
      <h1>📞 Da chiamare</h1>
      <p class="occhiello">Tutte le telefonate in un posto. Telefonate ai clienti in orario d’ufficio, non il lunedì.
        <span style="background:#DDEEFF;padding:0 6px;border-radius:3px">Napoli</span> <span style="background:#FFF4B8;padding:0 6px;border-radius:3px">fuori Napoli</span></p>
      <div class="azioni no-stampa">${tabs}</div>
      ${this.scheda === 'subito' ? await Urgenti.render() : this.scheda === 'richiami' ? this.vRichiami() : this.vElenco()}`;
  },

  vRichiami(){
    const el = this.richiami(), oggi = U.oggi();
    const set = el.filter(x => x.a.data < '2026-10-01').length;
    return `<div class="azioni no-stampa" style="margin:8px 0">
        <button class="b" onclick="DaChiamare.blocco('sposta')">📅 Sposta i selezionati</button>
        <button class="b" onclick="DaChiamare.blocco('chiudi')">✕ Chiudi i selezionati</button>
        ${set ? `<button class="b giallo" onclick="DaChiamare.chiudiSettembre()">✕ Chiudi tutti quelli di settembre (${set})</button>` : ''}
        <button class="b fantasma" onclick="window.print()">🖨 Stampa</button></div>
      ${el.length ? `<table class="tab dc"><tr><th class="no-stampa"><input type="checkbox" onchange="DaChiamare.tutti(this.checked)"></th><th>Quando</th><th>Chi</th><th>Telefono</th><th>Cosa</th><th class="no-stampa"></th></tr>
      ${el.map((x, i) => `<tr class="${this.napoli(x.c) ? 'dc-na' : 'dc-fu'}"><td class="no-stampa"><input type="checkbox" class="dc-s" data-i="${i}" ${this.sel.has(i) ? 'checked' : ''}></td>
        <td style="white-space:nowrap">${x.a.data < oggi ? '⚠ ' : ''}${U.data(x.a.data)} ${U.esc(x.a.ora || '')}${x.a.riporti ? `<br><small>↪ ${x.a.riporti} volte</small>` : ''}</td>
        <td><a onclick="Clienti.apri('${x.c.id}')"><b>${U.esc(x.c.nome)}</b></a><br><small>${U.esc(x.c.citta || '')}</small></td>
        <td>${this.tel(x.c) ? `<a href="tel:${U.esc(this.tel(x.c).replace(/\s/g, ''))}">${U.esc(this.tel(x.c))}</a>` : '—'}</td>
        <td><small>${U.esc(x.a.testo)}</small></td>
        <td class="no-stampa" style="white-space:nowrap">${this.tastiEsito(x.c.id, x.a.id)}</td></tr>`).join('')}</table>` : '<div class="vuoto-msg">Nessun richiamo aperto ✓</div>'}`;
  },
  vElenco(){
    const el = this.elenco().sort((a, b) => this.ordina(a, b));
    const colleghi = [...new Set((STATO.clienti || []).map(c => c.proprieta || '').filter(p => p.startsWith('girato:')).map(p => p.slice(7)))].sort();
    return `<div class="azioni no-stampa" style="margin:8px 0">
        ${this.scheda === 'girati' ? `<select onchange="DaChiamare.collega=this.value;vaiA('dachiamare')"><option value="">tutti i colleghi</option>${colleghi.map(k => `<option ${this.collega === k ? 'selected' : ''}>${U.esc(k)}</option>`).join('')}</select>` : ''}
        <label class="cl-filtro"><input type="checkbox" ${this.perGiorno ? 'checked' : ''} onchange="DaChiamare.perGiorno=this.checked;vaiA('dachiamare')"> 📅 Dividi per giorno (mar–ven)</label>
        ${this.perGiorno ? `<label>al giorno <input type="number" min="5" max="80" value="${this.alGiorno}" style="width:60px" onchange="DaChiamare.alGiorno=+this.value||25;vaiA('dachiamare')"></label>` : ''}
        <button class="b fantasma" onclick="window.print()">🖨 Stampa</button><button class="b fantasma" onclick="DaChiamare.esporta()">⬇ Excel</button>
        <span class="cl-origine">${el.length} contatti · ${el.filter(x => this.napoli(x)).length} a Napoli</span></div>
      ${el.length && this.perGiorno ? this.giorni(el) : ''}
      ${el.length && !this.perGiorno ? `<table class="tab dc"><tr><th>#</th><th>Chi</th><th>Telefono</th><th>Città</th><th>Indirizzo</th><th class="no-stampa">Esito</th></tr>
      ${el.map((x, i) => `<tr class="${this.napoli(x) ? 'dc-na' : 'dc-fu'}"><td>${i + 1}</td>
        <td>${x._prosp ? `<b>${U.esc(x.nome)}</b> <small class="tag">possibile cliente</small>` : `<a onclick="Clienti.apri('${x.id}')"><b>${U.esc(x.nome)}</b></a>`}${x.studio ? '<br><small>' + U.esc(x.studio) + '</small>' : ''}${x.proprieta && x.proprieta !== 'mio' ? '<br><small>🤝 ' + U.esc(x.proprieta.slice(7)) + '</small>' : ''}</td>
        <td>${this.tel(x) ? `<a href="tel:${U.esc(this.tel(x).replace(/\s/g, ''))}">${U.esc(this.tel(x))}</a>` : '—'}</td><td>${U.esc(x.citta || '')}</td><td><small>${U.esc(x.indirizzo || '')} ${U.esc(x.cap || '')}</small></td>
        <td class="no-stampa" style="white-space:nowrap">${x._prosp ? this.tastiProsp(x.id) : this.tastiEsito(x.id, '')}</td></tr>`).join('')}</table>` : el.length ? '' : '<div class="vuoto-msg">Nessun contatto in questa scheda.</div>'}`;
  },
  /* v3.5 — telefonate della settimana a blocchi: da martedì a venerdì (mai il lunedì), N al giorno, nell'ordine per zona */
  giorni(el){
    const out = [], d = new Date(); let i = 0;
    while(i < el.length && out.length < 20){
      d.setDate(d.getDate() + 1);
      if([0, 1, 6].includes(d.getDay())) continue;
      out.push([new Date(d), el.slice(i, i + this.alGiorno)]); i += this.alGiorno;
    }
    const riga = (x, n) => `<tr class="${this.napoli(x) ? 'dc-na' : 'dc-fu'}"><td>${n}</td><td>${x._prosp ? '<b>' + U.esc(x.nome) + '</b>' : `<a onclick="Clienti.apri('${x.id}')"><b>${U.esc(x.nome)}</b></a>`}</td>
      <td>${this.tel(x) ? `<a href="tel:${U.esc(this.tel(x).replace(/\s/g, ''))}">${U.esc(this.tel(x))}</a>` : '—'}</td><td>${U.esc(x.citta || '')}</td>
      <td class="no-stampa" style="white-space:nowrap">${x._prosp ? this.tastiProsp(x.id) : this.tastiEsito(x.id, '')}</td><td>☐ P ☐ NR ☐ NE ☐ A</td></tr>`;
    return out.map(([g, l]) => `<h3 style="margin:14px 0 4px">${g.toLocaleDateString('it-IT', {weekday:'long', day:'2-digit', month:'2-digit'})} · 9:00–12:30 <small class="cl-origine">(${l.length})</small></h3>
      <table class="tab dc"><tr><th>#</th><th>Chi</th><th>Telefono</th><th>Città</th><th class="no-stampa">Esito</th><th>A penna</th></tr>${l.map((x, k) => riga(x, k + 1)).join('')}</table>`).join('');
  },

  /* esito in un tocco: NR = nota + richiamo automatico in un'altra fascia; P / A / NE = nota completa */
  tastiEsito(cid, aid){
    return `<button class="b piccolo" title="Non risponde: richiamo automatico" onclick="DaChiamare.nr('${cid}','${aid}')">NR</button>
      <button class="b piccolo" title="Parlato: nota breve e prossimo passo" onclick="DaChiamare.p('${cid}','${aid}')">P</button>
      <button class="b piccolo" title="Appuntamento: nota e data in agenda" onclick="DaChiamare.app('${cid}','${aid}')">A</button>
      <button class="b piccolo fantasma" title="Numero errato: nota e correzione del numero" onclick="DaChiamare.ne('${cid}','${aid}')">NE</button>
      <button class="b piccolo fantasma" title="Depenna dalla lista con il motivo" onclick="DaChiamare.depenna('${cid}','${aid}')">✕</button>`;
  },
  /* v3.60.7 — ✕ depenna dalla lista con il motivo: chiude il richiamo, lascia la nota nel diario; se serve, non richiamare più */
  MOTIVI_DEPENNA: ['Non è più amministratore', 'Non interessato', 'Già sentito / già fatto', 'Ha già un\'impresa di fiducia', 'Contatto del collega (regola 6)',
    'Numero inesistente, nessun altro recapito', 'Doppione di un\'altra scheda', 'Altro'],
  depenna(cid, aid){
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    modale(`<h3>✕ Depenna dalla lista · ${U.esc(c.nome)}</h3>
      <div class="campo"><label>Motivo</label><select id="dp-motivo" onchange="document.getElementById('dp-no').checked=/amministratore|interessato|collega|inesistente|doppione/i.test(this.value)">
        ${this.MOTIVI_DEPENNA.map(m => `<option>${U.esc(m)}</option>`).join('')}</select></div>
      <div class="campo"><label>Dettaglio (facoltativo)</label><input id="dp-testo" placeholder="es. ha cambiato lavoro, gestisce solo 2 condomìni…"></div>
      <label class="interruttore"><input type="checkbox" id="dp-no" checked> Non richiamare più: esce da tutte le liste di chiamata (fuori target)</label>
      <div class="azioni"><button class="b primario" onclick="DaChiamare.confermaDepenna('${cid}','${aid}')">✕ Depenna</button><button class="b" onclick="chiudiModale()">Annulla</button></div>`);
  },
  async confermaDepenna(cid, aid){
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    const motivo = document.getElementById('dp-motivo').value, det = document.getElementById('dp-testo').value.trim(), no = document.getElementById('dp-no').checked;
    this._chiudiAz(c, aid);
    // chiude anche gli altri richiami aperti della scheda se non va più richiamato
    if(no) (c.seguiti || []).forEach(x => (x.azioni || []).forEach(a => { if(!a.fatto){ a.fatto = true; a.fattoIl = U.oggi(); } }));
    if(no){ c.fuoriTarget = true; c.fuoriTargetMotivo = motivo + (det ? ' · ' + det : ''); c.fuoriTargetIl = U.oggi(); }
    const ora = new Date();
    (c.seguiti = c.seguiti || []).push({id:U.id(), creato:ora.toISOString(), data:U.oggi(), ora:ora.toTimeString().slice(0, 5), durata:0, tipo:'nota', esito:'depennato',
      argomenti:[], testo:'✕ Depennato da «Da chiamare»: ' + motivo + (det ? ' · ' + det : '') + (no ? ' · non richiamare più' : ''), azioni:[], fasePiramide:'', sottoprodotti:[], modificato:ora.toISOString()});
    c.modificato = ora.toISOString();
    const r = await API.post('/clienti', {clienti:STATO.clienti}); if(r && r.errore) return avviso(r.errore, 'err');
    await Clienti.sincronizzaAgenda(c);
    chiudiModale(); avviso('✕ ' + c.nome + ' depennato: ' + motivo, 'ok'); vaiA(vistaCorrente);
  },
  tastiProsp(pid){
    return ['non_risponde:NR', 'richiamare:P', 'appuntamento:A', 'numero_errato:NE', 'non_interessato:✕']
      .map(s => { const [k, n] = s.split(':'); return `<button class="b piccolo" onclick="DaChiamare.esitoProsp('${pid}','${k}')">${n}</button>`; }).join(' ');
  },
  giornoUtile(dopo){ const d = new Date(); d.setDate(d.getDate() + (dopo || 1)); while([0, 1, 6].includes(d.getDay())) d.setDate(d.getDate() + 1); return d.toISOString().slice(0, 10); },
  async nr(cid, aid){
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    const ora = new Date(), h = ora.getHours(), fascia0 = h < 11 ? '11:30' : '09:30';
    // v3.60.8: NR chiede la nuova data del richiamo (proposta: il prossimo giorno utile in un'altra fascia)
    const q = prompt('Non risponde: quando lo richiamo? (gg/mm/aaaa hh:mm)', this.giornoUtile(1).split('-').reverse().join('/') + ' ' + fascia0);
    if(q === null) return;
    const m = q.trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?$/);
    const dataR = m ? m[3] + '-' + m[2].padStart(2, '0') + '-' + m[1].padStart(2, '0') : this.giornoUtile(1);
    const fascia = m && m[4] ? m[4].padStart(2, '0') + ':' + m[5] : fascia0;
    if(new Date(dataR + 'T12:00').getDay() === 1 && c.ruolo === 'amministratore' && !confirm('È lunedì: niente telefonate agli amministratori. Lo metto comunque?')) return;
    const n = {id:U.id(), creato:ora.toISOString(), data:U.oggi(), ora:ora.toTimeString().slice(0, 5), durata:2, tipo:'telefonata', esito:'non_risponde',
      argomenti:[], testo:'Non risponde', azioni:[{id:U.id(), testo:'Richiamare (non rispondeva)', data:dataR, ora:fascia, fatto:false, fattoIl:''}],
      fasePiramide:'', sottoprodotti:[], modificato:ora.toISOString()};
    (c.seguiti = c.seguiti || []).push(n);
    if(aid) (c.seguiti || []).forEach(x => (x.azioni || []).forEach(a => { if(a.id === aid){ a.fatto = true; a.fattoIl = U.oggi(); } }));
    const r = await API.post('/clienti', {clienti:STATO.clienti}); if(r && r.errore) return avviso(r.errore, 'err');
    await Clienti.sincronizzaAgenda(c);
    avviso('NR · richiamo il ' + U.data(n.azioni[0].data) + ' alle ' + fascia, 'ok'); vaiA('dachiamare');
  },
  _chiudiAz(c, aid){ if(aid) (c.seguiti || []).forEach(x => (x.azioni || []).forEach(a => { if(a.id === aid){ a.fatto = true; a.fattoIl = U.oggi(); } })); },
  async _salvaNota(c, esito, testo, azione){
    const ora = new Date();
    (c.seguiti = c.seguiti || []).push({id:U.id(), creato:ora.toISOString(), data:U.oggi(), ora:ora.toTimeString().slice(0, 5), durata:5, tipo:'telefonata', esito,
      argomenti:[], testo, azioni:azione ? [Object.assign({id:U.id(), fatto:false, fattoIl:''}, azione)] : [], fasePiramide:'', sottoprodotti:[], modificato:ora.toISOString()});
    const r = await API.post('/clienti', {clienti:STATO.clienti}); if(r && r.errore){ avviso(r.errore, 'err'); return false; }
    await Clienti.sincronizzaAgenda(c); return true;
  },
  async p(cid, aid){        // parlato: nota breve + prossimo passo (proposto fra 7 giorni)
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    const t = prompt('Parlato con ' + c.nome + ': cosa vi siete detti?', ''); if(t === null) return;
    const quando = prompt('Prossimo passo: richiamo il (AAAA-MM-GG) · vuoto = nessun richiamo', this.giornoUtile(7));
    this._chiudiAz(c, aid);
    if(await this._salvaNota(c, 'parlato', t || 'Parlato', quando && /^\d{4}-\d{2}-\d{2}$/.test(quando) ? {testo:'Richiamare', data:quando, ora:'10:00'} : null)){ avviso('✓ Parlato registrato', 'ok'); vaiA(vistaCorrente); }
  },
  async app(cid, aid){      // appuntamento: nota + scelta della data con «Trova data»
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    this._chiudiAz(c, aid);
    if(await this._salvaNota(c, 'parlato', '✅ Appuntamento fissato al telefono', null)){ avviso('✓ Appuntamento: scegli la data', 'ok'); Conflitti.trovaData(cid); }
  },
  async ne(cid, aid){       // numero errato: nota + correzione del numero
    const c = STATO.clienti.find(x => x.id === cid); if(!c) return;
    this._chiudiAz(c, aid);
    if(await this._salvaNota(c, 'numero_errato', 'Numero errato / disattivato: ' + (c.telefono || ''), null)){ avviso('Numero errato registrato: correggi o aggiungi un numero', 'ok'); Clienti.recapiti(cid); }
  },
  async nota(cid, aid){
    if(aid){ const c = STATO.clienti.find(x => x.id === cid); (c.seguiti || []).forEach(x => (x.azioni || []).forEach(a => { if(a.id === aid){ a.fatto = true; a.fattoIl = U.oggi(); } }));
      await API.post('/clienti', {clienti:STATO.clienti}); await Clienti.sincronizzaAgenda(c); }
    Clienti.nuovaNota(cid);
  },
  async esitoProsp(pid, esito){
    const r = await API.post('/prospetti/esito', {id:pid, esito}); if(r.errore) return avviso(r.errore, 'err');
    avviso('Esito registrato', 'ok'); vaiA('dachiamare');
  },

  /* richiami in blocco */
  tutti(si){ document.querySelectorAll('.dc-s').forEach(x => { x.checked = si; }); },
  scelti(){ const el = this.richiami(); return [...document.querySelectorAll('.dc-s:checked')].map(x => el[+x.dataset.i]).filter(Boolean); },
  async blocco(cosa){
    const s = this.scelti(); if(!s.length) return avviso('Seleziona almeno un richiamo', 'err');
    let data = '', motivo = '';
    if(cosa === 'sposta'){ data = prompt('Nuova data per ' + s.length + ' richiami (AAAA-MM-GG)', this.giornoUtile(1)); if(!data || !/^\d{4}-\d{2}-\d{2}$/.test(data)) return; }
    else { motivo = prompt('Chiudo ' + s.length + ' richiami. Motivo:', 'non più necessario'); if(motivo === null) return; }
    await this.applica(s, cosa, data, motivo);
  },
  async chiudiSettembre(){
    const s = this.richiami().filter(x => x.a.data < '2026-10-01');
    if(!confirm('Chiudo ' + s.length + ' richiami di settembre (motivo: «vecchio richiamo di settembre, pulizia»)?')) return;
    await this.applica(s, 'chiudi', '', 'vecchio richiamo di settembre, pulizia');
  },
  async applica(s, cosa, data, motivo){
    const toccati = new Set();
    s.forEach(({c, a}) => { if(cosa === 'sposta'){ a.data = data; a.riporti = 0; } else { a.fatto = true; a.fattoIl = U.oggi(); a.chiusaPer = motivo; } toccati.add(c); });
    const r = await API.post('/clienti', {clienti:STATO.clienti}); if(r && r.errore) return avviso(r.errore, 'err');
    for(const c of toccati) await Clienti.sincronizzaAgenda(c);
    this.sel.clear(); avviso((cosa === 'sposta' ? '📅 Spostati ' : '✕ Chiusi ') + s.length + ' richiami', 'ok'); vaiA('dachiamare');
  },
  esporta(){
    const el = this.elenco().sort((a, b) => this.ordina(a, b));
    const righe = [['#', 'Nome', 'Studio', 'Telefono', 'Città', 'Indirizzo', 'CAP', 'Zona', 'Proprietà']].concat(el.map((x, i) =>
      [i + 1, x.nome, x.studio, this.tel(x), x.citta, x.indirizzo, x.cap, this.napoli(x) ? 'Napoli' : 'Fuori Napoli', x._prosp ? 'mio (possibile cliente)' : (x.proprieta || 'mio')]));
    const csv = '﻿' + righe.map(r => r.map(v => '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"').join(';')).join('\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], {type:'text/csv'})); a.download = U.oggi() + '_vins_da-chiamare_' + this.scheda + '.csv'; a.click();
  },
};
