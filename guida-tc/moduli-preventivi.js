/* Preventivi e listini (beta) — preventivi a corpo con la scontistica a giorni di lavoro.
   Le regole vengono da listini/scontistica-giorni.md (versionato): scala dal 2° al 15°
   giorno, sconto solo sulle opere di lavoro (mai su allestimento e sicurezza), giorni
   accumulati sul trimestre dal titolare (l'amministratore per i suoi condomini), ripartenza
   con metà dei giorni, solo per chi paga con ritardo entro il limite. */

const PrevListini = {
  scheda:'preventivi', d:null, bozza:null, timer:null,

  async render(){
    try { this.d = await API.get('/preventivi'); } catch(e){ return '<h1>Preventivi e listini</h1><div class="vuoto-msg">Server non raggiungibile.</div>'; }
    if(this.d.errore) return '<h1>Preventivi e listini</h1><div class="vuoto-msg">' + U.esc(this.d.errore) + '</div>';
    const L = this.d.listino;
    if(this.scheda === 'offerta' || this.scheda === 'modelli') await Offerte.carica();
    this.htmlLav = this.scheda === 'listino' && this.listinoVista !== 'scontistica' ? await ListinoLav.render() : '';
    return `<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap"><h1>Preventivi e listini <span class="tag pl-beta">beta</span></h1>
      ${this.scheda === 'offerta' ? '<div id="pl-modello" class="campo" style="min-width:220px;margin-top:6px"></div>' : ''}</div>
      <p class="occhiello">Lavori a corpo · scontistica a giorni di lavoro · listino v${U.esc(L.versione)} del ${U.esc(L.aggiornata)}</p>
      ${L.avvisi.length ? '<div class="box giallo"><div class="tit">Da sistemare nel listino</div><ul>' + L.avvisi.map(a => '<li>' + U.esc(a) + '</li>').join('') + '</ul></div>' : ''}
      <div class="sf-tab">${[['offerta', 'Compila offerta'], ['preventivi', 'Preventivi'], ['affiliazione', 'Affiliazione trimestrale'], ['listino', 'Listino e regole'], ['modelli', 'Condizioni e privacy']].map(([k, t]) =>
        `<button class="${this.scheda === k ? 'attivo' : ''}" onclick="PrevListini.scheda='${k}';vaiA('preventivi')">${t}</button>`).join('')}</div>
      ${this['s_' + this.scheda]()}`;
  },

  s_offerta(){ setTimeout(() => Offerte.sceltaModello(), 80); return Offerte.pagina(); },
  s_modelli(){ return Offerte.paginaModelli(); },

  nome(id){ const c = STATO.clienti.find(x => x.id === id); return c ? c.nome : '—'; },
  perc(n){ return (Math.round(Number(n || 0) * 10) / 10).toString().replace('.', ',') + '%'; },

  s_preventivi(){
    const p = this.d.preventivi.slice().sort((a, b) => (b.data || '').localeCompare(a.data || ''));
    return `<p><button class="b primario" onclick="PrevListini.apri()">+ Nuovo preventivo</button></p>
      ${p.length ? `<table class="tabdati"><thead><tr><th>Data</th><th>Cliente</th><th>Lavoro</th><th class="num">Giorni</th><th class="num">Sconto</th><th class="num">Totale</th><th>Stato</th><th></th></tr></thead>
      <tbody>${p.map(x => `<tr><td><small>${U.data(x.data)}</small></td>
        <td>${U.esc(this.nome(x.clienteId))}${x.titolareId && x.titolareId !== x.clienteId ? '<br><small class="cl-origine">titolare ' + U.esc(this.nome(x.titolareId)) + '</small>' : ''}</td>
        <td>${U.esc(x.titolo || '')}</td><td class="num">${x.giorni}</td>
        <td class="num">${this.perc((x.sconto || {}).percentuale)}<br><small class="cl-origine">listino v${U.esc(((x.sconto || {}).listino || {}).versione || '?')}</small></td>
        <td class="num">${U.euro((x.sconto || {}).totale)}</td>
        <td><span class="tag pl-${x.stato}">${x.stato}</span>${x.stato === 'eseguito' && x.dataEsecuzione ? '<br><small>' + U.data(x.dataEsecuzione) + '</small>' : ''}</td>
        <td><button class="b piccolo" onclick="PrevListini.apri('${x.id}')">Apri</button></td></tr>`).join('')}</tbody></table>`
        : '<div class="vuoto-msg">Nessun preventivo ancora. I giorni dei preventivi <b>eseguiti</b> fanno salire lo sconto del titolare nel trimestre.</div>'}`;
  },

  s_affiliazione(){
    const righe = Object.entries(this.d.affiliazione).filter(([, a]) => a.maturati > 0 || a.giorniPrecedente > 0 || this.d.preventivi.some(p => p.titolareId))
      .sort((a, b) => b[1].maturati - a[1].maturati);
    const tutti = Object.entries(this.d.affiliazione);
    const lista = righe.length ? righe : tutti;
    const t = (tutti[0] || [, {}])[1];
    return `<p class="cl-origine">Trimestre ${U.esc(t.trimestre || '')}, fino al ${t.fino ? U.data(t.fino) : '—'}. I giorni contano quando il lavoro è eseguito; a inizio trimestre si riparte con metà dei giorni fatti nel precedente (massimo ${this.d.listino.parametri.ripartenza_massimo}).</p>
      <table class="tabdati"><thead><tr><th>Titolare</th><th class="num">Ripartenza</th><th class="num">Giorni fatti</th><th class="num">Maturati</th><th class="num">Sconto oggi</th><th>Prossimo gradino</th><th class="num">Riparte con</th><th>Pagamenti</th></tr></thead>
      <tbody>${lista.map(([id, a]) => `<tr><td>${U.esc(this.nome(id))}</td><td class="num">${a.bonus}</td><td class="num">${a.fatti}</td><td class="num"><b>${a.maturati}</b></td>
        <td class="num"><b>${this.perc(a.sconto)}</b></td>
        <td>${a.tettoRaggiunto ? '<span class="sf-chip verde">sconto massimo</span>' : a.prossimo ? 'giorno ' + a.prossimo.giorno + ' → ' + this.perc(a.prossimo.sconto) : '—'}</td>
        <td class="num">${a.ripartenzaProssima} gg</td>
        <td>${a.regolarita.ok ? '<span class="sf-chip verde">regolare</span>' : '<span class="sf-chip rosso">escluso</span>'}<br><small class="cl-origine">${U.esc(a.regolarita.nota)}</small></td></tr>`).join('')}</tbody></table>`;
  },

  /* Listino e regole: lavorazioni (prezzi, costi, rese: CATALOGO-LAVORAZIONI.md) o scontistica a giorni */
  s_listino(){
    const scelta = `<div class="ll-scelta">${[['lavorazioni', 'Listino lavorazioni'], ['scontistica', 'Scontistica a giorni']].map(([k, t]) =>
      `<button class="b ${(this.listinoVista || 'lavorazioni') === k ? 'primario' : 'fantasma'}" onclick="PrevListini.listinoVista='${k}';vaiA('preventivi')">${t}</button>`).join('')}</div>`;
    return scelta + (this.listinoVista === 'scontistica' ? this.s_scontistica() : this.htmlLav);
  },

  s_scontistica(){
    const L = this.d.listino, P = L.parametri, max = P.sconto_massimo || 1;
    return `<div class="rc-sez"><h2>${U.esc(L.titolo)}</h2>
        <p class="cl-origine">v${U.esc(L.versione)} ${L.stato ? '(' + U.esc(L.stato) + ')' : ''} · creato ${U.esc(L.creata)} · aggiornato ${U.esc(L.aggiornata)} · file <code>listini/scontistica-giorni.md</code></p>
        <p>${U.esc(L.descrizione)}</p></div>
      <div class="rc-sez"><h2>Scala</h2>
        <div class="pl-scala">${Object.entries(L.scala).map(([g, s]) => `<div class="pl-gr"><span>${g}°</span><i style="width:${Math.max(2, 100 * s / max)}%"></i><b>${this.perc(s)}</b></div>`).join('')}</div>
        <p class="pl-sim">Simulatore: <input type="range" min="0" max="${P.giorno_tetto + 3}" step="1" value="7" oninput="PrevListini.simula(this.value)">
          <span id="pl-sim">7 giorni → ${this.perc(L.scala[7])}</span></p></div>
      <div class="rc-sez"><h2>Categorie</h2><table class="tabdati"><tbody>${Object.entries(L.categorie).map(([k, c]) => `<tr><td><b>${U.esc(k)}</b></td>
        <td>${c.scontabile ? '<span class="sf-chip verde">scontabile</span>' : '<span class="sf-chip">sempre prezzo pieno</span>'}</td><td>${U.esc(c.descrizione)}</td></tr>`).join('')}</tbody></table></div>
      <div class="rc-sez"><h2>Regole</h2><ul>${L.regole.map(r => '<li>' + U.esc(r).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>') + '</li>').join('')}</ul></div>
      <div class="rc-sez"><h2>Parametri</h2><ul>${Object.entries(P).map(([k, v]) => `<li><code>${U.esc(k)}</code>: ${U.esc(String(v))}</li>`).join('')}</ul></div>
      <div class="rc-sez"><h2>Registro versioni</h2><table class="tabdati"><tbody>${L.registro.slice().reverse().map(x =>
        `<tr><td>${U.esc(x.versione)}</td><td>${U.esc(x.data)}</td><td>${U.esc(x.tipo)}</td><td>${U.esc(x.modifica)}</td></tr>`).join('')}</tbody></table></div>`;
  },

  simula(g){
    const L = this.d.listino, n = Math.min(Number(g), L.parametri.giorno_tetto);
    document.getElementById('pl-sim').textContent = g + ' giorni → ' + this.perc(L.scala[n] || 0);
  },

  /* ---------------- editor del preventivo, con il calcolo mentre scrivi ---------------- */
  apri(id){
    const x = id ? this.d.preventivi.find(p => p.id === id) : null;
    this.bozza = x ? JSON.parse(JSON.stringify(x)) : {clienteId:'', titolo:'', data:U.oggi(), giorni:'', stato:'bozza', voci:[
      {descrizione:'', categoria:'lavoro', importo:''}, {descrizione:'Allestimento e smontaggio cantiere', categoria:'allestimento', importo:''},
      {descrizione:'Oneri della sicurezza', categoria:'sicurezza', importo:''}]};
    this.disegna();
  },

  disegna(){
    const b = this.bozza, cat = Object.keys(this.d.listino.categorie);
    const clienti = STATO.clienti.filter(c => c.ruolo !== 'tecnico').sort((a, c) => (a.nome || '').localeCompare(c.nome || ''));
    modale(`<h3>${b.id ? 'Preventivo' : 'Nuovo preventivo'} <span class="tag pl-beta">beta</span></h3>
      <div class="griglia g2">
        <div class="campo"><label>Cliente *</label><select onchange="PrevListini.set('clienteId', this.value)"><option value="">—</option>
          ${clienti.map(c => `<option value="${c.id}" ${b.clienteId === c.id ? 'selected' : ''}>${U.esc(c.nome)} (${U.esc(c.ruolo || '')})</option>`).join('')}</select></div>
        <div class="campo"><label>Lavoro</label><input type="text" value="${U.esc(b.titolo || '')}" oninput="PrevListini.set('titolo', this.value, true)" placeholder="Ripristino frontalini, Via Toledo 3"></div>
        <div class="campo"><label>Data</label><input type="date" value="${U.esc(b.data || '')}" onchange="PrevListini.set('data', this.value)"></div>
        <div class="campo"><label>Giorni di lavorazione *</label><input type="number" min="0" step="0.5" value="${U.esc(String(b.giorni ?? ''))}" oninput="PrevListini.set('giorni', this.value, true)"></div>
        <div class="campo"><label>Stato</label><select onchange="PrevListini.set('stato', this.value);PrevListini.disegna()">${this.d.stati.map(s => `<option ${b.stato === s ? 'selected' : ''}>${s}</option>`).join('')}</select></div>
        ${b.stato === 'eseguito' ? `<div class="campo"><label>Data di esecuzione</label><input type="date" value="${U.esc(b.dataEsecuzione || U.oggi())}" onchange="PrevListini.set('dataEsecuzione', this.value)"></div>` : ''}
      </div>
      <h4>Voci del preventivo</h4>
      ${b.voci.map((v, i) => `<div class="sf-riga pl-voce">
        <input type="text" placeholder="Descrizione" value="${U.esc(v.descrizione)}" oninput="PrevListini.voce(${i}, 'descrizione', this.value)">
        <select onchange="PrevListini.voce(${i}, 'categoria', this.value)">${cat.map(c => `<option ${v.categoria === c ? 'selected' : ''}>${c}</option>`).join('')}</select>
        <input type="number" min="0" step="0.01" placeholder="€" value="${U.esc(String(v.importo ?? ''))}" oninput="PrevListini.voce(${i}, 'importo', this.value)">
        <button class="b piccolo fantasma" onclick="PrevListini.bozza.voci.splice(${i},1);PrevListini.disegna()">✕</button></div>`).join('')}
      <p><button class="b piccolo" onclick="PrevListini.bozza.voci.push({descrizione:'', categoria:'lavoro', importo:''});PrevListini.disegna()">+ Voce</button></p>
      <div id="pl-calcolo" class="pl-calcolo"><small class="cl-origine">Scegli il cliente e i giorni per vedere lo sconto.</small></div>
      <div class="azioni">
        <button class="b primario" onclick="PrevListini.salva()">Salva</button>
        ${b.id && b.stato !== 'bozza' ? '<button class="b" onclick="PrevListini.salva(true)" title="Ricalcola con il listino e i giorni di oggi">Ricalcola lo sconto</button>' : ''}
        ${b.id ? '<button class="b pericolo" onclick="PrevListini.elimina()">Elimina</button>' : ''}
        <button class="b fantasma" onclick="chiudiModale()">Chiudi</button></div>`);
    this.calcola();
  },

  set(k, v, dopo){ this.bozza[k] = v; dopo ? this.pianifica() : this.calcola(); },
  voce(i, k, v){ this.bozza.voci[i][k] = v; this.pianifica(); },
  pianifica(){ clearTimeout(this.timer); this.timer = setTimeout(() => this.calcola(), 400); },

  async calcola(){
    const el = document.getElementById('pl-calcolo');
    if(!el || !this.bozza.clienteId) return;
    let r;
    try { r = await API.post('/preventivi/calcola', {preventivo:this.bozza}); } catch(e){ return; }
    if(r.errore){ el.innerHTML = '<p class="vuoto-msg">' + U.esc(r.errore) + '</p>'; return; }
    const a = r.affiliazione;
    el.innerHTML = `<div class="pl-griglia">
        <div><small>Titolare</small><b>${U.esc(this.nome(this.bozza.titolareId || this.titolareDi(this.bozza.clienteId)))}</b></div>
        <div><small>Trimestre ${U.esc(a.trimestre)}</small><b>${a.bonus} + ${a.fatti} = ${a.maturati} gg</b><small>ripartenza + eseguiti</small></div>
        <div><small>Con questo lavoro</small><b>${r.giorniRiferimento} gg</b><small>${r.giorniLavoro} gg del preventivo</small></div>
        <div class="pl-grande"><small>Sconto</small><b>${this.perc(r.percentuale)}</b>${r.bloccato ? '<small>bloccato: listino v' + U.esc(r.listino.versione) + '</small>' : '<small>listino v' + U.esc(r.listino.versione) + '</small>'}</div>
      </div>
      ${r.motivo ? '<div class="box rosso"><p>' + U.esc(r.motivo) + '</p></div>' : '<p class="cl-origine">' + U.esc(r.regolarita.nota) + '</p>'}
      <table class="tabdati"><tbody>
        <tr><td>Opere di lavoro (scontabili)</td><td class="num">${U.euro(r.scontabile)}</td></tr>
        <tr><td>Sconto ${this.perc(r.percentuale)}</td><td class="num">− ${U.euro(r.sconto)}</td></tr>
        <tr><td>Allestimento e sicurezza (prezzo pieno)</td><td class="num">${U.euro(r.escluso)}</td></tr>
        <tr><td><b>Totale</b></td><td class="num"><b>${U.euro(r.totale)}</b></td></tr></tbody></table>`;
  },

  titolareDi(cid){ const c = STATO.clienti.find(x => x.id === cid) || {}; return c.ruolo === 'condominio' ? (c.amministratoreId || c.id) : c.id; },

  async salva(ricalcola){
    const r = await API.post('/preventivi/salva', {preventivo:Object.assign({}, this.bozza, {ricalcola:!!ricalcola})});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Preventivo salvato · sconto ' + this.perc(r.preventivo.sconto.percentuale), 'ok');
    chiudiModale(); vaiA('preventivi');
  },

  async elimina(){
    if(!confirm('Eliminare questo preventivo?')) return;
    const r = await API.post('/preventivi/elimina', {id:this.bozza.id});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); vaiA('preventivi');
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .tag.pl-beta{background:#fde68a;color:#92400e;vertical-align:middle}
  .tag.pl-bozza{background:#eceff5;color:#5b6880}.tag.pl-inviato{background:#e8f0fd;color:#1d4ed8}
  .tag.pl-accettato{background:#ede9fe;color:#6d28d9}.tag.pl-eseguito{background:#dcfce7;color:#166534}.tag.pl-rifiutato{background:#f1f1f1;color:#777}
  .pl-scala{display:flex;flex-direction:column;gap:3px;margin-top:6px}
  .pl-gr{display:grid;grid-template-columns:34px 1fr 52px;gap:8px;align-items:center;font-size:13px}
  .pl-gr i{display:block;height:12px;border-radius:6px;background:var(--giallo)}.pl-gr b{text-align:right}
  .pl-sim{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:10px}
  .pl-voce input[type=number]{max-width:130px}
  .pl-calcolo{background:#fff;border:1px solid var(--bordo);border-radius:12px;padding:12px;margin:10px 0}
  .pl-griglia{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin-bottom:8px}
  .pl-griglia div{display:flex;flex-direction:column}.pl-griglia small{color:var(--tenue);font-size:11.5px}.pl-griglia b{font-size:16px}
  .pl-grande b{font-size:24px;color:var(--blu)}`;
  document.head.appendChild(st);
})();
