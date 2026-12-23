/* VinS Realized · sezione «Storia» della scheda del Comune (v2.55.0, 23/12/2026).
   Un elenco solo, dalla cosa più recente: attività, note, variazioni, mail e WhatsApp. Usata da /scheda/<ipa> e dal fascicolo della Rubrica. */
const StoriaComune = {
  IC: {nota:'📝', appunto:'📝', fatto:'✔️', pratica:'🗂', attivita:'📌', mail:'✉️', whatsapp:'💬', sms:'💬', percorso:'🧭', variazione:'🔁', dato:'📊'},
  GR: [['', 'Tutto'], ['attivita', 'Attività'], ['note', 'Note'], ['variazioni', 'Variazioni'], ['messaggi', 'Mail e WhatsApp']],
  TIPI: [['nota', '📝 Nota'], ['telefonata', '📞 Telefonata'], ['incontro', '🤝 Incontro'], ['variazione', '🔁 Variazione'], ['documenti', '📄 Documenti'], ['altro', '• Altro']],
  ESITI: [['', 'Esito…'], ['non_risponde', '📵 Non risponde'], ['segreteria', '🗣 Segreteria / collaboratore'], ['parlato', '💬 Parlato, da richiamare'], ['appuntamento', '📅 Appuntamento preso'], ['non_interessato', '⛔ Non interessati'], ['numero_errato', '☎ Numero errato']],
  esc(t){ return String(t == null ? '' : t).replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c])); },
  it(d){ return /^\d{4}-\d{2}-\d{2}/.test(d || '') ? d.slice(8, 10) + '/' + d.slice(5, 7) + '/' + d.slice(0, 4) : (d || 'senza data'); },
  oggi(){ const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); },
  monta(el, ipa, tipo){
    const s = {el, ipa, gruppo:'', tutte:false, d:null}; el.classList.add('stc');
    if(!document.getElementById('stc-css')){ const c = document.createElement('style'); c.id = 'stc-css'; c.textContent = this.CSS; document.head.appendChild(c); }
    el.innerHTML = `<form class="stc-nuova"><select name="tipo" aria-label="Tipo">${this.TIPI.map(([k, t]) => `<option value="${k}">${t}</option>`).join('')}</select>
      <input type="date" name="data" value="${this.oggi()}" aria-label="Data"><input name="chi" placeholder="Con chi (facoltativo)" aria-label="Con chi">
      <span class="stc-tel" hidden><select name="esito" aria-label="Esito">${this.ESITI.map(([k, t]) => `<option value="${k}">${t}</option>`).join('')}</select>
        <label><span class="stc-quando">Richiamare il</span> <input type="date" name="quando"></label><input type="time" name="ora" aria-label="Ora"><small class="stc-aiuto"></small></span>
      <textarea name="testo" rows="2" placeholder="Scrivi una nota, l’esito di una telefonata, una variazione…" aria-label="Testo"></textarea><button type="submit">Salva nella storia</button><span class="stc-esito" role="status"></span></form>
      <div class="stc-corpo">Carico la storia…</div>`;
    const f = el.querySelector('form'), AIUTO = {non_risponde:'Senza data: fra 2 giorni feriali.', segreteria:'Senza data: fra 2 giorni feriali.', numero_errato:'Senza data: domani, con la ricerca del numero giusto.', parlato:'Senza data: fra una settimana.', appuntamento:'Il giorno serve. Con l’ora va anche in calendario.', non_interessato:'Senza data: si riprova fra 6 mesi.'};
    const campi = () => { f.querySelector('.stc-tel').hidden = f.tipo.value !== 'telefonata'; f.querySelector('.stc-quando').textContent = f.esito.value === 'appuntamento' ? 'Appuntamento il' : 'Richiamare il'; f.querySelector('.stc-aiuto').textContent = AIUTO[f.esito.value] || ''; };
    f.tipo.onchange = f.esito.onchange = campi; if(tipo) f.tipo.value = tipo; campi();
    el.querySelector('form').onsubmit = ev => { ev.preventDefault(); this.salva(s, ev.target); };
    el.querySelector('.stc-corpo').onclick = ev => { const b = ev.target.closest('button'); if(!b) return;
      if(b.dataset.g !== undefined){ s.gruppo = b.dataset.g; s.tutte = false; this.disegna(s); } else if(b.dataset.tutte){ s.tutte = !s.tutte; this.disegna(s); } else if(b.dataset.via) this.annulla(s, b.dataset.via); };
    return this.carica(s);
  },
  async carica(s){
    try{ const r = await fetch('/api/storia-comune?ipa=' + encodeURIComponent(s.ipa), {cache:'no-store'}); const d = await r.json(); if(!r.ok || d.errore) throw new Error(d.errore || 'errore ' + r.status); s.d = d; this.disegna(s); }
    catch(e){ s.el.querySelector('.stc-corpo').innerHTML = `<p class="stc-err">Storia non letta: ${this.esc(e.message)}. Il resto della scheda funziona.</p>`; }
  },
  async invia(corpo){ const r = await fetch('/api/storia-comune', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(corpo)}); const d = await r.json(); if(!r.ok || d.errore) throw new Error(d.errore || 'errore ' + r.status); return d; },
  async salva(s, f){
    const say = t => { f.querySelector('.stc-esito').textContent = t; }, b = f.querySelector('button');
    const tel = f.tipo.value === 'telefonata';
    if(tel && !f.esito.value){ say('Scegli l’esito della telefonata.'); f.esito.focus(); return; }
    if(!tel && !f.testo.value.trim()){ say('Scrivi prima il testo.'); f.testo.focus(); return; }
    b.disabled = true; say('Salvo…');
    try{ const r = await this.invia({ipa:s.ipa, tipo:f.tipo.value, testo:f.testo.value, data:f.data.value, chi:f.chi.value, ...(tel ? {esito:f.esito.value, quando:f.quando.value, ora:f.ora.value} : {})});
      f.testo.value = f.chi.value = f.quando.value = f.ora.value = f.esito.value = ''; f.esito.onchange(); s.gruppo = '';
      say('✓ ' + (r.riassunto || 'Salvata') + (r.calendario ? ' · calendario non aggiornato: ' + r.calendario : '')); await this.carica(s); }
    catch(e){ say('Non salvata: ' + e.message); }        // il testo resta nel campo
    b.disabled = false;
  },
  async annulla(s, id){ if(!confirm('Togliere questa voce dalla storia?')) return; try{ await this.invia({ipa:s.ipa, annulla:id}); await this.carica(s); }catch(e){ alert('Non tolta: ' + e.message); } },
  disegna(s){
    const d = s.d, e = x => this.esc(x), per = {}; d.eventi.forEach(x => per[x.gruppo] = (per[x.gruppo] || 0) + 1);
    const L = d.eventi.filter(x => !s.gruppo || x.gruppo === s.gruppo), vis = s.tutte ? L : L.slice(0, 8), oggi = this.oggi();
    s.el.querySelector('.stc-corpo').innerHTML = `<p class="stc-testa">Ultimo contatto: <b>${d.ultimo ? this.it(d.ultimo) : 'mai'}</b>${d.fase ? ` · Fase: <b>${e(d.fase.replace(/_/g, ' '))}</b>` : ''}${d.prossima ? ` · Prossimo passo: <b>${e(d.prossima)}</b>` : ''}</p>
      ${d.note ? `<p class="stc-note"><b>Note della pratica:</b> ${e(d.note)}</p>` : ''}
      ${d.daFare.length ? `<div class="stc-fare"><b>Da fare (${d.daFare.length})</b><ul>${d.daFare.slice(0, 6).map(a => `<li>${e(a.testo)}${a.scadenza ? ` · <span class="${a.scadenza < oggi ? 'stc-err' : ''}">entro ${this.it(a.scadenza)}</span>` : ''}</li>`).join('')}</ul></div>` : ''}
      <div class="stc-filtri">${this.GR.map(([k, t]) => `<button type="button" data-g="${k}" aria-pressed="${s.gruppo === k}">${t} ${k ? per[k] || 0 : d.eventi.length}</button>`).join('')}</div>
      ${vis.length ? `<ol class="stc-lista">${vis.map(x => `<li><span class="stc-data">${this.it(x.data)} ${e(x.ora)}</span><span>${this.IC[x.canale] || '•'} ${e(x.testo)}</span>${x.id ? `<button type="button" class="stc-via" data-via="${e(x.id)}" title="Togli questa voce" aria-label="Togli questa voce">✕</button>` : ''}</li>`).join('')}</ol>` : '<p>Ancora niente qui. La prima nota si scrive nel riquadro sopra.</p>'}
      ${L.length > 8 ? `<button type="button" class="stc-piu" data-tutte="1">${s.tutte ? 'Mostra solo le ultime 8' : `Mostra tutte (${L.length})`}</button>` : ''}`;
  },
  CSS: `.stc-tel{display:flex;flex-wrap:wrap;gap:6px;align-items:center;flex-basis:100%}.stc-tel[hidden]{display:none}.stc-tel label{display:inline-flex;gap:6px;align-items:center;margin:0}.stc-aiuto{color:#4b5563}.stc-esito{flex:1;min-width:180px}
.stc{color:#1d1d1b;font-size:14px;line-height:1.45}.stc p{margin:6px 0}.stc-nuova{display:flex;flex-wrap:wrap;gap:6px;align-items:center;background:#f3f6fb;border-radius:8px;padding:8px;margin-bottom:8px}
.stc select,.stc input,.stc textarea{font:14px system-ui;color:#1d1d1b;background:#fff;border:1px solid #aab4c5;border-radius:6px;padding:6px;box-sizing:border-box;width:auto;margin:0}.stc input[name=chi]{flex:1;min-width:140px}.stc textarea{flex-basis:100%;width:100%}
.stc button{font:600 13px system-ui;border:1px solid #aab4c5;background:#fff;color:#1d1d1b;border-radius:6px;padding:6px 10px;cursor:pointer}.stc-filtri{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.stc button[aria-pressed=true]{background:#dbe5ff;border-color:#0b1fd6}
.stc-lista{list-style:none;margin:0;padding:0}.stc-lista li{display:flex;gap:10px;padding:7px 0;border-bottom:1px solid #e3e7ee;align-items:flex-start}.stc-lista li>span:nth-child(2){flex:1;min-width:0;overflow-wrap:anywhere;white-space:pre-line}.stc-data{flex:0 0 118px;color:#4b5563;font-variant-numeric:tabular-nums}
.stc .stc-via{border:0;background:none;color:#4b5563;padding:0 6px}.stc-piu{margin-top:8px}.stc-err{color:#b91c1c}.stc-fare ul{margin:4px 0;padding-left:20px}.stc-note{white-space:pre-line}@media(max-width:560px){.stc-lista li{flex-wrap:wrap;gap:2px 10px}.stc-lista li>span:nth-child(2){flex-basis:80%}.stc-data{flex-basis:100%}}`
};
if(typeof window !== 'undefined') window.StoriaComune = StoriaComune;
