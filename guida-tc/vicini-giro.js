/* VinS Realized · Vicini e Giro giornaliero (22/11/2026)
   Clic sul Comune → «prescelto» (punto di partenza). Pannello con 2 schede:
   1) Vicini: tabella ordinabile per ogni colonna (km di strada, minuti, punteggio, spesa…), numero a scelta (da 10), filtri = LEGENDA della mappa (stato unico), «Estendi da qui».
   2) Giro: da 1–4 Comuni «ancora» propone gli altri (max 6 in tutto) spiegando il perché, con escludi / altri vicini / alternative; invio WhatsApp, Telegram, calendario. */
const ViciniGiro = {
  prescelto: null, pila: [], n: 10, sort: {k:'km', dir:1}, dati: null, scheda: 'vicini', ancore: [], esclusi: [], extra: 3, peso: 0.5, ritorno: true, giro: null, vicinoA: null,
  esc(t){ return String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;'}[c])); },
  C(ipa){ return (MappaComuni.D ? MappaComuni.D.comuni : []).find(c => c.ipa === ipa); },
  filtri(){ return [...MappaComuni.off]; },
  /* ---------- Comune prescelto: anello sulla mappa + etichetta ---------- */
  scegli(c){
    this.prescelto = c.ipa; this.pila = [];
    this.disegnaPre(); let b = document.getElementById('vg-chip');
    if(!b){ b = document.createElement('div'); b.id = 'vg-chip'; b.style.cssText = 'position:fixed;bottom:24px;right:110px;z-index:2400;background:#0b1fd6;color:#fff;padding:9px 14px;border-radius:24px;box-shadow:0 4px 16px rgba(0,0,0,.35);font:600 13px system-ui;cursor:pointer'; document.body.appendChild(b); }
    b.innerHTML = `📍 Partenza: <b>${this.esc(c.nome)}</b> · Vicini e giro ›`; b.onclick = () => this.apri(c.ipa);
  },
  disegnaPre(){
    const m = MappaComuni.mappa; if(!m) return; if(!this.livPre) this.livPre = L.layerGroup().addTo(m); this.livPre.clearLayers();
    const c = this.C(this.prescelto); if(!c) return;
    L.circleMarker([c.lat, c.lng], {radius:26, color:'#0b1fd6', weight:4, fillColor:'#0b1fd6', fillOpacity:.12, dashArray:'6 4'}).addTo(this.livPre).bindTooltip('📍 Partenza: ' + c.nome, {permanent:true, direction:'bottom', offset:[0, 22]});
  },
  /* ---------- pannello ---------- */
  apri(ipa){
    if(ipa) { this.prescelto = ipa; } this.chiudi(); const largo = window.innerWidth > 900;
    const v = document.createElement('div'); v.id = 'vg'; v.style.cssText = `position:fixed;top:0;right:0;bottom:0;width:${largo ? 'min(1240px,82vw)' : '100vw'};z-index:2600;background:#fff;box-shadow:-8px 0 30px rgba(0,0,0,.35);display:flex;flex-direction:column`;
    document.body.appendChild(v); this._k = ev => { if(ev.key === 'Escape') this.chiudi(); }; document.addEventListener('keydown', this._k); this.carica();
  },
  chiudi(){ const v = document.getElementById('vg'); if(v) v.remove(); if(this._k) document.removeEventListener('keydown', this._k); },
  async carica(){
    const v = document.getElementById('vg'); if(!v) return; v.innerHTML = '<div style="padding:30px">Calcolo le distanze di strada…</div>';
    const r = await API.post('/vg/tabella', {da:this.prescelto, n:this.n, filtri:this.filtri()}); this.dati = r; this.disegna();
  },
  /* ---------- filtri come la legenda ---------- */
  GRUPPI: [['Consip', [['k:si', 'In Consip'], ['k:no', 'Non Consip']]], ['Come compra', [['c:diretto', 'Diretto'], ['c:consip', 'Consip/conv.'], ['c:gara', 'Gare/CUC'], ['c:nessuno', 'Nessun CIG']]],
           ['ANAC', [['q:SF1', 'SF1'], ['q:SF2', 'SF2'], ['q:SF3', 'SF3'], ['q:L', 'Solo lavori'], ['q:no', 'Non qualificato']]], ['Trend spesa', [['t:su', '▲'], ['t:giu', '▼'], ['t:uguale', '＝'], ['t:nd', 'n.d.']]]],
  chip(k, t){ const spento = MappaComuni.off.has(k); return `<button class="b piccolo ${spento ? 'fantasma' : ''}" style="${spento ? 'text-decoration:line-through;opacity:.55' : 'background:#e0ecff;color:#0b1fd6;border:1px solid #93b4f5'}" onclick="ViciniGiro.tgl('${k}')">${t}</button>`; },
  tgl(k){ MappaComuni.tgl(k); this.disegnaPre(); if(this.scheda === 'vicini') this.carica(); else this.disegna(); },
  barraFiltri(){
    return `<div style="display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center;font-size:12px;margin:6px 0">${this.GRUPPI.map(([g, v]) => `<span><b style="color:#6b7280">${g}:</b> ${v.map(([k, t]) => this.chip(k, t)).join(' ')}</span>`).join('')}
      ${MappaComuni.off.size ? `<a href="#" onclick="MappaComuni.tuttoAcceso();ViciniGiro.disegnaPre();ViciniGiro.carica();return false">👁 mostra tutto (${MappaComuni.off.size} nascosti)</a>` : ''}
      <small style="color:#6b7280">· stessi filtri della legenda della mappa · i Comuni oltre il confine regionale sono sempre inclusi (↗)</small></div>`;
  },
  /* ---------- scheda 1: tabella dei vicini ---------- */
  VAL: {km: r => r.km, minuti: r => r.minuti, punteggio: r => -r.punteggio, spesa: r => -(r.spesa2025 || 0), valore: r => -(r.punteggio / Math.max(1, r.km)), nome: r => r.nome, prov: r => r.prov, regione: r => r.regione, canale: r => r.canaleNome || '', anac: r => r.anac, trend: r => r.trend},
  ordina(k){ this.sort = {k, dir: this.sort.k === k ? -this.sort.dir : 1}; this.disegna(); },
  setN(n){ this.n = Math.max(1, Math.min(60, +n || 10)); this.carica(); },
  estendi(ipa){ this.pila.push(this.prescelto); this.prescelto = ipa; this.disegnaPre(); this.carica(); },
  indietro(i){ this.prescelto = this.pila[i]; this.pila = this.pila.slice(0, i); this.disegnaPre(); this.carica(); },
  th(k, t, al){ const a = this.sort.k === k ? (this.sort.dir > 0 ? ' ▲' : ' ▼') : ''; return `<th style="cursor:pointer;text-align:${al || 'left'};white-space:nowrap" onclick="ViciniGiro.ordina('${k}')" data-aiuto="Clic per ordinare. Secondo clic: ordine inverso">${t}${a}</th>`; },
  tabella(){
    const d = this.dati, f = this.VAL[this.sort.k] || this.VAL.km; const R = [...d.comuni].sort((a, b) => { const x = f(a), y = f(b); return (x < y ? -1 : x > y ? 1 : 0) * this.sort.dir; });
    const it = x => String(x).replace('.', ','), canC = {diretto:'⚫', consip:'🔵', gara:'🟣', nessuno:'⚪'};
    return `<table style="width:100%;border-collapse:collapse;font-size:13px"><thead style="position:sticky;top:0;background:#f3f4f6"><tr><th>#</th>${this.th('nome', 'Comune')}${this.th('prov', 'Prov.')}${this.th('km', 'km strada', 'right')}${this.th('minuti', 'min', 'right')}${this.th('punteggio', 'Punteggio', 'right')}${this.th('valore', 'Valore ÷ km', 'right')}${this.th('spesa', 'Spesa 2025', 'right')}${this.th('canale', 'Come compra')}${this.th('anac', 'ANAC')}${this.th('trend', 'Trend')}<th>Note</th><th></th></tr></thead><tbody>
      ${R.map((r, i) => `<tr style="border-top:1px solid #e5e7eb"><td>${i + 1}</td><td><b>${this.esc(r.nome)}</b>${r.fuoriRegione ? ` <span title="Oltre il confine regionale: ${this.esc(r.regione)}" style="color:#b45309">↗ ${this.esc(r.regione)}</span>` : ''}</td><td>${r.prov}</td>
        <td style="text-align:right"><b>${it(r.km)}</b>${r.stimato ? '<small title="Distanza stimata in linea d’aria ×1,3"> ≈</small>' : ''}</td><td style="text-align:right">${r.minuti}</td>
        <td style="text-align:right"><b>${Math.round(r.punteggio)}</b></td><td style="text-align:right">${it((r.punteggio / Math.max(1, r.km)).toFixed(1))}</td><td style="text-align:right">${MappaComuni.fmtKk(r.spesa2025)}</td>
        <td>${canC[r.canale] || ''} ${this.esc(r.canaleNome || '')}${r.consip ? ' <b style="background:#2563eb;color:#fff;border-radius:7px;padding:0 4px;font-size:10px">C</b>' : ''}</td><td>${r.anac}</td>
        <td>${r.trend === 'su' ? '<b style="color:#dc2626">▲</b>' : r.trend === 'giu' ? '<b style="color:#16a34a">▼</b>' : r.trend === 'uguale' ? '＝' : ''}</td><td style="font-size:11px">${r.commissariato ? 'commiss. ' : ''}${r.stabile ? '≈ stabile' : ''}</td>
        <td style="white-space:nowrap"><button class="b piccolo" onclick="ViciniGiro.aggiungiAncora('${r.ipa}')" data-aiuto="Aggiunge il Comune come tappa fissa del giro (max 4 ancore)">+ Giro</button>
          <button class="b piccolo fantasma" onclick="ViciniGiro.estendi('${r.ipa}')" data-aiuto="Ricalcola i vicini usando questo Comune come nuova partenza (vicino del vicino)">Estendi da qui</button>
          <a class="b piccolo fantasma" target="_blank" href="/scheda/${r.ipa}">Scheda</a></td></tr>`).join('')}</tbody></table>
      <p style="font-size:11px;color:#6b7280">${d.comuni.length} di ${d.disponibili} Comuni disponibili con i filtri · ${this.esc(d.fonte)} · calcolato ${d.calcolato}. «Valore ÷ km» = punteggio diviso km di strada (più alto = più conveniente).</p>`;
  },
  /* ---------- struttura del pannello ---------- */
  testata(){
    const d = this.dati, pila = this.pila.map((ipa, i) => `<a href="#" onclick="ViciniGiro.indietro(${i});return false">${this.esc((this.C(ipa) || {}).nome || ipa)}</a> › `).join('');
    return `<div style="display:flex;gap:8px;align-items:center;padding:8px 12px;background:#0b1fd6;color:#fff;flex-wrap:wrap"><b style="margin-right:auto">📍 ${pila ? `<span style="font-weight:400">${pila}</span>` : ''}${this.esc(d.da.nome)} (${d.da.prov}) · ${Math.round(d.da.punteggio)} pt${d.da.regione ? ' · ' + this.esc(d.da.regione) : ''}</b>
      <button class="b piccolo ${this.scheda === 'vicini' ? '' : 'fantasma'}" onclick="ViciniGiro.scheda='vicini';ViciniGiro.disegna()">Vicini</button>
      <button class="b piccolo ${this.scheda === 'giro' ? '' : 'fantasma'}" onclick="ViciniGiro.scheda='giro';ViciniGiro.disegna()">Giro (${this.ancore.length})</button>
      <button class="b piccolo" onclick="ViciniGiro.chiudi()">✕</button></div>`;
  },
  disegna(){
    const v = document.getElementById('vg'); if(!v || !this.dati) return; if(this.dati.errore){ v.innerHTML = `<div style="padding:20px">${this.esc(this.dati.errore)} <button class="b" onclick="ViciniGiro.chiudi()">Chiudi</button></div>`; return; }
    const corpo = this.scheda === 'vicini' ? `
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-size:13px"><b>Quanti Comuni:</b>
        <button class="b piccolo" onclick="ViciniGiro.setN(ViciniGiro.n-5)">−5</button><input type="number" min="1" max="60" value="${this.n}" style="width:60px" onchange="ViciniGiro.setN(this.value)"><button class="b piccolo" onclick="ViciniGiro.setN(ViciniGiro.n+5)">+5</button>
        ${[10, 15, 20, 30, 40].map(x => `<button class="b piccolo ${x === this.n ? '' : 'fantasma'}" onclick="ViciniGiro.setN(${x})">${x}</button>`).join('')}
        <span style="margin-left:auto"><b>Ordina per:</b> <select onchange="ViciniGiro.ordina(this.value);" style="font-size:13px">${[['km', 'km di strada'], ['minuti', 'minuti'], ['punteggio', 'punteggio'], ['valore', 'valore ÷ km'], ['spesa', 'spesa 2025'], ['nome', 'nome']].map(([k, t]) => `<option value="${k}" ${this.sort.k === k ? 'selected' : ''}>${t}</option>`).join('')}</select> (o clic sulle colonne)</span></div>
      ${this.barraFiltri()}<div style="overflow:auto">${this.tabella()}</div>` : this.giroHtml();
    v.innerHTML = this.testata() + `<div style="flex:1;overflow:auto;padding:10px 14px">${corpo}</div>`;
  },
  /* ---------- scheda 2: giro giornaliero ---------- */
  aggiungiAncora(ipa){
    if(this.ancore.includes(ipa)) return avviso('Già nel giro', 'err'); if(this.ancore.length >= 4) return avviso('Al massimo 4 Comuni fissi: gli altri li propone il giro', 'err');
    this.ancore.push(ipa); this.esclusi = this.esclusi.filter(x => x !== ipa); avviso((this.C(ipa) || {}).nome + ' aggiunto al giro', 'ok'); this.disegna();
  },
  togliAncora(ipa){ this.ancore = this.ancore.filter(x => x !== ipa); this.giro = null; this.disegna(); },
  escludi(ipa){ if(!this.esclusi.includes(ipa)) this.esclusi.push(ipa); this.ancore = this.ancore.filter(x => x !== ipa); this.proponi(); },
  riammetti(ipa){ this.esclusi = this.esclusi.filter(x => x !== ipa); this.proponi(); },
  async proponi(vicinoA){
    if(vicinoA !== undefined) this.vicinoA = vicinoA; if(!this.ancore.length){ this.giro = null; return this.disegna(); }
    const v = document.getElementById('vg'); v.querySelector('div[style*="overflow:auto"]').innerHTML = '<p>Calcolo il giro…</p>';
    const ex = Math.max(0, Math.min(6 - this.ancore.length, this.extra));
    const r = await API.post('/vg/giro', {ancore:this.ancore, extra:ex, peso:this.peso, ritorno:this.ritorno, filtri:this.filtri(), escludi:this.esclusi, vicino_a:this.vicinoA});
    this.giro = r; this.vicinoA = null; this.disegna(); this.disegnaGiroMappa();
  },
  disegnaGiroMappa(){
    const m = MappaComuni.mappa, r = this.giro; if(!m || !MappaComuni.livGiro || !r || !r.tappe) return; MappaComuni.livGiro.clearLayers();
    const p = r.partenza, pts = [[p.lat, p.lng], ...r.tappe.map(t => [t.lat, t.lng])]; if(r.ritorno) pts.push([p.lat, p.lng]);
    L.polyline(pts, {color:'#dc2626', weight:4, dashArray:'8 6'}).addTo(MappaComuni.livGiro);
    r.tappe.forEach((t, i) => L.marker([t.lat, t.lng], {icon:L.divIcon({className:'', html:`<div style="background:#dc2626;color:#fff;border:2px solid #fff;border-radius:50%;width:24px;height:24px;display:flex;align-items:center;justify-content:center;font:700 12px system-ui">${i + 1}</div>`})}).addTo(MappaComuni.livGiro));
  },
  giroHtml(){
    const nA = this.ancore.length, maxE = Math.max(0, 6 - nA), r = this.giro, it = x => String(x).replace('.', ',');
    const anc = this.ancore.map(ipa => `<span style="display:inline-block;background:#e0ecff;border:1px solid #93b4f5;border-radius:14px;padding:3px 10px;margin:2px">${this.esc((this.C(ipa) || {}).nome || ipa)} <a href="#" onclick="ViciniGiro.togliAncora('${ipa}');return false" title="Togli">✕</a></span>`).join('');
    const esc = this.esclusi.map(ipa => `<span style="display:inline-block;background:#fee2e2;border:1px solid #fca5a5;border-radius:14px;padding:3px 10px;margin:2px;text-decoration:line-through">${this.esc((this.C(ipa) || {}).nome || ipa)} <a href="#" onclick="ViciniGiro.riammetti('${ipa}');return false" title="Riammetti">↺</a></span>`).join('');
    let h = `<div class="box" style="margin:0 0 10px"><b>1. Comuni fissi del giro</b> (da 1 a 4, scegli «+ Giro» nella tabella dei vicini o dalla mappa)<div>${anc || '<i>Nessuno: apri «Vicini» e premi «+ Giro» su 2 Comuni.</i>'}</div>
      ${this.prescelto && !this.ancore.includes(this.prescelto) ? `<button class="b piccolo" onclick="ViciniGiro.aggiungiAncora('${this.prescelto}')">+ ${this.esc((this.C(this.prescelto) || {}).nome)} (partenza prescelta)</button>` : ''}
      <div style="display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin-top:8px;font-size:13px">
        <label><b>2. Quanti ne aggiungo:</b> <select onchange="ViciniGiro.extra=+this.value">${[1, 2, 3, 4, 5].filter(x => x <= Math.max(1, maxE)).map(x => `<option ${x === Math.min(this.extra, maxE) ? 'selected' : ''}>${x}</option>`).join('')}</select> <small>(massimo 6 Comuni in tutto)</small></label>
        <label><b>3. Più punteggio</b> <input type="range" min="0" max="100" value="${Math.round(this.peso * 100)}" style="vertical-align:middle" oninput="ViciniGiro.peso=this.value/100"> <b>meno km</b></label>
        <label><input type="checkbox" ${this.ritorno ? 'checked' : ''} onchange="ViciniGiro.ritorno=this.checked"> ritorno alla partenza (${this.esc(((MappaComuni.D || {}).partenza || {}).nome || 'sede')})</label>
        <button class="b primario" onclick="ViciniGiro.proponi()" ${nA ? '' : 'disabled'}>🧮 Proponi il giro</button></div>
      ${this.barraFiltri()}${this.esclusi.length ? `<div style="margin-top:4px"><b style="font-size:12px;color:#b91c1c">Esclusi dal giro:</b> ${esc}</div>` : ''}</div>`;
    if(!r) return h + '<p style="color:#6b7280">Scegli i Comuni fissi e premi «Proponi il giro»: ti dirò quali altri Comuni conviene aggiungere e perché.</p>';
    if(r.errore) return h + `<p style="color:#b91c1c">${this.esc(r.errore)}</p>`;
    h += `<div class="box" style="margin:0 0 10px;background:#f0fdf4"><b>🚗 Giro proposto</b> · partenza ${this.esc(r.partenza.nome)}${r.ritorno ? ' e ritorno' : ''} · <b>${it(r.km_totali)} km</b> · <b>${r.minuti_guida} min</b> di guida · ${this.esc(r.nota)}<br><small>${this.esc(r.fonte)}</small></div>`;
    h += r.tappe.map((t, i) => `<div class="box" style="margin:0 0 8px;border-left:4px solid ${t.ancora ? '#0b1fd6' : '#16a34a'}"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><b style="font-size:15px">${i + 1}. ${this.esc(t.nome)} (${t.prov})</b>
        <span class="chip">${it(t.tratta_km)} km · ${t.tratta_min} min dalla tappa prima</span><span class="chip">${Math.round(t.punteggio)} pt</span>${t.fuoriRegione ? '<span class="chip" style="color:#b45309">↗ oltre il confine regionale</span>' : ''}
        <span style="margin-left:auto">${t.ancora ? '<button class="b piccolo fantasma" onclick="ViciniGiro.togliAncora(\'' + t.ipa + '\')">Togli</button>' : ''}<button class="b piccolo fantasma" onclick="ViciniGiro.escludi('${t.ipa}')" data-aiuto="Esclude il Comune e ricalcola il giro">⛔ Escludi</button>
        <button class="b piccolo fantasma" onclick="ViciniGiro.proponi('${t.ipa}')" data-aiuto="Propone altri Comuni vicini a questa tappa">🔎 Altri vicini a questo</button></span></div>
        <div style="font-size:13px;margin-top:4px"><b>${t.ancora ? 'Scelto da te' : 'Perché è nel giro'}:</b> ${t.perche.map(x => this.esc(x)).join(' · ')}</div></div>`).join('');
    if(r.alternative && r.alternative.length) h += `<div class="box" style="margin:0 0 10px"><b>Alternative</b> (non scelte, con la deviazione che costerebbero) ${r.alternative.map(a => `<div style="margin:3px 0">${this.esc(a.nome)} (${a.prov}) · ${Math.round(a.punteggio)} pt · +${it(a.deviazione_km)} km${a.regione !== r.tappe[0].regione ? ' ↗ ' + this.esc(a.regione) : ''} <button class="b piccolo" onclick="ViciniGiro.aggiungiAncora('${a.ipa}');ViciniGiro.proponi()" data-aiuto="Lo rende un Comune fisso e ricalcola">+ Fisso</button> <button class="b piccolo fantasma" onclick="ViciniGiro.escludi('${a.ipa}')">⛔</button></div>`).join('')}</div>`;
    const oggi = new Date().toISOString().slice(0, 10);
    h += `<div class="box" style="margin:0 0 10px"><b>Invia o salva il giro</b> (ogni invio parte solo dal tuo clic)<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:6px">
      <a class="b piccolo" target="_blank" href="${this.esc(r.link)}">🧭 Apri in Google Maps</a>
      <button class="b piccolo" onclick="ViciniGiro.invia('wa')">📲 WhatsApp</button><button class="b piccolo" onclick="ViciniGiro.invia('tg')">✈️ Telegram</button>
      <input type="date" id="vg-data" value="${oggi}"><input type="time" id="vg-ora" value="09:00"><button class="b piccolo" onclick="ViciniGiro.invia('cal')">📅 Salva nel calendario «Realized»</button></div><div id="vg-esito" style="font-size:12px;margin-top:4px"></div></div>`;
    return h;
  },
  async invia(come){
    const r = this.giro, e = document.getElementById('vg-esito'); if(!r || !r.tappe) return; e.textContent = 'Invio…';
    if(come === 'wa'){ const n = (prompt('Numero WhatsApp a cui inviare il giro (es. 3771234567)', localStorage.getItem('vz-wa') || '') || '').replace(/\D/g, ''); if(!n){ e.textContent = ''; return; } localStorage.setItem('vz-wa', n);
      const x = await API.post('/realized/wa/invia', {numero:n, testo:r.testo}); e.textContent = x.errore ? '✗ ' + x.errore : '✓ Inviato su WhatsApp'; }
    else if(come === 'tg'){ const x = await API.post('/vg/telegram', {testo:r.testo}); e.textContent = x.errore ? '✗ ' + x.errore : '✓ Inviato su Telegram'; }
    else { const x = await API.post('/vg/salva', {giro:r, data:document.getElementById('vg-data').value, ora:document.getElementById('vg-ora').value});
      e.textContent = x.errore ? '✗ ' + x.errore + (/401|Unauthorized/i.test(x.errore) ? ' · esegui «composio login»' : '') : '✓ Giro salvato nel calendario «Realized»'; }
  }
};
