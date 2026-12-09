/* VinS Realized · Barra in alto a destra: completezza dei dati fino al mese in corso e aggiornamento notturno (25/11/2026).
   Clic sulla barra: dettaglio per fonte, copertura dei Comuni, regioni, passi della notte e dati da estrarre con modelli più potenti. */
const BarraAgg = {
  d: null, a: null,
  async attivi(){ try { this.a = await (await fetch('/api/realized/aggiornamenti/attivi')).json(); } catch(e){ this.a = null; } this.disegna(); },
  async comando(c, x){ this.a = await (await fetch('/api/realized/aggiornamenti/' + c, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({x})})).json(); this.disegna(); },
  async carica(){ try { this.d = await (await fetch('/api/realized/stato-aggiornamenti')).json(); } catch(e){ this.d = null; } this.disegna(); },
  col(p){ return p >= 90 ? '#16a34a' : p >= 60 ? '#eab308' : '#dc2626'; },
  disegna(){
    let b = document.getElementById('barra-agg');
    if(!b){ b = document.createElement('div'); b.id = 'barra-agg'; b.title = 'Completezza dei dati: clic per i dettagli · trascina per spostare · doppio clic per rimetterla in alto a destra';
      b.style.cssText = 'position:fixed;top:8px;right:12px;z-index:9999;background:#fff;border:1px solid #d9dee8;border-radius:10px;padding:4px 8px;font:600 11px system-ui;cursor:grab;user-select:none;box-shadow:0 1px 4px rgba(0,0,0,.12);min-width:190px';
      try { const p = JSON.parse(localStorage.getItem('barraAggPos') || 'null'); if(p){ b.style.left = p.x + 'px'; b.style.top = p.y + 'px'; b.style.right = 'auto'; } } catch(e){}
      // trascinamento: tieni premuto e sposta; un clic senza spostamento apre i dettagli
      let tr = null, mosso = false;
      b.addEventListener('mousedown', ev => { if(ev.target.closest('button,select')) return; const r = b.getBoundingClientRect(); tr = {dx: ev.clientX - r.left, dy: ev.clientY - r.top}; mosso = false; ev.preventDefault(); });
      document.addEventListener('mousemove', ev => { if(!tr) return; mosso = true; b.style.cursor = 'grabbing';
        const x = Math.max(0, Math.min(innerWidth - b.offsetWidth, ev.clientX - tr.dx)), y = Math.max(0, Math.min(innerHeight - b.offsetHeight, ev.clientY - tr.dy));
        b.style.left = x + 'px'; b.style.top = y + 'px'; b.style.right = 'auto'; });
      document.addEventListener('mouseup', () => { if(!tr) return; tr = null; b.style.cursor = 'grab';
        if(mosso) localStorage.setItem('barraAggPos', JSON.stringify({x: parseInt(b.style.left), y: parseInt(b.style.top)})); });
      b.addEventListener('dblclick', () => { localStorage.removeItem('barraAggPos'); b.style.left = ''; b.style.top = '8px'; b.style.right = '12px'; });
      b.onclick = ev => { if(mosso){ mosso = false; return; } this.dettagli(); }; document.body.appendChild(b); }
    const d = this.d; if(!d || d.errore){ b.textContent = 'Dati: stato non disponibile'; return; }
    const n = d.notte || {}, inCorso = Object.values(n.passi || {}).some(p => p.stato === 'in corso');
    const A = this.a || {}, gira = A.attivi > 0 && !A.inPausa;
    if(!document.getElementById('ba-css')){ const st = document.createElement('style'); st.id = 'ba-css'; st.textContent = '@keyframes bagira{to{transform:rotate(360deg)}} .ba-g{display:inline-block} .ba-g.on{animation:bagira 1.6s linear infinite} #barra-agg button,#barra-agg select{all:unset;font:600 10px system-ui!important;border:1px solid #d9dee8!important;background:#fff!important;color:#111!important;border-radius:6px!important;padding:1px 5px!important;cursor:pointer;min-height:0!important;height:auto!important;width:auto!important;line-height:14px!important;box-sizing:border-box} #barra-agg small{white-space:nowrap}'; document.head.appendChild(st); }
    b.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px"><span><span class="ba-g ${gira ? 'on' : ''}" title="${A.inPausa ? 'in pausa' : gira ? A.attivi + ' processi al lavoro' : 'fermo'}">⚙️</span> 📊 Dati ${d.meseCorrente}</span><span>${d.totale}%</span></div>
      <div style="display:flex;gap:4px;align-items:center;margin-top:2px" onclick="event.stopPropagation()"><small style="flex:1;color:#555">${A.inPausa ? '⏸ in pausa' : gira ? 'in corso (' + A.attivi + ')' : 'fermo'}</small>
      ${A.inPausa ? `<button onclick="BarraAgg.comando('riprendi')">▶︎ Riprendi</button>` : `<button onclick="BarraAgg.comando('pausa')">⏸ Pausa</button>`}
      <select onchange="BarraAgg.comando('velocita', this.value)" style="font:10px system-ui" title="Velocità della rotazione notturna (regioni in parallelo)">${[1,2,3,5,10,20,50,100].map(v => `<option value="${v}" ${v == (A.velocita || 1) ? 'selected' : ''}>x${v}</option>`).join('')}</select></div>
      <div style="height:6px;background:#eef1f6;border-radius:4px;margin-top:3px;overflow:hidden"><div style="height:100%;width:${d.totale}%;background:${this.col(d.totale)}"></div></div>`;
  },
  dettagli(){
    const d = this.d; if(!d) return; const e = s => String(s ?? '').replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'})[c]);
    const riga = (n, p) => `<div style="display:flex;align-items:center;gap:6px;margin:2px 0"><span style="flex:1">${n}</span><span style="width:120px;height:6px;background:#eef1f6;border-radius:4px;overflow:hidden"><span style="display:block;height:100%;width:${p}%;background:${this.col(p)}"></span></span><b style="width:36px;text-align:right">${p}%</b></div>`;
    const n = d.notte || {}; const P = n.passi || {};
    const passi = ['fonti','madri','energia','verifica','stato'].map(k => { const p = P[k] || {}; return `<tr><td>${k}</td><td>${p.stato === 'ok' ? '✅' : p.stato === 'errore' ? '❌' : p.stato === 'in corso' ? '🔄' : '—'} ${e(p.stato || 'non ancora eseguito')}</td><td>${e(p.quando || '')}</td></tr>`; }).join('');
    const w = document.createElement('div');
    w.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.35);z-index:10000;display:flex;align-items:flex-start;justify-content:flex-end;padding:50px 14px';
    w.onclick = ev => { if(ev.target === w) w.remove(); };
    w.innerHTML = `<div style="background:#fff;border-radius:12px;max-width:620px;width:100%;max-height:85vh;overflow:auto;padding:14px 16px;font:13px system-ui;box-shadow:0 6px 24px rgba(0,0,0,.25)">
      <div style="display:flex;justify-content:space-between"><b style="font-size:15px">📊 Stato dei dati · ${e(d.meseCorrente)}</b><a href="#" onclick="this.closest('div[style*=fixed]').remove();return false">✕</a></div>
      <p style="margin:4px 0;color:#555">Completezza complessiva <b>${d.totale}%</b> (fonti aggiornate ${d.fontiPct}% · copertura dei Comuni). Calcolato ${e(d.creato)}.</p>
      <h4 style="margin:10px 0 4px">Fonti: fino a quale mese abbiamo i dati</h4>
      <table style="width:100%;border-collapse:collapse;font-size:12px"><tr style="text-align:left;color:#555"><th>Fonte</th><th>Dati al</th><th>Atteso</th><th>Mancano</th><th>Ogni</th></tr>
      ${d.fonti.map(f => `<tr style="border-top:1px solid #eee"><td>${e(f.nome)}${f.nota ? `<br><small style="color:#777">${e(f.nota)}</small>` : ''}</td><td>${e(f.datiAl)}</td><td>${e(f.atteso)}</td><td style="color:${this.col(f.pct)}"><b>${f.mesiMancanti ?? '—'}</b> mesi</td><td><small>${e(f.frequenza)}</small></td></tr>`).join('')}</table>
      <h4 style="margin:12px 0 4px">Copertura dei ${d.copertura[0] ? d.copertura[0].tot : ''} Comuni</h4>${d.copertura.map(x => riga(`${e(x.voce)} <small style="color:#777">(${x.n})</small>`, x.pct)).join('')}
      <h4 style="margin:12px 0 4px">Verifica Consip con esito, per regione</h4>${d.regioni.map(x => riga(`${e(x.regione)} <small style="color:#777">(${x.conEsito}/${x.comuni})</small>`, x.pct)).join('')}
      <h4 style="margin:12px 0 4px">🌙 Aggiornamento automatico (ogni notte alle 2:30 e all'accensione del Mac)</h4>
      <table style="width:100%;font-size:12px">${passi}</table><small style="color:#777">Solo script, nessun costo di modelli. Registro: dati/aggiornamento-notte.log</small>
      <h4 style="margin:12px 0 4px">🔁 Rotazione del mese ${e((d.rotazione || {}).mese || '')}: ${(d.rotazione || {}).pct ?? 0}% (Campania per prima)</h4>
      <div style="font-size:12px">${(() => { const R = {}; ((d.rotazione || {}).coda || []).forEach(x => { (R[x.regione] = R[x.regione] || []).push(x); }); return Object.entries(R).map(([r, L]) => `<div style="display:flex;gap:6px;margin:1px 0"><span style="width:150px">${e(r)}</span>${L.map(x => `<span title="${e(x.nome)}: ${e(x.stato)}">${x.stato === 'fatto' ? '✅' : x.stato === 'errore' ? '❌' : x.stato === 'in corso' ? '🔄' : '⬜'} <small>${e(x.voce)}</small></span>`).join(' ')}</div>`).join('') || '<small>La rotazione parte al prossimo avvio.</small>'; })()}</div>
      <h4 style="margin:12px 0 4px">⚠️ Errori da riaffrontare</h4><div id="ba-errori"><small>carico…</small></div>
      <h4 style="margin:12px 0 4px">📝 Da fare</h4><div id="ba-dafare"><small>carico…</small></div>
      <div style="display:flex;gap:6px;margin-top:4px"><input id="ba-nuovo" placeholder="Aggiungi una cosa da fare" style="flex:1;font:13px system-ui;padding:4px 6px;border:1px solid #d9dee8;border-radius:6px"><button onclick="BarraAgg.aggiungi()" style="font:600 12px system-ui">Aggiungi</button></div>
      <h4 style="margin:12px 0 4px">🧠 Da estrarre con strumenti più potenti (modelli di linguaggio come Opus 5.5)</h4>
      <table style="width:100%;border-collapse:collapse;font-size:12px">${d.daLLM.map(x => `<tr style="border-top:1px solid #eee"><td><b>${e(x.cosa)}</b><br><small>${e(x.perche)}</small></td><td style="text-align:right"><b>${x.quanti}</b></td><td><small>${e(x.strumento)}</small></td></tr>`).join('')}</table>
      <small style="color:#777">Queste estrazioni non partono da sole: hanno un costo e vanno avviate a lotti, con conferma.</small></div>`;
    document.body.appendChild(w); this.liste();
  },
  async liste(){
    const e = s => String(s ?? '').replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'})[c]);
    let L; try { L = await (await fetch('/api/realized/errori')).json(); } catch(x){ return; }
    const E = (L.errori || []).filter(x => x.stato !== 'risolto'), F = L.daFare || [];
    const be = document.getElementById('ba-errori'), bf = document.getElementById('ba-dafare'); if(!be) return;
    be.innerHTML = E.length ? E.map(x => `<div style="border-top:1px solid #eee;padding:4px 0;font-size:12px"><b>${e(x.oggetto)}</b> <small style="color:#777">· ${e(x.fonte)} · ${e(x.quando)}${x.tentativi ? ' · tentativi ' + x.tentativi : ''}</small><br>${e(x.messaggio)}<br>
      ${x.comando ? `<button onclick="BarraAgg.err('riprova','${x.id}',this)" style="font:12px system-ui">🔁 Riprova</button> ` : '<small style="color:#a16207">da affrontare a mano o con uno strumento più potente</small> '}<button onclick="BarraAgg.err('risolto','${x.id}',this)" style="font:12px system-ui">✓ Risolto</button></div>`).join('') : '<small>Nessun errore aperto.</small>';
    bf.innerHTML = F.length ? F.map(x => `<label style="display:block;font-size:12px;margin:2px 0;${x.fatto ? 'color:#999;text-decoration:line-through' : ''}"><input type="checkbox" ${x.fatto ? 'checked' : ''} onchange="BarraAgg.fatto('${x.id}',this.checked)"> ${e(x.testo)}</label>`).join('') : '<small>Niente da fare.</small>';
  },
  async err(az, id, b){ b.disabled = true; b.textContent = az === 'riprova' ? '… in corso' : '…'; const r = await (await fetch('/api/realized/errori/' + az, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id})})).json(); if(az === 'riprova') alert(r.ok ? 'Riuscito' : ('Ancora in errore: ' + (r.errore || r.esito || ''))); this.liste(); },
  async fatto(id, f){ await fetch('/api/realized/dafare/segna', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id, fatto: f})}); this.liste(); },
  async aggiungi(){ const i = document.getElementById('ba-nuovo'); if(!i.value.trim()) return; await fetch('/api/realized/dafare/aggiungi', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({testo: i.value})}); i.value = ''; this.liste(); }
};
document.addEventListener('DOMContentLoaded', () => { BarraAgg.carica(); BarraAgg.attivi(); setInterval(() => BarraAgg.carica(), 10 * 60 * 1000); setInterval(() => BarraAgg.attivi(), 20 * 1000); });
