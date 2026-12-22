/* VinS Realized v1.4.0 — MAPPA DEI COMUNI per l'esterna: caratteristiche, punteggi e dati sulla mappa, assegnazione ai colleghi,
   ultima azione e ultime note, «vicini», giro del giorno ottimizzato (fino a 9 tappe) e GIRI SETTIMANALI per mezze giornate.
   Dati: /api/realized/mappa · giro: /api/itinerario · salvataggi: realized-pipeline (assegnato), realized-colleghi, realized-giri. */
const MappaComuni = {
  D: null, mappa: null, livello: null, livUff: null, livGiro: null, pos: null, giro: [],
  // categorie spente dalla legenda (si salvano sul dispositivo): c:<canale> · q:<SF1|SF2|SF3|L|no> · d:<decina 0-9>
  off: new Set((() => { try { return JSON.parse(localStorage.getItem('realized-mappa-off') || '[]'); } catch(e){ return []; } })()),
  chiaveQ(c){ const q = c.qualif || {}; return q.livelloSF || (q.qualificato ? 'L' : 'no'); },
  decinaDi(c){ return Math.min(9, Math.max(0, Math.floor((+c.punteggio || 0) / 10))); },
  tgl(k){ this.off.has(k) ? this.off.delete(k) : this.off.add(k); localStorage.setItem('realized-mappa-off', JSON.stringify([...this.off])); this.disegna(); },
  tuttoAcceso(){ this.off.clear(); localStorage.setItem('realized-mappa-off', '[]'); this.disegna(); },
  dim: 'punteggio', col: 'decina', f: {prov:'', ass:'', fase:'', min:0, extra:''}, uffici: false,
  // ricerca per nome Comune: più nomi separati da virgola, evidenziati sulla mappa con un anello giallo pulsante
  cerca: '',
  normalizza(s){ return (s || '').toString().normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim(); },
  cercaTermini(){ return (this.cerca || '').split(',').map(t => this.normalizza(t)).filter(Boolean); },
  // confine di parola: «controne» deve matchare «Controne» (inizio nome) ma NON la parte interna di «Scontrone»
  matchaComune(c){ const t = this.cercaTermini(); if(!t.length) return false; const n = this.normalizza(c.nome);
    return t.some(x => new RegExp('(^|[^a-z0-9])' + x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).test(n)); },
  cercaInput(v){
    this.cerca = v; clearTimeout(this._ctimer);
    this._ctimer = setTimeout(() => {
      this.disegna();
      if(this.cerca.trim()){
        // la prima volta che la ricerca dà risultati, chiude la legenda: da aperta copre i pallini dove la mappa si sposta con lo zoom
        if(!this._legendaChiusaPerRicerca && this.legApri){ this.legApri = false; this.legenda(); this._legendaChiusaPerRicerca = true; }
        this.zoomRisultati();
      } else this._legendaChiusaPerRicerca = false;
    }, 220);
  },
  pulisciCerca(){ this.cerca = ''; this._legendaChiusaPerRicerca = false; const el = document.getElementById('mc-cerca'); if(el) el.value = ''; this.disegna(); },
  zoomRisultati(){ if(!this.mappa) return; this.mappa.invalidateSize(); const pts = this.D.comuni.filter(c => c.lat && this.matchaComune(c)).map(c => [c.lat, c.lng]); if(pts.length) this.mappa.fitBounds(pts, {maxZoom:13, padding:[40, 40]}); },
  vaiAComune(ipa){ const c = this.D.comuni.find(x => x.ipa === ipa); if(!c) return; if(c.lat && this.mappa) this.mappa.setView([c.lat, c.lng], Math.max(this.mappa.getZoom(), 12)); this.apriScheda(c); },
  COL_FASE: {da_contattare:'#0b1fd6', contattato:'#2563eb', incontro:'#f59e0b', documenti:'#a855f7', analisi:'#ec4899', atto:'#ea580c', attivo:'#16a34a', scartato:'#9ca3af'},
  // gradiente per decina di punteggio: 0–9 freddo (grigio-azzurro) → 90+ caldo (rosso scuro)
  COL_DEC: ['#cbd5e1', '#93c5fd', '#38bdf8', '#2dd4bf', '#4ade80', '#a3e635', '#facc15', '#fb923c', '#ef4444', '#b91c1c'],
  // bordo = come compra (ANAC 2023–25): diretto continuo nero, Consip doppio blu, gare/CUC tratteggiato viola, nessun CIG puntinato grigio
  BORDO: {diretto:'3px solid #111827', consip:'4px double #1d4ed8', gara:'3px dashed #7c3aed', nessuno:'2px dotted #6b7280'},
  NOME_CANALE: {diretto:'Affidamento diretto', consip:'Consip / convenzione', gara:'Gare / CUC', nessuno:'Nessun CIG energia'},
  /* spesa energia 2023-25 con variazioni % e segno «stabile» (≤10% tra minimo e massimo nei 3 anni) */
  fmtK(v){ return !v ? '—' : v >= 1e6 ? (v / 1e6).toFixed(2).replace('.', ',') + ' M€' : Math.round(v / 1000).toLocaleString('it-IT') + ' k€'; },
  fmtVar(x){ return x == null ? '' : `<b style="color:${x > 10 ? '#dc2626' : x < -10 ? '#16a34a' : '#6b7280'}">${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(x).toFixed(1).replace('.', ',')}%</b>`; },
  fmtKk(v){ return v ? Math.round(v / 1000).toLocaleString('it-IT') + ' k€' : '—'; },
  /* tabella allineata: anno · spesa · variazione; il 2026 è parziale (mesi disponibili) e confrontato con gli stessi mesi del 2025 */
  tabellaSpesa(c, compatta){
    const s = c.spese || {}, v = c.var || [], p = c.sp26 || {}, MESI = ['', 'gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic'];
    const td = (x, al) => `<td style="padding:0 6px;text-align:${al || 'right'};white-space:nowrap">${x}</td>`;
    const riga = (an, val, va, nota) => `<tr>${td(an, 'left')}${td('<b>' + this.fmtKk(val) + '</b>')}${td(this.fmtVar(va))}${td(nota || '', 'left')}</tr>`;
    const fino = p.fino ? MESI[+p.fino] : '';
    return `<table style="border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:${compatta ? 12 : 12.5}px;margin:2px 0">
      <tr style="color:#6b7280;font-size:10.5px"><td></td>${td('spesa')}${td('vs anno prima')}<td></td></tr>
      ${riga('2023', s['2023'], null)}${riga('2024', s['2024'], v[0])}${riga('2025', s['2025'], v[1])}
      ${p.tot ? riga('2026 <small>parz.</small>', p.tot, p.var, `<small style="color:#6b7280">gen–${fino} (${p.mesi} mesi)${p.var != null ? ' · vs stessi mesi 2025' : ''}</small>`) : ''}</table>`; },
  bloccoSpesa(c){
    return `<div style="margin:3px 0;padding:3px 6px;background:#eef6ff;border-radius:5px" data-aiuto="Spesa per energia elettrica (SIOPE, IVA compresa) per anno, con la variazione rispetto all’anno prima. Il 2026 è parziale.">
      ⚡ <b>Energia elettrica</b> (SIOPE)${this.tabellaSpesa(c, false)}
      ${c.stabile ? '<span style="color:#0f766e;font-weight:700">≈ spesa stabile: 2023-25 varia al massimo del 10%</span>' : ''}</div>`; },
  /* trend della spesa energia: ultimo anno intero (2025 sul 2024). Soglia «uguale»: variazione entro ±5% */
  TREND_SOGLIA: 5,
  trendDi(c){ const x = (c.var || [])[1]; if(x == null) return ''; return x > this.TREND_SOGLIA ? 'su' : x < -this.TREND_SOGLIA ? 'giu' : 'uguale'; },
  TREND_INFO: {su:['▲', '#dc2626', 'spesa in salita'], giu:['▼', '#16a34a', 'spesa in discesa'], uguale:['＝', '#6b7280', 'spesa invariata (±5%)']},
  badgeTrend(c){ const t = this.trendDi(c); if(!t) return ''; const [sg, col] = this.TREND_INFO[t];
    return `<span title="Spesa energia 2025 su 2024: ${this.fmtVar((c.var || [])[1]).replace(/<[^>]+>/g, '')}" style="position:absolute;top:-6px;left:-8px;background:${col};color:#fff;border:1px solid #fff;border-radius:7px;font:700 8px system-ui;padding:1px 3px;line-height:1">${sg}</span>`; },
  // stato di acquisto: Consip (attuale/passato) · salvaguardia (confermata/probabile) · libero mercato; * = dati parziali
  // v1.93.0: salvaguardia per gruppi (A scritta negli atti · B paga l'esercente della regione · C CIG con «salvaguardia»)
  CMP: {completo:['#15803d','completo (85-100)'], buono:['#84cc16','buono (65-84)'], parziale:['#f59e0b','parziale (40-64)'], scarso:['#dc2626','scarso (sotto 40)'], no:['#e5e7eb','non calcolato']},
  SGV: {A:['#b91c1c','A · salvaguardia scritta negli atti'], B:['#f59e0b','B · paga l’esercente della salvaguardia (senza CIG dal 2023)'], C:['#2563eb','C · CIG ANAC con «salvaguardia»'], no:['#e5e7eb','nessun segnale di salvaguardia']},
  CAT_ACQ: [['cattuale', '#2563eb', 'C', 'Consip / convenzione regionale attuale'], ['cpassato', '#93c5fd', 'C', 'Consip / convenzione regionale passata'], ['salvc', '#ea580c', 'S', 'In salvaguardia — confermata'], ['salvp', '#fdba74', 'S?', 'In salvaguardia — probabile (da verificare)'], ['libero', '#e5e7eb', '–', 'Né Consip né salvaguardia']],
  catAcq(c){ const a = c.stAcq || {}, r = []; if(a.consip === 'attuale') r.push('cattuale'); else if(a.consip === 'passato') r.push('cpassato'); if(a.salv === 'confermata') r.push('salvc'); else if(a.salv === 'probabile') r.push('salvp'); if(!r.length) r.push('libero'); return r; },
  badgeAcq(c){
    const a = c.stAcq || {}, b = (bg, col, t, tip, pos, bd) => `<span title="${tip}" style="position:absolute;${pos};background:${bg};color:${col};border-radius:7px;font:700 9px system-ui;padding:0 4px;border:${bd || '1px solid #fff'}">${t}</span>`;
    let h = '';
    if(a.consip === 'attuale') h += b('#2563eb', '#fff', 'C', 'Convenzione attuale: ' + (a.centrale || 'Consip o centrale regionale'), 'left:-5px;bottom:-4px');
    else if(a.consip === 'passato') h += b('#fff', '#2563eb', 'C', 'Consip passato', 'left:-5px;bottom:-4px', '1.5px solid #2563eb');
    if(a.salv === 'confermata') h += b('#ea580c', '#fff', 'S', 'In salvaguardia (confermata)', 'left:-5px;top:-4px');
    else if(a.salv === 'probabile') h += b('#fff', '#ea580c', 'S?', 'In salvaguardia probabile: da verificare', 'left:-5px;top:-4px', '1.5px dashed #ea580c');
    if(a.parziale) h += b('#fde047', '#111', '*', 'Dati parziali: albo pretorio/archivio non letti a sufficienza', 'right:-5px;top:-6px', '1px solid #854d0e');
    return h;
  },
  badgeStabile(c){ return c.stabile ? `<span title="Spesa energia stabile 2023-25 (≤10%)" style="position:absolute;bottom:-6px;right:-8px;background:#0f766e;color:#fff;border:1px solid #fff;border-radius:7px;font:700 9px system-ui;padding:0 3px;line-height:1.2">≈</span>` : ''; },
  badgeAnac(c, r){ const q = c.qualif || {}, t = q.livelloSF || (q.qualificato ? 'L' : '✕'), bg = q.livelloSF ? '#16a34a' : (q.qualificato ? '#f59e0b' : '#dc2626');
    return `<span style="position:absolute;top:-6px;right:-8px;background:${bg};color:#fff;border:1px solid #fff;border-radius:7px;font:700 8px system-ui;padding:1px 3px;line-height:1">${t}</span>`; },
  legendaHtml(){
    const ag = (this.D.aggiornamenti || []).map(a => `<div style="display:flex;justify-content:space-between;gap:8px;border-bottom:1px solid #eee"><span>${this.esc(a.dato)}</span><b style="white-space:nowrap">${this.esc(a.mese)}</b></div>`).join('');
    const tq = (k, bg, t, desc) => `<a href="#" data-aiuto="Clic: mostra o nascondi i Comuni con questa qualificazione ANAC" onclick="MappaComuni.tgl('q:${k}');return false" style="color:inherit;text-decoration:none;white-space:nowrap;${this.off.has('q:' + k) ? 'opacity:.35;text-decoration:line-through' : ''}">${pill(bg, t)} ${desc}</a>`;
    const pill = (bg, t) => `<span style="background:${bg};color:#fff;border-radius:7px;font:700 9px system-ui;padding:1px 4px">${t}</span>`;
    return `<div style="font:11.5px/1.35 system-ui;max-width:260px">
      <div style="display:flex;justify-content:space-between;align-items:center"><b>Legenda</b><a href="#" onclick="MappaComuni.legApri=!MappaComuni.legApri;MappaComuni.legenda();return false">${this.legApri ? '▾ chiudi' : '▸ apri'}</a></div>
      ${this.legApri ? `
      <div style="margin-top:4px"><b>Numero nel pallino</b> = punteggio · <b>grandezza</b> = ${this.esc(this.dim)}</div>
      <div style="margin-top:4px"><b>Colore</b> = ${this.col === 'decina' ? 'punteggio per decine' : this.esc(this.col)}<br>${this.col === 'decina' ? this.COL_DEC.map((v, i) => `<span data-aiuto="Clic: mostra o nascondi i Comuni di questa decina di punteggio" onclick="MappaComuni.tgl('d:${i}')" style="cursor:pointer;display:inline-block;width:22px;text-align:center;background:${v};border:1px solid #1f2937;font-size:9px;color:${i < 6 ? '#111' : '#fff'};${this.off.has('d:' + i) ? 'opacity:.3;text-decoration:line-through' : ''}">${i * 10}</span>`).join('') : this.col === 'fase' ? Object.entries(this.COL_FASE).map(([k, v]) => `<span style="color:${v}">●</span>${k.replace('_', ' ')}`).join(' ') : ''}</div>
      <div style="margin-top:4px"><b>Bordo = come compra</b> (CIG ANAC) <small style="color:#666">· clic per nascondere</small><br>${Object.entries(this.BORDO).map(([k, b]) => `<a href="#" data-aiuto="Clic: mostra o nascondi i Comuni con questo modo di acquisto" onclick="MappaComuni.tgl('c:${k}');return false" style="color:inherit;text-decoration:none;display:block;${this.off.has('c:' + k) ? 'opacity:.35;text-decoration:line-through' : ''}"><span style="display:inline-block;width:12px;height:12px;border-radius:50%;border:${b};vertical-align:middle"></span> ${this.NOME_CANALE[k]}</a>`).join('')}</div>
      <div style="margin-top:4px"><b>Etichetta = qualificazione ANAC</b> <small style="color:#666">· clic per nascondere</small><br>${tq('SF1', '#16a34a', 'SF1', 'senza limiti')} ${tq('SF2', '#16a34a', 'SF2', '≤ 5 mln')} ${tq('SF3', '#16a34a', 'SF3', '≤ 750 k€')}<br>${tq('L', '#f59e0b', 'L', 'solo lavori')} ${tq('no', '#dc2626', '✕', 'non qualificato: da solo < 140 k€')}</div>
      <div style="margin-top:4px"><b>Come compra l'energia</b> <small style="color:#666">· clic per nascondere</small><br>${this.CAT_ACQ.map(([k, col, t, d]) => { const n = this.D.comuni.filter(c => this.catAcq(c).includes(k)).length, off = this.off.has('s:' + k); return `<a href="#" data-aiuto="Clic: mostra o nascondi" onclick="MappaComuni.tgl('s:${k}');return false" style="color:inherit;text-decoration:${off ? 'line-through' : 'none'};opacity:${off ? .45 : 1};display:block"><span style="display:inline-block;min-width:22px;text-align:center;background:${col};color:${k === 'libero' || k === 'cpassato' || k === 'salvp' ? '#111' : '#fff'};border-radius:7px;font:700 9px system-ui;padding:0 4px;border:1px solid #64748b${k === 'salvp' ? ';border-style:dashed' : ''}">${t}</span> ${d} <small style="color:#666">(${n})</small></a>`; }).join('')}
        <a href="#" data-aiuto="Clic: mostra o nascondi i Comuni con dati parziali (asterisco)" onclick="MappaComuni.tgl('p:parz');return false" style="color:inherit;text-decoration:${this.off.has('p:parz') ? 'line-through' : 'none'};opacity:${this.off.has('p:parz') ? .45 : 1};display:block"><span style="background:#fde047;border:1px solid #854d0e;border-radius:7px;font:700 9px system-ui;padding:0 4px">*</span> <b>dati parziali</b> <small style="color:#666">(${this.D.comuni.filter(c => c.stAcq && c.stAcq.parziale).length})</small>: albo pretorio/archivio non letti a sufficienza, lo stato non è certo</a><br><small style="color:#666">La salvaguardia indica lo stato, non la causa (mancato pagamento, gara scaduta o deserta): la causa è nella scheda.</small></div>
      ${this.off.size ? `<div style="margin-top:4px"><a href="#" onclick="MappaComuni.tuttoAcceso();return false">👁 Mostra tutto (${this.off.size} nascosti)</a></div>` : ''}
      <div style="margin-top:4px"><span style="background:#0f766e;color:#fff;border-radius:7px;font:700 9px system-ui;padding:0 4px">≈</span> <b>spesa energia stabile</b>: 2023-25 entro il 10% tra minimo e massimo · sotto il nome: spesa per anno e variazione % (rosso oltre +10%, verde oltre −10%)</div>
      <div style="margin-top:4px"><b>Trend spesa energia</b> (2025 su 2024) <small style="color:#666">· clic per nascondere</small><br>${[['su', '#dc2626', '▲', 'in salita (oltre +5%)'], ['giu', '#16a34a', '▼', 'in discesa (oltre −5%)'], ['uguale', '#6b7280', '＝', 'invariata (entro ±5%)'], ['nd', '#cbd5e1', '·', 'dato non disponibile']].map(([k, col, sg, tx]) => `<a href="#" data-aiuto="Clic: mostra o nascondi i Comuni con questo andamento della spesa" onclick="MappaComuni.tgl('t:${k}');return false" style="color:inherit;text-decoration:none;display:block;${this.off.has('t:' + k) ? 'opacity:.35;text-decoration:line-through' : ''}"><span style="background:${col};color:#fff;border-radius:7px;font:700 8px system-ui;padding:1px 4px">${sg}</span> ${tx}</a>`).join('')}</div>
      <div style="margin-top:4px"><b>Aggiornamento dati</b>${ag}</div>` : ''}</div>`;
  },
  legenda(){ if(this.legCtl) this.legCtl.getContainer().innerHTML = this.legendaHtml(); },
  legApri: window.innerWidth > 700,   // sul telefono parte chiusa per non coprire la mappa
  COL_PROV: {NA:'#0b1fd6', SA:'#16a34a', CE:'#ea580c', AV:'#a855f7', BN:'#0891b2', PZ:'#be123c', MT:'#854d0e', CB:'#0f766e', IS:'#4d7c0f', CS:'#c2410c', CZ:'#1d4ed8', RC:'#9333ea', KR:'#0e7490', VV:'#be185d', BA:'#b45309', BT:'#a21caf', BR:'#047857', FG:'#1e40af', LE:'#be123c', TA:'#0369a1'},
  esc(s){ return U.esc(s == null ? '' : String(s)); },
  euro(v){ return v ? Math.round(v).toLocaleString('it-IT') + ' €' : '—'; },
  km(a, b){ const R = 6371, r = x => x * Math.PI / 180, dl = r(b.lat - a.lat), dg = r(b.lng - a.lng);
    return 2 * R * Math.asin(Math.sqrt(Math.sin(dl / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(dg / 2) ** 2)); },

  render(){
    setTimeout(() => this.avvia(), 30); FiltroRegioni.hook = () => { this.f.prov = ''; if(this.livello) this.disegna(); };
    return `<h1>Mappa dei Comuni</h1>${FiltroRegioni.barra()}
      <div class="azioni" style="flex-wrap:wrap">
        <label>🔎 Cerca Comuni <input id="mc-cerca" list="mc-cerca-elenco" value="${this.esc(this.cerca)}" placeholder="uno o più nomi, separati da virgola" oninput="MappaComuni.cercaInput(this.value)" style="width:240px" data-aiuto="Scrivi uno o più nomi di Comune separati da virgola: vengono evidenziati sulla mappa con un anello giallo pulsante"></label>
        <datalist id="mc-cerca-elenco"></datalist>
        ${this.cerca ? '<button class="b fantasma" onclick="MappaComuni.pulisciCerca()">✕ pulisci ricerca</button>' : ''}
        <label>Dimensione <select onchange="MappaComuni.dim=this.value;MappaComuni.disegna()"><option value="punteggio">punteggio</option><option value="spesa24">spesa energia 2024</option><option value="euroAb">€ per abitante</option><option value="eurAbQ">€ elettricità per abitante (ultimo anno, ISTAT)</option><option value="abitanti">abitanti</option><option value="mancanti">dati mancanti</option><option value="uguale">tutti uguali</option></select></label>
        <label>Colore <select onchange="MappaComuni.col=this.value;MappaComuni.disegna()"><option value="decina">punteggio (decine)</option><option value="fase">fase</option><option value="assegnato">assegnato a</option><option value="prov">provincia</option><option value="consip">Consip / contratto</option><option value="acq">stato di acquisto (Consip / salvaguardia / libero)</option><option value="epc">potenziale cliente / clienti preferiti</option><option value="va">verifica Consip/salvaguardia (regole fisse)</option><option value="fin">stato finanziario (dissesto / commissariati / normale)</option><option value="sgv">salvaguardia A / B / C</option><option value="cmp">completezza dei dati</option><option value="agg">🤝 soggetto aggregatore (aderisce / potrebbe / nessuno)</option></select></label>
        <label>Provincia <select onchange="MappaComuni.f.prov=this.value;MappaComuni.disegna()"><option value="">tutte</option>${FiltroRegioni.opzioni().map(([p]) => `<option>${p}</option>`).join('')}</select></label>
        <label>Assegnati <select id="mc-ass" onchange="MappaComuni.f.ass=this.value;MappaComuni.disegna()"></select></label>
        <label>Fase <select onchange="MappaComuni.f.fase=this.value;MappaComuni.disegna()"><option value="">tutte</option>${Object.keys(this.COL_FASE).map(k => `<option value="${k}">${k.replace('_', ' ')}</option>`).join('')}</select></label>
        <label>Punteggio ≥ <input id="mc-min" type="number" value="0" style="width:60px" onchange="MappaComuni.f.min=+this.value;MappaComuni.disegna()"></label>
        <label>Solo <select onchange="MappaComuni.f.extra=this.value;MappaComuni.disegna()"><option value="">—</option><option value="senza">senza contratto energia</option><option value="consip">in Consip</option><option value="a:salv">in salvaguardia (confermata o probabile)</option><option value="a:libero">né Consip né salvaguardia</option><option value="va:salv">🧭 salvaguardia confermata o probabile (verifica)</option><option value="va:uscito">🧭 usciti da Consip (verifica)</option><option value="va:proprio">🧭 contratto proprio, non Consip (verifica)</option><option value="va:canone">🧭 energia in un canone (illuminazione/servizio energia)</option><option value="va:consip">🧭 in Consip (verifica)</option><option value="epc:pref">⭐ clienti preferiti (salvaguardia o fuori Consip)</option><option value="epc:alto">potenziale cliente alto (≥ 60)</option><option value="a:parz">con dati parziali *</option><option value="stabile">≈ spesa energia stabile (≤10% in 3 anni)</option><option value="scaduto">contratto stimato scaduto</option><option value="comm">commissariati</option><option value="fin:dissesto">🔴 in dissesto</option><option value="fin:riequilibrio">🟠 in riequilibrio (predissesto)</option><option value="fin:normale">🟢 gestione normale (né dissesto, né riequilibrio, né commissariati)</option><option value="note">con attività</option><option value="c:diretto">compra con affidamento diretto</option><option value="c:consip">compra in Consip/convenzione</option><option value="c:gara">compra con gare/CUC</option><option value="c:nessuno">nessun CIG energia</option><option value="q:si">qualificati ANAC</option><option value="q:no">NON qualificati ANAC</option><option value="agg:aderisce">🤝 aderiscono a un aggregatore</option><option value="agg:potrebbe">🤝 potrebbero aderire a un aggregatore</option><option value="agg:nessuno">🤝 nessun aggregatore (solo Consip)</option><option value="agg:bersaglio">🎯 non convenzionati con contratto scaduto o in scadenza entro 12 mesi</option><option value="agg:mancante">📅 scadenza del contratto: dato mancante</option></select></label>
        <label><input type="checkbox" onchange="MappaComuni.uffici=this.checked;MappaComuni.disegna()"> sedi uffici</label>
        <button class="b" onclick="MappaComuni.posizione()">📍 La mia posizione</button><button class="b primario" onclick="MappaComuni.viciniAuto()">🧭 10 vicini in auto</button><button class="b fantasma" onclick="MappaComuni.colleghi()">👥 Colleghi</button><a class="b fantasma" href="/scadenze-comuni" target="_blank" data-aiuto="Elenco di tutti i Comuni con la scadenza del contratto, convenzionati e no, scaricabile in Excel">📅 Scadenze contratti</a>
      </div>
      <div id="mc-cerca-ris"></div>
      <div id="mc-mappa" style="height:62vh;border-radius:10px;border:1px solid var(--bordo)"></div>
      <div id="mc-leg" class="cl-origine" style="margin:6px 0"></div>
      <div style="display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px">
        <div class="box"><h3>🚗 Giro del giorno <small class="cl-origine">(fino a 9 Comuni · partenza Centro Direzionale Isola G8)</small></h3><div id="mc-giro"></div></div>
        <div class="box"><h3>🗓 Giri settimanali</h3><div id="mc-sett"></div></div></div>
      <div id="mc-vicini"></div>
      <div id="mc-elenco"></div>`;
  },
  async avvia(){
    this.D = await API.get('/realized/mappa');
    await new Promise((ok, ko) => { if(window.L) return ok();
      const c = document.createElement('link'); c.rel = 'stylesheet'; c.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'; document.head.appendChild(c);
      const s = document.createElement('script'); s.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'; s.onload = ok; s.onerror = ko; document.head.appendChild(s); });
    const el = document.getElementById('mc-mappa'); if(!el) return;
    this.mappa = L.map(el).setView([40.85, 14.6], 8);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom:19, attribution:'© OpenStreetMap'}).addTo(this.mappa);
    L.marker([this.D.partenza.lat, this.D.partenza.lng]).addTo(this.mappa).bindPopup('<b>' + this.D.partenza.nome + '</b>');
    this.legCtl = L.control({position:'bottomright'}); this.legCtl.onAdd = () => { const d = L.DomUtil.create('div'); d.style.cssText = 'background:rgba(255,255,255,.95);padding:7px 9px;border-radius:8px;box-shadow:0 1px 5px rgba(0,0,0,.35);max-height:55vh;overflow:auto'; L.DomEvent.disableClickPropagation(d); L.DomEvent.disableScrollPropagation(d); return d; }; this.legCtl.addTo(this.mappa);
    this.livello = L.layerGroup().addTo(this.mappa); this.livUff = L.layerGroup().addTo(this.mappa); this.livGiro = L.layerGroup().addTo(this.mappa);
    const dl = document.getElementById('mc-cerca-elenco'); if(dl) dl.innerHTML = this.D.comuni.map(c => `<option value="${this.esc(c.nome)}">`).join('');
    this.selAss(); this.disegna(); this.disegnaGiro(); this.disegnaSett();
  },
  selAss(){ const s = document.getElementById('mc-ass'); if(s) s.innerHTML = `<option value="">tutti</option><option value="io">a me</option><option value="nessuno">non assegnati</option>${this.D.colleghi.map(c => `<option>${this.esc(c)}</option>`).join('')}`; },
  visibili(){
    // con una ricerca attiva per nome, sulla mappa restano SOLO i Comuni trovati: la ricerca ha la priorità su tutti gli altri filtri
    if(this.cercaTermini().length) return this.D.comuni.filter(c => c.lat && this.matchaComune(c));
    const f = this.f, oggi = new Date().toISOString().slice(0, 10);
    return this.D.comuni.filter(c => c.lat && FiltroRegioni.ok(c.prov) && !this.off.has('c:' + c.canale) && this.catAcq(c).some(k => !this.off.has('s:' + k)) && !(this.col === 'sgv' && this.off.has('g:' + ((c.sgv || {}).g || 'no'))) && !(this.col === 'cmp' && this.off.has('k:' + ((c.cmp || {}).l || 'no'))) && !(this.off.has('p:parz') && c.stAcq && c.stAcq.parziale) && !this.off.has('q:' + this.chiaveQ(c)) && !this.off.has('d:' + this.decinaDi(c)) && !this.off.has('t:' + (this.trendDi(c) || 'nd')) && (!f.prov || c.prov === f.prov) && (!f.fase || c.fase === f.fase) && c.punteggio >= f.min
      && (!f.ass || (f.ass === 'io' ? (!c.assegnato || c.assegnato === 'Vincenzo Vignola') : f.ass === 'nessuno' ? !c.assegnato : c.assegnato === f.ass))
      && (!f.extra || (f.extra === 'senza' && !c.nContratti) || (f.extra === 'consip' && c.consip) || (f.extra === 'a:salv' && c.stAcq && c.stAcq.salv !== 'no') || (f.extra === 'a:libero' && c.stAcq && c.stAcq.libero) || (f.extra === 'a:parz' && c.stAcq && c.stAcq.parziale) || (f.extra === 'epc:pref' && c.epc && c.epc.preferito) || (f.extra.startsWith('va:') && c.va && ({salv: /^salv_/, uscito: /^uscito/, proprio: /^proprio$/, canone: /^energia_canone$/, consip: /^(consip|regionale|convenzione)$/})[f.extra.slice(3)].test(c.va.stato)) || (f.extra === 'epc:alto' && c.epc && c.epc.punti >= 60) || (f.extra === 'comm' && c.commissariato) || (f.extra === 'fin:dissesto' && (c.fin || {}).stato === 'dissesto') || (f.extra === 'fin:riequilibrio' && (c.fin || {}).stato === 'riequilibrio') || (f.extra === 'fin:normale' && this.catFin(c) === 'normale') || (f.extra === 'stabile' && c.stabile) || (f.extra.startsWith('c:') && c.canale === f.extra.slice(2)) || (f.extra === 'q:si' && c.qualif && c.qualif.qualificato) || (f.extra === 'q:no' && !(c.qualif && c.qualif.qualificato))
          || (f.extra.startsWith('agg:') && this.filtroAgg(c, f.extra.slice(4))) || (f.extra === 'scaduto' && c.scadenza && c.scadenza < oggi) || (f.extra === 'note' && (c.ultimaAzione || c.nota))));
  },
  colore(c){
    if(this.col === 'fin') return this.COL_FIN[this.catFin(c)];
    if(this.col === 'agg') return (this.AGG[(c.agg || {}).s] || ['#ffffff'])[0];
    if(this.col === 'decina') return this.COL_DEC[Math.min(9, Math.max(0, Math.floor((+c.punteggio || 0) / 10)))];
    if(this.col === 'prov') return this.COL_PROV[c.prov];
    if(this.col === 'va'){ const k = c.va ? c.va.stato : ''; return {salv_confermata:'#b91c1c', salv_molto_probabile:'#ea580c', salv_probabile:'#fb923c', uscito_consip:'#facc15', uscito_convenzione:'#fde68a', consip:'#2563eb', regionale:'#3b82f6', convenzione:'#93c5fd', proprio:'#475569', energia_canone:'#16a34a', dati_insufficienti:'#d4d4d4'}[k] || '#ffffff'; }
    if(this.col === 'epc'){ const e = c.epc || {punti: 0}; return e.punti >= 60 ? '#15803d' : e.punti >= 35 ? '#facc15' : '#e5e7eb'; }
    if(this.col === 'cmp') return (this.CMP[(c.cmp || {}).l || 'no'] || this.CMP.no)[0];
    if(this.col === 'sgv') return (this.SGV[(c.sgv || {}).g || 'no'] || this.SGV.no)[0];
    if(this.col === 'acq'){ const k = this.catAcq(c)[0]; return {cattuale:'#2563eb', cpassato:'#93c5fd', salvc:'#ea580c', salvp:'#fdba74', libero:'#e5e7eb'}[k]; }
    if(this.col === 'consip') return c.consip ? '#16a34a' : (c.nContratti ? '#f59e0b' : '#dc2626');
    if(this.col === 'assegnato'){ if(!c.assegnato || c.assegnato === 'Vincenzo Vignola') return '#0b1fd6'; const i = this.D.colleghi.indexOf(c.assegnato); return ['#ea580c', '#16a34a', '#a855f7', '#0891b2', '#db2777'][i % 5] || '#6b7280'; }
    return this.COL_FASE[c.fase] || '#0b1fd6';
  },
  // v2.16.0 — soggetto aggregatore (quadro_comuni.py): aderisce (adesione letta nei CIG) / potrebbe aderire (l'aggregatore della regione fa gare energia) / nessuno (solo Consip)
  AGG: {aderisce:['#7c3aed', 'aderisce a un aggregatore'], potrebbe:['#f59e0b', 'potrebbe aderire'], nessuno:['#cbd5e1', 'nessun aggregatore (solo Consip o gare proprie)']},
  filtroAgg(c, k){ const a = c.agg || {}; if(k === 'bersaglio') return !!c.agg && !a.conv && a.tipo !== 'dato mancante' && a.g !== null && a.g !== undefined && a.g <= 365; if(k === 'mancante') return !c.agg || a.fine === 'dato mancante'; return a.s === k; },
  // 26/11/2026 — stato finanziario: dissesto / riequilibrio (predissesto) dalla Corte dei conti al 31/12/2025; commissariati dal Min. Interno
  COL_FIN: {dissesto:'#b91c1c', riequilibrio:'#f97316', commissariato:'#7c3aed', normale:'#16a34a'},
  NOME_FIN: {dissesto:'in dissesto', riequilibrio:'in riequilibrio (predissesto)', commissariato:'commissariato', normale:'gestione normale'},
  catFin(c){ const s = (c.fin || {}).stato; return s === 'dissesto' || s === 'riequilibrio' ? s : c.commissariato ? 'commissariato' : 'normale'; },
  raggio(c, max){ if(this.dim === 'uguale') return 7; const v = Math.max(0, +c[this.dim] || 0); return 9 + 9 * Math.sqrt(v / (max || 1)); },
  disegna(){
    if(!this.mappa) return; this.livello.clearLayers(); this.livUff.clearLayers();
    const V = this.visibili(), max = Math.max(1, ...V.map(c => +c[this.dim] || 0));
    const matchIpa = new Set(this.D.comuni.filter(c => this.matchaComune(c)).map(c => c.ipa));
    // i più importanti disegnati per ultimi (sopra); gli evidenziati dalla ricerca sempre in cima, con anello giallo pulsante
    [...V].sort((a, b) => (matchIpa.has(a.ipa) ? 1 : 0) - (matchIpa.has(b.ipa) ? 1 : 0) || a.punteggio - b.punteggio).forEach((c, i) => {
      const evid = matchIpa.has(c.ipa);
      const r = Math.round(this.raggio(c, max)) + (evid ? 4 : 0), col = this.colore(c), chiaro = ['#cbd5e1', '#93c5fd', '#facc15', '#a3e635', '#4ade80', '#2dd4bf'].includes(col);
      const m = L.marker([c.lat, c.lng], {zIndexOffset: evid ? 10000 + i : i, icon:L.divIcon({className:'mc-pin', iconSize:[2 * r, 2 * r], iconAnchor:[r, r],
        // l'animazione (classe mc-evid) va sul div INTERNO, mai sul div esterno: Leaflet posiziona il marker con un transform
        // inline su quel div esterno, e un'animazione CSS che tocca «transform» lo sovrascriverebbe, spostando il pallino all'origine
        html:`<div class="${evid ? 'mc-evid' : ''}" style="width:${2 * r}px;height:${2 * r}px;border-radius:50%;background:${col};border:${evid ? '3px solid #facc15' : (this.BORDO[c.canale] || '2px solid #1f2937')};box-shadow:${evid ? '0 0 0 4px rgba(250,204,21,.55),0 2px 8px rgba(0,0,0,.5)' : '0 1px 3px rgba(0,0,0,.45)'};position:relative;display:flex;align-items:center;justify-content:center;font:700 ${Math.max(9, Math.round(r * .75))}px system-ui;color:${chiaro ? '#111' : '#fff'}">${Math.round(c.punteggio)}${this.badgeAnac(c, r)}${this.badgeStabile(c)}${this.badgeTrend(c)}${this.badgeAcq(c)}</div>`})}).addTo(this.livello);
      m.bindTooltip(`<b>${this.esc(c.nome)}</b> · ${c.punteggio} pt<br>${this.tabellaSpesa(c, true)}${c.stabile ? '<span style="color:#0f766e;font-weight:700">≈ spesa stabile (≤10% in 3 anni)</span>' : ''}`, {direction:'top'}); m.on('click', () => this.apriScheda(c));
      if(this.uffici) c.uffici.forEach(u => L.circleMarker([u.lat, u.lng], {radius:4, color:this.colore(c), weight:2, fillOpacity:0}).addTo(this.livUff).bindTooltip(`${c.nome}: ${u.nome}`));
    });
    this.legenda();
    const ricerca = this.cercaTermini().length > 0;
    const senza = ricerca ? 0 : this.D.comuni.filter(c => !c.lat).length;   // con ricerca attiva, il «senza posizione» si vede già nel riquadro dei risultati
    document.getElementById('mc-leg').innerHTML = `${V.length} Comuni sulla mappa${ricerca ? ' (solo i risultati della ricerca)' : ''}${senza ? ` · ${senza} non ancora localizzati` : ''} · dimensione = ${this.dim} · colore = ${this.col}`
      + '<br><b>Bordo = come compra:</b> ' + Object.entries(this.BORDO).map(([k, b]) => `<span style="display:inline-block;width:14px;height:14px;border-radius:50%;border:${b};vertical-align:middle;margin:0 3px 0 8px"></span>${this.NOME_CANALE[k]} (${this.D.comuni.filter(c => c.canale === k).length})`).join('')
      + (this.col === 'decina' ? '<br>' + this.COL_DEC.map((v, i) => `<span style="display:inline-block;padding:1px 7px;margin:1px;border-radius:9px;background:${v};border:1px solid #1f2937;color:${i < 6 ? '#111' : '#fff'};font-size:11px">${i * 10}${i === 9 ? '+' : '–' + (i * 10 + 9)}</span>`).join('') : '')
      + (this.col === 'fin' ? '<br>' + Object.keys(this.COL_FIN).map(k => `<span style="color:${this.COL_FIN[k]}">●</span> ${this.NOME_FIN[k]} (${this.D.comuni.filter(c => this.catFin(c) === k).length})`).join(' · ') + '<br><span style="font-size:11px;color:#64748b">Dissesto e riequilibrio: Corte dei conti, Sez. Autonomie, delib. 15/2026 (dati al 31/12/2025). Commissariati: Ministero dell’Interno, anagrafe degli amministratori. Se un Comune è in dissesto e commissariato, prevale il dissesto nel colore.</span>' : '')
      + (this.col === 'agg' ? '<br>' + Object.entries(this.AGG).map(([k, [col, t]]) => `<span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:${col};border:1px solid #1f2937;vertical-align:middle"></span> ${t} (${this.D.comuni.filter(c => (c.agg || {}).s === k).length})`).join(' · ') + '<br><span style="font-size:11px;color:#64748b">«Aderisce» = adesione degli ultimi 18 mesi nei CIG ANAC · «potrebbe» = SCR Piemonte, IN.VA, APAC Trento, ACP Bolzano, Intercent-ER, Regione Toscana/CET, SEL Basilicata · filtro «🎯 non convenzionati in scadenza» nel menu Solo</span>' : '')
      + (this.col === 'cmp' ? '<br>' + Object.entries(this.CMP).map(([k, [col, t]]) => { const n = this.D.comuni.filter(c => ((c.cmp || {}).l || 'no') === k).length, off = this.off.has('k:' + k); return `<a href="#" onclick="MappaComuni.tgl('k:${k}');return false" data-aiuto="Clic: mostra o nascondi" style="color:inherit;display:block;text-decoration:${off ? 'line-through' : 'none'};opacity:${off ? .45 : 1}"><span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:${col};border:1px solid #1f2937;vertical-align:middle"></span> ${t} (${n})</a>`; }).join('') + '<span style="font-size:11px;color:#64748b">Dati presenti su 100: albo, contratti, SIOPE, durate, Consip, pagamenti, anagrafica · aggiornato il mercoledì e il sabato</span>' : '')
      + (this.col === 'sgv' ? '<br>' + Object.entries(this.SGV).map(([k, [col, t]]) => { const n = this.D.comuni.filter(c => ((c.sgv || {}).g || 'no') === k).length, off = this.off.has('g:' + k); return `<a href="#" onclick="MappaComuni.tgl('g:${k}');return false" data-aiuto="Clic: mostra o nascondi" style="color:inherit;display:block;text-decoration:${off ? 'line-through' : 'none'};opacity:${off ? .45 : 1}"><span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:${col};border:1px solid #1f2937;vertical-align:middle"></span> ${t} (${n})</a>`; }).join('') + '<span style="font-size:11px;color:#64748b">Esercenti ufficiali Acquirente Unico · aggiornato il mercoledì e il sabato</span>' : '')
      + (this.col === 'fase' ? ' · ' + Object.entries(this.COL_FASE).map(([k, v]) => `<span style="color:${v}">●</span> ${k.replace('_', ' ')}`).join(' ') : '');
    this.disegnaRisultatiRicerca(V);
    this.disegnaElenco(V);
    // il riquadro appena sopra la mappa cambia altezza (vuoto/pieno) e sposta il div della mappa sulla pagina:
    // Leaflet va avvisato, altrimenti ricalcola le posizioni dei marker sulla posizione vecchia e li disegna spostati
    if(this.mappa) this.mappa.invalidateSize();
  },
  disegnaRisultatiRicerca(V){
    const box = document.getElementById('mc-cerca-ris'); if(!box) return;
    const termini = this.cercaTermini();
    if(!termini.length){ box.innerHTML = ''; return; }
    // con la ricerca attiva, la mappa mostra SOLO questi Comuni (visibili() dà priorità alla ricerca su ogni altro filtro)
    const senzaLat = this.D.comuni.filter(c => !c.lat && this.matchaComune(c));
    const tot = V.length + senzaLat.length;
    const elenco = this.D.comuni.filter(c => this.matchaComune(c))
      .map(c => `<a href="#" onclick="MappaComuni.vaiAComune('${c.ipa}');return false" style="color:inherit;text-decoration:none;border-bottom:1px dotted"><b>${this.esc(c.nome)}</b> <small>(${c.prov})</small>${!c.lat ? ' <small style="color:#b45309">senza posizione</small>' : ''}</a>`).join(' · ');
    box.innerHTML = `<div class="box" style="background:#fffbeb;border:1px solid #fde68a;margin:6px 0">
      <b>🔎 ${tot} Comun${tot === 1 ? 'e trovato' : 'i trovati'}</b> per «${this.esc(this.cerca)}» <small class="cl-origine">· sulla mappa solo questi</small>
      ${V.length ? ` · <a href="#" onclick="MappaComuni.zoomRisultati();return false">🔍 zoom sui risultati</a>` : ''}
      ${tot ? `<div style="margin-top:5px;font-size:12.5px">${elenco}</div>` : '<div style="margin-top:4px"><i>Nessun Comune corrisponde</i></div>'}</div>`;
  },
  /* clic sul pallino: si apre la scheda del Comune a destra (con stampa PDF, invio a telefono, aggiornamento) senza perdere la mappa */
  apriScheda(c){
    if(window.ViciniGiro) ViciniGiro.scegli(c);
    this.chiudiScheda(); const largo = window.innerWidth > 900;
    const v = document.createElement('div'); v.id = 'mc-scheda'; v.style.cssText = `position:fixed;top:0;right:0;bottom:0;width:${largo ? 'min(1000px,62vw)' : '100vw'};z-index:2500;background:#fff;box-shadow:-8px 0 30px rgba(0,0,0,.3);display:flex;flex-direction:column`;
    v.innerHTML = `<div style="display:flex;gap:6px;align-items:center;padding:6px 10px;background:#0b1fd6;color:#fff;flex-wrap:wrap"><b style="margin-right:auto">${this.esc(c.nome)} (${c.prov}) · ${c.punteggio} pt</b>
      <button class="b piccolo" onclick="MappaComuni.aggiungiGiro('${c.id}')" data-aiuto="Aggiunge il Comune al giro di oggi">+ Giro</button>
      <button class="b piccolo" onclick="ViciniGiro.apri('${c.ipa}')" data-aiuto="Vicini in auto (tabella ordinabile con filtri della legenda) e giro giornaliero">🧭 Vicini e giro</button>
      <button class="b piccolo" onclick="MappaComuni.altreAzioni('${c.ipa}')" data-aiuto="Assegnazione, fase, note e le altre azioni rapide">⋯ Altre azioni</button>
      <a class="b piccolo" target="_blank" href="/scheda/${c.ipa}" data-aiuto="Apre la scheda in una scheda del browser">↗</a><button class="b piccolo" onclick="MappaComuni.chiudiScheda()" data-aiuto="Chiude la scheda e torna alla mappa">✕</button></div>
      <iframe src="/scheda/${c.ipa}" style="flex:1;border:0;width:100%"></iframe>`;
    document.body.appendChild(v); this._esc = ev => { if(ev.key === 'Escape') this.chiudiScheda(); }; document.addEventListener('keydown', this._esc);
  },
  chiudiScheda(){ const v = document.getElementById('mc-scheda'); if(v) v.remove(); if(this._esc){ document.removeEventListener('keydown', this._esc); this._esc = null; } },
  altreAzioni(ipa){ const c = this.D.comuni.find(x => x.ipa === ipa); this.chiudiScheda(); if(c && c.lat) L.popup({maxWidth:360}).setLatLng([c.lat, c.lng]).setContent(this.popup(c)).openOn(this.mappa); },
  popup(c){
    const ua = c.ultimaAzione, pa = c.prossimaAzione, nav = `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(c.lat + ',' + c.lng)}`;
    return `<div style="font-size:12.5px;line-height:1.45"><b style="font-size:14px">${this.esc(c.nome)}</b> (${c.prov}) · <b>${c.punteggio} pt</b>${c.commissariato ? ' · ⚖ commissariato' : ''}${c.fin && c.fin.stato === 'dissesto' ? ' · 🔴 in dissesto' + (c.fin.anno ? ' dal ' + c.fin.anno : '') : ''}${c.fin && c.fin.stato === 'riequilibrio' ? ' · 🟠 riequilibrio' + (c.fin.anno ? ' dal ' + c.fin.anno : '') + (c.fin.patto ? ' e Patto' : '') : ''}<br>
      ${this.bloccoSpesa(c)}
      <div style="margin:4px 0;padding:4px 6px;border-left:${this.BORDO[c.canale] || ''};background:#f3f4f6"><b>🛒 ${this.esc(c.canaleNome || '')}</b> · ${c.nAffDiretti || 0} aff. diretti${c.maxAffDiretto ? ' (max ' + this.euro(c.maxAffDiretto) + ')' : ''} · ${c.nConvenzioni || 0} convenz. · ${c.nGare || 0} gare${c.cuc ? ' · CUC' : ''}<br><small>${this.esc(c.comeRivolgersi || '')}</small><br><small>${c.qualif && c.qualif.qualificato ? '✅' : '⛔'} <b>${this.esc((c.qualif || {}).testo || '')}</b></small></div>
      ${c.va ? `<div style="margin:3px 0;padding:3px 6px;background:#eff6ff;border-left:3px solid #2563eb"><b>🧭 Verifica Consip:</b> ${this.esc(({salv_confermata:'salvaguardia confermata', salv_molto_probabile:'salvaguardia molto probabile', salv_probabile:'salvaguardia probabile', uscito_consip:'uscito da Consip', uscito_convenzione:'uscito da convenzione', consip:'in Consip', regionale:'in convenzione regionale', convenzione:'in convenzione', proprio:'non in Consip · contratto proprio', energia_canone:'energia probabilmente in un canone di servizio', dati_insufficienti:'dati insufficienti'})[c.va.stato] || c.va.stato)}<br><small>${c.va.passi.map(x => this.esc(x)).join('<br>')}</small><br><a href="/scheda/${c.ipa}#consipwhy" target="_blank">perché → scheda</a></div>` : ''}
      ${c.epc ? `<div style="margin:3px 0;padding:3px 6px;background:#f0fdf4;border-left:3px solid #15803d"><b>Potenziale cliente:</b> ${c.epc.punti}/100 (${c.epc.livello})${c.epc.preferito ? ' · ⭐ cliente preferito' : ''}<br><small>${c.epc.perche.map(x => this.esc(x)).join('<br>')}</small></div>` : ''}
      ${c.cmp ? `<div style="margin:3px 0;padding:3px 6px;background:#f8fafc;border-left:3px solid ${this.CMP[c.cmp.l][0]}"><b>🧩 Dati ${c.cmp.p}/100 (${this.esc(c.cmp.l)})</b>${c.cmp.a ? `<br><small>manca: ${this.esc(c.cmp.ar)} · ${this.esc(c.cmp.m)}<br>→ ${this.esc(c.cmp.a)} (${this.esc(c.cmp.me)})</small>` : ''}</div>` : ''}
      ${c.sgv ? `<div style="margin:3px 0;padding:3px 6px;background:#fef2f2;border-left:3px solid ${this.SGV[c.sgv.g][0]}"><b>🛟 Salvaguardia ${c.sgv.g}:</b> ${this.esc(c.sgv.ev)}<br><small>esercente ${this.esc(c.sgv.e || '')}${c.sgv.cambia ? ' → dal 2027 ' + this.esc(c.sgv.e27 || '') : ''}${c.sgv.att ? ` · <a href="${c.sgv.att}" target="_blank">atto</a>` : ''}</small></div>` : ''}
      ${c.stAcq ? `<div style="margin:3px 0;padding:3px 6px;background:#fff7ed;border-left:3px solid #ea580c"><b>Stato:</b> ${this.catAcq(c).map(k => this.CAT_ACQ.find(x => x[0] === k)[3]).join(' + ')}${c.stAcq.parziale ? ' <b style="background:#fde047;padding:0 4px;border-radius:6px">*</b>' : ''}<br><small>${c.stAcq.perche.map(x => this.esc(x)).join('<br>')}</small></div>` : ''}
      ${c.agg ? `<div style="margin:3px 0;padding:3px 6px;background:#f5f3ff;border-left:3px solid ${(this.AGG[c.agg.s] || ['#7c3aed'])[0]}"><b>🤝 Aggregatore:</b> ${this.esc((this.AGG[c.agg.s] || [, c.agg.s])[1])}${c.agg.n ? ' · ' + this.esc(c.agg.n) : ''}${c.agg.cs ? ' · Consip in corso' : ''}<br><b>📅 Contratto luce:</b> ${this.esc(c.agg.tipo)} · ${this.esc(c.agg.forn)}<br>dal ${this.esc(c.agg.ini)} al <b>${this.esc(c.agg.fine)}</b>${c.agg.liv ? ' (affidabilità ' + this.esc(c.agg.liv) + ')' : ''} · <a href="/scheda/${c.ipa}#contrattoattuale" target="_blank">scheda</a></div>` : ''}
      ${c.abitanti.toLocaleString('it-IT')} ab.${c.eurAbQ ? ' · <b>' + c.eurAbQ.toFixed(1).replace('.', ',') + ' €/ab</b>' + (c.pctCorr ? ' (' + c.pctCorr.toFixed(1).replace('.', ',') + '% spesa corrente)' : '') : ''} · energia 2024 <b>${this.euro(c.spesa24)}</b> · ${c.euroAb ? c.euroAb.toFixed(1) + ' €/ab' : ''}<br>
      ${(c.fornitori || []).length ? 'Fornitori energia: ' + c.fornitori.map(f => `<b>${this.esc(f.nome)}</b> <small>(${f.fonte}${f.consip ? ', Consip' : ''}${f.dal ? ', dal ' + this.esc(f.dal) : ''}${f.url ? `, <a href="${this.esc(f.url)}" target="_blank">atto</a>` : ''}: ${this.esc(f.rif.slice(0, 3).join(', ').slice(0, 160))})</small>`).join('; ') : (c.fornitore ? 'Fornitore ' + this.esc(c.fornitore) : 'Fornitore n.d.')}${c.scadenza ? ' · scad. stimata ' + this.esc(c.scadenza) : ''}${!c.nContratti ? ' · nessun contratto trovato' : ''}<br>
      Sindaco: ${this.esc(c.sindaco)}${c.vicesindaco ? ' · Vice: ' + this.esc(c.vicesindaco) : ''}<br>
      ${c.centralino ? `☎ <a href="tel:${this.esc(c.centralino)}">${this.esc(c.centralino)}</a> · ` : ''}${c.tecnico.tel ? `🔧 <a href="tel:${this.esc(c.tecnico.tel)}">${this.esc(c.tecnico.tel)}</a> ${this.esc(c.tecnico.resp)}` : ''}<br>
      <span class="cl-origine">${this.esc(c.perche.slice(0, 3).join(' · '))}</span><hr style="margin:5px 0">
      <b>Fase:</b> ${this.esc(c.fase.replace('_', ' '))} · <b>Assegnato:</b> <select onchange="MappaComuni.assegna('${c.id}',this.value)"><option value="">Vincenzo Vignola</option>${this.D.colleghi.map(x => `<option ${c.assegnato === x ? 'selected' : ''}>${this.esc(x)}</option>`).join('')}</select><br>
      <b>Ultima azione:</b> ${ua ? `${this.esc(ua.data)} ${this.esc(ua.tipo)} ${this.esc(ua.chi)} — ${this.esc(ua.esito)}` : '—'}<br>
      <b>Prossima:</b> ${pa ? `${this.esc(pa.data)} ${this.esc(pa.tipo)} — ${this.esc(pa.esito)}` : this.esc(c.prossima || '—')}${c.nota ? `<br><b>Note:</b> ${this.esc(c.nota.slice(0, 240))}` : ''}
      ${c.mancanti ? `<br><span class="cl-avv">❓ ${c.mancanti} dati mancanti</span>` : ''}
      <div class="azioni" style="margin-top:6px"><a class="b piccolo primario" href="${nav}" target="_blank">🧭 Naviga</a>
        <button class="b piccolo" onclick="MappaComuni.aggiungiGiro('${c.id}')">+ Giro</button><a class="b piccolo" target="_blank" href="/scheda/${c.ipa}" data-aiuto="Apre la scheda del Comune: sempre aggiornata, da leggere o stampare su A4 a colori">🗂 Scheda</a><button class="b piccolo" onclick="MappaComuni.viciniAuto('${c.ipa}')">🧭 10 vicini in auto</button><button class="b piccolo" onclick="MappaComuni.inviaPercorsoScheda('${c.ipa}')">📲 Percorso + scheda PDF</button><a class="b piccolo fantasma" target="_blank" href="/api/realized/scheda-pdf?ipa=${c.ipa}">📄 PDF</a>
        <a class="b piccolo" target="_blank" href="/diario-comune/${c.ipa}">📒 Diario</a>
        <button class="b piccolo fantasma" onclick="vaiA('rubricacomuni');setTimeout(()=>RubricaComuni.apri('${c.ipa}'),1500)">Fascicolo</button></div></div>`;
  },
  async assegna(id, nome){
    await Realized.carica(); const s = Object.assign({fase:'da_contattare', persone:[], note:''}, Realized.stato(id)); s.assegnato = nome;
    Realized.P[id] = s; await Realized.salva('pipeline', Realized.P); this.D.comuni.find(c => c.id === id).assegnato = nome; avviso(nome ? 'Assegnato a ' + nome : 'Assegnato a te', 'ok'); this.disegna();
  },
  async colleghi(){
    const v = prompt('Colleghi a cui assegnare i Comuni (nomi separati da virgola):', this.D.colleghi.join(', ')); if(v === null) return;
    this.D.colleghi = v.split(',').map(x => x.trim()).filter(Boolean); await API.post('/realized/dati', {f:'colleghi', dati:{elenco:this.D.colleghi}}); this.selAss(); avviso('Colleghi salvati', 'ok');
  },
  // ---- 10 Comuni più vicini IN AUTO (Google Routes) da GPS o da un Comune; invio su WhatsApp (wa.me: il messaggio parte solo premendo Invia in WhatsApp)
  async viciniAuto(ipa){
    const box = document.getElementById('mc-vicini'); box.innerHTML = '<div class="box">🧭 Calcolo i tempi in auto con Google…</div>'; box.scrollIntoView({behavior:'smooth'});
    let q;
    if(ipa) q = 'da=' + encodeURIComponent(ipa);
    else {
      const sel = await new Promise(ok => {
        const opz = this.D.comuni.filter(c => c.lat).sort((a, b) => a.nome.localeCompare(b.nome)).map(c => `<option value="${c.ipa}">${this.esc(c.nome)} (${c.prov})</option>`).join('');
        box.innerHTML = `<div class="box"><h3>🧭 10 Comuni più vicini in auto</h3><div class="azioni" style="flex-wrap:wrap;gap:8px">
          <button class="b primario" id="vz-gps">📍 Dalla mia posizione (GPS)</button>
          <label>oppure dal Comune <select id="vz-com"><option value="">— scegli —</option>${opz}</select></label></div></div>`;
        document.getElementById('vz-gps').onclick = () => ok('gps');
        document.getElementById('vz-com').onchange = e => e.target.value && ok(e.target.value);
      });
      if(sel === 'gps'){
        box.innerHTML = '<div class="box">📍 Leggo la posizione…</div>';
        try { const p = await new Promise((ok, ko) => navigator.geolocation.getCurrentPosition(ok, ko, {enableHighAccuracy:true, timeout:15000}));
              q = `lat=${p.coords.latitude}&lng=${p.coords.longitude}`; }
        catch(e){ box.innerHTML = `<div class="box errore">Posizione non disponibile (${this.esc(e.message || e)}). ${this.avvisoHttps()}</div>`; return; }
        box.innerHTML = '<div class="box">🧭 Calcolo i tempi in auto con Google…</div>';
      } else q = 'da=' + encodeURIComponent(sel);
    }
    const d = await API.get('/realized/vicini?' + q + '&prov=' + FiltroRegioni.attive().join(','));
    if(!d || d.errore){ box.innerHTML = `<div class="box errore">${this.esc((d || {}).errore || 'Errore')}</div>`; return; }
    this.ultimiVicini = d; this.vzOrd = this.vzOrd || 'minuti'; this.disegnaVicini();
  },
  // stima di chiusura 2026 (media dei mesi pagati ×12) e % rispetto al totale 2025: null se mancano i dati
  stimaEnergia(c){
    const sp25 = c.spesa25 || 0, s26 = c.sp26 || {}, mesi = s26.mesi || 0, tot26 = s26.tot || 0;
    const stima26 = mesi ? Math.round(tot26 / mesi * 12) : null;
    const pct = (sp25 && stima26) ? Math.round((stima26 / sp25 - 1) * 1000) / 10 : null;
    return {sp25, tot26, mesi, fino: s26.fino || '', stima26, pct};
  },
  disegnaVicini(){
    const d = this.ultimiVicini, k = this.vzOrd, box = document.getElementById('mc-vicini');
    const L = [...d.comuni].sort((a, b) => k === 'punteggio' ? b.punteggio - a.punteggio
      : k === 'nome' ? a.nome.localeCompare(b.nome)
      : k === 'spesa25' ? (b.spesa25 || 0) - (a.spesa25 || 0)
      : k === 'stima26' ? ((this.stimaEnergia(b).stima26 || 0) - (this.stimaEnergia(a).stima26 || 0))
      : k === 'pct' ? ((this.stimaEnergia(b).pct ?? -999) - (this.stimaEnergia(a).pct ?? -999))
      : a[k] - b[k]);
    const tel = t => t ? `<a href="tel:${t}">📞 ${this.esc(t.replace('+39', ''))}</a>` : '—';
    const th = (c, t, tit) => `<th style="cursor:pointer" ${tit ? `title="${this.esc(tit)}"` : ''} onclick="MappaComuni.vzOrd='${c}';MappaComuni.disegnaVicini()">${t}${k === c ? ' ▾' : ''}</th>`;
    const num = localStorage.getItem('vz-wa') || '3779610657';
    const pctTxt = p => p === null ? '—' : `<span style="color:${p > 0 ? '#b91c1c' : p < 0 ? '#15803d' : '#6b7280'}">${p > 0 ? '+' : ''}${p.toFixed(1)}%</span>`;
    box.innerHTML = `<div class="box"><h3>🧭 10 Comuni più vicini in auto da ${this.esc(d.da)} <small>· ${this.esc(d.fonte)} · ${this.esc(d.calcolato)}</small></h3>
      <div style="overflow-x:auto"><table style="width:100%;font-size:12.5px"><tr>${th('minuti', 'Min')}${th('km', 'Km')}${th('nome', 'Comune')}${th('punteggio', 'Punt.')}<th>Compra / ANAC</th><th>Centralino</th><th>Ufficio fatture</th>${th('spesa25', 'Energia 2025', 'Totale pagato per energia (SIOPE) nel 2025')}${th('stima26', 'Stima chiusura 2026', 'Pagato nel 2026 ÷ mesi pagati × 12 — stima, non il dato definitivo')}${th('pct', '2026 vs 2025', 'Variazione percentuale tra la stima di chiusura 2026 e il totale 2025')}<th></th></tr>
      ${L.map(c => { const s = this.stimaEnergia(c); return `<tr><td><b>${c.minuti}</b></td><td>${c.km}</td><td><b>${this.esc(c.nome)}</b> <small>${c.prov}</small><br><small>${this.esc((c.fase || '').replace('_', ' '))}</small></td>
        <td><span style="display:inline-block;min-width:26px;text-align:center;border-radius:10px;background:${this.COL_DEC[Math.min(9, Math.max(0, Math.floor(c.punteggio / 10)))]}">${Math.round(c.punteggio)}</span></td>
        <td>${this.esc(c.canale)}<br><small>ANAC ${this.esc(c.anac)}</small></td><td>${tel(c.centralino)}</td>
        <td>${c.fatture && (c.fatture.tel || c.fatture.resp) ? `${tel(c.fatture.tel)}<br><small>${this.esc(c.fatture.resp || '')} · ${this.esc((c.fatture.nome || '').slice(0, 40))}</small>` : '—'}</td>
        <td>${this.euro(s.sp25)}</td>
        <td>${s.stima26 !== null ? this.euro(s.stima26) : '—'}<br><small class="cl-origine">${s.mesi ? `${this.euro(s.tot26)} su ${s.mesi} mes${s.mesi === 1 ? 'e' : 'i'}${s.fino ? ' (fino a ' + this.esc(s.fino) + ')' : ''}` : 'nessun pagamento 2026 in SIOPE'}</small></td>
        <td>${pctTxt(s.pct)}</td>
        <td style="white-space:nowrap"><a class="b piccolo" href="${c.naviga}" target="_blank">🗺</a> <button class="b piccolo" onclick="MappaComuni.inviaPercorsoScheda('${c.ipa}')">📲 Percorso + PDF</button> <button class="b piccolo" onclick="MappaComuni.aggiungiGiro && MappaComuni.aggiungiGiro('${c.id}')">+ Giro</button> <button class="b piccolo fantasma" onclick="MappaComuni.viciniAuto('${c.ipa}')">🧭</button></td></tr>`; }).join('')}</table></div>
      <small class="cl-origine">Energia 2025 e stima 2026: pagamenti SIOPE (codice 1.03.02.05.004, energia elettrica). La stima di chiusura 2026 è il pagato ÷ mesi pagati × 12: una proiezione, non il dato definitivo — i pagamenti SIOPE possono essere in ritardo o accorpati su più mesi.</small>
      <div class="azioni" style="flex-wrap:wrap;gap:8px;margin-top:8px">
        <label>📲 WhatsApp al numero <input id="vz-num" value="${this.esc(num)}" style="width:150px" placeholder="es. 3771234567"></label>
        <button class="b primario" onclick="MappaComuni.inviaVicini()">📲 Invia elenco su WhatsApp</button>
        <small>Invio con il collegamento WhatsApp di VinS: prima vedi il testo, parte solo con «Invia».</small></div></div>`;
  },
  testoVicini(){
    const d = this.ultimiVicini;
    return `🧭 Comuni più vicini in auto da ${d.da} (${d.calcolato})\n\n` + d.comuni.map((c, i) => {
      const s = this.stimaEnergia(c);
      const en = `💡 2025 ${this.euro(s.sp25)} · stima chiusura 2026 ${s.stima26 !== null ? this.euro(s.stima26) : 'n.d.'}${s.pct !== null ? ` (${s.pct > 0 ? '+' : ''}${s.pct.toFixed(1)}% vs 2025)` : ''}`;
      return `${i + 1}. ${c.nome} (${c.prov}) · ${c.minuti} min, ${c.km} km · punteggio ${Math.round(c.punteggio)} · ${c.canale}, ANAC ${c.anac}\n` +
      `   ${en}\n` +
      `   ☎ centralino ${c.centralino ? c.centralino.replace('+39', '') : '—'}` + (c.fatture && c.fatture.tel ? ` · uff. fatture ${c.fatture.tel.replace('+39', '')}${c.fatture.resp ? ' (' + c.fatture.resp + ')' : ''}` : '') +
      `\n   ▶ naviga: ${this.linkNav(c)}`;
    }).join('\n\n');
  },
  // link Google Maps che sul telefono avvia SUBITO la navigazione dalla posizione attuale verso il municipio
  linkNav(c){ return `https://www.google.com/maps/dir/?api=1&destination=${c.lat},${c.lng}&travelmode=driving&dir_action=navigate`; },
  numeroWa(){
    let n = ((document.getElementById('vz-num') || {}).value || localStorage.getItem('vz-wa') || '3779610657').replace(/[^\d+]/g, '').replace(/^\+/, '');
    localStorage.setItem('vz-wa', n); return (n.startsWith('39') && n.length > 10) ? n : '39' + n;
  },
  inviaPercorso(ipa){
    const c = this.ultimiVicini.comuni.find(x => x.ipa === ipa); if(!c) return;
    const t = `🚗 Percorso verso il Comune di ${c.nome} (${c.prov})\n${c.minuti} min · ${c.km} km da ${this.ultimiVicini.da} (traffico ${this.ultimiVicini.calcolato})\n\n▶ Avvia il navigatore: ${this.linkNav(c)}\n\n` +
      `☎ Centralino: ${c.centralino ? c.centralino.replace('+39', '') : '—'}` + (c.fatture && c.fatture.tel ? `\n☎ Ufficio fatture: ${c.fatture.tel.replace('+39', '')}${c.fatture.resp ? ' (' + c.fatture.resp + ')' : ''}` : '') +
      `\nPunteggio ${Math.round(c.punteggio)} · ${c.canale} · ANAC ${c.anac}`;
    return this.mandaWa(t);
  },
  // invio con il collegamento WhatsApp di VinS (ponte): prima mostra testo e destinatario, parte solo con «Invia»
  // ---- destinatario: predefinito 3779610657, recenti (ultimi 8) e rubrica/chat WhatsApp/referenti dei Comuni
  recenti(){ try { return JSON.parse(localStorage.getItem('vz-recenti') || '[]'); } catch(e){ return []; } },
  ricorda(n, nome){ const r = this.recenti().filter(x => x.numero !== n); r.unshift({numero:n, nome:nome || ''}); localStorage.setItem('vz-recenti', JSON.stringify(r.slice(0, 8))); localStorage.setItem('vz-wa', n); },
  async campoDestinatario(){
    if(!this._dest) this._dest = ((await API.get('/realized/destinatari').catch(() => ({}))) || {}).destinatari || [];
    const base = [{numero:'3779610657', nome:'Il mio numero'}], rec = this.recenti(), att = localStorage.getItem('vz-wa') || '3779610657';
    const chip = x => `<button class="b piccolo fantasma" onclick="document.getElementById('wa-num').value='${x.numero}'">${this.esc(x.nome || x.numero)}</button>`;
    return `<div style="margin:6px 0"><label><b>A:</b> <input id="wa-num" list="wa-lista" value="${this.esc(att)}" style="width:230px" placeholder="numero o cerca in rubrica"></label>
      <datalist id="wa-lista">${[...base, ...rec, ...this._dest].map(x => `<option value="${x.numero}">${this.esc((x.nome || '') + (x.fonte ? ' · ' + x.fonte : ''))}</option>`).join('')}</datalist>
      <div style="margin-top:4px">${base.map(chip).join(' ')} ${rec.length ? '<small>Recenti:</small> ' + rec.map(chip).join(' ') : ''}</div></div>`;
  },
  numeroScelto(){
    let n = (document.getElementById('wa-num').value || '').replace(/[^\d]/g, ''); if(n.startsWith('39') && n.length > 10) n = n.slice(2);
    const x = [...this.recenti(), ...(this._dest || [])].find(y => y.numero === n); this.ricorda(n, x ? x.nome : (n === '3779610657' ? 'Il mio numero' : ''));
    return '39' + n;
  },
  async mandaWa(testo){
    if(this.mappa) this.mappa.closePopup();
    modale(`<h3>📲 Inviare su WhatsApp?</h3><p>Da: WhatsApp collegato a VinS</p>${await this.campoDestinatario()}
      <pre style="white-space:pre-wrap;background:#f3f4f6;padding:8px;border-radius:8px;max-height:45vh;overflow:auto;font-size:12.5px">${this.esc(testo)}</pre>
      <div class="azioni"><button class="b primario" id="wa-ok">Invia</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div><p id="wa-esito" class="nota"></p>`);
    document.getElementById('wa-ok').onclick = async () => {
      const n = this.numeroScelto(), e = document.getElementById('wa-esito'); e.textContent = 'Invio a +' + n + '…';
      const r = await API.post('/realized/wa/invia', {numero: n, testo}).catch(() => ({errore: 'VinS non raggiungibile'}));
      e.innerHTML = r.errore ? '✗ ' + this.esc(r.errore) + ` · <a target="_blank" href="https://wa.me/${n}?text=${encodeURIComponent(testo)}">apri in WhatsApp</a>` : '✓ Inviato su WhatsApp a +' + n;
      if(!r.errore) setTimeout(chiudiModale, 1200);
    };
  },
  // percorso (navigatore dalla posizione attuale) + scheda PDF del Comune, con il WhatsApp collegato a VinS; parte solo con «Invia»
  async inviaPercorsoScheda(ipa){
    if(this.mappa) this.mappa.closePopup();
    const c = this.D.comuni.find(x => x.ipa === ipa) || {}, v = (this.ultimiVicini && this.ultimiVicini.comuni.find(x => x.ipa === ipa)) || {}, f = c.fatture || {};
    const testo = `🚗 Comune di ${c.nome} (${c.prov}) · punteggio ${Math.round(c.punteggio)}` + (v.minuti ? `\n${v.minuti} min · ${v.km} km da ${this.ultimiVicini.da}` : '') +
      `\n▶ Avvia il navigatore: ${this.linkNav(c)}\n☎ Centralino: ${c.centralino ? c.centralino.replace('+39', '') : '—'}` +
      (f.tel ? `\n☎ Ufficio fatture: ${f.tel.replace('+39', '')}${f.resp ? ' (' + f.resp + ')' : ''}` : '') + `\n📄 In allegato la scheda del Comune (PDF).`;
    modale(`<h3>📲 Percorso + scheda PDF su WhatsApp?</h3><p>Da: WhatsApp collegato a VinS · allegato: scheda PDF di ${this.esc(c.nome)}
      (<a target="_blank" href="/api/realized/scheda-pdf?ipa=${ipa}">vedi il PDF</a>)</p>${await this.campoDestinatario()}
      <pre style="white-space:pre-wrap;background:#f3f4f6;padding:8px;border-radius:8px;font-size:12.5px">${this.esc(testo)}</pre>
      <div class="azioni"><button class="b primario" id="wa-ok">Invia</button><button class="b fantasma" onclick="chiudiModale()">Annulla</button></div><p id="wa-esito" class="nota"></p>`);
    document.getElementById('wa-ok').onclick = async () => {
      const n = this.numeroScelto(), e = document.getElementById('wa-esito'); e.textContent = 'Preparo il PDF e invio a +' + n + '…';
      const r = await API.post('/realized/wa/percorso-scheda', {ipa, numero: n, testo}).catch(() => ({errore: 'VinS non raggiungibile'}));
      e.textContent = r.errore ? '✗ ' + r.errore : '✓ Inviati percorso e scheda PDF a +' + n; if(!r.errore) setTimeout(chiudiModale, 1500);
    };
  },
  inviaVicini(){
    let n = (document.getElementById('vz-num').value || '').replace(/[^\d+]/g, '').replace(/^\+/, '');
    if(!n){ alert('Scrivi il numero'); return; }
    localStorage.setItem('vz-wa', n); if(!n.startsWith('39') || n.length <= 10) n = '39' + n.replace(/^0+/, '').replace(/^39(?=\d{10})/, '');
    localStorage.setItem('vz-wa', n); return this.mandaWa(this.testoVicini());
  },
  urlHttps(){ return 'https://macbook-air-di-vincenzo.tail3c1ed9.ts.net:9443/' + location.hash; },
  avvisoHttps(){ return window.isSecureContext ? '' : ` Dal telefono il GPS funziona solo dall’indirizzo https: <a href="${this.urlHttps()}"><b>apri la versione https</b></a>.`; },
  posizione(){
    if(!navigator.geolocation) return avviso('Posizione non disponibile su questo dispositivo', 'err');
    navigator.geolocation.getCurrentPosition(p => {
      this.pos = {lat:p.coords.latitude, lng:p.coords.longitude}; L.circleMarker([this.pos.lat, this.pos.lng], {radius:8, color:'#dc2626', fillOpacity:1}).addTo(this.livGiro).bindPopup('Sei qui');
      this.mappa.setView([this.pos.lat, this.pos.lng], 11);
      const v = this.visibili().map(c => Object.assign({d:this.km(this.pos, c)}, c)).filter(c => c.d <= 15).sort((a, b) => b.punteggio - a.punteggio);
      document.getElementById('mc-vicini').innerHTML = `<div class="box"><h3>📍 Comuni entro 15 km (${v.length})</h3><table style="width:100%;font-size:12.5px">${v.map(c => `<tr><td><b>${this.esc(c.nome)}</b></td><td>${c.d.toFixed(1)} km</td><td>${c.punteggio} pt</td><td>${this.esc(c.fase.replace('_', ' '))}</td><td>${c.mancanti ? '❓' + c.mancanti : ''}</td>
        <td><a class="b piccolo" target="_blank" href="https://www.google.com/maps/dir/?api=1&destination=${c.lat},${c.lng}">🧭</a> <button class="b piccolo" onclick="MappaComuni.aggiungiGiro('${c.id}')">+ Giro</button></td></tr>`).join('')}</table></div>`;
    }, e => { avviso(window.isSecureContext ? 'Permesso di posizione negato' : 'Il GPS richiede l’indirizzo https: ' + this.urlHttps(), 'err'); if(!window.isSecureContext && confirm('Apro la versione https (necessaria per il GPS)?')) location.href = this.urlHttps(); }, {enableHighAccuracy:true, timeout:15000});
  },

  /* ---------- giro del giorno (≤ 9) ---------- */
  aggiungiGiro(id){ if(this.giro.includes(id)) return; if(this.giro.length >= 9) return avviso('Al massimo 9 Comuni per giro', 'err'); this.giro.push(id); this.disegnaGiro(); avviso('Aggiunto al giro', 'ok'); },
  disegnaGiro(r){
    const el = document.getElementById('mc-giro'); if(!el) return; const C = id => this.D.comuni.find(c => c.id === id);
    el.innerHTML = (this.giro.length ? this.giro.map((id, i) => `<div>${i + 1}. ${this.esc(C(id).nome)} <a href="#" onclick="MappaComuni.giro.splice(${i},1);MappaComuni.disegnaGiro();return false">✕</a></div>`).join('') : '<p class="cl-origine">Aggiungi i Comuni dalla mappa con «+ Giro».</p>')
      + (this.giro.length ? `<div class="azioni"><label><input type="checkbox" id="mc-rit" checked> ritorno</label><button class="b primario" onclick="MappaComuni.ottimizza()">Ordine migliore</button><button class="b fantasma" onclick="MappaComuni.giro=[];MappaComuni.disegnaGiro()">Svuota</button></div>` : '')
      + (r ? `<p><b>${r.minutiTotali} min · ${r.kmTotali} km</b> <small class="cl-origine">(${this.esc(r.fonte)}; nell'ordine inserito ${r.minutiOrdineInserito} min)</small></p><ol>${r.tappe.map(t => `<li>${this.esc(t.nome)}</li>`).join('')}</ol>
        <div class="azioni"><a class="b primario" href="${r.link}" target="_blank">🧭 Apri in Google Maps</a></div>` : '');
  },
  async ottimizza(){
    const p = this.D.partenza, r = await API.post('/itinerario', {tappe:this.giro, partenza:{lat:p.lat, lng:p.lng, nome:p.nome}, ritorno:document.getElementById('mc-rit').checked, modo:'DRIVE'});
    if(r.errore) return avviso(r.errore, 'err');
    this.livGiro.clearLayers(); L.polyline([[p.lat, p.lng], ...r.tappe.map(t => [t.lat, t.lng])], {color:'#dc2626', weight:4}).addTo(this.livGiro); this.disegnaGiro(r);
  },

  /* ---------- giri settimanali per mezze giornate ---------- */
  disegnaSett(){
    const el = document.getElementById('mc-sett'); if(!el) return;
    const lun = new Date(); lun.setDate(lun.getDate() + ((8 - lun.getDay()) % 7 || 7));
    el.innerHTML = `<div class="azioni" style="flex-wrap:wrap"><label>Settimana dal <input type="date" id="ms-da" value="${lun.toISOString().slice(0, 10)}"></label>
      <span>Giorni in esterna: ${['Lun', 'Mar', 'Mer', 'Gio', 'Ven'].map((g, i) => `<label><input type="checkbox" class="ms-g" value="${i}" ${[2, 4].includes(i) ? 'checked' : ''}>${g}</label>`).join(' ')}</span>
      <label><input type="checkbox" id="ms-pom"> anche il pomeriggio (solo mar/gio)</label>
      <label>Appuntamenti per mezza giornata <input type="number" id="ms-min" value="3" style="width:46px">–<input type="number" id="ms-max" value="5" style="width:46px"></label>
      <label>Incontro <input type="number" id="ms-dur" value="45" style="width:50px"> min</label>
      <label>Raggio zona <input type="number" id="ms-rag" value="20" style="width:50px"> km</label>
      <label>Comuni <select id="ms-cand"><option value="mie">miei e non assegnati</option><option value="tutti">tutti</option></select></label>
      <button class="b primario" onclick="MappaComuni.pianifica()">Proponi i giri</button></div><div id="ms-ris"></div>`;
  },
  pianifica(){
    const g = id => document.getElementById(id), giorni = [...document.querySelectorAll('.ms-g:checked')].map(x => +x.value), mn = +g('ms-min').value, mx = +g('ms-max').value, dur = +g('ms-dur').value, rag = +g('ms-rag').value;
    if(!giorni.length) return avviso('Scegli almeno un giorno in esterna', 'err');
    const slot = []; const da = new Date(g('ms-da').value);
    giorni.forEach(i => { const d = new Date(da); d.setDate(da.getDate() + i); const iso = d.toISOString().slice(0, 10), nome = ['Lunedì', 'Martedì', 'Mercoledì', 'Giovedì', 'Venerdì'][i];
      slot.push({data:iso, nome, parte:'mattina', inizio:'09:30', fine:'13:00'}); if(g('ms-pom').checked && [1, 3].includes(i)) slot.push({data:iso, nome, parte:'pomeriggio', inizio:'15:00', fine:'17:30'}); });
    let cand = this.visibili().filter(c => !['attivo', 'scartato'].includes(c.fase) && (g('ms-cand').value === 'tutti' || !c.assegnato || c.assegnato === 'Vincenzo Vignola')).sort((a, b) => b.punteggio - a.punteggio);
    const p = this.D.partenza, piani = [];
    for(const s of slot){
      if(!cand.length) break;
      const seme = cand[0]; let grp = [seme], resto = cand.slice(1);
      while(grp.length < mx){
        const vic = resto.map(c => ({c, d:Math.min(...grp.map(x => this.km(x, c)))})).filter(x => x.d <= rag).sort((a, b) => (a.d - b.d) || (b.c.punteggio - a.c.punteggio))[0];
        if(!vic) break; grp.push(vic.c); resto = resto.filter(c => c !== vic.c);
      }
      const fineMin = +s.fine.split(':')[0] * 60 + +s.fine.split(':')[1], [h, m] = s.inizio.split(':').map(Number);
      const calcola = G => { const ord = [], da0 = [...G]; let cur = p; while(da0.length){ da0.sort((a, b) => this.km(cur, a) - this.km(cur, b)); cur = da0.shift(); ord.push(cur); }
        let t = h * 60 + m + Math.round(this.km(p, ord[0]) * 1.3 / 50 * 60);
        const tappe = ord.map((c, i) => { if(i) t += dur + Math.round(this.km(ord[i - 1], c) * 1.3 / 45 * 60) + 10; return {id:c.id, ipa:c.ipa, nome:c.nome, ora:`${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`, punteggio:c.punteggio}; });
        return {ord, tappe, fine:t + dur}; };
      let ris = calcola(grp);
      while(ris.fine > fineMin && grp.length > 1){ const via = [...grp].slice(1).sort((a, b) => a.punteggio - b.punteggio)[0]; grp = grp.filter(c => c !== via); ris = calcola(grp); }
      const ord = ris.ord, tappe = ris.tappe;
      const kmTot = (ord.reduce((t, c, i) => t + this.km(i ? ord[i - 1] : p, c), 0) + this.km(ord[ord.length - 1], p)) * 1.3;
      piani.push(Object.assign({}, s, {tappe, km:Math.round(kmTot), ok:tappe.length >= mn, sfora:ris.fine > fineMin}));
      cand = cand.filter(c => !grp.includes(c));
    }
    this.piani = piani;
    const link = s => `https://www.google.com/maps/dir/?api=1&origin=${p.lat},${p.lng}&destination=${p.lat},${p.lng}&travelmode=driving&waypoints=${encodeURIComponent(s.tappe.map(t => { const c = this.D.comuni.find(x => x.id === t.id); return c.lat + ',' + c.lng; }).join('|'))}`;
    document.getElementById('ms-ris').innerHTML = piani.map((s, i) => `<div class="box" style="margin:6px 0"><b>${s.nome} ${s.data.split('-').reverse().join('/')} · ${s.parte}</b> · ${s.tappe.length} Comuni · ~${s.km} km
        ${!s.ok ? `<span class="cl-avv"> ⚠ meno di ${mn} appuntamenti nell’orario: zona lontana dalla sede, valutare un’uscita dedicata o un giro più vicino</span>` : ''}${s.sfora ? '<span class="cl-avv"> ⚠ sfora l’orario: togliere un Comune</span>' : ''}
        <ol>${s.tappe.map(t => `<li>${t.ora} ${this.esc(t.nome)} <small>(${t.punteggio} pt)</small></li>`).join('')}</ol>
        <div class="azioni"><a class="b piccolo" href="${link(s)}" target="_blank">🧭 Google Maps</a><button class="b piccolo" onclick="MappaComuni.giro=MappaComuni.piani[${i}].tappe.map(t=>t.id).slice(0,9);MappaComuni.disegnaGiro();MappaComuni.ottimizza()">Ottimizza con i tempi reali</button></div></div>`).join('')
      + (piani.length ? `<div class="azioni"><button class="b primario" onclick="MappaComuni.salvaPiani()">📅 Metti in calendario come «appuntamenti da fissare»</button></div>` : '<p class="cl-origine">Nessun Comune candidato con questi filtri.</p>');
  },
  async salvaPiani(){
    await Agenda.carica();
    for(const s of this.piani) for(const t of s.tappe)
      Agenda.dati.voci.push({id:'giro' + Date.now() + Math.random().toString(36).slice(2, 6), t:`🤝 ${t.nome} · incontro da fissare`, area:'Uffici comunali', q:1, tipo:'una', data:s.data, ora:t.ora, durata:+document.getElementById('ms-dur').value, avviso:30,
        nota:`Giro ${s.nome} ${s.parte} · telefonare per fissare l’appuntamento (tecnico + ragioneria) · Mappa dei Comuni`, comune:t.ipa});
    await Agenda.salva();
    const G = (await API.get('/realized/dati?f=giri')) || {}; delete G.errore; G[new Date().toISOString()] = this.piani; await API.post('/realized/dati', {f:'giri', dati:G});
    avviso('Giri salvati e messi in calendario', 'ok');
  },
  // 26/11/2026: elenco dei Comuni visualizzati sulla mappa, colonne ordinabili (clic = crescente, di nuovo = decrescente)
  ordEl: {k:'punteggio', dir:-1},
  COL_EL: [['nome','Comune'],['prov','Prov.'],['abitanti','Abitanti'],['punteggio','Punteggio'],['spesa24','Spesa energia 2024'],['sp25','Spesa 2025'],['sp26','Spesa 2026 (a oggi)'],['var26','2026 vs 2025 (media 12 mesi)'],['acq','Acquisto'],['finT','Stato finanziario'],['fornitore','Fornitori energia'],['fase','Fase']],
  valEl(c, k){
    if(k === 'acq'){ const a = c.stAcq || {}; return a.salv === 'confermata' ? 'Salvaguardia confermata' : a.salv === 'probabile' ? 'Salvaguardia probabile' : a.consip === 'attuale' ? 'Consip attuale' : a.consip === 'passato' ? 'Consip passato' : (a.parziale ? 'Dati parziali' : 'Né Consip né salvaguardia'); }
    if(k === 'finT') return (this.NOME_FIN || {})[this.catFin(c)] || '';
    if(k === 'sp26') return +((c.sp26 || {}).tot) || 0;
    if(k === 'var26'){ const m = (c.sp26 || {}).mesi, t = (c.sp26 || {}).tot, a = +((c.spese || {})['2025']) || 0; return (m && a) ? Math.round((t / m * 12 / a - 1) * 1000) / 10 : ''; }
    if(k === 'fornitore') return (c.fornitori || []).map(f => f.nome).join(' · ') || c.fornitore || '';
    if(k === 'sp25') return +((c.spese || {})['2025']) || 0;
    if(['abitanti','punteggio','spesa24'].includes(k)) return +c[k] || 0;
    return c[k] == null ? '' : c[k];
  },
  ordinaEl(k){ this.ordEl = {k, dir: this.ordEl.k === k ? -this.ordEl.dir : (['nome','prov','acq','finT','fornitore','fase'].includes(k) ? 1 : -1)}; this.disegnaElenco(this.visibili()); },
  disegnaElenco(V){
    const box = document.getElementById('mc-elenco'); if(!box) return;
    const {k, dir} = this.ordEl, num = x => typeof x === 'number';
    const L = [...V].sort((a, b) => { const x = this.valEl(a, k), y = this.valEl(b, k); return (num(x) && num(y) ? x - y : String(x).localeCompare(String(y), 'it')) * dir; });
    const eur = v => v ? Math.round(v).toLocaleString('it-IT') + ' €' : '';
    const dx = ['abitanti','punteggio','spesa24','sp25','sp26','var26'];
    const cella = (c, kk) => { const v = this.valEl(c, kk); if(kk === 'var26') return v === '' ? '' : `<b style="color:${v > 0 ? '#dc2626' : '#16a34a'}">${v > 0 ? '+' : ''}${v.toFixed(1)}%</b>`; return ['spesa24','sp25','sp26'].includes(kk) ? eur(v) : kk === 'abitanti' ? (v ? (+v).toLocaleString('it-IT') : '') : this.esc(String(v).replace('_', ' ')); };
    box.innerHTML = `<div class="box"><h3>📋 Elenco dei Comuni sulla mappa (${L.length}) <small class="cl-origine">· clic sull’intestazione per ordinare ▲ crescente / ▼ decrescente · clic sul nome per la scheda</small></h3>
      <div style="max-height:70vh;overflow:auto"><table style="width:100%;font-size:12.5px;border-collapse:collapse">
      <thead style="position:sticky;top:0;background:#1f4e78;color:#fff"><tr>${this.COL_EL.map(([kk, t]) => `<th style="padding:5px 6px;text-align:${dx.includes(kk) ? 'right' : 'left'};cursor:pointer;white-space:nowrap" onclick="MappaComuni.ordinaEl('${kk}')">${t}${kk === k ? (dir > 0 ? ' ▲' : ' ▼') : ' ⇅'}</th>`).join('')}</tr></thead>
      <tbody>${L.map((c, i) => `<tr style="background:${i % 2 ? '#f8fafc' : '#fff'}">${this.COL_EL.map(([kk]) => kk === 'nome' ? `<td style="padding:3px 6px"><a href="#" onclick="MappaComuni.apriScheda(MappaComuni.D.comuni.find(x=>x.ipa==='${c.ipa}'));return false"><b>${this.esc(c.nome)}</b></a></td>` : `<td style="padding:3px 6px;${dx.includes(kk) ? 'text-align:right' : ''}">${cella(c, kk)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></div>`;
  },
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  @keyframes mcEvidPulse { 0%,100%{ filter:drop-shadow(0 0 1px rgba(250,204,21,.9)); transform:scale(1); } 50%{ filter:drop-shadow(0 0 9px rgba(250,204,21,.95)); transform:scale(1.1); } }
  .mc-evid{ animation: mcEvidPulse 1.2s ease-in-out infinite; }
  `;
  document.head.appendChild(st);
})();
