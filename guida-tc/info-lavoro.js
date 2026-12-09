/* v1.140.0 — Info di lavoro: le informazioni generali sul lavoro che non sono clienti né possibili clienti.
   Colleghi e responsabili Realized S.r.l. (es. Gennaro, responsabile nazionale Campania), referenti di sede,
   fornitori, conoscenti utili, uffici, regole e contatti. Si scrivono qui o arrivano dalle note vocali
   (azione «ℹ️ Info di lavoro»). Dati in dati/info-lavoro.json. */

const InfoLavoro = {
  d:{voci:[], tipi:{}}, q:'', tipo:'',
  ICONE:{persona:'👤', ufficio:'🏢', fornitore:'🤝', regola:'📘', contatto:'📇', altro:'ℹ️'},

  async render(){
    try { this.d = await API.get('/info-lavoro'); } catch(e){}
    return `<h1>Info di lavoro</h1>
      <p class="occhiello">Chi è chi e cosa sapere sul lavoro: colleghi, referenti, uffici, fornitori, regole e contatti utili.
        Non sono clienti né possibili clienti. Arrivano anche dalle note vocali (azione «ℹ️ Info di lavoro»).</p>
      <div class="azioni">
        <input type="search" id="il-q" placeholder="🔍 Cerca per nome, ruolo, azienda, parola…" value="${U.esc(this.q)}"
          oninput="InfoLavoro.q=this.value;InfoLavoro.disegna()" style="flex:1;min-width:240px">
        <select onchange="InfoLavoro.tipo=this.value;InfoLavoro.disegna()"><option value="">Tutti i tipi</option>
          ${Object.entries(this.d.tipi || {}).map(([k, t]) => `<option value="${k}" ${this.tipo === k ? 'selected' : ''}>${this.ICONE[k] || ''} ${U.esc(t)}</option>`).join('')}</select>
        <button class="b giallo" onclick="InfoLavoro.modifica()">+ Nuova info</button>
      </div>
      <div id="il-elenco">${this.elenco()}</div>`;
  },

  filtrate(){
    const parole = this.q.toLowerCase().split(/\s+/).filter(Boolean);
    return (this.d.voci || []).filter(v => (!this.tipo || v.tipo === this.tipo) &&
      parole.every(p => [v.titolo, v.testo, v.ruolo, v.azienda, v.telefono, v.email, v.tag, v.fonte].join(' ').toLowerCase().includes(p)))
      .sort((a, b) => (a.titolo || '').localeCompare(b.titolo || '', 'it', {sensitivity:'base'}));
  },
  disegna(){ const el = document.getElementById('il-elenco'); if(el) el.innerHTML = this.elenco(); },

  elenco(){
    const x = this.filtrate();
    if(!x.length) return '<div class="vuoto-msg">Nessuna informazione' + (this.q || this.tipo ? ' con questi filtri' : ': aggiungine una o usa le note vocali') + '.</div>';
    return `<div class="il-griglia">${x.map(v => `<div class="scheda il-voce">
        <div class="il-testa"><b>${this.ICONE[v.tipo] || 'ℹ️'} ${U.esc(v.titolo)}</b>
          <span class="tag">${U.esc((this.d.tipi || {})[v.tipo] || v.tipo || '')}</span></div>
        ${v.ruolo || v.azienda ? `<div class="cl-origine">${U.esc([v.ruolo, v.azienda].filter(Boolean).join(' · '))}</div>` : ''}
        ${v.testo ? `<p>${U.esc(v.testo).replace(/\n/g, '<br>')}</p>` : ''}
        ${v.telefono || v.email ? `<p>${v.telefono ? `📞 <a href="tel:${U.esc(v.telefono)}">${U.esc(v.telefono)}</a> ` : ''}${v.email ? `✉️ <a href="mailto:${U.esc(v.email)}">${U.esc(v.email)}</a>` : ''}</p>` : ''}
        <small class="cl-origine">${U.esc(v.fonte || '')}${v.creata ? ' · ' + U.data(v.creata.slice(0, 10)) : ''}${v.tag ? ' · #' + U.esc(v.tag) : ''}</small>
        <div class="azioni"><button class="b piccolo" onclick="InfoLavoro.modifica('${v.id}')">✏️ Modifica</button>
          <button class="b piccolo fantasma" onclick="InfoLavoro.elimina('${v.id}')">Elimina</button></div>
      </div>`).join('')}</div>`;
  },

  modifica(id){
    const v = (this.d.voci || []).find(x => x.id === id) || {};
    const campo = (k, t, tipo) => `<div class="campo"><label>${t}</label><input id="il-${k}" type="${tipo || 'text'}" value="${U.esc(v[k] || '')}"></div>`;
    modale(`<h3>${id ? 'Modifica' : 'Nuova'} info di lavoro</h3>
      <div class="griglia g2">
        ${campo('titolo', 'Titolo (nome e ruolo, o argomento)')}
        <div class="campo"><label>Tipo</label><select id="il-tipo">${Object.entries(this.d.tipi || {}).map(([k, t]) =>
          `<option value="${k}" ${v.tipo === k ? 'selected' : ''}>${this.ICONE[k] || ''} ${U.esc(t)}</option>`).join('')}</select></div>
        ${campo('ruolo', 'Ruolo')}${campo('azienda', 'Azienda / sede')}
        ${campo('telefono', 'Telefono', 'tel')}${campo('email', 'Email', 'email')}
        ${campo('tag', 'Parola chiave (facoltativa)')}${campo('fonte', 'Fonte (dove / quando)')}
      </div>
      <div class="campo"><label>Cosa sapere</label><textarea id="il-testo" style="min-height:110px">${U.esc(v.testo || '')}</textarea></div>
      <div class="azioni"><button class="b primario" onclick="InfoLavoro.salva('${id || ''}')">Salva</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },
  async salva(id){
    const g = k => (document.getElementById('il-' + k) || {}).value || '';
    const voce = {id, titolo:g('titolo'), tipo:g('tipo'), ruolo:g('ruolo'), azienda:g('azienda'), telefono:g('telefono'),
      email:g('email'), tag:g('tag'), fonte:g('fonte') || 'scritta a mano', testo:g('testo')};
    const r = await API.post('/info-lavoro', {azione: id ? 'modifica' : 'aggiungi', voce});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Salvata', 'ok'); vaiA('info');
  },
  async elimina(id){
    if(!confirm('Eliminare questa informazione?')) return;
    const r = await API.post('/info-lavoro', {azione:'elimina', voce:{id}});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('Eliminata', 'ok'); vaiA('info');
  },
};
