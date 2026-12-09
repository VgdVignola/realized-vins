/* VinS · ⚡ Preventivatore rapido (v3.88.0, 29/10/2026) — dentro Pratiche › Preventivo.
   Voci di lavorazione di gestionale (macrofase › fase) × quantità per sezione (prospetti, piani, altro) → prezzi subito.
   Prezzi: media €/u delle pratiche presentate (dati/prezzario/motore.json, /api/motore-prezzi), mai la formula di Albert.
   «Da dimensionamento»: ml/mq/n/% degrado → quantità delle fasi del caso studio scelto (stesse formule del Dimensionatore).
   Calcolo nel browser, aggiornato mentre si scrive; si salva da solo in preventivo.rapido (senza ridisegnare la pagina). Sola lettura di Albert. */
const Rapido = {
  M:null, C:null, R:null, idx:{}, t:null,
  K(s){ return String(s || '').toUpperCase().split(/\s+/).join(' ').trim(); },
  eu(n){ return (Math.round((+n || 0) * 100) / 100).toLocaleString('it-IT', {minimumFractionDigits:2, maximumFractionDigits:2}) + ' €'; },
  num(n){ return (Math.round((+n || 0) * 100) / 100).toLocaleString('it-IT'); },
  async carica(){
    if(!this.M){ try { this.M = await API.get('/motore-prezzi'); } catch(e){ this.M = {fasi:{}}; }
      this.idx = {}; Object.entries(this.M.fasi || {}).forEach(([k, v]) => { this.idx[this.K(k)] = v; }); }
    if(!this.C){ try { this.C = await API.get('/casi-studio'); } catch(e){ this.C = {casi:[], misure:{}}; } }
  },
  stato(){ const r = ((Sopralluoghi.sp || {}).preventivo || {}).rapido; return r && r.sezioni ? JSON.parse(JSON.stringify(r)) : {sezioni:[{id:'s1', nome:'Totale'}], righe:[], sconto:''}; },
  async monta(){
    const el = document.getElementById('rapido-box'); if(!el || !Sopralluoghi.sp) return;
    await this.carica(); this.R = this.stato(); this.disegna();
  },
  val(s){   // espressione: 12*3,2 · 15 x 4 · 38+38+20
    s = String(s || '').trim().toLowerCase().replace(/,/g, '.').replace(/×|x/g, '*'); if(!s) return 0;
    if(!/^[0-9+\-*/().\s]+$/.test(s)) return NaN;
    try { const v = Function('return (' + s + ')')(); return isFinite(v) && v >= 0 ? v : NaN; } catch(e){ return NaN; }
  },
  info(r){ return this.idx[this.K(r.k)] || null; },
  prezzo(r){ const o = String(r.prezzo || '').replace(',', '.'); if(o !== '' && !isNaN(+o)) return +o; const i = this.info(r); return i && i.prezzo != null ? i.prezzo : null; },
  calcola(){
    const R = this.R, sez = R.sezioni, righe = R.righe.map(r => {
      const q = sez.map(s => this.val((r.q || {})[s.id])), qt = q.reduce((a, x) => a + (isNaN(x) ? 0 : x), 0), p = this.prezzo(r), i = this.info(r);
      return {r, q, qt, p, e: p != null ? qt * p : 0, c: i && i.costoMedio != null ? qt * i.costoMedio : null, i};
    });
    const perSez = sez.map((s, j) => righe.reduce((a, x) => a + (x.p != null && !isNaN(x.q[j]) ? x.q[j] * x.p : 0), 0));
    const tot = righe.reduce((a, x) => a + x.e, 0), sc = Math.max(0, Math.min(100, +String(R.sconto || '').replace(',', '.') || 0));
    const netto = tot * (1 - sc / 100), conCosto = righe.filter(x => x.c != null && x.e > 0), costo = conCosto.reduce((a, x) => a + x.c, 0), ric = conCosto.reduce((a, x) => a + x.e, 0);
    const mlc = ric ? 1 - costo / (ric * (1 - sc / 100)) : null;
    const all = righe.filter(x => /^ALLESTIMENTO/i.test(x.i ? x.i.macrofase : x.r.k)), zone = Math.max(1, sez.filter((s, j) => all.some(x => x.q[j] > 0)).length);
    return {righe, perSez, tot, sc, netto, mlc, copertura: ric && tot ? ric / tot : 0, all: all.reduce((a, x) => a + x.e, 0), zone};
  },
  badge(i){ if(!i) return '<span title="voce non nel catalogo letto: prezzo da inserire" style="color:#b91c1c">●</span>';
    const c = {verde:'#15803d', giallo:'#b45309', rosso:'#b91c1c'}[i.affidabilita] || '#64748b';
    return `<span style="color:${c}" title="${U.esc(i.fonte)} · n=${i.n}${i.media != null ? ' · media ' + this.eu(i.media) : ''}${i.p25 != null ? ' · forbice ' + this.eu(i.p25) + ' – ' + this.eu(i.p75) : ''}">●</span>`; },
  disegna(){
    const el = document.getElementById('rapido-box'); if(!el) return;
    const R = this.R, c = this.calcola(), fasi = Object.values(this.M.fasi || {}).sort((a, b) => (a.macrofase + a.fase).localeCompare(b.macrofase + b.fase, 'it'));
    const macro = [...new Set(fasi.map(f => f.macrofase))];
    el.innerHTML = `<div class="rp">
      <div class="rp-barra">
        <label>Aggiungi voce <input list="rp-fasi" id="rp-nuova" placeholder="cerca una voce di gestionale…" onchange="Rapido.aggiungi(this.value);this.value=''"></label>
        <datalist id="rp-fasi">${fasi.map(f => `<option value="${U.esc(f.macrofase + ' › ' + f.fase)}">`).join('')}</datalist>
        <label>oppure le voci abituali di <select onchange="Rapido.abituali(this.value);this.value=''"><option value="">scegli una macrofase…</option>${macro.map(m => `<option>${U.esc(m)}</option>`).join('')}</select></label>
        <span class="rp-sez"><b>Sezioni</b> ${R.sezioni.map((s, j) => `<span class="sp-chip">${U.esc(s.nome)}${R.sezioni.length > 1 ? ` <a href="#" onclick="Rapido.togliSezione(${j});return false" title="Toglie la sezione">✕</a>` : ''}</span>`).join('')}
          <button class="b piccolo" onclick="Rapido.nuovaSezione('Prospetto')">+ Prospetto</button><button class="b piccolo" onclick="Rapido.nuovaSezione('Piano')">+ Piano</button><button class="b piccolo" onclick="Rapido.nuovaSezione('')">+ Altro…</button></span>
      </div>
      ${this.pannelloDim()}
      ${R.righe.length ? `<div class="rp-scroll"><table class="tabdati rp-tab"><thead><tr><th>Voce gestionale</th><th>UM</th><th>€/u</th>
        ${R.sezioni.map((s, j) => `<th><input class="rp-nome" value="${U.esc(s.nome)}" onchange="Rapido.rinomina(${j},this.value)" title="Nome sezione (prospetto, piano, altro)"></th>`).join('')}
        <th>Q.tà</th><th>Totale</th><th></th></tr></thead><tbody>
        ${c.righe.map((x, i) => `<tr><td><small class="cl-origine">${U.esc(x.i ? x.i.macrofase : '')}</small><br>${U.esc(x.i ? x.i.fase : x.r.k)} ${this.badge(x.i)}</td>
          <td>${U.esc(x.i ? x.i.um : '')}</td>
          <td><input class="rp-p" value="${U.esc(x.r.prezzo !== undefined && x.r.prezzo !== '' ? x.r.prezzo : (x.p != null ? Math.round(x.p * 100) / 100 : ''))}" placeholder="manca" onchange="Rapido.prezzoRiga(${i},this.value)" title="Media delle pratiche presentate; scrivi un valore per cambiarlo, svuota per tornare alla media"></td>
          ${R.sezioni.map((s, j) => `<td><input class="rp-q ${isNaN(x.q[j]) ? 'rp-err' : ''}" value="${U.esc((x.r.q || {})[s.id] || '')}" placeholder="0" oninput="Rapido.cella(${i},'${s.id}',this)"></td>`).join('')}
          <td class="num" id="rp-qt-${i}">${this.num(x.qt)}</td><td class="num" id="rp-e-${i}"><b>${x.p != null ? this.eu(x.e) : '—'}</b></td>
          <td><a href="#" onclick="Rapido.togliRiga(${i});return false" title="Toglie la voce">✕</a></td></tr>`).join('')}
        </tbody><tfoot><tr><td colspan="3"><b>Totale per sezione</b></td>${c.perSez.map((v, j) => `<td class="num" id="rp-s-${j}"><b>${this.eu(v)}</b></td>`).join('')}<td></td><td class="num" id="rp-tot"><b>${this.eu(c.tot)}</b></td><td></td></tr></tfoot></table></div>
        <div class="rp-riep" id="rp-riep">${this.riepilogo(c)}</div>
        <div class="azioni"><button class="b piccolo" onclick="Rapido.copiaAlbert()" title="Copia le righe nell'ordine di gestionale: macrofase › fase, UM, quantità, importo e netto (× 1,03 ÷ 1,0918)">📋 Copia per gestionale</button>
          <small class="cl-origine">Prezzi: media delle pratiche presentate · ● verde 5 o più casi, giallo 3-4, rosso meno di 3 · il salvataggio su gestionale lo premi sempre tu.</small></div>`
        : '<p class="cl-origine">Aggiungi le voci di gestionale o usa «Da dimensionamento»: scrivi le quantità (anche espressioni come 12*3,2 o 38+38+20) e il prezzo compare subito.</p>'}
    </div>`;
  },
  riepilogo(c){
    const cont = [];
    cont.push(c.all >= 800 * c.zone ? ['ok', `Allestimento ${this.eu(c.all)} ≥ ${this.eu(800 * c.zone)} (800 € per zona, ${c.zone} zon${c.zone === 1 ? 'a' : 'e'})`] : ['no', `Allestimento ${this.eu(c.all)} sotto ${this.eu(800 * c.zone)}: aggiungi le voci dell’allestimento (ancoraggi, pulizia, mantovana, reti)`]);
    cont.push(c.mlc == null ? ['no', 'Costi non disponibili per queste voci: marginalità (≥55%) da verificare su gestionale'] : c.mlc >= 0.55 ? ['ok', `Marginalità ${(c.mlc * 100).toFixed(1)}% ≥ 55%${c.copertura < .9 ? ' (calcolata sul ' + Math.round(c.copertura * 100) + '% delle voci)' : ''}`] : ['no', `Marginalità ${(c.mlc * 100).toFixed(1)}% sotto il 55%`]);
    cont.push(c.netto > 50000 ? ['no', 'Oltre 50.000 €: valutazione con l’Area Manager e RSPP'] : c.netto > 20000 ? ['no', 'Oltre 20.000 €: contratto d’appalto M-COM-5 e SAL intermedio'] : ['ok', 'Sotto 20.000 €: conferma d’ordine M-COM-4']);
    this._ctrl = cont.map(([k, x]) => `<div class="${k === 'ok' ? 'sem-verde' : 'sem-rosso'}">${k === 'ok' ? '✓' : '✕'} ${U.esc(x)}</div>`).join('');
    return `<div class="rp-tot"><span>Totale lavori <b id="rp-lav">${this.eu(c.tot)}</b></span>
      <label>sconto % <input class="rp-sc" value="${U.esc(this.R.sconto || '')}" placeholder="0" oninput="Rapido.sconto(this.value)"></label>
      <span>Totale offerta <b id="rp-off">${this.eu(c.netto)}</b></span></div><div class="rp-ctrl" id="rp-ctrl">${this._ctrl}</div>`;
  },
  /* aggiornamento al volo: niente ridisegno, il cursore resta nella cella */
  ritocca(){
    const c = this.calcola();
    c.righe.forEach((x, i) => { const a = document.getElementById('rp-qt-' + i), b = document.getElementById('rp-e-' + i); if(a) a.textContent = this.num(x.qt); if(b) b.innerHTML = '<b>' + (x.p != null ? this.eu(x.e) : '—') + '</b>'; });
    c.perSez.forEach((v, j) => { const e = document.getElementById('rp-s-' + j); if(e) e.innerHTML = '<b>' + this.eu(v) + '</b>'; });
    const t = document.getElementById('rp-tot'); if(t) t.innerHTML = '<b>' + this.eu(c.tot) + '</b>';
    if(document.getElementById('rp-riep')){ this.riepilogo(c); const l = document.getElementById('rp-lav'), o = document.getElementById('rp-off'), k = document.getElementById('rp-ctrl');
      if(l) l.textContent = this.eu(c.tot); if(o) o.textContent = this.eu(c.netto); if(k) k.innerHTML = this._ctrl; }
    document.querySelectorAll('.rp-q').forEach(x => x.classList.toggle('rp-err', isNaN(this.val(x.value))));
  },
  salva(){
    clearTimeout(this.t);
    this.t = setTimeout(async () => {
      const sp = Sopralluoghi.sp; if(!sp) return;
      const pv = Sopralluoghi.pvCopia(); pv.rapido = this.R;
      const r = await API.post('/sopralluogo/modifica', {id:sp.id, preventivo:pv}).catch(() => ({errore:'non salvato'}));
      if(r.errore) return avviso(r.errore, 'err');
      sp.preventivo = Object.assign({}, sp.preventivo || {}, {rapido:JSON.parse(JSON.stringify(this.R))});
    }, 700);
  },
  cella(i, sid, input){ const r = this.R.righe[i]; r.q = r.q || {}; r.q[sid] = input.value; this.ritocca(); this.salva(); },
  sconto(v){ this.R.sconto = v; this.ritocca(); this.salva(); },
  prezzoRiga(i, v){ this.R.righe[i].prezzo = String(v).trim(); this.disegna(); this.salva(); },
  aggiungi(k){ k = String(k || '').trim(); if(!k) return; if(this.R.righe.some(r => this.K(r.k) === this.K(k))) return avviso('Voce già presente', 'err');
    const i = this.idx[this.K(k)]; this.R.righe.push({k: i ? i.macrofase + ' › ' + i.fase : k, q:{}, prezzo:''}); this.disegna(); this.salva(); },
  abituali(m){ if(!m) return; Object.values(this.M.fasi).filter(f => f.macrofase === m && f.n >= 5).sort((a, b) => b.n - a.n)
      .forEach(f => { const k = f.macrofase + ' › ' + f.fase; if(!this.R.righe.some(r => this.K(r.k) === this.K(k))) this.R.righe.push({k, q:{}, prezzo:''}); });
    this.disegna(); this.salva(); },
  togliRiga(i){ this.R.righe.splice(i, 1); this.disegna(); this.salva(); },
  nuovaSezione(tipo){
    let nome = tipo; if(!tipo){ nome = prompt('Nome della sezione (es. cortile, vano scale, copertura):'); if(!nome) return; }
    else { const n = this.R.sezioni.filter(s => s.nome.startsWith(tipo)).length; nome = tipo + ' ' + (tipo === 'Prospetto' ? String.fromCharCode(65 + n) : n); }
    if(this.R.sezioni.length === 1 && this.R.sezioni[0].nome === 'Totale' && !this.R.righe.some(r => (r.q || {})[this.R.sezioni[0].id])) this.R.sezioni[0].nome = nome.startsWith('Piano') ? 'Piano T' : nome;
    else this.R.sezioni.push({id:'s' + Date.now().toString(36), nome});
    this.disegna(); this.salva(); },
  rinomina(j, v){ this.R.sezioni[j].nome = v.trim() || this.R.sezioni[j].nome; this.salva(); },
  togliSezione(j){ if(!confirm('Togliere la sezione «' + this.R.sezioni[j].nome + '» e le sue quantità?')) return; const id = this.R.sezioni[j].id; this.R.sezioni.splice(j, 1); this.R.righe.forEach(r => { if(r.q) delete r.q[id]; }); this.disegna(); this.salva(); },
  /* ---- da dimensionamento: ml/mq/n/% degrado → quantità delle fasi del caso studio */
  dim:{caso:'', liv:'RF', bio:false, sez:'', mis:{}},
  pannelloDim(){
    const C = this.C || {casi:[]}, d = this.dim, caso = C.casi.find(x => x.id === d.caso);
    return `<details class="rp-dim" ${d.caso ? 'open' : ''}><summary>📐 Da dimensionamento (ml · mq · n · % degrado)</summary><div class="rp-dimc">
      <label>Intervento <select onchange="Rapido.dimCaso(this.value)"><option value="">scegli…</option>${C.casi.map(x => `<option value="${x.id}" ${x.id === d.caso ? 'selected' : ''}>${U.esc(x.nome)}</option>`).join('')}</select></label>
      ${caso ? `<label>Livello <select onchange="Rapido.dim.liv=this.value"><option value="MS" ${d.liv === 'MS' ? 'selected' : ''}>solo messa in sicurezza</option><option value="RF" ${d.liv === 'RF' ? 'selected' : ''}>ripristino finito</option></select></label>
        ${caso.bioscud ? `<label class="interruttore"><input type="checkbox" ${d.bio ? 'checked' : ''} onchange="Rapido.dim.bio=this.checked"> con Bioscud</label>` : ''}
        ${(caso.misure || []).map(k => `<label>${U.esc((C.misure || {})[k] || k)} <input class="rp-m" type="number" min="0" step="any" value="${U.esc(d.mis[k] != null ? d.mis[k] : '')}" onchange="Rapido.dim.mis['${k}']=this.value"></label>`).join('')}
        <label>Metti nella sezione <select onchange="Rapido.dim.sez=this.value">${this.R.sezioni.map(s => `<option value="${s.id}" ${s.id === (d.sez || this.R.sezioni[0].id) ? 'selected' : ''}>${U.esc(s.nome)}</option>`).join('')}</select></label>
        <button class="b piccolo primario" onclick="Rapido.dimApplica()">⚡ Quantifica e aggiungi</button>` : ''}
    </div></details>`;
  },
  dimCaso(id){ const c = (this.C.casi || []).find(x => x.id === id); this.dim.caso = id; this.dim.mis = c ? Object.assign({}, c.esempio, {deg: c.esempio && c.esempio.deg != null ? Math.round(c.esempio.deg * 100) : 0}) : {}; this.dim.bio = false; this.disegna(); },
  entra(r, liv, bio){ if(r.livello === 'MS') return true; if(r.livello === 'MSO') return liv === 'MS'; if(r.livello === 'RFO' || r.livello === 'RF') return liv === 'RF'; if(r.livello === 'BIO') return bio; return false; },
  qta(expr, m){ const v = Object.assign({ml:0, mqs:0, mqf:0, mqc:0, n:0, deg:0}, m);
    try { return Math.max(0, +Function('ml', 'mqs', 'mqf', 'mqc', 'n', 'deg', 'return (' + expr + ')')(+v.ml || 0, +v.mqs || 0, +v.mqf || 0, +v.mqc || 0, +v.n || 0, +v.deg || 0)) || 0; } catch(e){ return 0; } },
  dimApplica(){
    const d = this.dim, caso = (this.C.casi || []).find(x => x.id === d.caso); if(!caso) return;
    const m = Object.assign({}, d.mis); m.deg = (+m.deg || 0) / 100; const sid = d.sez || this.R.sezioni[0].id; let n = 0;
    caso.righe.filter(r => this.entra(r, d.liv, d.bio)).forEach(r => {
      const q = Math.round(this.qta(r.q, m) * 100) / 100; if(q <= 0) return;
      const i = this.idx[this.K(r.macrofase + ' › ' + r.fase)], k = i ? i.macrofase + ' › ' + i.fase : r.macrofase + ' › ' + r.fase;
      let riga = this.R.righe.find(x => this.K(x.k) === this.K(k)); if(!riga){ riga = {k, q:{}, prezzo:''}; this.R.righe.push(riga); }
      riga.q = riga.q || {}; riga.q[sid] = String(q).replace('.', ','); n++;
    });
    avviso(n ? n + ' voci quantificate' : 'Nessuna voce con queste misure', n ? 'ok' : 'err'); this.disegna(); this.salva();
  },
  /* ---- prezzo medio di un CICLO (per Costi e resa): ciclo → caso studio e livello → somma delle fasi × prezzo medio delle pratiche */
  MAPPA:[[/^CORNICIONE – .*RIPRISTINO COMPLETO/i, 'cornicione-alto', 'RF'], [/^CORNICIONE – /i, 'cornicione-alto', 'MS'],
    [/^CORNICIONE RIPRISTINO H 0\.30-0\.60/i, 'cornicione-alto', 'RF'], [/^CORNICIONE RIPRISTINO/i, 'cornicione', 'RF'],
    [/^BALCONI – .*RIPRISTINO COMPLETO/i, 'balcone', 'RF'], [/^BALCONI – /i, 'balcone', 'MS'], [/^MESSA IN SICUREZZA BALCONI/i, 'balcone', 'MS'], [/^RISANAMENTO BALCONI/i, 'balcone', 'RF'],
    [/^FACCIATA SPICCONATURA|^MESSA IN SICUREZZA E APPOSIZIONE RETE/i, 'facciata', 'MS'], [/^FACCIATA/i, 'facciata', 'RF'],
    [/^(IMPERMEABILIZZAZIONE COPERTURA PIANA A FREDDO|TERRAZZI E BALCONI – IMPERMEABILIZZAZIONE CON (SIKA|BIOSCUD))/i, 'copertura-freddo', 'RF'],
    [/^(IMPERMEABILIZZAZIONE COPERTURA PIANA A CALDO|IMPERMEABILIZZAZIONE TERRAZZO A CALDO|TERRAZZI E BALCONI – IMPERMEABILIZZAZIONE A CALDO)/i, 'copertura-caldo', 'RF'],
    [/^PLUVIALI/i, 'pluviali', 'RF'], [/^IMPERMEABILIZZAZIONE CANALE DI GRONDA/i, 'gronde', 'RF'], [/^DISSUASORI/i, 'dissuasori', 'MS'], [/^ISPEZIONE/i, 'ispezione', 'RF'],
    [/^PULIZIA FINESTRE/i, 'pulizia-vetri', 'RF'], [/^COPERTURA A FALDE/i, 'falde', 'RF']],
  prezzoCiclo(titolo, unitaCiclo){
    if(/^ALLESTIMENTO/i.test(titolo)) return {eu:this.MIN_ALL, costo:null, fonte:'regola degli 800 € (minimo)', fisso:true};
    const m = this.MAPPA.find(x => x[0].test(titolo)); if(!m || !this.C) return null;
    const caso = (this.C.casi || []).find(c => c.id === m[1]); if(!caso) return null;
    const e = caso.esempio || {}, us = caso.unitaSintesi;
    const base = us === 'ml' ? +e.ml : us === 'n' ? +e.n : (+e.mqf || +e.mqc || ((+e.mqs || 0) + (+e.ml || 0) * 0.2)); if(!base) return null;
    if(unitaCiclo && us !== String(unitaCiclo).toLowerCase() && !(us === 'ml' && /^ml$/i.test(unitaCiclo))) return {errore:'il ciclo è in «' + unitaCiclo + '», il prezzo medio è per ' + us + ': inserisci il prezzo a corpo'};
    const misure = {}; Object.keys(e).forEach(k => { misure[k] = k === 'deg' ? +e[k] : +e[k] / base; });
    let eu = 0, costo = 0, mancano = 0;
    caso.righe.filter(r => this.entra(r, m[2], false)).forEach(r => {
      const q = this.qta(r.q, misure); if(q <= 0) return;
      const i = this.idx[this.K(r.macrofase + ' › ' + r.fase)];
      if(i && i.prezzo != null){ eu += q * i.prezzo; costo += q * (i.costoMedio != null ? i.costoMedio : 0); } else mancano++;
    });
    return eu > 0 ? {eu, costo, caso:caso.id, liv:m[2], unita:us, mancano, fonte:'media delle pratiche presentate · caso «' + caso.id + '» ' + (m[2] === 'MS' ? 'messa in sicurezza' : 'ripristino finito')} : null;
  },
  MIN_ALL:800,
  copiaAlbert(){
    const c = this.calcola(), ord = c.righe.filter(x => x.qt > 0).sort((a, b) => /^ALLESTIMENTO/i.test(b.i ? b.i.macrofase : '') - /^ALLESTIMENTO/i.test(a.i ? a.i.macrofase : ''));
    const righe = ord.map(x => [x.i ? x.i.macrofase : '', x.i ? x.i.fase : x.r.k, x.i ? x.i.um : '', String(x.qt).replace('.', ','), (x.e * (1 - c.sc / 100)).toFixed(2).replace('.', ','), (x.e * (1 - c.sc / 100) * 1.03 / 1.0918).toFixed(2).replace('.', ',')].join('\t'));
    const t = 'Macrofase\tFase\tUM\tQuantità\tImporto M-COM-4\tNetto gestionale\n' + righe.join('\n') + '\nTotale\t\t\t\t' + c.netto.toFixed(2).replace('.', ',') + '\t';
    (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => avviso('Copiato: incolla dove ti serve (es. in un foglio)', 'ok')).catch(() => avviso('Copia non riuscita', 'err'));
  }
};
(function(){
  const st = document.createElement('style');
  st.textContent = `.rp-barra{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:flex-end;margin:6px 0}.rp-barra input[list]{min-width:280px}
  .rp-scroll{overflow-x:auto}.rp-tab input{width:90px;padding:4px 6px}.rp-tab input.rp-nome{width:110px;font-weight:700}.rp-tab input.rp-p{width:78px}.rp-tab input.rp-err{border-color:#b91c1c;background:#fee2e2}
  .rp-tab td.num{text-align:right;white-space:nowrap}.rp-tab tfoot td{background:#eef3ff}
  .rp-tot{display:flex;gap:18px;align-items:center;flex-wrap:wrap;font-size:16px;margin:8px 0}.rp-sc{width:56px}
  .rp-ctrl>div{padding:2px 0;font-size:13.5px}.rp-dim{border:1px dashed #94a3b8;border-radius:10px;padding:6px 10px;margin:8px 0}.rp-dim summary{cursor:pointer;font-weight:700}
  .rp-dimc{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:flex-end;padding-top:8px}.rp-m{width:80px}`;
  document.head.appendChild(st);
})();
