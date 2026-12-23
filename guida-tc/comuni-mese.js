// VinS Realized v1.18.0 (27/11/2026) — Comuni assegnati del mese: 4 fasi, prossima azione, soggetto, stop con motivo
const ComuniMese = {
  d: null, mese: '',
  esc: s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])),
  async post(az, corpo){
    const r = await fetch('/api/comuni-mese/' + az, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(Object.assign({mese: this.mese}, corpo))});
    const j = await r.json(); if(j.errore) alert(j.errore); return j;
  },
  async render(){
    const r = await fetch('/api/comuni-mese' + (this.mese ? '?mese=' + this.mese : '')); this.d = await r.json(); this.mese = this.d.mese;
    const d = this.d, c = d.contatori, E = this.esc;
    const col = f => d.comuni.filter(x => x.stato === 'attivo' && x.fase === f);
    const card = x => {
      const p = x.prossima, s = x.soggetto || {};
      return `<div class="cm-card${x.fermo || x.scaduta ? ' cm-allarme' : ''}">
        <b>${E(x.nome)}</b>${x.riportatoDa ? ' <small>↩ da ' + E(x.riportatoDa) + '</small>' : ''}<br>
        <small>${x.giorniFase} gg in questa fase${x.fermo ? ' · ⚠️ fermo' : ''}</small>
        ${s.nome ? `<div class="cm-sog">👤 ${E(s.nome)} ${s.ruolo ? '· ' + E(s.ruolo) : ''} ${s.telefono ? '· <a href="tel:' + E(s.telefono) + '">' + E(s.telefono) + '</a>' : ''}${s.reperibilita ? '<br><small>🕘 ' + E(s.reperibilita) + '</small>' : ''}</div>` : ''}
        ${p ? `<div class="cm-az${x.scaduta ? ' cm-scad' : ''}">${{telefonata:'📞',appuntamento:'🤝',call_to_action:'📣',recall:'🔁',indagine:'🔎'}[p.tipo] || '📌'} ${E(p.testo)}<br><small>entro ${p.scadenza.slice(8)}/${p.scadenza.slice(5,7)}${p.ora ? ' ore ' + p.ora : ''}${p.tentativi ? ' · tentativi ' + p.tentativi : ''}</small>
          <div class="cm-bt"><button onclick="ComuniMese.azione('${x.ipa}','${p.id}','fatta')">✔️</button><button onclick="ComuniMese.azione('${x.ipa}','${p.id}','non risponde')" title="non risponde: +2 giorni">📵</button><button onclick="ComuniMese.azione('${x.ipa}','${p.id}','rinviata',1)" title="domani">+1g</button></div></div>` : ''}
        ${(x.attivita || []).map(a => `<div class="cm-att"><small>${E((a.data || '').split('-').reverse().slice(0, 2).join('/'))} ${E(a.testo.slice(0, 140))}</small></div>`).join('')}
        <div class="cm-bt"><a href="/diario-comune/${encodeURIComponent(x.ipa)}" target="_blank" rel="noopener" title="Tutto quello che è successo con questo Comune">📒 Diario</a> <a href="/dossier/${encodeURIComponent(x.ipa)}" target="_blank" rel="noopener" title="Tutto per l’incontro">🗂 Dossier</a></div>
        <div class="cm-bt"><button class="cm-av" onclick="ComuniMese.avanza('${x.ipa}',${x.fase})">Chiudi fase ${x.fase} ➜</button><button onclick="ComuniMese.soggetto('${x.ipa}')">👤</button><button onclick="ComuniMese.stop('${x.ipa}')">⛔</button></div>
      </div>`;
    };
    setTimeout(() => this.numeri(), 0);
    const chiusi = d.comuni.filter(x => x.stato !== 'attivo');
    return `<style>
      .cm-cont{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}.cm-cont span{background:#eef2ff;border-radius:8px;padding:4px 10px;font-size:13px}
      .cm-col{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.cm-col>div{background:#f6f7fb;border-radius:10px;padding:8px;min-height:120px}
      .cm-col h4{margin:2px 0 8px;font-size:13px}.cm-card{background:#fff;border:1px solid #e3e6ef;border-radius:8px;padding:8px;margin-bottom:8px;font-size:13px}
      .cm-allarme{border-color:#e0a100;box-shadow:0 0 0 2px #ffe8a3}.cm-az{margin-top:6px;background:#f2fbf5;border-radius:6px;padding:5px}.cm-scad{background:#fff1f0}
      .cm-bt{display:flex;gap:4px;flex-wrap:wrap;margin-top:5px}.cm-bt button{font-size:12px;padding:2px 7px;border:1px solid #ccd;border-radius:6px;background:#fff;cursor:pointer}
      .cm-att{margin-top:4px;padding-left:6px;border-left:3px solid #c7d2fe}.cm-bt a{font-size:12px}
      .cm-av{font-weight:700}.cm-sog{margin-top:4px}textarea.cm-in{width:100%;min-height:60px}
    </style>
    <h1>🗂 Comuni del mese</h1>
    <p>Mese <select onchange="ComuniMese.mese=this.value;vaiA('comunimese')">${(d.mesi.includes(d.mese) ? d.mesi : d.mesi.concat([d.mese])).map(m => `<option${m === d.mese ? ' selected' : ''}>${m}</option>`).join('')}</select>
      · 4 fasi: Indagine → Contatto (telefonata, soggetto, appuntamento) → Incontro (consulenza) → Contratto e avvio, oppure stop con motivo.</p>
    <div class="cm-cont"><span>Assegnati <b>${c.assegnati}</b></span><span>🔎 ${c.indagine}</span><span>📞 ${c.contatto}</span><span>🤝 ${c.incontro}</span><span>📝 ${c.chiusura}</span><span>✅ Contratti <b>${c.contratti}</b></span><span>⛔ Stop ${c.stop}</span>${c.fermi ? `<span style="background:#fff3cd">⚠️ Fermi ${c.fermi}</span>` : ''}</div>
    <div id="cm-numeri"></div>
    <details${c.assegnati ? '' : ' open'}><summary><b>＋ Assegna Comuni a questo mese</b></summary>
      <textarea class="cm-in" id="cm-nomi" placeholder="Incolla i nomi dei Comuni (uno per riga o separati da virgola), anche dalla colonna di un Excel"></textarea>
      <button onclick="ComuniMese.assegna()">Assegna</button> <button onclick="ComuniMese.riporta()">↩ Riporta i Comuni aperti del mese precedente</button>
      <small> Da Telegram: /assegna Villaricca, Marano · /mese</small></details>
    <div class="cm-col" style="margin-top:12px">${[1,2,3,4].map(f => `<div><h4>${f} · ${E(d.fasi[f])} (${col(f).length})</h4>${col(f).map(card).join('') || '<small>—</small>'}</div>`).join('')}</div>
    ${chiusi.length ? `<h3 style="margin-top:16px">Chiusi</h3><table class="tab"><tr><th>Comune</th><th>Esito</th><th>Dettaglio</th></tr>${chiusi.map(x => `<tr><td>${E(x.nome)}</td><td>${x.stato === 'contratto' ? '✅ contratto' : x.stato === 'stop' ? '⛔ stop' : '↪ ' + E(x.stato)}</td><td>${x.stato === 'stop' ? E(x.stop.motivo) + (x.stop.nota ? ' — ' + E(x.stop.nota) : '') + ' · rientro ' + E(x.stop.rientro) : E(x.esito)}</td></tr>`).join('')}</table>` : ''}`;
  },
  /* v2.61.0: quanti Comuni arrivano a ogni passo e dove si fermano */
  async numeri(){
    let n; try { n = await (await fetch('/api/numeri-mese')).json(); } catch(e){ return; }
    const el = document.getElementById('cm-numeri'), E = this.esc; if(!el || !n.mesi) return;
    const MM = ['gen','feb','mar','apr','mag','giu','lug','ago','set','ott','nov','dic'], q = n.mesi[0], P = n.passi;
    let perso = ''; if(q.chiamati >= 10){ let min = 2; for(let i = 1; i < P.length; i++){ const a = q[P[i-1][0]], b = q[P[i][0]]; if(a >= 5 && b / a < min){ min = b / a; perso = `Il passaggio più debole è da «${P[i-1][1].toLowerCase()}» a «${P[i][1].toLowerCase()}»: ${b} su ${a}.`; } } }
    else perso = `Comuni chiamati questo mese: ${q.chiamati}. È presto per dire dove si perdono: ne servono almeno 10.`;
    const st = Object.entries(q.stop).sort((a, b) => b[1] - a[1]).map(([t, k]) => `${E(t)} (${k})`).join(', ');
    el.innerHTML = `<h3 style="margin:14px 0 4px">Numeri del mese</h3><div style="overflow-x:auto"><table class="tab"><tr><th>Mese</th>${P.map(p => `<th>${E(p[1])}</th>`).join('')}</tr>
      ${n.mesi.map((m, i) => `<tr><td>${i ? '' : '<b>'}${MM[+m.mese.slice(5) - 1]} ${m.mese.slice(0, 4)}${i ? '' : '</b>'}</td>${P.map(p => `<td>${i ? m[p[0]] : '<b>' + m[p[0]] + '</b>'}</td>`).join('')}</tr>`).join('')}</table></div>
      <p>${perso}${st ? ' Stop di questo mese: ' + st + '.' : ''}<br><small>Si contano i Comuni, non le telefonate. Valgono solo le cose registrate: dalla scheda, da «＋ Attività» o dal Diario.</small></p>`;
  },
  ricarica(){ vaiA('comunimese'); },
  async assegna(){ const t = document.getElementById('cm-nomi').value; if(!t.trim()) return; const r = await this.post('assegna', {nomi: t}); if(r.nonTrovati && r.nonTrovati.length) alert('Non trovati: ' + r.nonTrovati.join(', ')); this.ricarica(); },
  async riporta(){ const [y, m] = this.mese.split('-').map(Number); const da = m === 1 ? (y - 1) + '-12' : y + '-' + String(m - 1).padStart(2, '0'); const r = await this.post('riporta', {da}); alert('Riportati: ' + (r.riportati || 0)); this.ricarica(); },
  async azione(ipa, id, stato, rinvio){ await this.post('azione', {ipa, id, stato, rinvio: rinvio || 0}); this.ricarica(); },
  async avanza(ipa, fase){
    const d = this.d; let esito = '', app = null, sog = null;
    if(fase === 1){ esito = prompt('Esito indagine: ' + d.esitiIndagine.join(' / '), d.esitiIndagine[0]); if(esito === null) return; }
    if(fase === 2){
      const n = prompt('Soggetto individuato (nome, ruolo, telefono, reperibilità — separati da virgola)', ''); if(n === null) return;
      const p = n.split(',').map(x => x.trim()); sog = {nome: p[0], ruolo: p[1], telefono: p[2], reperibilita: p.slice(3).join(', ')};
      const dt = prompt('Appuntamento: data e ora (AAAA-MM-GG HH:MM). Va nel calendario «Realized».', ''); if(dt === null) return;
      const m = dt.match(/(\d{4}-\d{2}-\d{2})\s*(\d{1,2}:\d{2})?/); if(m) app = {data: m[1], ora: m[2] || ''};
    }
    if(fase === 3){ esito = prompt('Esito incontro: ' + d.esitiIncontro.join(' / '), d.esitiIncontro[0]); if(esito === null) return; }
    if(fase === 4 && !confirm('Contratto firmato e procedure avviate?')) return;
    const nota = prompt('Nota (facoltativa)', '') || '';
    const r = await this.post('avanza', {ipa, esito, nota, soggetto: sog, appuntamento: app});
    if(r.calendario && r.calendario.errore) alert('Calendario non aggiornato: ' + r.calendario.errore);
    this.ricarica();
  },
  async soggetto(ipa){
    const n = prompt('Soggetto: nome, ruolo, telefono, reperibilità (es. «mar e gio 10-12»)', ''); if(!n) return;
    const p = n.split(',').map(x => x.trim()); await this.post('soggetto', {ipa, soggetto: {nome: p[0], ruolo: p[1], telefono: p[2], reperibilita: p.slice(3).join(', ')}}); this.ricarica();
  },
  async stop(ipa){
    const M = this.d.motiviStop; const i = prompt('Motivo dello stop (numero):\n' + M.map((m, k) => (k + 1) + '. ' + m).join('\n'), '1'); if(i === null) return;
    const motivo = M[parseInt(i) - 1] || i; const nota = prompt('Spiega lo stop (obbligatorio)', ''); if(!nota) return alert('Lo stop va spiegato.');
    const rientro = prompt('Quando ricontattare? (AAAA-MM-GG, vuoto = tra 6 mesi)', '') || '';
    await this.post('stop', {ipa, motivo, nota, rientro}); this.ricarica();
  }
};
