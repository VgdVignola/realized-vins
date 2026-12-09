/* Intervista guidata — le schede di schede/*.md diventano domande da leggere al cliente
   una alla volta, con la risposta dettata e trascritta in diretta (riconoscimento
   vocale del browser, in italiano). Ogni risposta si salva subito, con la versione della
   scheda. Si apre dalla scheda cliente (🎤 Intervista) o dalla scheda del fabbricato
   (🎤 Sopralluogo guidato). Sul telefono: scorri a destra/sinistra per cambiare domanda. */

const Intervista = {
  ctx:{}, elenco:[], sk:null, iv:null, dom:[], i:0, rec:null, ascolto:false, timer:null, tasti:false,

  SR(){ return window.SpeechRecognition || window.webkitSpeechRecognition; },
  puoDettare(){ return !!this.SR() && window.isSecureContext; },

  async scegli(ctx){
    this.ferma();
    this.ctx = ctx || {};
    modale('<h2>🎤 Intervista</h2><p class="cl-origine">Carico le schede…</p>');
    const q = new URLSearchParams({cliente:this.ctx.clienteId || '', luogo:this.ctx.luogoId || ''});
    let sch, iv;
    try { [sch, iv] = await Promise.all([API.get('/schede'), API.get('/interviste?' + q)]); }
    catch(e){ return avviso('Server non raggiungibile', 'err'); }
    this.elenco = iv.interviste || [];
    const per = this.ctx.luogoId ? 'fabbricato' : 'cliente';
    const schede = (sch.schede || []).sort((a, b) => (b.per === per || b.per === 'entrambi') - (a.per === per || a.per === 'entrambi'));
    const mic = this.puoDettare() ? '<span class="sf-chip verde">🎤 dettatura attiva</span>' :
      `<div class="box giallo"><div class="tit">Dettatura del browser non disponibile qui</div><p>${!window.isSecureContext ?
        'Il microfono funziona solo con indirizzo sicuro (https). Dal telefono apri la dashboard dall’indirizzo <b>https://…ts.net</b> di Tailscale.' :
        'Questo browser non ha il riconoscimento vocale: usa Chrome.'} Intanto puoi dettare con il microfono della tastiera del telefono.</p></div>`;
    modale(`<h2>🎤 Intervista</h2>${mic}
      <h3>Scegli la scheda</h3>
      ${schede.map(s => `<div class="iv-carta">
        <div><b>${U.esc(s.titolo)}</b> <small class="cl-origine">v${U.esc(s.versione)} · aggiornata ${U.esc(s.aggiornata)} · ${s.totale} domande</small>
          <p class="cl-origine">${U.esc(s.descrizione)}</p>
          ${s.avvisi.length ? '<ul class="iv-avvisi">' + s.avvisi.map(a => '<li>⚠ ' + U.esc(a) + '</li>').join('') + '</ul>' : ''}</div>
        <button class="b primario" onclick="Intervista.avvia('${U.esc(s.id)}')">Inizia</button></div>`).join('') ||
        '<div class="vuoto-msg">Nessuna scheda nella cartella schede/.</div>'}
      ${this.elenco.length ? `<h3>Interviste già fatte (${this.elenco.length})</h3>` + this.elenco.slice().reverse().map(x => `<div class="iv-carta">
        <div><b>${U.esc(x.titolo)}</b> <small class="cl-origine">v${U.esc(x.versione)} · ${U.esc((x.inizio || '').slice(0, 16).replace('T', ' '))}
          · ${Object.values(x.risposte || {}).filter(r => r.v || r.n).length} risposte${x.chiusa ? ' · chiusa' : ''}</small></div>
        <span><button class="b piccolo" onclick="Intervista.avvia('${U.esc(x.scheda)}','${x.id}')">Riprendi</button>
          <button class="b piccolo" onclick="Intervista.avvia('${U.esc(x.scheda)}','${x.id}',true)">Riepilogo</button></span></div>`).join('') : ''}`);
  },

  async avvia(sid, ivId, riepilogo){
    let r;
    try { r = await API.get('/scheda-intervista?id=' + encodeURIComponent(sid)); } catch(e){ return avviso('Server non raggiungibile', 'err'); }
    if(r.errore) return avviso(r.errore, 'err');
    this.sk = r;
    this.dom = r.sezioni.flatMap(s => s.domande.map(d => Object.assign({sezione:s.titolo}, d)));
    this.iv = ivId ? JSON.parse(JSON.stringify(this.elenco.find(x => x.id === ivId) || {})) : null;
    if(!this.iv || !this.iv.id) this.iv = {id:'iv-' + U.id(), scheda:r.id, versione:r.versione, titolo:r.titolo,
      clienteId:this.ctx.clienteId || '', luogoId:this.ctx.luogoId || '', risposte:{}};
    const primaVuota = this.dom.findIndex(d => !this.risposta(d.id).v && !this.risposta(d.id).n);
    this.i = primaVuota < 0 ? 0 : primaVuota;
    if(!this.tasti){ this.tasti = true; document.addEventListener('keydown', e => this.tasto(e)); }
    riepilogo ? this.riepilogo() : this.disegna();
  },

  risposta(id){ return (this.iv.risposte || {})[id] || {}; },
  semplice(d){ return ['testo', 'numero', 'data'].includes(d.tipo); },

  disegna(){
    const d = this.dom[this.i], r = this.risposta(d.id), n = this.dom.length;
    const fatte = this.dom.filter(x => this.risposta(x.id).v || this.risposta(x.id).n).length;
    const scelte = {sino:['Sì', 'No', 'Non so'], voto:['1', '2', '3', '4', '5'], scelta:d.opzioni, multipla:d.opzioni}[d.tipo];
    const scelto = v => d.tipo === 'multipla' ? (r.v || '').split(' · ').includes(v) : r.v === v;
    const campo = d.tipo === 'numero' ? `<input id="iv-r" type="text" inputmode="decimal" value="${U.esc(r.v || '')}" oninput="Intervista.cambia()" placeholder="numero">`
      : d.tipo === 'data' ? `<input id="iv-r" type="date" value="${U.esc(r.v || '')}" onchange="Intervista.cambia()">`
      : `<textarea id="iv-r" rows="5" oninput="Intervista.cambia()" placeholder="${d.tipo === 'testo' ? 'Risposta: parla o scrivi' : 'Note: parla o scrivi'}">${U.esc((d.tipo === 'testo' ? r.v : r.n) || '')}</textarea>`;
    modale(`<div class="iv">
      <div class="iv-testa"><b>${U.esc(d.sezione)}</b><small>${U.esc(this.sk.titolo)} · v${U.esc(this.sk.versione)}</small><span>${this.i + 1} / ${n}</span></div>
      <div class="fb-barra"><i style="width:${Math.round(100 * fatte / n)}%"></i></div>
      <div class="iv-domanda" id="iv-card">${U.esc(d.testo)}</div>
      ${d.aiuto ? '<p class="iv-aiuto">💡 ' + U.esc(d.aiuto) + '</p>' : ''}
      ${scelte ? `<div class="iv-scelte">${scelte.map(v => `<button class="${scelto(v) ? 'si' : ''}" onclick="Intervista.scelta(this.dataset.v)" data-v="${U.esc(v)}">${d.tipo === 'voto' ? v + ' · ' + ['pessimo', 'scarso', 'discreto', 'buono', 'ottimo'][v - 1] : U.esc(v)}</button>`).join('')}</div>` : ''}
      ${campo}
      <div id="iv-provv" class="iv-provv"></div>
      <div class="iv-bottoni">
        <button class="b" onclick="Intervista.vai(-1)" ${this.i ? '' : 'disabled'}>← Indietro</button>
        <button class="b iv-mic ${this.ascolto ? 'on' : ''}" id="iv-mic" onclick="Intervista.microfono()">${this.ascolto ? '⏹ Ferma' : '🎤 Registra'}</button>
        <button class="b primario" onclick="${this.i < n - 1 ? 'Intervista.vai(1)' : 'Intervista.riepilogo()'}">${this.i < n - 1 ? 'Avanti →' : 'Fine ✓'}</button>
      </div>
      <div class="iv-sotto"><select onchange="Intervista.salta(this.value)"><option>Vai alla domanda…</option>${this.sk.sezioni.map(s =>
        `<optgroup label="${U.esc(s.titolo)}">${s.domande.map(x => { const k = this.dom.findIndex(y => y.id === x.id), ok = this.risposta(x.id).v || this.risposta(x.id).n;
          return `<option value="${k}">${ok ? '✓' : '○'} ${U.esc(x.testo.slice(0, 60))}</option>`; }).join('')}</optgroup>`).join('')}</select>
        <button class="b piccolo" onclick="Intervista.riepilogo()">Riepilogo</button>
        <button class="b piccolo fantasma" onclick="Intervista.esci()">Chiudi</button></div>
    </div>`);
    const card = document.getElementById('iv-card');
    let x0 = null, y0 = null;
    card.parentElement.addEventListener('touchstart', e => { if(e.touches.length === 1){ x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; } }, {passive:true});
    card.parentElement.addEventListener('touchend', e => {
      if(x0 == null) return;
      const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0; x0 = null;
      if(Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(dy) && !e.target.closest('textarea,input,select')) this.vai(dx < 0 ? 1 : -1);
    }, {passive:true});
  },

  /* valori del campo corrente -> risposta, salvata dopo una pausa */
  cambia(){
    const d = this.dom[this.i], el = document.getElementById('iv-r');
    if(!d || !el) return;
    const r = Object.assign({}, this.risposta(d.id)), k = this.semplice(d) ? 'v' : 'n';
    if((r[k] || '') === el.value) return;       // niente di nuovo: non si salva una risposta vuota
    r[k] = el.value;
    this.metti(d, r);
  },

  metti(d, r){
    this.iv.risposte[d.id] = Object.assign(r, {d:d.testo, s:d.sezione});
    this.daSalvare = this.daSalvare || {};
    this.daSalvare[d.id] = this.iv.risposte[d.id];
    clearTimeout(this.timer); this.timer = setTimeout(() => this.salva(), 700);
  },

  scelta(v){
    const d = this.dom[this.i], r = Object.assign({}, this.risposta(d.id));
    if(d.tipo === 'multipla'){ const s = new Set((r.v || '').split(' · ').filter(Boolean)); s.has(v) ? s.delete(v) : s.add(v); r.v = [...s].join(' · '); }
    else r.v = r.v === v ? '' : v;
    const el = document.getElementById('iv-r'); if(el) r.n = el.value;
    this.metti(d, r);
    this.disegna();
  },

  async salva(){
    clearTimeout(this.timer);
    if(!this.daSalvare) return;
    const risposte = this.daSalvare; this.daSalvare = null;
    const iv = this.iv;
    try {
      const r = await API.post('/intervista', {id:iv.id, scheda:iv.scheda, versione:iv.versione, titolo:iv.titolo,
        clienteId:iv.clienteId, luogoId:iv.luogoId, risposte});
      if(r.errore) avviso(r.errore, 'err');
    } catch(e){ this.daSalvare = Object.assign(risposte, this.daSalvare || {}); avviso('Risposta non salvata: riprovo alla prossima', 'err'); }
  },

  vai(passo){ this.cambia(); this.salva(); const k = this.i + passo; if(k < 0 || k >= this.dom.length) return; this.i = k; this.disegna(); },
  salta(k){ k = Number(k); if(isNaN(k)) return; this.cambia(); this.salva(); this.i = k; this.disegna(); },

  tasto(e){
    if(!document.querySelector('#modale .iv') || e.target.closest('textarea,input,select')) return;
    if(e.key === 'ArrowRight') this.vai(1);
    if(e.key === 'ArrowLeft') this.vai(-1);
  },

  /* riconoscimento vocale continuo: resta acceso anche cambiando domanda */
  microfono(){
    if(this.ascolto) return this.ferma(true);
    const SR = this.SR();
    if(!this.puoDettare()) return avviso(window.isSecureContext ? 'Riconoscimento vocale non disponibile: usa Chrome' :
      'Serve l’indirizzo https (Tailscale). Intanto usa il microfono della tastiera', 'err');
    const rec = new SR();
    rec.lang = 'it-IT'; rec.continuous = true; rec.interimResults = true;
    rec.onresult = e => {
      let provv = '';
      for(let k = e.resultIndex; k < e.results.length; k++){
        const t = e.results[k][0].transcript;
        if(e.results[k].isFinal) this.aggiungi(t); else provv += t;
      }
      const p = document.getElementById('iv-provv'); if(p) p.textContent = provv;
    };
    rec.onerror = e => { if(['not-allowed', 'service-not-allowed', 'audio-capture'].includes(e.error)){
      avviso('Microfono non disponibile: ' + e.error, 'err'); this.ferma(true); } };
    rec.onend = () => { if(this.ascolto) try { rec.start(); } catch(_){} };
    this.rec = rec; this.ascolto = true;
    try { rec.start(); } catch(e){ this.ascolto = false; return avviso('Non riesco ad avviare il microfono', 'err'); }
    this.bottone();
  },

  ferma(ridisegna){
    this.ascolto = false;
    if(this.rec) try { this.rec.stop(); } catch(_){}
    this.rec = null;
    if(ridisegna) this.bottone();
  },

  bottone(){
    const b = document.getElementById('iv-mic'); if(!b) return;
    b.classList.toggle('on', this.ascolto); b.textContent = this.ascolto ? '⏹ Ferma' : '🎤 Registra';
    const p = document.getElementById('iv-provv'); if(p && !this.ascolto) p.textContent = '';
  },

  aggiungi(t){
    const el = document.getElementById('iv-r'); t = (t || '').trim();
    if(!el || !t || el.tagName !== 'TEXTAREA' && el.type === 'date') return;
    if(el.tagName === 'INPUT'){ el.value = t.replace(/[^\d,.\s]/g, '').trim() || el.value; }
    else el.value = (el.value.trim() ? el.value.replace(/\s+$/, '') + (/[.!?]$/.test(el.value.trim()) ? ' ' : '. ') : '') + t.charAt(0).toUpperCase() + t.slice(1);
    this.cambia();
  },

  testo(){
    let out = this.sk.titolo + ' (v' + this.iv.versione + ')\n', sez = '';
    this.dom.forEach(d => { const r = this.risposta(d.id); if(!r.v && !r.n) return;
      if(d.sezione !== sez){ sez = d.sezione; out += '\n' + sez.toUpperCase() + '\n'; }
      out += '- ' + d.testo + '\n  ' + [r.v, r.n].filter(Boolean).join(' — ') + '\n'; });
    // risposte a domande tolte nelle versioni successive della scheda
    Object.entries(this.iv.risposte).filter(([k]) => !this.dom.some(d => d.id === k)).forEach(([k, r]) => {
      out += '- ' + (r.d || k) + ' (domanda non più nella scheda)\n  ' + [r.v, r.n].filter(Boolean).join(' — ') + '\n'; });
    return out;
  },

  riepilogo(){
    this.cambia(); this.salva(); this.ferma();
    const c = STATO.clienti.find(x => x.id === this.iv.clienteId);
    modale(`<div class="iv-riep"><h2>🎤 ${U.esc(this.sk.titolo)}</h2>
      <p class="cl-origine">Scheda v${U.esc(this.iv.versione)}${this.iv.versione !== this.sk.versione ? ' (oggi la scheda è alla v' + U.esc(this.sk.versione) + ')' : ''}${c ? ' · ' + U.esc(c.nome) : ''}</p>
      <pre class="iv-testo">${U.esc(this.testo())}</pre>
      <div class="azioni">
        <button class="b" onclick="Intervista.disegna()">← Torna alle domande</button>
        <button class="b" onclick="Intervista.copia()">📋 Copia il testo</button>
        ${c ? '<button class="b primario" onclick="Intervista.alDiario()">Aggiungi al diario del cliente</button>' : ''}
        <button class="b fantasma" onclick="Intervista.esci()">Chiudi</button></div></div>`);
  },

  async copia(){ try { await navigator.clipboard.writeText(this.testo()); avviso('Testo copiato', 'ok'); } catch(e){ avviso('Copia non riuscita', 'err'); } },

  async alDiario(){
    const c = STATO.clienti.find(x => x.id === this.iv.clienteId);
    if(!c) return;
    const ora = new Date();
    c.seguiti = c.seguiti || [];
    c.seguiti.push({id:U.id(), creato:ora.toISOString(), data:U.oggi(), ora:ora.toTimeString().slice(0, 5),
      tipo:'Intervista', argomenti:this.sk.titolo, testo:this.testo(), azioni:[]});
    await API.post('/clienti', {clienti:STATO.clienti});
    await API.post('/intervista', {id:this.iv.id, scheda:this.iv.scheda, chiusa:true, risposte:{}});
    avviso('Intervista aggiunta al diario di ' + c.nome, 'ok');
  },

  esci(){ this.cambia(); this.salva(); this.ferma(); chiudiModale(); }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .modale:has(.iv){max-width:760px}
  .iv-testa{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap;font-size:13px;color:var(--tenue);padding-right:28px}
  .iv-testa b{color:var(--blu)}.iv-testa span{margin-left:auto;font-weight:700}
  .iv-domanda{font-size:clamp(21px,5.2vw,29px);line-height:1.3;font-weight:650;margin:16px 0 8px;color:var(--blu)}
  .iv-aiuto{background:#fef9e7;border-radius:8px;padding:7px 11px;font-size:14px;margin:6px 0}
  .iv-scelte{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
  .iv-scelte button{padding:11px 16px;font-size:16px;border-radius:22px;border:1px solid var(--bordo);background:#fff;cursor:pointer;font-family:inherit}
  .iv-scelte button.si{background:var(--giallo);border-color:var(--giallo-scuro,#d9a300);font-weight:700}
  .iv textarea,.iv input{width:100%;font-size:17px;box-sizing:border-box;margin-top:6px}
  .iv-provv{color:var(--tenue);font-style:italic;min-height:1.3em;margin:4px 0}
  .iv-bottoni{display:grid;grid-template-columns:1fr 1.3fr 1fr;gap:8px;margin-top:8px}
  .iv-bottoni .b{padding:14px 8px;font-size:16px;justify-content:center}
  .iv-mic.on{background:#dc2626;color:#fff;border-color:#dc2626;animation:ivpulsa 1.3s infinite}
  @keyframes ivpulsa{50%{box-shadow:0 0 0 8px #dc262633}}
  .iv-sotto{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:14px}
  .iv-sotto select{flex:1 1 200px;min-width:0;max-width:100%}
  .iv-carta{display:flex;gap:10px;justify-content:space-between;align-items:center;border:1px solid var(--bordo);border-radius:10px;padding:10px 12px;margin:8px 0;background:#fff}
  .iv-carta p{margin:4px 0 0}.iv-avvisi{margin:4px 0 0;padding-left:16px;color:#b45309;font-size:12.5px}
  .iv-testo{white-space:pre-wrap;background:#fff;border:1px solid var(--bordo);border-radius:10px;padding:12px;font-family:inherit;font-size:14px;max-height:60vh;overflow:auto}
  @media(max-width:700px){.iv-carta{flex-direction:column;align-items:stretch}}`;
  document.head.appendChild(st);
})();
