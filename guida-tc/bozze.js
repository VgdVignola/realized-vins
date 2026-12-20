/* Da inviare — bozze pronte che Vincenzo approva una per una: recap degli appuntamenti
   (3 giorni prima, 24 ore prima, mattina, grazie della sera), solleciti delle fatture,
   ricevute di pagamento e avvisi di ritardo. Niente parte senza «Approva e invia».
   Vive come scheda dell'Agenda («✉️ Da inviare»). */

const Bozze = {
  d:null, n:0,
  ICONE:{whatsapp:'📱', email:'✉️', entrambi:'📱✉️'},
  GRUPPI:[['recap','Recap degli appuntamenti'], ['ritardo','Avvisi di ritardo'],
          ['sollecito','Fatture e solleciti'], ['ricevuta','Ricevute di pagamento'], ['fidelizzazione','⭐ Fidelizzazione'], ['evento','📣 Eventi e inviti'], ['appunto','💬 Messaggi dagli appunti']],

  corpo(){
    setTimeout(() => this.carica(), 0);
    return '<div id="bz-box"><p class="cl-origine">Preparo le bozze…</p></div>';
  },

  async carica(){
    const el = document.getElementById('bz-box');
    try { this.d = await API.get('/bozze'); } catch(e){ if(el) el.innerHTML = '<div class="vuoto-msg">Server non raggiungibile.</div>'; return; }
    this.n = this.d.bozze.length;
    if(el) el.innerHTML = this.html();
  },

  html(){
    const d = this.d;
    const interni = d.interni.length ? `<div class="box rosso"><div class="tit">Da fare tu (${d.interni.length})</div>
        <ul>${d.interni.map(x => '<li>' + U.esc(x.testo) + '</li>').join('')}</ul></div>` : '';
    const oggi = d.oggi.length ? `<div class="bz-oggi"><b>Oggi:</b> ${d.oggi.map(x => `<span>${U.esc(x.ora)} ${U.esc(x.cliente)}
        <button class="b piccolo" onclick="Bozze.ritardo('${U.esc(x.chiave)}')">⏱ Avvisa ritardo</button></span>`).join('')}</div>` : '';
    const conferme = Object.values(d.conferme || {}).filter(c => (c.evento || {}).inizio >= new Date().toISOString().slice(0, 16));
    const conf = conferme.length ? `<p class="cl-origine">${conferme.map(c => `${c.stato === 'confermato' ? '✔' : '↺'} ${U.esc(c.cliente || '')}
        ${U.esc((c.evento || {}).giorno || '')} ${U.esc((c.evento || {}).ora || '')}: ${c.stato === 'confermato' ? 'confermato' : 'chiede di spostare'}`).join(' · ')}</p>` : '';
    const gruppi = this.GRUPPI.map(([t, nome]) => {
      const el = d.bozze.filter(b => b.tipo === t);
      return el.length ? `<h3>${nome} (${el.length})${t === 'fidelizzazione' && VISTE.fidelizzazione ? ` <button class="b piccolo" onclick="vaiA('fidelizzazione')">Invia in blocco dalla sezione Fidelizzazione</button>` : ''}</h3>` + el.map(b => this.carta(b)).join('') : '';
    }).join('');
    return `<div class="bz-testa"><p>Bozze preparate al momento giusto: le leggi, le correggi se serve e le invii con un clic.
        <b>Nessun messaggio parte da solo.</b> Le mail partono da vgdvignola@gmail.com; se vuoi scrivere dall’indirizzo
        aziendale usa «Copia» e incolla in Outlook.</p></div>
      ${interni}${oggi}${conf}
      ${gruppi || '<div class="vuoto-msg">Nessuna bozza da approvare adesso. I recap compaiono 3 giorni prima degli appuntamenti con un cliente collegato; i solleciti seguono le scadenze delle fatture.</div>'}
      ${d.inviate.length ? `<details class="bz-inviate"><summary>Ultime inviate (${d.inviate.length})</summary>
        ${d.inviate.map(b => `<div><small>${U.data(b.inviataIl)} · ${this.ICONE[b.canale] || ''} ${U.esc(b.cliente || '')} · ${U.esc(b.nomeMomento || '')}</small></div>`).join('')}</details>` : ''}`;
  },

  carta(b){
    const id = U.esc(b.id);
    const mail = b.canale === 'email' || b.canale === 'entrambi';
    return `<div class="bz-carta" data-id="${id}">
      <div class="bz-meta"><b>${U.esc(b.cliente || '')}</b> <span class="tag">${U.esc(b.nomeMomento || '')}</span>
        <small>${this.ICONE[b.canale] || ''} ${U.esc(b.destinatario || 'manca il recapito')} · dal ${U.data(b.dovutoIl)}
        ${b.evento ? ' · ' + U.esc(b.evento.titolo || '') + ' ' + U.esc(b.evento.giorno || '') + ' ' + U.esc(b.evento.ora || '') : ''}
        ${b.tipo === 'sollecito' ? ' · residuo ' + U.euro(b.residuo) + (b.giorniRitardo > 0 ? ' · scaduta da ' + b.giorniRitardo + ' gg' : '') +
          ' · per te circa ' + U.euro(b.vale) : ''}</small></div>
      <input class="bz-dest" value="${U.esc(b.destinatario || '')}" placeholder="${b.canale === 'whatsapp' ? '📱 Numero WhatsApp (es. +39 333…)' : '✉️ Indirizzo mail'}"
        style="width:100%;margin:6px 0;${b.destinatario ? '' : 'border:2px solid #e0a020;background:#fffceb'}">
      ${mail ? `<input class="bz-oggetto" value="${U.esc(b.oggetto || '')}" placeholder="Oggetto della mail">` : ''}
      <textarea class="bz-testo" rows="${Math.min(10, Math.max(3, Math.ceil((b.testo || '').length / 80)))}">${U.esc(b.testo || '')}</textarea>
      ${b.biglietto ? `<label class="bz-big"><img src="/api/fidelizzazione/biglietto?nome=${encodeURIComponent(b.biglietto)}" alt="">
        <input type="checkbox" class="bz-allega" checked> allega il biglietto ${b.canale === 'whatsapp' ? '(il testo diventa la didascalia)' : '(in allegato alla mail)'}</label>` : ''}
      <div class="bz-azioni">
        <button class="b primario piccolo" onclick="Bozze.approva(this)">Approva e invia</button>
        <button class="b piccolo" onclick="Bozze.copia(this)">📋 Copia</button>
        <button class="b piccolo fantasma" onclick="Bozze.scarta(this)">${b.tipo === 'sollecito' ? 'Già fatto a mano' : 'Scarta'}</button>
      </div></div>`;
  },

  valori(bt){
    const c = bt.closest('.bz-carta'), id = c.dataset.id;
    const b = this.d.bozze.find(x => x.id === id) || {};
    const al = c.querySelector('.bz-allega');
    return {id, b, testo:c.querySelector('.bz-testo').value, oggetto:(c.querySelector('.bz-oggetto') || {}).value || '', allega:al ? al.checked : true,
            destinatario:(c.querySelector('.bz-dest') || {}).value || ''};
  },

  async approva(bt){
    const {id, b, testo, oggetto, allega, destinatario} = this.valori(bt);
    if(!destinatario.trim()) return avviso('Manca il recapito: scrivi il numero o la mail nella bozza', 'err');
    if(!confirm(`Inviare a ${b.cliente || ''} (${destinatario}) via ${b.canale === 'entrambi' ? 'WhatsApp e mail' : b.canale === 'email' ? 'mail' : 'WhatsApp'}?`)) return;
    bt.disabled = true;
    const r = await API.post('/bozze/approva', {id, testo, oggetto, canale:b.canale, allega, destinatario});
    bt.disabled = false;
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Inviato e archiviato nella cartella del cliente', 'ok');
    this.carica();
  },

  async scarta(bt){
    const {id, b, testo, oggetto} = this.valori(bt);
    if(b.tipo === 'sollecito' && !confirm('Segno questo sollecito come già fatto a mano? Non verrà riproposto.')) return;
    const r = await API.post('/bozze/scarta', {id, testo, oggetto, canale:b.canale});
    if(r.errore) return avviso(r.errore, 'err');
    this.carica();
  },

  async copia(bt){
    const {testo, oggetto} = this.valori(bt);
    try { await navigator.clipboard.writeText((oggetto ? 'Oggetto: ' + oggetto + '\n\n' : '') + testo); avviso('Copiato: incollalo in Outlook o WhatsApp', 'ok'); }
    catch(e){ avviso('Copia non riuscita: seleziona il testo e copia a mano', 'err'); }
  },

  async ritardo(chiave){
    const m = prompt('Di quanti minuti sei in ritardo?', '15');
    if(m === null) return;
    const r = await API.post('/bozze/ritardo', {chiave, minuti:m});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Bozza pronta: controllala e inviala', 'ok');
    this.carica();
  }
};
