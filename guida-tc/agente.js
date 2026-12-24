/* VinS Realized · Agente orchestratore (dal ＋ giallo). Pannello a destra: chiedi ricerche ed estrazioni, ottieni file xlsx.
   Motore Gemini; solo lettura e creazione di file; nessun invio senza il tuo «sì» (in questo passo l'agente non invia nulla).
   Registro di tutto ciò che ha fatto: «📜 Cosa ha fatto». */
const Agente = {
  storia: [], occupato: false,
  esc(t){ return String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); },
  apri(){
    let p = document.getElementById('agente-pannello');
    if(p){ p.remove(); return; }
    p = document.createElement('div'); p.id = 'agente-pannello';
    p.innerHTML = `<div class="ag-testa"><b>🤖 Agente VinS</b><span><button onclick="Agente.registro()" title="Registro delle operazioni">📜 Cosa ha fatto</button> <button onclick="Agente.nuova()" title="Nuova conversazione">↺</button> <button onclick="document.getElementById('agente-pannello').remove()">✕</button></span></div>
      <div id="ag-chat" class="ag-chat"><div class="ag-m ag">Ciao! Leggo agenda, Percorso, Storia dei Comuni, gare, scadenze e confronti delle bollette. Posso anche cercare Comuni, estrarre elenchi in <b>xlsx</b>, creare schede (PDF, punteggio) e documenti Word di bozza; note e calendario solo con il tuo <b>✔ Conferma</b>. Esempi:<br>
        <a href="#" onclick="Agente.esempio(this);return false">Quanti Comuni del Salernitano sono in salvaguardia? Fammi un xlsx con referente e PEC.</a><br>
        <a href="#" onclick="Agente.esempio(this);return false">I 10 Comuni con più spesa energia in Campania che non sono in Consip.</a><br>
        <a href="#" onclick="Agente.esempio(this);return false">Cosa ho domani e chi devo richiamare?</a><br>
        <a href="#" onclick="Agente.esempio(this);return false">Scheda di Montesano sulla Marcellana.</a><br>
        <small>Non invio mai mail o messaggi: preparo solo bozze. I Comuni con * hanno dati parziali.</small></div></div>
      <form class="ag-form" onsubmit="Agente.invia(event)"><textarea id="ag-testo" rows="2" placeholder="Cosa devo fare?"></textarea><button class="b" id="ag-vai">Invia</button></form>`;
    document.body.appendChild(p); document.getElementById('ag-testo').focus();
    document.getElementById('ag-testo').addEventListener('keydown', e => { if(e.key === 'Enter' && !e.shiftKey){ e.preventDefault(); Agente.invia(e); } });
  },
  esempio(a){ document.getElementById('ag-testo').value = a.textContent; document.getElementById('ag-testo').focus(); },
  nuova(){ this.storia = []; const p = document.getElementById('agente-pannello'); if(p){ p.remove(); this.apri(); } },
  aggiungi(cl, html){ const c = document.getElementById('ag-chat'); c.insertAdjacentHTML('beforeend', `<div class="ag-m ${cl}">${html}</div>`); c.scrollTop = c.scrollHeight; return c.lastElementChild; },
  async invia(e){
    if(e) e.preventDefault(); if(this.occupato) return;
    const t = document.getElementById('ag-testo'), testo = t.value.trim(); if(testo.length < 3) return;
    t.value = ''; this.occupato = true; document.getElementById('ag-vai').disabled = true;
    this.aggiungi('ut', this.esc(testo)); const att = this.aggiungi('ag', '<i>sto lavorando…</i>');
    try {
      const r = await (await fetch('/api/agente', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({testo, storia:this.storia})})).json();
      const nomi = {agenda:'📅 ho letto l’agenda', chi_chiamare:'📞 ho preparato chi chiamare', percorso:'🧭 ho letto il Percorso', storia_comune:'📒 ho letto la Storia del Comune', gare_radar:'📡 ho letto il Radar', contratti_in_scadenza:'⏳ ho cercato i contratti in scadenza', confronti_bollette:'⚡ ho letto i confronti delle bollette', cerca_comuni:'🔎 ho cercato i Comuni', scheda_comune:'📄 ho letto la scheda', esporta_xlsx:'📊 ho creato il file', simula_pun:'🔮 ho simulato il PUN', crea_recap:'🗓 ho creato il recap', crea_scheda_pdf:'📄 ho creato la scheda PDF', crea_scheda_punteggio:'🎯 ho creato la scheda punteggio', crea_documento:'📝 ho scritto il documento', nota_comune:'🗒 nota proposta', evento_calendario:'🗓 evento proposto'};
      att.innerHTML = (r.passi || []).map(p => `<div class="ag-passo">${nomi[p.strumento] || p.strumento} <small>${this.esc(JSON.stringify(p.args))}${p.esito !== 'ok' ? ' · ' + this.esc(p.esito) : ''}</small></div>`).join('')
        + this.esc(r.testo || r.errore || '').replace(/\n/g, '<br>')
        + (r.file || []).map(f => `<div class="ag-file">📎 <b>${this.esc(f)}</b> <a class="b piccolo" href="/api/agente/file?nome=${encodeURIComponent(f)}">⬇ Scarica</a> <button class="b piccolo" onclick="Agente.finder('${this.esc(f)}')">📂 Apri nel Finder</button></div>`).join('');
      if((r.conferme || []).length) att.insertAdjacentHTML('beforeend', r.conferme.map(c => `<div class="ag-conf" id="ag-c-${c.id}">⚠ <b>Da confermare:</b> ${this.esc(c.descrizione)}<br><button class="b piccolo" onclick="Agente.conferma('${c.id}', true)">✔ Conferma</button> <button class="b piccolo" onclick="Agente.conferma('${c.id}', false)">✖ Annulla</button></div>`).join(''));
      this.storia.push({r:'u', t:testo}, {r:'a', t:r.testo || ''});
    } catch(err){ att.textContent = 'Errore: ' + err; }
    this.occupato = false; document.getElementById('ag-vai').disabled = false; document.getElementById('ag-chat').scrollTop = 1e9;
  },
  async conferma(id, ok){
    const el = document.getElementById('ag-c-' + id); if(el) el.querySelectorAll('button').forEach(b => b.disabled = true);
    const r = await (await fetch('/api/agente/conferma', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({id, ok})})).json();
    if(el) el.innerHTML = (r.errore ? '❌ ' + this.esc(r.errore) : (r.esito === 'eseguita' ? '✅ Eseguito: ' : r.esito === 'annullata' ? '✖ Annullato: ' : '❌ ') + this.esc((r.esito || '').startsWith('errore') ? r.esito : r.descrizione || ''));
  },
  async finder(nome){
    const r = await (await fetch('/api/agente/apri', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({nome})})).json();
    avviso(r.ok ? 'Aperto nel Finder (sul Mac)' : (r.errore || 'Non riesco ad aprirlo'), r.ok ? 'ok' : 'err');
  },
  async registro(){
    const r = await (await fetch('/api/agente/registro')).json(), v = r.voci || [];
    this.aggiungi('ag', `<b>📜 Cosa ha fatto l'agente</b> (ultime ${v.length})<br>` + (v.length ? v.slice(0, 15).map(x => `<div class="ag-passo"><small>${this.esc(x.quando.replace('T', ' ').slice(0, 16))}</small> ${this.esc(x.richiesta.slice(0, 120))}<br><small>${(x.passi || []).map(p => this.esc(p.strumento) + ' (' + this.esc(p.esito) + ')').join(' → ') || 'nessuno strumento'}${(x.file || []).length ? ' · file: ' + x.file.map(f => this.esc(f)).join(', ') : ''}</small></div>`).join('') : 'Ancora niente.'));
  }
};
(() => { const s = document.createElement('style'); s.textContent = `
#agente-pannello{position:fixed;top:0;right:0;bottom:0;width:min(440px,100vw);z-index:950;background:#fff;box-shadow:-6px 0 24px rgba(0,0,0,.25);display:flex;flex-direction:column;font:14px/1.45 system-ui}
.ag-testa{display:flex;justify-content:space-between;align-items:center;padding:10px 12px;background:#0b1fd6;color:#fff}.ag-testa button{background:rgba(255,255,255,.18);color:#fff;border:0;border-radius:6px;padding:3px 8px;cursor:pointer}
.ag-chat{flex:1;overflow:auto;padding:10px;display:flex;flex-direction:column;gap:8px;background:#f3f4f6}
.ag-m{max-width:92%;padding:8px 10px;border-radius:12px;word-break:break-word}.ag-m.ag{background:#fff;align-self:flex-start;border:1px solid #e5e7eb}.ag-m.ut{background:#0b1fd6;color:#fff;align-self:flex-end}
.ag-passo{font-size:12px;color:#334155;border-left:3px solid #facc15;padding:1px 6px;margin:2px 0}.ag-conf{margin-top:6px;padding:6px;background:#fffbeb;border:1px solid #facc15;border-radius:8px}.ag-file{margin-top:6px;padding:6px;background:#ecfdf5;border-radius:8px}
.ag-form{display:flex;gap:6px;padding:8px;border-top:1px solid #e5e7eb}.ag-form textarea{flex:1;resize:none;border:1px solid #cbd5e1;border-radius:8px;padding:6px}`; document.head.appendChild(s); })();
