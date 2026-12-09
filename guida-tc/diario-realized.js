// VinS Realized · pagina «Diario»: appunti del giorno, azioni, eventi, recap e calendario «Realized» (21/11/2026)
const DiarioR = {
  data: new Date().toISOString().slice(0, 10), st: null,
  async carica(){ try{ this.st = await (await fetch('/api/diario?data=' + this.data)).json(); }catch(e){ this.st = {note: [], azioni: [], eventi: [], calendario: {}, nomi: {}, errore: String(e)}; } this.disegna(); },
  async post(az, corpo){ const r = await fetch('/api/diario/' + az, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(corpo)}); return r.json(); },
  sposta(g){ const d = new Date(this.data + 'T12:00:00'); d.setDate(d.getDate() + g); this.data = d.toISOString().slice(0, 10); this.carica(); },
  esc(t){ return String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c])); },
  render(){ setTimeout(() => this.carica(), 20); return '<h1>Diario · Realized</h1><div id="diarioR">Caricamento…</div>'; },
  async nota(){ const t = document.getElementById('dr-testo'); if(!t.value.trim()) return; t.disabled = true; await this.post('nota', {testo: t.value}); this.carica(); },
  async azione(az, id, extra){ const r = await this.post(az, Object.assign({id}, extra || {})); if(r.errore) alert(r.errore + (/401|Unauthorized|login/i.test(r.errore) ? '\n\nIn un terminale esegui «composio login» e riprova.' : '')); this.carica(); },
  async correggi(id){ const t = prompt('Testo corretto:'); if(t) { await this.post('correggi', {id, testo: t}); this.carica(); } },
  async recap(){ const r = await this.post('recap', {data: this.data}); document.getElementById('dr-recap').textContent = r.testo || r.errore || ''; },
  riga(r){
    const e = x => this.esc(x), nomi = this.st.nomi || {}, com = (r.comuni || []).map(i => nomi[i] || i).join(', ');
    const IC = {ufficio: '🏢', telefonata: '📞', sul_campo: '🚗', online: '💻', altro: '🗒'};
    const ft = (r.fatti || []).map(f => `<li>✔️ Fatto: ${e(f.testo)}</li>`).join('');
    const az = ft + (r.azioni || []).map(a => `<li>${IC[a.dove] || '🗒'} ${a.tipo === 'call_to_action' ? '📣 ' : ''}${e(a.testo)} · ${a.scadenza ? 'entro ' + a.scadenza.slice(8) + '/' + a.scadenza.slice(5, 7) : `<input type="date" onchange="DiarioR.azione('scadenza','${r.id}',{aid:'${a.id}',data:this.value})" title="scadenza obbligatoria">`} <i>(${e(a.stato)})</i> ${a.stato !== 'fatta' ? `<button onclick="DiarioR.azione('fatta','${r.id}',{aid:'${a.id}'})">✔️ fatta</button>` : ''}</li>`).join('');
    const ev = (r.eventi || []).map(x => `<li>📅 ${e(x.titolo)} · ${x.data.slice(8)}/${x.data.slice(5, 7)} ${e(x.ora || '(ora da decidere)')} <i>(${e(x.stato)})</i> ${x.stato !== 'in_calendario' ? `<button onclick="DiarioR.azione('calendario','${r.id}',{evento:'${x.id}'})">Metti in calendario «Realized»</button>` : ''}</li>`).join('');
    const dn = (r.dati_nuovi || []).map(x => `<li>➕ ${e(nomi[x.comune] || x.comune)} · ${e(x.campo)}: <b>${e(x.valore)}</b> <i>(${e(x.stato)})</i></li>`).join('');
    const bt = r.stato === 'da_confermare' ? `<button onclick="DiarioR.azione('conferma','${r.id}',{tutto:true})">✅ Conferma</button> ` : '<i>confermata</i> ';
    return `<div class="scheda" style="margin:8px 0;padding:10px"><b>${e(r.ora)} · ${e(r.tipo)}</b>${com ? ' · ' + e(com) : ''}<div>${e(r.riassunto)}</div>${r.testo ? `<details><summary>trascrizione</summary>${e(r.testo)}</details>` : ''}<ul>${az}${ev}${dn}</ul>${bt}<button onclick="DiarioR.correggi('${r.id}')">✏️ Correggi</button> <button onclick="DiarioR.azione('scarta','${r.id}')">🗑 Scarta</button></div>`;
  },
  disegna(){
    const el = document.getElementById('diarioR'); if(!el || !this.st) return; const s = this.st, cal = s.calendario || {};
    el.innerHTML = `<div class="azioni"><button onclick="DiarioR.sposta(-1)">◀</button> <b>${this.data}</b> <button onclick="DiarioR.sposta(1)">▶</button> <button onclick="DiarioR.recap()">🗓 Recap del giorno</button>
      <span style="margin-left:auto;font-size:12px">Calendario «Realized»: ${cal.id ? '✅ collegato (' + this.esc(cal.email) + ')' : '⚠️ non ancora creato <button onclick="DiarioR.azione(\'calendario-prepara\',\'\')">Crea / collega</button>'}</span></div>
      <textarea id="dr-testo" rows="3" style="width:100%" placeholder="Scrivi un appunto (i vocali arrivano dal bot Telegram)…"></textarea><button onclick="DiarioR.nota()">Analizza e salva nota</button>
      <pre id="dr-recap" style="white-space:pre-wrap"></pre>
      <h3>Note del giorno (${(s.note || []).length})</h3>${(s.note || []).map(r => this.riga(r)).join('') || '<p>Nessuna nota.</p>'}
      <h3>Da fare (${(s.azioni || []).length})</h3><ul>${(s.azioni || []).map(a => `<li>${this.esc(a.testo)}${a.scadenza ? ' · entro ' + a.scadenza : ' · ⚠️ senza scadenza'} <button onclick="DiarioR.azione('fatta','${a.nota}',{aid:'${a.id}'})">✔️ fatta</button></li>`).join('')}</ul>`;
  }
};
