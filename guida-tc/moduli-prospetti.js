/* Possibili clienti — liste di contatti da acquisire, separate dai Clienti e assegnate a
   chi le lavora. Flusso: da arricchire → da contattare → in contatto → interessato →
   appuntamento → cliente (oppure in pausa / scartato). Ogni esito di telefonata aggiorna
   da solo i sottoprodotti della settimana (cap. 4 e 9: conta solo se hai parlato con
   l'amministratore). Nessun messaggio parte da qui: si chiama dal telefono. */

const Prospetti = {
  d:null, lista:'', vista:'coda', fase:'', albert:'', cerca:'', cercaCoda:'',

  /* v1.117.0 — ricerca per parole chiave: tutte le parole devono comparire (in qualsiasi ordine)
     in nome, studio, telefono, email, indirizzo, città, zona, note, lista, fonte e storia delle telefonate */
  testoCerca(p){
    return [p.nome, p.studio, p.telefono, (p.telefoni || []).map(t => t.numero).join(' '), p.email, p.indirizzo, p.citta, p.cap,
      p.zona, p.note, p.fonte, this.nomeLista(p.listaId), this.nomeFase(p.fase), this.nomeCtrlAlbert(this.ctrlAlbert(p)),
      p.controlloAlbertNota, (p.storia || []).map(s => s.nota).join(' ')].join(' ').toLowerCase()
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  },
  trovaParole(p, q){
    const parole = (q || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').split(/\s+/).filter(Boolean);
    if(!parole.length) return true;
    const t = this.testoCerca(p), cifre = t.replace(/\D/g, '');
    return parole.every(w => t.includes(w) || (/^\+?\d{4,}$/.test(w) && cifre.includes(w.replace(/\D/g, ''))));
  },

  async carica(){ this.d = await API.get('/prospetti'); },
  perId(id){ return this.d.prospetti.find(p => p.id === id); },
  nomeFase(k){ return ((this.d.fasi || []).find(f => f[0] === k) || [k, k])[1]; },
  descFase(k){ return ((this.d.fasi || []).find(f => f[0] === k) || [k, k, ''])[2]; },
  nomeLista(id){ const l = this.d.liste.find(x => x.id === id); return l ? l.nome : '—'; },
  /* v1.118.1: «__tel» è la lista virtuale «Da telefonare» (dati/urgenti.json), accanto alle liste vere */
  inLista(p){ return !this.lista || (this.lista === '__tel' ? Urgenti.ha('prospetto', p.id) : p.listaId === this.lista); },
  visibili(){ return this.d.prospetti.filter(p => this.inLista(p) && this.inFascia(p)); },
  /* VinS Realized v0.8.0 — filtro per fascia di fatturato (Telemaco): ogni fascia è neutra, inclusa (✓) o esclusa (✕).
     Se c'è almeno una fascia inclusa si vedono solo quelle; le escluse si tolgono sempre. Scelta ricordata nel browser. */
  async rubrica(){
    const el = this.visibili().filter(p => (!this.fase || p.fase === this.fase) && p.fase !== 'scartato' && (p.telefono || p.email));
    if(!el.length) return avviso('Nessun contatto con telefono o mail in questa vista', 'err');
    const r = await API.post('/realized/rubrica', {ids:el.map(p => p.id)});
    const nome = 'Realized_' + (this.lista ? this.nomeLista(this.lista).replace(/[^A-Za-z0-9]+/g, '-').slice(0, 30) : 'tutti') + '_' + new Date().toISOString().slice(0, 10) + '.vcf';
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([r.vcf], {type:'text/vcard'})); a.download = nome; a.click();
    avviso(r.n + ' contatti esportati in ' + nome + ' · nome «RZ Comune», gruppo Realized', 'ok');
  },
  queryGoogle(p){
    const n = (p.nome || '').replace(/["“”]/g, '').replace(/\b(s\.?\s?r\.?\s?l\.?s?|s\.?\s?n\.?\s?c\.?|s\.?\s?a\.?\s?s\.?|s\.?\s?p\.?\s?a\.?|societa'?|società|a responsabilita'?|limitata|semplificata|unipersonale|cooperativa|in liquidazione|socio unico|di)\b/gi, ' ')
      .replace(/\s+/g, ' ').replace(/^[\s\-–.,]+|[\s\-–.,]+$/g, '');
    return ('"' + n + '" ' + (p.citta || '') + (/carrozz/i.test(p.ruolo || '') && !/carrozz/i.test(n) ? ' carrozzeria' : '')).trim();
  },
  FASCE:['≥ 5.000.000', '1.500.000–4.999.999', '500.000–1.499.999', '150.000–499.999', '100.000–149.999', '75.000–99.999', ''],
  nomeFascia(f){ return f ? f + ' €' : 'senza fascia'; },
  statoFasce(){ if(!this._fasce){ try { this._fasce = JSON.parse(localStorage.getItem('realized-fasce') || '{}'); } catch(e){ this._fasce = {}; } } return this._fasce; },
  inFascia(p){
    const st = this.statoFasce(), f = (p.extra || {}).fasciaFatturato || '';
    if(st[f] === 'escludi') return false;
    const inclusi = Object.keys(st).filter(k => st[k] === 'includi');
    return !inclusi.length || inclusi.includes(f);
  },
  fascia(f){
    const st = this.statoFasce(); st[f] = !st[f] ? 'includi' : st[f] === 'includi' ? 'escludi' : undefined;
    if(!st[f]) delete st[f];
    try { localStorage.setItem('realized-fasce', JSON.stringify(st)); } catch(e){}
    vaiA('prospetti', true);
  },
  fasceDa(soglia){
    const i = this.FASCE.indexOf(soglia); this._fasce = {};
    this.FASCE.forEach((f, j) => { if(f && j <= i) this._fasce[f] = 'includi'; });
    try { localStorage.setItem('realized-fasce', JSON.stringify(this._fasce)); } catch(e){}
    vaiA('prospetti', true);
  },
  barraFasce(){
    const st = this.statoFasce(), base = this.d.prospetti.filter(p => this.inLista(p));
    const conta = f => base.filter(p => ((p.extra || {}).fasciaFatturato || '') === f).length;
    return `<div class="pr-liste" style="margin-top:6px"><span class="cl-origine" style="align-self:center">💶 Fatturato:</span>
      ${this.FASCE.map(f => `<button class="pr-chip ${st[f] === 'includi' ? 'attiva' : ''}" style="${st[f] === 'escludi' ? 'text-decoration:line-through;opacity:.55' : ''}"
        title="Clic: includi · secondo clic: escludi · terzo clic: neutra" onclick="Prospetti.fascia('${f}')">${st[f] === 'includi' ? '✓ ' : st[f] === 'escludi' ? '✕ ' : ''}${U.esc(this.nomeFascia(f))} <b>${conta(f)}</b></button>`).join('')}
      <button class="b piccolo" onclick="Prospetti.fasceDa('≥ 5.000.000')">solo ≥ 5 M</button>
      <button class="b piccolo" onclick="Prospetti.fasceDa('1.500.000–4.999.999')">≥ 1,5 M</button>
      <button class="b piccolo" onclick="Prospetti.fasceDa('500.000–1.499.999')">≥ 500 mila</button>
      <button class="b piccolo primario" style="margin-left:auto" onclick="Prospetti.rubrica()" title="Scarica in formato rubrica (vCard) i contatti con recapiti di questa vista: nome «RZ Comune», gruppo Realized">📇 Esporta rubrica AB</button>
      ${Object.keys(st).length ? `<button class="b piccolo fantasma" onclick="Prospetti._fasce={};try{localStorage.removeItem('realized-fasce')}catch(e){};vaiA('prospetti',true)">Tutte le fasce</button>` : ''}</div>`;
  },
  nomeEsito(k){ return k === 'convertito' ? 'Diventato cliente' : ((this.d.esiti || {})[k] || {}).nome || k; },
  ctrlAlbert(p){ return p.controlloAlbert || 'da_controllare'; },
  nomeCtrlAlbert(k){ return ((this.d.controlloAlbert || {})[k] || {}).nome || k; },

  async render(){
    try { await this.carica(); } catch(e){ return '<div class="vuoto-msg">Server della dashboard non raggiungibile.</div>'; }
    await SelezioneEA.caricaEsportati();
    const d = this.d, sett = d.settimana || {};
    STATO.attivita.settimane[U.settimana()] = Object.assign(STATO.attivita.settimane[U.settimana()] || {}, sett);
    const vis = this.visibili();
    const coda = d.coda.map(id => this.perId(id)).filter(p => p && this.inLista(p));
    const conta = k => vis.filter(p => p.fase === k).length;
    const massimo = Math.max(1, ...d.fasi.map(f => conta(f[0])));
    return `
      <h1>Possibili clienti</h1>
      <p class="occhiello">Contatti da acquisire, tenuti <b>separati dai Clienti</b> e assegnati a
        <b>${U.esc(d.proprietario)}</b>. Li lavori dalla coda di chiamata; quando fissi l’appuntamento o
        nasce il rapporto, con «Diventa cliente» passano in Clienti con tutta la storia delle telefonate.</p>

      <div class="azioni">
        <button class="b primario" onclick="Prospetti.pannelloImporta()">Importa contatti</button>
        <button class="b" onclick="Prospetti.nuovaLista()">+ Nuova lista</button>
        <button class="b" onclick="Prospetti.verificaDoppioni()">🔍 Verifica doppioni con i Clienti</button>
        <button class="b" onclick="Prospetti.modifica()">+ Aggiungi contatto</button>
      </div>

      <div class="pr-liste">
        <button class="pr-chip ${!this.lista ? 'attiva' : ''}" onclick="Prospetti.scegliLista('')">Tutte le liste <b>${d.prospetti.length}</b></button>
        <button class="pr-chip ${this.lista === '__tel' ? 'attiva' : ''}" onclick="Prospetti.scegliLista('__tel')" title="I possibili clienti segnati con 📞">📞 Da telefonare <b>${Urgenti.ids('prospetto').length}</b></button>
        ${d.liste.map(l => `<button class="pr-chip ${this.lista === l.id ? 'attiva' : ''}" onclick="Prospetti.scegliLista('${l.id}')"
          title="${U.esc((l.fonte || '') + ' · di ' + (l.proprietario || '') + ' · creata il ' + U.data(l.creata))}">${U.esc(l.nome)}
          <b>${d.prospetti.filter(p => p.listaId === l.id).length}</b></button>`).join('')}
        ${this.lista && this.lista !== '__tel' ? `<button class="b piccolo pericolo" onclick="Prospetti.eliminaLista('${this.lista}')">Elimina lista</button>` : ''}
      </div>
      ${this.barraFasce()}

      <div class="kpi">
        <div class="k"><div class="v">${sett.telefonateNuovi || 0} / 40</div><div class="l">Telefonate su nuovi (settimana)</div></div>
        <div class="k"><div class="v">${sett.appuntamentiNuovi || 0} / 10</div><div class="l">Appuntamenti presi (settimana)</div></div>
        <div class="k"><div class="v">${coda.length}</div><div class="l">Da chiamare adesso</div></div>
        <div class="k"><div class="v">${conta('da_arricchire')}</div><div class="l">Senza telefono</div></div>
        <div class="k"><div class="v">${conta('convertito')}</div><div class="l">Diventati clienti</div></div>
      </div>

      <div class="pr-imbuto">${d.fasi.map(([k, nome, desc]) => `
        <div class="pr-fase" onclick="Prospetti.filtraFase('${k}')" title="${U.esc(desc)}">
          <span>${U.esc(nome)}</span>
          <i class="f-${k}" style="width:${Math.round(100 * conta(k) / massimo)}%"></i><b>${conta(k)}</b></div>`).join('')}
      </div>

      <div class="cl-viste">
        <button class="b ${this.vista === 'coda' ? 'primario' : ''}" onclick="Prospetti.cambiaVista('coda')">📞 Da chiamare ora (${coda.length})</button>
        <button class="b ${this.vista === 'tutti' ? 'primario' : ''}" onclick="Prospetti.cambiaVista('tutti')">Tutti i contatti (${vis.length})</button>
        ${typeof ProspMappa !== 'undefined' ? `<button class="b ${this.vista === 'mappa' ? 'primario' : ''}" onclick="Prospetti.cambiaVista('mappa')">🗺 Mappa (${vis.filter(p => p.lat).length})</button>` : ''}
      </div>
      <div id="pr-barra-sel">${SelezioneEA.barra()}</div>
      ${this.vista === 'coda' ? this.vCoda(coda) : this.vista === 'mappa' && typeof ProspMappa !== 'undefined' ? ProspMappa.html(vis) : this.vTutti()}`;
  },

  scegliLista(id){ this.lista = id; vaiA('prospetti'); },
  cambiaVista(v){ this.vista = v; vaiA('prospetti'); },
  filtraFase(k){ this.fase = k; this.vista = 'tutti'; vaiA('prospetti'); },

  /* ---------------- coda di chiamata ---------------- */
  vCoda(tutta){
    const q = this.cercaCoda;
    return `<div class="pr-cerca"><input type="search" id="pr-cerca-coda" value="${U.esc(q)}" autocomplete="off"
        placeholder="🔎 Cerca per parole chiave: nome, zona, via, telefono, email, note… (es. «vomero studio», «pec», «fuorigrotta»)"
        oninput="Prospetti.cercaCoda=this.value;clearTimeout(Prospetti._tc);Prospetti._tc=setTimeout(()=>Prospetti.aggiornaCoda(),200)">
      <small id="pr-cerca-conta" class="cl-origine"></small></div>
      <div id="pr-coda">${this.htmlCoda(tutta)}</div>`;
  },
  aggiornaCoda(){
    const el = document.getElementById('pr-coda'); if(!el) return;
    const coda = this.d.coda.map(id => this.perId(id)).filter(p => p && this.inLista(p));
    el.innerHTML = this.htmlCoda(coda);
  },
  htmlCoda(tutta){
    const q = this.cercaCoda.trim();
    const coda = q ? tutta.filter(p => this.trovaParole(p, q)) : tutta;
    const c = document.getElementById('pr-cerca-conta');
    if(c) c.textContent = q ? coda.length + ' su ' + tutta.length + ' in coda' : '';
    if(q && !coda.length) return `<div class="vuoto-msg">Nessun contatto in coda con «${U.esc(q)}». Prova in «Tutti i contatti», che cerca anche fuori dalla coda.</div>`;
    const quanti = q ? 60 : 15, ids = coda.map(p => p.id);
    if(q) return `<h3>Trovati ${coda.length}${coda.length > quanti ? ' (ne mostro ' + quanti + ')' : ''}
        <button class="b piccolo" onclick="SelezioneEA.tutti('prospetto', ${U.esc(JSON.stringify(ids))}, true)">☑ Seleziona tutti i ${coda.length} trovati</button>
        <button class="b piccolo fantasma" onclick="SelezioneEA.tutti('prospetto', ${U.esc(JSON.stringify(ids))}, false)">☐ Nessuno</button></h3>`
      + coda.slice(0, quanti).map(p => this.scheda(p, false)).join('');
    return this.vCodaBase(coda);
  },
  vCodaBase(coda){
    if(!this.d.prospetti.length) return `<div class="vuoto-msg">Nessun possibile cliente ancora.
      Usa «Importa contatti»: gli studi trovati su Google Maps hanno già il telefono.</div>`;
    if(!coda.length) return `<div class="vuoto-msg">Nessuno da chiamare adesso: i richiami sono tutti nei prossimi giorni.
      ${this.visibili().some(p => p.fase === 'da_arricchire') ? 'Intanto puoi completare i contatti <b>senza telefono</b>.' : ''}</div>`;
    return `<p class="cl-origine">Prima i richiami scaduti, poi i nuovi con più possibilità (cellulare, email, studio noto su Google).
        Conta come «telefonata su nuovi» solo se hai parlato con l’amministratore.</p>
      ${this.scheda(coda[0], true)}
      ${coda.length > 1 ? `<h3>Poi (${coda.length - 1})
        <button class="b piccolo" onclick="SelezioneEA.tutti('prospetto', ${U.esc(JSON.stringify(coda.slice(0, 15).map(p => p.id)))}, true)">☑ Seleziona tutti</button>
        <button class="b piccolo fantasma" onclick="SelezioneEA.tutti('prospetto', ${U.esc(JSON.stringify(coda.slice(0, 15).map(p => p.id)))}, false)">☐ Nessuno</button></h3>`
        + coda.slice(1, 15).map(p => this.scheda(p, false)).join('') : ''}`;
  },

  /* ---------------- azioni di gruppo sui selezionati (v1.116.0) ---------------- */
  GRUPPO_ESITI:['non_risponde', 'segreteria', 'numero_errato', 'non_interessato'],
  idsSelezionati(){ return SelezioneEA.voci().filter(v => v.tipo === 'prospetto').map(v => v.id); },
  barraGruppo(){
    const d = this.d || {};
    return `<select onchange="if(this.value){Prospetti.gruppo('albert',this.value);this.value=''}"><option value="">gestionale: segna come…</option>
        ${Object.entries(d.controlloAlbert || {}).map(([k, c]) => `<option value="${k}">${U.esc(c.nome)}</option>`).join('')}</select>
      <select onchange="if(this.value){Prospetti.gruppo('esito',this.value);this.value=''}"><option value="">Esito telefonata…</option>
        ${this.GRUPPO_ESITI.filter(k => (d.esiti || {})[k]).map(k => `<option value="${k}">${U.esc(d.esiti[k].nome)}</option>`).join('')}</select>
      <select onchange="if(this.value){Prospetti.gruppo('lista',this.value);this.value=''}"><option value="">Sposta nella lista…</option>
        ${(d.liste || []).map(l => `<option value="${l.id}">${U.esc(l.nome)}</option>`).join('')}</select>
      <button class="b piccolo" onclick="Urgenti.aggiungiGruppo('prospetto', Prospetti.idsSelezionati())">⚡ Da chiamare subito</button>
      <button class="b piccolo" onclick="Prospetti.gruppo('nota')">📝 Nota</button>
      <button class="b piccolo pericolo" onclick="Prospetti.gruppo('elimina')">Elimina</button>`;
  },
  async gruppo(cosa, valore){
    const ids = this.idsSelezionati(), n = ids.length, d = this.d;
    if(!n) return;
    let nota = '';
    if(cosa === 'nota'){ nota = prompt('Nota da aggiungere a ' + n + ' contatti:'); if(!nota) return; }
    const cosaDice = {albert:'segnare «' + ((d.controlloAlbert || {})[valore] || {}).nome + '»',
      esito:'registrare «' + ((d.esiti || {})[valore] || {}).nome + '»', lista:'spostare nella lista «' + this.nomeLista(valore) + '»',
      nota:'aggiungere la nota', elimina:'ELIMINARE'}[cosa];
    if(!confirm('Vuoi ' + cosaDice + ' per ' + n + ' contatt' + (n === 1 ? 'o' : 'i') + '?' +
                (cosa === 'esito' && valore === 'non_interessato' ? '\n\nConta come telefonata su nuovi per ciascuno: fallo solo se hai parlato con tutti.' : ''))) return;
    if(cosa === 'esito' && valore === 'non_interessato') nota = prompt('Nota comune (facoltativa):') || '';
    const r = await API.post('/prospetti/gruppo', {ids, cosa, valore, nota});
    if(r.errore) return avviso(r.errore, 'err');
    if(r.settimana) STATO.attivita.settimane[U.settimana()] = r.settimana;
    avviso(r.fatti + ' contatti aggiornati' + (r.saltati && r.saltati.length ? ' · ' + r.saltati.length + ' saltati' : ''), 'ok');
    SelezioneEA.svuota();
    vaiA('prospetti', true);
  },

  scheda(p, grande){
    const ultime = (p.storia || []).slice(-3).reverse(), du = this.dubbi(p);
    const ca = this.ctrlAlbert(p);
    return `<div class="pr-card ${grande ? 'grande' : ''} ${du.length ? 'pr-dubbio' : ''}">
      ${du.length ? `<div class="pr-dubbi">⚠ Dati da verificare: ${du.map(x => U.esc(x)).join(' · ')}</div>` : ''}
      <div class="pr-testa"><input type="checkbox" class="pr-sel" title="Seleziona per le azioni di gruppo" data-sel-tipo="prospetto" data-sel-id="${p.id}"
          ${SelezioneEA.ha('prospetto', p.id) ? 'checked' : ''} onchange="SelezioneEA.toggle('prospetto','${p.id}',this.checked)"><b>${U.esc(p.nome)}</b> <span class="tag pr-f-${p.fase}">${U.esc(this.nomeFase(p.fase))}</span>
        <small>${U.esc(this.nomeLista(p.listaId))} · priorità ${p.priorita}</small>
        <a class="b piccolo fantasma" target="_blank" rel="noopener" title="Apre Google con la ricerca dell'impresa"
          href="https://www.google.com/search?q=${encodeURIComponent(Prospetti.queryGoogle(p))}">🔎 ${U.esc(Prospetti.queryGoogle(p))}</a>
        ${(p.extra || {}).fasciaFatturato ? `<span class="tag" title="Fascia di fatturato (Telemaco${(p.extra || {}).ultimoBilancio ? ', bilancio ' + U.esc(p.extra.ultimoBilancio) : ''})">💶 ${U.esc(p.extra.fasciaFatturato)} €</span>` : ''}
        <span style="margin-left:auto">${Urgenti.bottone('prospetto', p.id, true)}</span>
        <button class="b piccolo" onclick="Prospetti.apri('${p.id}')">Apri</button></div>
      <div class="pr-albert" style="display:none">${Object.entries(this.d.controlloAlbert || {}).map(([k, c]) => `<button
        class="b piccolo ${k === ca ? 'primario' : 'fantasma'}" onclick="Prospetti.impostaAlbert('${p.id}','${k}')"
        title="Segna dopo aver cercato il nominativo su gestionale">${U.esc(c.nome)}</button>`).join('')}</div>
      <div class="pr-dati">
        ${p.telefono ? `<a class="pr-tel ${Urgenti.ha('prospetto', p.id) ? 'tel-da-chiamare' : ''}" data-urg-tel="prospetto:${p.id}" href="tel:${U.esc(p.telefono)}">📞 ${U.esc(p.telefono)}</a>` : '<span class="cl-avv">senza telefono</span>'}
        ${p.email ? `<a href="mailto:${U.esc(p.email)}">${U.esc(p.email)}</a>` : ''}
        ${p.indirizzo ? `<span>${U.esc(p.indirizzo)}${p.zona ? ' · ' + U.esc(p.zona) : ''}</span>` : ''}
        ${p.sito ? `<a href="${U.esc(p.sito)}" target="_blank" rel="noopener">sito</a>` : ''}
        ${p.maps ? `<a href="${U.esc(p.maps)}" target="_blank" rel="noopener">Maps</a>` : ''}</div>
      ${p.prossimaData ? `<div class="pr-prossimo ${p.prossimaData < U.oggi() ? 'scaduto' : ''}">⏰ ${U.data(p.prossimaData)} — ${U.esc(p.prossimaAzione || '')}</div>` : ''}
      ${ultime.length ? `<ul class="pr-storia">${ultime.map(s => `<li><small>${U.data(s.data)}</small> ${U.esc(this.nomeEsito(s.esito))}${s.nota ? ' — ' + U.esc(s.nota) : ''}</li>`).join('')}</ul>` : ''}
      ${p.note ? `<p class="pr-note">📝 ${U.esc(p.note)}</p>` : ''}
      ${p.fase === 'convertito' ? '' : `<div class="pr-esiti">${Object.entries(this.d.esiti).map(([k, e]) =>
        `<button class="b piccolo es-${k}" onclick="Prospetti.esito('${p.id}','${k}')">${U.esc(e.nome)}</button>`).join('')}
        ${['interessato','appuntamento'].includes(p.fase) ? `<button class="b piccolo giallo" onclick="Prospetti.converti('${p.id}')">Diventa cliente →</button>` : ''}</div>`}
    </div>`;
  },

  /* ------------- controllo su gestionale: papabile / assegnato / cliente / non utile ------------- */
  impostaAlbert(id, k){
    if(k === 'gia_assegnato' || k === 'gia_cliente' || k === 'non_utile'){
      const p = this.perId(id);
      modale(`<h3>${U.esc(p.nome)} — ${U.esc(this.d.controlloAlbert[k].nome)}</h3>
        <div class="campo"><label>Cosa hai trovato su gestionale (facoltativo)</label>
          <textarea id="ca-nota" rows="2" placeholder="es. assegnato a Rossi dal 2026, o già cliente dal 2024…">${U.esc(p.controlloAlbertNota || '')}</textarea></div>
        <div class="azioni"><button class="b primario" onclick="Prospetti.confermaAlbert('${id}','${k}')">Segna</button>
          <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
      document.getElementById('ca-nota').focus();
      return;
    }
    this.confermaAlbert(id, k);
  },

  confermaAlbert(id, k){
    const nota = (document.getElementById('ca-nota') || {}).value || '';
    chiudiModale();
    this.inviaAlbert(id, k, nota);
  },

  async inviaAlbert(id, k, nota){
    const r = await API.post('/prospetti/controllo-albert', {id, valore:k, nota});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(this.nomeCtrlAlbert(k) + (this.d.controlloAlbert[k].chiama ? '' : ': tolto dalla coda di chiamata'), 'ok');
    vaiA('prospetti', true);
  },

  /* ---------------- esito di una telefonata ---------------- */
  esito(id, k){
    if(['non_risponde', 'segreteria', 'numero_errato'].includes(k)) return this.inviaEsito(id, k, '', '', '');
    const p = this.perId(id), e = this.d.esiti[k];
    const app = k === 'appuntamento';
    modale(`<h3>${U.esc(p.nome)} — ${U.esc(e.nome)}</h3>
      <div class="campo"><label>${app ? 'Dove e cosa' : 'Com’è andata · cosa ti ha detto'}</label>
        <textarea id="es-nota" rows="3" placeholder="${app ? 'Incontro in studio, Via…' : 'Es.: ha 8 condomini al Vomero; richiamare dopo l’assemblea…'}"></textarea></div>
      <div class="griglia g2">
        <div class="campo"><label>${app ? 'Data dell’incontro *' : 'Prossimo contatto (vuoto = automatico)'}</label>
          <input type="date" id="es-data"></div>
        ${app ? '<div class="campo"><label>Ora</label><input type="time" id="es-ora" value="10:00"></div>'
              : '<div class="campo"><label>Prossimo passo (vuoto = automatico)</label><input type="text" id="es-azione"></div>'}
      </div>
      <div class="azioni"><button class="b primario" onclick="Prospetti.confermaEsito('${id}','${k}')">Registra</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
    document.getElementById('es-nota').focus();
  },

  confermaEsito(id, k){
    const v = x => (document.getElementById(x) || {}).value || '';
    if(k === 'appuntamento' && !v('es-data')) return avviso('Indica la data dell’incontro', 'err');
    const azione = k === 'appuntamento' ? 'Incontro' + (v('es-ora') ? ' alle ' + v('es-ora') : '') : v('es-azione');
    chiudiModale();
    this.inviaEsito(id, k, v('es-nota'), v('es-data'), azione);
  },

  async inviaEsito(id, k, nota, data, azione){
    const r = await API.post('/prospetti/esito', {id, esito:k, nota, prossimaData:data, prossimaAzione:azione});
    if(r.errore) return avviso(r.errore, 'err');
    STATO.attivita.settimane[U.settimana()] = r.settimana;
    const c = r.contatori;
    avviso(this.nomeEsito(k) + (c.telefonateNuovi ? ` · telefonata su nuovi ${r.settimana.telefonateNuovi || 0}/40` : '') +
           (c.appuntamenti ? ` · appuntamenti ${r.settimana.appuntamentiNuovi || 0}/10` : '') +
           (r.prospetto.fase === 'in_pausa' ? ' · 3 tentativi a vuoto: in pausa 30 giorni' : ''), 'ok');
    vaiA('prospetti', true);
    if(k === 'appuntamento') setTimeout(() => {
      if(confirm('Appuntamento fissato. Vuoi spostarlo subito in Clienti?')) this.converti(id, true);
    }, 300);
  },

  async converti(id, gia){
    const p = this.perId(id);
    if(!gia && !confirm(`Spostare ${p.nome} in Clienti? La storia delle telefonate diventa il suo diario.`)) return;
    const r = await API.post('/prospetti/converti', {id});
    if(r.errore) return avviso(r.errore, 'err');
    if(r.avviso) avviso(r.avviso, 'err');
    try { STATO.clienti = (await API.get('/clienti')).clienti || []; } catch(e){}
    if((typeof Clienti !== 'undefined')) await Clienti.carica();
    chiudiModale(); avviso(p.nome + ' è ora in Clienti', 'ok'); vaiA('prospetti', true);
  },

  /* ---------------- tutti i contatti ---------------- */
  vTutti(){
    const d = this.d;
    return `<div class="griglia g3" style="margin-bottom:12px">
        <div class="campo"><label>Cerca per parole chiave</label><input type="search" value="${U.esc(this.cerca)}"
          placeholder="🔎 più parole insieme: «vomero studio», «pec», un numero…" oninput="Prospetti.setCerca(this.value)"></div>
        <div class="campo"><label>Fase</label><select onchange="Prospetti.fase=this.value; vaiA('prospetti')">
          <option value="">Tutte le fasi</option>${d.fasi.map(([k, n]) =>
            `<option value="${k}" ${this.fase === k ? 'selected' : ''}>${U.esc(n)}</option>`).join('')}</select></div>
        <div class="campo"><label>Controllo gestionale</label><select onchange="Prospetti.albert=this.value; vaiA('prospetti')">
          <option value="">Tutti</option>${Object.entries(d.controlloAlbert || {}).map(([k, c]) =>
            `<option value="${k}" ${this.albert === k ? 'selected' : ''}>${U.esc(c.nome)}</option>`).join('')}</select></div></div>
      <div class="tab-scroll"><table class="tabdati"><thead><tr><th><input type="checkbox" title="Seleziona tutti quelli visibili (max 400)"
        onchange="SelezioneEA.tutti('prospetto', [...document.querySelectorAll('#pr-corpo input[data-sel-tipo]')].map(c => c.dataset.selId), this.checked)"></th><th>Contatto</th><th>Telefono</th><th>Zona</th>
        <th>Fase</th><th>gestionale</th><th>Prossimo</th><th></th></tr></thead><tbody id="pr-corpo">${this.righe()}</tbody></table></div>`;
  },

  /* dati potenzialmente sbagliati: la riga, la scheda e il pallino sulla mappa diventano gialli */
  dubbi(p){
    const d = [], n = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]/g, '');
    if(p.lat && p.citta && p.indirizzoGoogle && !n(p.indirizzoGoogle).includes(n(p.citta)))
      d.push('Comune della lista (' + p.citta + ') diverso da quello dell’indirizzo (' + ((p.indirizzoGoogle.match(/\d{5} ([^,]+?)(?: [A-Z]{2})?,/) || [, '?'])[1]) + ')');
    const capG = ((p.indirizzoGoogle || '').match(/\b(\d{5})\b/) || [])[1];
    if(p.lat && p.cap && capG && capG !== p.cap) d.push('CAP diverso: ' + p.cap + ' nella lista, ' + capG + ' trovato da Google');
    if(p.geoStato === 'da_verificare') d.push('Posizione approssimata');
    if(p.geoNonTrovato) d.push('Indirizzo non trovato da Google');
    if(!p.indirizzo) d.push('Manca l’indirizzo');
    if((p.telefoni || []).some(t => !t.tipo)) d.push('Numero di telefono non riconosciuto');
    return d;
  },

  righe(){
    const q = this.cerca.toLowerCase().trim();
    const el = this.visibili().filter(p => (!this.fase || p.fase === this.fase) &&
      (!this.albert || this.ctrlAlbert(p) === this.albert) &&
      this.trovaParole(p, q))
      .sort((a, b) => (a.prossimaData || '9') .localeCompare(b.prossimaData || '9') || b.priorita - a.priorita);
    if(!el.length) return '<tr><td colspan="8" class="vuoto-msg">Nessun contatto con questi filtri.</td></tr>';
    return el.slice(0, 400).map(p => { const du = this.dubbi(p), ca = this.ctrlAlbert(p); return `<tr class="${du.length ? 'pr-dubbio' : ''}" title="${U.esc(du.join(' · '))}">
      <td><input type="checkbox" title="Seleziona per le azioni di gruppo" data-sel-tipo="prospetto" data-sel-id="${p.id}" ${SelezioneEA.ha('prospetto', p.id) ? 'checked' : ''}
        onchange="SelezioneEA.toggle('prospetto','${p.id}',this.checked)"></td>
      <td>${Urgenti.bottone('prospetto', p.id)}${du.length ? '⚠ ' : ''}<b>${U.esc(p.nome)}</b>${SelezioneEA.inRubrica('prospetto', p.id) ? ' <span class="cl-sel-ea" title="Già spostato in rubrica">✓ in rubrica</span>' : ''}
        <br><small style="color:var(--tenue)">${U.esc(this.nomeLista(p.listaId))} · ${U.esc(p.fonte || '')}</small></td>
      <td><small>${p.telefono ? Urgenti.telefono('prospetto', p.id, p.telefono) : '—'}</small></td>
      <td><small>${U.esc(p.zona || p.citta || '—')}</small></td>
      <td><span class="tag pr-f-${p.fase}">${U.esc(this.nomeFase(p.fase))}</span></td>
      <td><span class="tag pr-a-${ca}">${U.esc(this.nomeCtrlAlbert(ca))}</span></td>
      <td><small class="${p.prossimaData && p.prossimaData < U.oggi() ? 'cl-prossimo scaduto' : ''}">${p.prossimaData ? U.data(p.prossimaData) + '<br>' + U.esc(p.prossimaAzione || '') : '—'}</small></td>
      <td><button class="b piccolo" onclick="Prospetti.apri('${p.id}')">Apri</button></td></tr>`; }).join('');
  },
  setCerca(v){ this.cerca = v; clearTimeout(this._tt); this._tt = setTimeout(() => { const c = document.getElementById('pr-corpo'); if(c) c.innerHTML = this.righe(); }, 200); },

  apri(id){
    const p = this.perId(id);
    modale(`${this.scheda(p, true)}
      <h3>Storia completa (${(p.storia || []).length})</h3>
      ${(p.storia || []).length ? '<ul class="pr-storia">' + p.storia.slice().reverse().map(s =>
        `<li><small>${U.data(s.data)}</small> ${U.esc(this.nomeEsito(s.esito))}${s.nota ? ' — ' + U.esc(s.nota) : ''}</li>`).join('') + '</ul>'
        : '<p style="color:var(--tenue)">Nessuna telefonata registrata.</p>'}
      <p class="cl-origine">Fonte: ${U.esc(p.fonte || '—')} · di ${U.esc(p.proprietario || '')} · inserito il ${U.data(p.creato)}
        ${p.motivoScarto ? ' · scartato: ' + U.esc(p.motivoScarto) : ''}${p.clienteId ? ' · <b>ora in Clienti</b>' : ''}</p>
      <div class="azioni">
        <button class="b" onclick="Prospetti.modifica('${p.id}')">Modifica</button>
        <button class="b" onclick="ContattoEA.apri('prospetto', '${p.id}')" title="Riepilogo e scheda contatto sul tuo WhatsApp, per la rubrica">📇 Contatto EA</button>
        ${p.fase !== 'convertito' ? `<button class="b giallo" onclick="Prospetti.converti('${p.id}')">Diventa cliente</button>` : ''}
        <button class="b pericolo" onclick="Prospetti.elimina('${p.id}')">Elimina</button></div>`);
  },

  modifica(id){
    const p = id ? this.perId(id) : {};
    const liste = this.d.liste;
    if(!liste.length) return avviso('Crea prima una lista con «+ Nuova lista»', 'err');
    const campo = (k, l, t) => `<div class="campo"><label>${l}</label><input type="${t || 'text'}" id="pm-${k}" value="${U.esc(p[k] || '')}"></div>`;
    modale(`<h3>${id ? 'Modifica contatto' : 'Nuovo possibile cliente'}</h3>
      <div class="pm-drop" id="pm-drop" onclick="document.getElementById('pm-file').click()">
        <span>📇 Incolla (⌘V) o trascina qui un’immagine — bigliettino da visita, screenshot di una pagina o di una
          scheda Google Maps — e compilo i campi da solo. Oppure clicca per scegliere un file.</span>
        <input type="file" id="pm-file" accept="image/*" style="display:none" onchange="Prospetti.immagineScelta(this.files[0])">
      </div>
      <div id="pm-drop-esito"></div>
      <div class="griglia g2">${campo('nome', 'Nome e cognome / studio *')}${campo('studio', 'Studio')}
        ${campo('telefono', 'Telefono', 'tel')}${campo('email', 'Email', 'email')}
        ${campo('indirizzo', 'Indirizzo')}${campo('sito', 'Sito')}
        <div class="campo"><label>Lista</label><select id="pm-lista">${liste.map(l =>
          `<option value="${l.id}" ${(p.listaId || this.lista) === l.id ? 'selected' : ''}>${U.esc(l.nome)}</option>`).join('')}</select></div></div>
      <div class="campo"><label>Note su come gestirlo</label><textarea id="pm-note" rows="3">${U.esc(p.note || '')}</textarea></div>
      <div class="azioni"><button class="b primario" onclick="Prospetti.salva('${id || ''}')">Salva</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
    this.attivaIncollaImmagine();
  },

  /* --------------- immagine -> campi (bigliettino da visita, screenshot) ---------------
     Non serve la fotocamera del telefono: si incolla o trascina l'immagine nella finestra
     e Gemini legge nome, telefono, email, indirizzo, sito. I campi già scritti a mano non
     vengono toccati, a meno di scegliere "Sovrascrivi anche i campi già compilati". */
  attivaIncollaImmagine(){
    this._pmIncolla = e => {
      const file = [...(e.clipboardData ? e.clipboardData.items : [])]
        .find(x => x.type && x.type.startsWith('image/'));
      if(file) this.immagineScelta(file.getAsFile());
    };
    this._pmDrop = e => { e.preventDefault(); e.currentTarget.classList.remove('pm-drop-sopra');
      const f = e.dataTransfer.files[0]; if(f && f.type.startsWith('image/')) this.immagineScelta(f); };
    this._pmDragOver = e => { e.preventDefault(); e.currentTarget.classList.add('pm-drop-sopra'); };
    this._pmDragLeave = e => e.currentTarget.classList.remove('pm-drop-sopra');
    document.addEventListener('paste', this._pmIncolla);
    const z = document.getElementById('pm-drop');
    if(z){ z.addEventListener('drop', this._pmDrop); z.addEventListener('dragover', this._pmDragOver); z.addEventListener('dragleave', this._pmDragLeave); }
    const chiusuraPrecedente = window._alChiudereModale;
    window._alChiudereModale = () => {
      document.removeEventListener('paste', this._pmIncolla);
      if(chiusuraPrecedente) chiusuraPrecedente();
    };
  },

  async immagineScelta(file){
    if(!file) return;
    this._ultimaImmagine = file;
    const esito = document.getElementById('pm-drop-esito');
    if(esito) esito.innerHTML = '<p class="cl-origine">📇 Leggo l’immagine…</p>';
    const b64 = await new Promise((ris, rej) => {
      const r = new FileReader();
      r.onload = () => ris(r.result); r.onerror = rej; r.readAsDataURL(file);
    });
    let r;
    try { r = await API.post('/prospetti/estrai-immagine', {dati:b64, tipo:file.type || 'image/jpeg'}); }
    catch(e){ if(esito) esito.innerHTML = '<p class="cl-origine">Server non raggiungibile. <button class="b piccolo" onclick="Prospetti.immagineScelta(Prospetti._ultimaImmagine)">🔁 Riprova</button></p>'; return; }
    if(r.errore){ if(esito) esito.innerHTML = `<div class="box giallo"><p>${U.esc(r.errore)}
        <button class="b piccolo" onclick="Prospetti.immagineScelta(Prospetti._ultimaImmagine)">🔁 Riprova</button></p></div>`; return; }
    const dt = r.dati, v = k => (document.getElementById('pm-' + k) || {}).value || '';
    const sovrascritti = [], riempiti = [];
    ['nome', 'studio', 'telefono', 'email', 'indirizzo', 'sito'].forEach(k => {
      const el = document.getElementById('pm-' + k);
      if(!el || !dt[k]) return;
      if(v(k).trim()) sovrascritti.push(k); else { el.value = dt[k]; riempiti.push(k); }
    });
    // in nota resta sempre traccia che il contatto viene da un'immagine incollata (con data e
    // ora), anche quando Gemini non ha trovato altro da aggiungere oltre ai campi già riempiti
    {
      const n = document.getElementById('pm-note');
      if(n) n.value = (n.value ? n.value + '\n' : '') + '📇 Da immagine incollata il ' + U.adesso() + (dt.note ? ' — ' + dt.note : '');
    }
    if(esito) esito.innerHTML = dt.confidenza < 0.35
      ? `<div class="box giallo"><p>Immagine poco chiara (affidabilità bassa): controlla e completa a mano.
          ${dt.note ? U.esc(dt.note) : ''}</p></div>`
      : `<p class="cl-origine">✓ Letti dall’immagine: ${riempiti.length ? riempiti.join(', ') : 'nessun campo vuoto da riempire'}.
          ${sovrascritti.length ? `<button class="b piccolo" onclick="Prospetti.sovrascriviDaImmagine(${JSON.stringify(dt).replace(/"/g, '&quot;')})">Sovrascrivi anche ${sovrascritti.join(', ')}</button>` : ''}</p>`;
  },

  sovrascriviDaImmagine(dt){
    ['nome', 'studio', 'telefono', 'email', 'indirizzo', 'sito'].forEach(k => {
      const el = document.getElementById('pm-' + k);
      if(el && dt[k]) el.value = dt[k];
    });
    avviso('Campi sovrascritti dall’immagine', 'ok');
  },

  async salva(id){
    const v = k => (document.getElementById('pm-' + k) || {}).value || '';
    if(!v('nome').trim()) return avviso('Il nome è obbligatorio', 'err');
    const dati = {nome:v('nome'), studio:v('studio'), telefono:v('telefono'), email:v('email'),
                  indirizzo:v('indirizzo'), sito:v('sito'), note:v('note')};
    const r = await API.post('/prospetti/salva', {id, dati, listaId:v('lista')});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Contatto salvato', 'ok'); vaiA('prospetti', true);
  },

  async elimina(id){
    if(!confirm('Eliminare questo contatto dalle liste?')) return;
    await API.post('/prospetti/elimina', {id});
    chiudiModale(); vaiA('prospetti', true);
  },

  /* ---------------- liste e import ---------------- */
  async nuovaLista(){
    const nome = prompt('Nome della lista (es. «Studi Vomero – settembre»):');
    if(!nome) return;
    const r = await API.post('/prospetti/lista', {nome});
    if(r.errore) return avviso(r.errore, 'err');
    this.lista = r.lista.id; vaiA('prospetti');
  },

  async eliminaLista(id){
    const n = this.d.prospetti.filter(p => p.listaId === id && p.fase !== 'convertito').length;
    if(!confirm(`Eliminare la lista «${this.nomeLista(id)}» e i suoi ${n} contatti non ancora clienti?`)) return;
    await API.post('/prospetti/elimina-lista', {id});
    this.lista = ''; vaiA('prospetti');
  },

  /* possibili clienti che sono già tra i Clienti da gestionale → lista «Doppioni con i Clienti» */
  async verificaDoppioni(){
    modale('<h3>🔍 Doppioni con i Clienti</h3><p class="cl-origine">Confronto i possibili clienti con i Clienti…</p>');
    let r;
    try { r = await API.post('/prospetti/doppioni', {}); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(r.errore) return avviso(r.errore, 'err');
    const riga = (x, sel) => `<label class="pr-dop"><input type="checkbox" value="${x.id}" ${sel ? 'checked' : ''}>
      <span><b>${U.esc(x.nome)}</b> ⇄ <a href="#" onclick="chiudiModale();Clienti.apri('${x.cliente.id}');return false">${U.esc(x.cliente.nome)}</a>
      <small>${U.esc(x.motivo)}${x.telefono ? ' · ' + U.esc(x.telefono) : ''}${x.indirizzo ? ' · ' + U.esc(x.indirizzo) : ''}</small></span></label>`;
    modale(`<h3>🔍 Doppioni con i Clienti</h3>
      <p class="cl-origine">Ogni possibile cliente confrontato con i Clienti da Albert. <b>Certi</b>: stesso telefono, email o codice fiscale (già selezionati).
        <b>Da controllare</b>: stesso nome o stesso palazzo — due studi possono stare allo stesso indirizzo, spunta solo quelli che sono davvero lo stesso.</p>
      <h4>Certi (${r.certi.length})</h4>${r.certi.map(x => riga(x, true)).join('') || '<p class="cl-origine">Nessuno.</p>'}
      <h4>Da controllare (${r.possibili.length})</h4>${r.possibili.map(x => riga(x, false)).join('') || '<p class="cl-origine">Nessuno.</p>'}
      <div class="azioni">${r.certi.length || r.possibili.length ? '<button class="b primario" onclick="Prospetti.spostaDoppioni()">Sposta i selezionati in «Doppioni con i Clienti»</button>' : ''}
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>
      <p class="cl-origine">Non si cancella nulla: i selezionati passano nella lista dei doppioni, escono dalla coda di chiamata e restano collegati al cliente.</p>`);
  },

  async spostaDoppioni(){
    const ids = [...document.querySelectorAll('.pr-dop input:checked')].map(i => i.value);
    if(!ids.length) return avviso('Nessun contatto selezionato', 'err');
    const r = await API.post('/prospetti/sposta-doppioni', {ids});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso(r.spostati + ' spostati nella lista «Doppioni con i Clienti»', 'ok');
    this.lista = r.listaId; vaiA('prospetti');
  },

  pannelloImporta(){
    const f = this.d.fonti;
    modale(`<h3>Importa possibili clienti</h3>
      <p>Chi è già tra i Clienti o già in una lista (stesso telefono, email, scheda Google o codice fiscale) viene saltato.</p>
      <div class="griglia g2">
        <div class="campo"><label>In quale lista</label><select id="im-lista" onchange="document.getElementById('im-nuova-box').hidden = this.value !== ''">
          <option value="">➕ Nuova lista…</option>${this.d.liste.map(l =>
            `<option value="${l.id}" ${this.lista === l.id ? 'selected' : ''}>${U.esc(l.nome)}</option>`).join('')}</select></div>
        <div class="campo" id="im-nuova-box" ${this.lista ? 'hidden' : ''}><label>Nome della nuova lista</label>
          <input type="text" id="im-nuova" placeholder="Studi Vomero – settembre"></div>
      </div>
      <div class="campo"><label>Da dove</label><select id="im-fonte" onchange="Prospetti.cambiaFonte(this.value)">
        ${f.map((x, i) => `<option value="${i}">${U.esc(x.nome)}</option>`).join('')}
        <option value="incolla">Incolla un elenco (nome; telefono; email; indirizzo)</option></select></div>
      <div id="im-extra">${this.extraFonte(f.length ? '0' : 'incolla')}</div>
      <div class="azioni"><button class="b primario" onclick="Prospetti.importa(this)">Importa</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
    if(!f.length) document.getElementById('im-fonte').value = 'incolla';
  },

  extraFonte(v){
    if(v === 'incolla') return `<div class="campo"><label>Una riga per contatto</label>
      <textarea id="im-testo" rows="6" placeholder="Studio Rossi; 347 1234567; rossi@gmail.com; Via Scarlatti 10 Napoli"></textarea></div>`;
    const x = this.d.fonti[Number(v)];
    if(x && x.tipo === 'excel') return `<p class="cl-origine">📁 Lista di <b>${U.esc(this.d.proprietario || 'Vincenzo Vignola')}</b>, ricerca personale:
      non fornita da colleghi né da Realized S.r.l.. Lo stesso studio trovato su più fonti diventa un contatto solo;
      chi non ha telefono entra come «Da arricchire».</p>`;
    if(x && x.tipo === 'rubrica') return `<p class="cl-avv">Queste voci non hanno telefono: entrano come «Da arricchire».</p>
      <div class="griglia g2"><div class="campo"><label>Comune</label><input type="text" id="im-comune" value="Napoli"></div>
        <div class="campo"><label>Quanti al massimo</label><input type="number" id="im-limite" value="50" min="1" max="1000"></div></div>`;
    return '';
  },
  cambiaFonte(v){ document.getElementById('im-extra').innerHTML = this.extraFonte(v); },

  async importa(bt){
    const v = x => (document.getElementById(x) || {}).value || '';
    const sel = v('im-fonte');
    const fonte = sel === 'incolla' ? {tipo:'incolla'} : this.d.fonti[Number(sel)];
    bt.disabled = true;
    const r = await API.post('/prospetti/importa', {listaId:v('im-lista'), nuovaLista:v('im-nuova'),
      fonte:{tipo:fonte.tipo, file:fonte.file}, comune:v('im-comune'), limite:v('im-limite'), testo:v('im-testo')});
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale();
    avviso(`Aggiunti ${r.aggiunti} · già clienti ${r.giaClienti} · doppioni ${r.doppioni}`, 'ok');
    this.lista = r.listaId; vaiA('prospetti');
  }
};
