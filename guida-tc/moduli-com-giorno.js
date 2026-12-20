/* v3.65.0 — Comunicazioni del giorno: tutto quello che parte (o è partito) verso i clienti in una giornata,
   in ordine di ora: promemoria degli appuntamenti, bozze (recap, eventi, solleciti, ricevute), comunicazioni
   di pagamento, e i messaggi già inviati dalle chat. Da qui si opera: niente parte senza il tuo clic. */
const ComGiorno = {
  g:'', filtro:'tutte', d:null,
  STATI:{programmata:['🕒', 'programmata'], da_inviare:['🔴', 'da inviare'], bozza:['📝', 'bozza'], inviata:['✅', 'inviata'], scartata:['⏭', 'scartata'], scaduta:['⌛', 'scaduta']},
  ICONE:{whatsapp:'📱', email:'✉️', entrambi:'📱✉️'},
  oggi(){ return new Date().toLocaleDateString('sv'); },
  sposta(n){ const d = new Date((this.g || this.oggi()) + 'T12:00:00'); d.setDate(d.getDate() + n); this.g = d.toLocaleDateString('sv'); vaiA('com-giorno', true); },
  async render(){
    const g = this.g || this.oggi();
    try { this.d = await API.get('/comunicazioni/giornata?g=' + g); } catch(e){ return '<h1>📨 Comunicazioni del giorno</h1><div class="vuoto-msg">Server non raggiungibile.</div>'; }
    if(this.d.errore) return '<h1>📨 Comunicazioni del giorno</h1><div class="vuoto-msg">' + U.esc(this.d.errore) + '</div>';
    const v = this.d.voci, c = this.d.conta || {};
    const daFare = (c.da_inviare || 0) + (c.bozza || 0);
    const vis = v.filter(x => this.filtro === 'tutte' || (this.filtro === 'dafare' ? ['da_inviare', 'bozza'].includes(x.stato) : x.stato === this.filtro));
    const chip = (k, t, n) => `<button class="b piccolo ${this.filtro === k ? 'primario' : ''}" onclick="ComGiorno.filtro='${k}';vaiA('com-giorno',true)">${t}${n !== undefined ? ' (' + n + ')' : ''}</button>`;
    const giorno = new Date(g + 'T12:00:00').toLocaleDateString('it-IT', {weekday:'long', day:'numeric', month:'long'});
    return `<h1>📨 Comunicazioni del giorno</h1>
      <p class="occhiello">Promemoria, bozze, solleciti e messaggi della giornata in ordine di ora. <b>Niente parte senza il tuo clic.</b></p>
      <div class="azioni" style="align-items:center">
        <button class="b piccolo" onclick="ComGiorno.sposta(-1)">‹</button>
        <input type="date" value="${g}" onchange="ComGiorno.g=this.value;vaiA('com-giorno',true)">
        <button class="b piccolo" onclick="ComGiorno.sposta(1)">›</button>
        <button class="b piccolo" onclick="ComGiorno.g='';vaiA('com-giorno',true)">Oggi</button>
        <b style="margin-left:8px">${U.esc(giorno)}</b></div>
      <div class="azioni">${chip('tutte', 'Tutte', v.length)}${chip('dafare', '🔴📝 Da fare', daFare)}${chip('programmata', '🕒 Programmate', c.programmata || 0)}
        ${chip('inviata', '✅ Inviate', c.inviata || 0)}${chip('scartata', '⏭ Scartate', (c.scartata || 0))}</div>
      ${this.d.bozzeVecchie ? `<p class="cl-origine">📂 Ci sono anche <b>${this.d.bozzeVecchie}</b> bozze più vecchie di 2 giorni mai inviate: <a href="javascript:void 0" onclick="Agenda.vista='inviare';vaiA('agenda',true)">aprile in «Da inviare»</a> e scarta quelle superate.</p>` : ''}
      <div class="azioni" style="align-items:center"><small>🧹 Scarta le bozze mai inviate di appuntamenti passati da più di</small>
        <input type="number" id="cg-gg" min="0" value="${this.gg ?? 2}" style="width:60px" onchange="ComGiorno.gg=+this.value"> <small>giorni</small>
        <button class="b piccolo" onclick="ComGiorno.scartaVecchie()">Scarta</button></div>
      ${vis.length ? vis.map((x, i) => this.carta(x, v.indexOf(x))).join('') : '<div class="vuoto-msg">Nessuna comunicazione ' + (this.filtro === 'tutte' ? '' : 'in questo filtro ') + 'per questo giorno.</div>'}
      <details ${this.d.inviati.length ? 'open' : ''} style="margin-top:14px"><summary><b>💬 Messaggi partiti dalle chat (${this.d.inviati.length})</b></summary>
        ${this.d.inviati.map(m => `<div class="bz-carta" style="opacity:.9"><small><b>${U.esc(m.ora)}</b> · ${this.ICONE[m.canale] || ''} <b>${U.esc(m.cliente || '')}</b>${m.automatico ? ' · automatico' : ''}</small>
          <div style="white-space:pre-wrap">${U.esc(m.testo)}</div></div>`).join('') || '<p class="cl-origine">Nessun messaggio inviato in questo giorno.</p>'}</details>`;
  },
  carta(x, i){
    const [ic, nome] = this.STATI[x.stato] || ['•', x.stato];
    const aperta = ['da_inviare', 'bozza', 'programmata'].includes(x.stato) && x.fonte !== 'pagamenti';
    const tasti = x.fonte === 'pagamenti' && VISTE.pagamenti ? `<button class="b piccolo" onclick="vaiA('pagamenti')">Apri Pagamenti</button>`
      : x.fonte === 'bozza' ? (x.stato === 'bozza' ? `<button class="b piccolo primario" onclick="ComGiorno.invia(${i},this)">Approva e invia</button>
          <button class="b piccolo" onclick="ComGiorno.copia(${i},this)">📋 Copia</button>
          <button class="b piccolo fantasma" onclick="ComGiorno.scarta(${i},this)">Scarta</button>` : '')
      : aperta ? `<button class="b piccolo primario" onclick="ComGiorno.invia(${i},this)">📱 Invia ora</button>
          <button class="b piccolo" onclick="ComGiorno.salva(${i},this)">💾 Salva testo</button>
          <button class="b piccolo" onclick="ComGiorno.waMe(${i},this)">Apri in WhatsApp</button>
          <button class="b piccolo" onclick="ComGiorno.segna(${i},this,'inviato')">✔ Già inviato</button>
          <button class="b piccolo fantasma" onclick="ComGiorno.segna(${i},this,'saltato')">⏭ Non serve</button>`
      : `<button class="b piccolo" onclick="ComGiorno.segna(${i},this,'riapri')">↺ Riapri</button>`;
    return `<div class="bz-carta" data-i="${i}" style="${x.stato === 'inviata' || x.stato === 'scartata' ? 'opacity:.75' : ''}${x.stato === 'da_inviare' ? ';border-left:4px solid #dc2626' : ''}">
      <div class="bz-meta"><b>${U.esc(x.ora || (x.arretrata ? 'arretrata' : '—'))}</b> · ${ic} <span class="tag">${U.esc(nome)}</span>
        <b>${U.esc(x.cliente || '')}</b> <span class="tag">${U.esc(x.cosa || '')}</span>
        <small>${this.ICONE[x.canale] || ''} ${U.esc(x.destinatario || '')}${x.arretrata ? ' · rimasta da un giorno prima' : ''}</small></div>
      ${aperta || x.stato === 'bozza' ? `${x.oggetto !== undefined && x.canale !== 'whatsapp' ? `<input class="cg-ogg" value="${U.esc(x.oggetto || '')}" placeholder="Oggetto" style="width:100%">` : ''}
        <input class="cg-dest" value="${U.esc(x.destinatario || '')}" placeholder="Numero o mail" style="width:100%;margin:4px 0">
        <textarea class="cg-testo" rows="${Math.min(8, Math.max(3, Math.ceil((x.testo || '').length / 90)))}" style="width:100%">${U.esc(x.testo || '')}</textarea>`
        : `<div style="white-space:pre-wrap">${U.esc(x.testo || '')}</div>`}
      <div class="bz-azioni">${tasti}</div></div>`;
  },
  val(i, bt){ const c = bt.closest('.bz-carta'); const x = this.d.voci[i];
    return {x, testo:(c.querySelector('.cg-testo') || {}).value || x.testo || '', dest:(c.querySelector('.cg-dest') || {}).value || x.destinatario || '', ogg:(c.querySelector('.cg-ogg') || {}).value || x.oggetto || ''}; },
  async invia(i, bt){
    const {x, testo, dest, ogg} = this.val(i, bt);
    if(!dest.trim()) return avviso('Manca il numero o la mail', 'err');
    if(!confirm(`Inviare adesso a ${x.cliente || dest} (${dest})?`)) return;
    bt.disabled = true;
    const r = x.fonte === 'bozza'
      ? await API.post('/bozze/approva', {id:x.id, testo, oggetto:ogg, canale:x.canale, allega:true, destinatario:dest}).catch(() => ({errore:'Server non raggiungibile'}))
      : await API.post('/promemoria-wa/invia-scheda', {chiave:x.id, testo}).catch(() => ({errore:'Server non raggiungibile'}));
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Inviato', 'ok'); vaiA('com-giorno', true);
  },
  async scartaVecchie(){
    const giorni = Math.max(0, +document.getElementById('cg-gg').value || 0); this.gg = giorni;
    const p = await API.post('/comunicazioni/scarta-vecchie', {giorni, prova:true}).catch(() => ({errore:'Server non raggiungibile'}));
    if(p.errore) return avviso(p.errore, 'err');
    if(!p.n) return avviso('Nessuna bozza aperta di appuntamenti passati da più di ' + giorni + ' giorni', 'ok');
    if(!confirm(`Scarto ${p.n} bozze mai inviate di appuntamenti (o scadenze) prima del ${p.prima.split('-').reverse().join('/')}? Non parte nessun messaggio; restano nell'archivio come scartate.`)) return;
    const r = await API.post('/comunicazioni/scarta-vecchie', {giorni}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Scartate ' + r.scartate + ' bozze vecchie', 'ok'); vaiA('com-giorno', true);
  },
  async scarta(i, bt){
    const {x, testo, ogg} = this.val(i, bt);
    const r = await API.post('/bozze/scarta', {id:x.id, testo, oggetto:ogg, canale:x.canale}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err'); vaiA('com-giorno', true);
  },
  async salva(i, bt){
    const {x, testo} = this.val(i, bt);
    const r = await API.post('/promemoria-wa/segna', {chiave:x.id, stato:'bozza', testo}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err'); avviso('Testo salvato: sarà questo all’invio', 'ok');
  },
  async segna(i, bt, stato){
    const {x, testo} = this.val(i, bt);
    const r = await API.post('/promemoria-wa/segna', {chiave:x.id, stato, testo}).catch(() => ({errore:'Server non raggiungibile'}));
    if(r.errore) return avviso(r.errore, 'err'); vaiA('com-giorno', true);
  },
  waMe(i, bt){ const {testo, dest} = this.val(i, bt); window.open('https://wa.me/' + U.telPulito(dest) + '?text=' + encodeURIComponent(testo), '_blank'); },
  async copia(i, bt){ const {testo, ogg} = this.val(i, bt);
    try { await navigator.clipboard.writeText((ogg ? 'Oggetto: ' + ogg + '\n\n' : '') + testo); avviso('Copiato', 'ok'); } catch(e){ avviso('Copia non riuscita', 'err'); } }
};
