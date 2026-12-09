/* Libreria dei modelli — consultazione, compilazione e invio */

const Libreria = {
  gruppo:'', cerca:'', apertoId:null, miei:[], contesto:{},

  async carica(){
    const r = await API.get('/modelli');
    this.miei = r.modelli || [];
  },

  tutti(){
    const modificati = {};
    this.miei.forEach(m => modificati[m.id] = m);
    const base = MODELLI.map(m => Object.assign({}, m, modificati[m.id] || {},
      {daCatalogo:true, modificato: !!modificati[m.id]}));
    const propri = this.miei.filter(m => !MODELLI.some(b => b.id === m.id))
      .map(m => Object.assign({}, m, {daCatalogo:false}));
    return base.concat(propri);
  },

  async render(){
    await this.carica();
    const tutti = this.tutti();
    const q = this.cerca.toLowerCase().trim();
    const visibili = tutti.filter(m => {
      if(this.gruppo && m.gruppo !== this.gruppo) return false;
      if(!q) return true;
      return [m.nome, m.corpo, m.quando, m.oggetto].some(v => (v||'').toLowerCase().includes(q));
    });

    const perGruppo = {};
    visibili.forEach(m => (perGruppo[m.gruppo] = perGruppo[m.gruppo] || []).push(m));

    return `
      <h1>Libreria dei modelli</h1>
      <p class="occhiello">I testi pronti da usare: mail, telefonate, script di vendita,
        documenti operativi e procedure. Dove il mansionario detta le parole esatte,
        il testo è quello del manuale.</p>

      <div class="griglia g2" style="margin-bottom:14px">
        <div class="campo"><label>Cerca</label>
          <input type="text" placeholder="sollecito, obiezione, sopralluogo…"
            value="${U.esc(this.cerca)}" oninput="Libreria.setCerca(this.value)"></div>
        <div class="campo"><label>Tipo</label>
          <select onchange="Libreria.setGruppo(this.value)">
            <option value="">Tutti (${tutti.length})</option>
            ${Object.keys(GRUPPI_MODELLI).map(k => {
              const n = tutti.filter(m => m.gruppo === k).length;
              return `<option value="${k}" ${this.gruppo===k?'selected':''}>${GRUPPI_MODELLI[k].icona} ${GRUPPI_MODELLI[k].nome} (${n})</option>`;
            }).join('')}
          </select></div>
      </div>

      <div class="azioni" style="margin-top:0">
        <button class="b primario" onclick="Libreria.modifica()">+ Nuovo modello</button>
        <button class="b" onclick="Libreria.esportaTutti()">Esporta la libreria in markdown</button>
      </div>

      ${Object.keys(perGruppo).length ? Object.keys(perGruppo).map(g => `
        <h2>${GRUPPI_MODELLI[g] ? GRUPPI_MODELLI[g].icona + ' ' + GRUPPI_MODELLI[g].nome : g}</h2>
        <p style="color:var(--tenue);font-size:14px;margin-top:-6px">
          ${U.esc((GRUPPI_MODELLI[g]||{}).nota || '')}</p>
        <div class="modelli">
          ${perGruppo[g].map(m => `
            <div class="modello" onclick="Libreria.apri('${U.esc(m.id)}')">
              <div class="testa">
                <div class="nome">${U.esc(m.nome)}</div>
                ${m.capitolo ? `<span class="cap">cap. ${m.capitolo}</span>` : ''}
              </div>
              ${m.quando ? `<div class="quando">${U.esc(m.quando)}</div>` : ''}
              <div class="anteprima">${U.esc((m.corpo||'').replace(/\n+/g,' ').slice(0,150))}…</div>
              ${m.modificato ? '<div class="segno">adattato da te</div>' :
                (!m.daCatalogo ? '<div class="segno">tuo</div>' : '')}
            </div>`).join('')}
        </div>`).join('') :
        '<div class="vuoto-msg">Nessun modello con questi filtri.</div>'}
    `;
  },

  setCerca(v){ this.cerca = v; vaiA('libreria'); },
  setGruppo(v){ this.gruppo = v; vaiA('libreria'); },

  /* ------------------------ segnaposto ------------------------ */
  valori(){
    const p = STATO.config.profilo || {};
    const c = this.contesto.cliente || {};
    const pr = this.contesto.proposta || {};
    return {
      'cliente':     c.nome || '',
      'studio':      c.studio || '',
      'citta':       c.citta || '',
      'condominio':  pr.condominio || '',
      'lavorazione': pr.lavorazioneNome || '',
      'importo':     pr.importo ? U.euro2(pr.importo) : '',
      'protocollo':  pr.id ? 'ACR-' + new Date().getFullYear() + '-' + pr.id.slice(-5).toUpperCase() : '',
      'fattura':     this.contesto.fattura || '',
      'scadenza':    this.contesto.scadenza ? U.data(this.contesto.scadenza) : '',
      'data':        U.data(U.oggi()),
      'io.nome':     p.nome || '', 'io.ruolo': p.ruolo || '',
      'io.telefono': p.telefono || '', 'io.email': p.email || '',
      'io.sede':     p.sede || ''
    };
  },

  compila(testo){
    const v = this.valori();
    return (testo || '').replace(/\{\{([\w.]+)\}\}/g, (tutto, chiave) => {
      const val = v[chiave];
      return (val === undefined || val === '') ? '[' + chiave + ']' : val;
    });
  },

  mancanti(testo){
    const v = this.valori();
    const trovati = [...(testo || '').matchAll(/\{\{([\w.]+)\}\}/g)].map(m => m[1]);
    return [...new Set(trovati)].filter(k => !v[k]);
  },

  /* --------------------------- scheda -------------------------- */
  apri(id){
    const m = this.tutti().find(x => x.id === id);
    if(!m) return;
    this.apertoId = id;
    const cl = STATO.clienti || [];
    const pr = STATO.proposte || [];
    const mancano = this.mancanti((m.oggetto||'') + ' ' + m.corpo);

    modale(`
      <h3>${U.esc(m.nome)}
        ${m.capitolo ? `<a href="#c${m.capitolo}" onclick="chiudiModale();vaiA('c${m.capitolo}')"
          style="font-size:13px;font-weight:400">capitolo ${m.capitolo} →</a>` : ''}</h3>
      ${m.quando ? `<div class="box giallo"><div class="tit">Quando si usa</div>
        <p>${U.esc(m.quando)}</p></div>` : ''}

      <div class="griglia g2">
        <div class="campo"><label>Compila per il cliente</label>
          <select id="lb-cliente" onchange="Libreria.setContesto()">
            <option value="">— nessuno, lascio i segnaposto —</option>
            ${cl.map(c => `<option value="${c.id}" ${this.contesto.cliente&&this.contesto.cliente.id===c.id?'selected':''}>${U.esc(c.nome)}</option>`).join('')}
          </select></div>
        <div class="campo"><label>Proposta / cantiere</label>
          <select id="lb-proposta" onchange="Libreria.setContesto()">
            <option value="">— nessuna —</option>
            ${pr.map(p => `<option value="${p.id}" ${this.contesto.proposta&&this.contesto.proposta.id===p.id?'selected':''}>${U.esc((p.condominio||p.cliente||'senza nome'))}</option>`).join('')}
          </select></div>
      </div>
      ${(mancano.includes('fattura') || mancano.includes('scadenza')) ? `
      <div class="griglia g2" style="margin-top:12px">
        <div class="campo"><label>Numero fattura</label>
          <input type="text" id="lb-fattura" value="${U.esc(this.contesto.fattura||'')}"
            oninput="Libreria.contesto.fattura=this.value;Libreria.aggiorna()"></div>
        <div class="campo"><label>Nuova scadenza</label>
          <input type="date" id="lb-scadenza" value="${this.contesto.scadenza||''}"
            onchange="Libreria.contesto.scadenza=this.value;Libreria.aggiorna()"></div>
      </div>` : ''}

      <div id="lb-esito" style="margin-top:16px">${this.esito(m)}</div>

      <div class="azioni">
        <button class="b primario" onclick="Libreria.copia()">Copia il testo</button>
        ${m.gruppo === 'mail' ? `<button class="b" onclick="Libreria.mail()">Apri nel client di posta</button>
          <button class="b" onclick="Libreria.whatsapp()">Manda su WhatsApp</button>` : ''}
        ${m.gruppo === 'documenti' ? `<button class="b" onclick="Libreria.pdf()">Genera PDF</button>` : ''}
        <button class="b" onclick="Libreria.stampa()">Stampa</button>
        <button class="b fantasma" onclick="Libreria.modifica('${U.esc(m.id)}')">Adatta il testo</button>
      </div>
      ${m.dopo ? `<div class="box blu"><div class="tit">Subito dopo</div>
        <p>${U.esc(m.dopo)}</p></div>` : ''}
    `);
  },

  esito(m){
    m = m || this.tutti().find(x => x.id === this.apertoId);
    const mancano = this.mancanti((m.oggetto||'') + ' ' + m.corpo);
    return `
      ${m.oggetto ? `<div class="campo" style="margin-bottom:10px">
        <label>Oggetto</label>
        <input type="text" id="lb-oggetto" value="${U.esc(this.compila(m.oggetto))}"></div>` : ''}
      <div class="campo"><label>Testo</label>
        <textarea id="lb-corpo" style="min-height:300px;line-height:1.6">${U.esc(this.compila(m.corpo))}</textarea></div>
      ${mancano.length ? `<p style="font-size:13px;color:var(--att);margin-top:7px">
        Da completare a mano: ${mancano.map(k => '<code>' + U.esc(k) + '</code>').join(' · ')}
        — compaiono fra parentesi quadre nel testo.</p>` : ''}`;
  },

  setContesto(){
    const idc = (document.getElementById('lb-cliente')||{}).value;
    const idp = (document.getElementById('lb-proposta')||{}).value;
    this.contesto.cliente = STATO.clienti.find(c => c.id === idc) || null;
    this.contesto.proposta = STATO.proposte.find(p => p.id === idp) || null;
    if(this.contesto.proposta && !this.contesto.cliente)
      this.contesto.cliente = STATO.clienti.find(c => c.id === this.contesto.proposta.clienteId) || null;
    this.aggiorna();
  },

  aggiorna(){
    const d = document.getElementById('lb-esito');
    if(d) d.innerHTML = this.esito();
  },

  testo(){ return (document.getElementById('lb-corpo')||{}).value || ''; },
  oggetto(){ return (document.getElementById('lb-oggetto')||{}).value || ''; },

  copia(){ U.copia(this.testo()); },

  mail(){
    const c = this.contesto.cliente;
    location.href = 'mailto:' + encodeURIComponent(c && c.email ? c.email : '') +
      '?subject=' + encodeURIComponent(this.oggetto()) +
      '&body=' + encodeURIComponent(this.testo());
  },

  whatsapp(){
    const c = this.contesto.cliente;
    const t = encodeURIComponent(this.testo());
    if(c && c.telefono) window.open('https://wa.me/' + U.telPulito(c.telefono) + '?text=' + t, '_blank');
    else window.open('https://wa.me/?text=' + t, '_blank');
  },

  documentoHtml(){
    const m = this.tutti().find(x => x.id === this.apertoId) || {};
    return `<!doctype html><html lang="it"><head><meta charset="utf-8">
      <title>${U.esc(m.nome||'')}</title>${STILE_DOC}
      <style>.testo{white-space:pre-wrap;font-size:11pt;line-height:1.6}</style></head><body>
      <div class="testata"><div><div class="marchio">REALIZED</div>
        <div class="claim">RIPRISTINO SISTEMI REALIZED</div></div>
        <div class="rif">${U.data(U.oggi())}</div></div>
      <h1>${U.esc(m.nome||'')}</h1>
      ${this.oggetto() ? '<p><strong>' + U.esc(this.oggetto()) + '</strong></p>' : ''}
      <div class="testo">${U.esc(this.testo())}</div>
      <div class="pie"><span>Realized</span><span>Capitolo ${m.capitolo||''} del mansionario</span></div>
      </body></html>`;
  },

  stampa(){
    const w = window.open('', '_blank');
    w.document.write(this.documentoHtml()); w.document.close();
    setTimeout(() => w.print(), 400);
  },

  async pdf(){
    const m = this.tutti().find(x => x.id === this.apertoId) || {};
    const r = await API.post('/pdf', {html:this.documentoHtml(),
      nome: m.nome + ' ' + U.oggi(), cartella:'proposte'});
    if(r.errore) return avviso(r.errore, 'err');
    avviso('PDF salvato in output/proposte', 'ok');
    API.post('/apri', {percorso:r.percorso});
  },

  /* ------------------------- modifica -------------------------- */
  modifica(id){
    const m = id ? this.tutti().find(x => x.id === id) : {gruppo:'mail'};
    chiudiModale();
    setTimeout(() => modale(`
      <h3>${id ? 'Adatta il modello' : 'Nuovo modello'}</h3>
      ${id ? `<p style="font-size:13.5px;color:var(--tenue)">Il testo originale del
        mansionario resta disponibile: puoi sempre tornare indietro con «Ripristina».</p>` : ''}
      <div class="griglia g2">
        <div class="campo"><label>Nome *</label>
          <input type="text" id="lm-nome" value="${U.esc(m.nome||'')}"></div>
        <div class="campo"><label>Tipo</label>
          <select id="lm-gruppo">
            ${Object.keys(GRUPPI_MODELLI).map(k =>
              `<option value="${k}" ${m.gruppo===k?'selected':''}>${GRUPPI_MODELLI[k].nome}</option>`).join('')}
          </select></div>
      </div>
      <div class="campo" style="margin-top:12px"><label>Quando si usa</label>
        <input type="text" id="lm-quando" value="${U.esc(m.quando||'')}"></div>
      <div class="campo" style="margin-top:12px"><label>Oggetto (solo per le mail)</label>
        <input type="text" id="lm-oggetto" value="${U.esc(m.oggetto||'')}"></div>
      <div class="campo" style="margin-top:12px"><label>Testo</label>
        <textarea id="lm-corpo" style="min-height:320px">${U.esc(m.corpo||'')}</textarea>
        <span class="aiuto">segnaposto: {{cliente}} {{studio}} {{condominio}} {{importo}}
          {{fattura}} {{scadenza}} {{lavorazione}} {{protocollo}} {{data}}
          {{io.nome}} {{io.ruolo}} {{io.telefono}} {{io.email}}</span></div>
      <div class="campo" style="margin-top:12px"><label>Subito dopo</label>
        <input type="text" id="lm-dopo" value="${U.esc(m.dopo||'')}"></div>
      <div class="azioni">
        <button class="b primario" onclick="Libreria.salva('${U.esc(id||'')}')">Salva</button>
        ${id && m.modificato ? `<button class="b pericolo" onclick="Libreria.ripristina('${U.esc(id)}')">Ripristina l’originale</button>` : ''}
        ${id && !m.daCatalogo ? `<button class="b pericolo" onclick="Libreria.elimina('${U.esc(id)}')">Elimina</button>` : ''}
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button>
      </div>`), 80);
  },

  async salva(id){
    const v = k => (document.getElementById('lm-' + k)||{}).value || '';
    if(!v('nome').trim() || !v('corpo').trim())
      return avviso('Nome e testo sono obbligatori', 'err');
    const base = id ? (MODELLI.find(x => x.id === id) || {}) : {};
    const voce = {
      id: id || ('mio-' + U.id()),
      gruppo: v('gruppo'), nome: v('nome').trim(), quando: v('quando'),
      oggetto: v('oggetto'), corpo: v('corpo'), dopo: v('dopo'),
      capitolo: base.capitolo || null
    };
    const r = await API.post('/modelli/salva', {modello: voce});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Modello salvato', 'ok'); vaiA('libreria');
  },

  async ripristina(id){
    if(!confirm('Tornare al testo originale del mansionario?')) return;
    await API.post('/modelli/elimina', {id});
    chiudiModale(); avviso('Testo originale ripristinato', 'ok'); vaiA('libreria');
  },

  async elimina(id){
    if(!confirm('Eliminare questo modello?')) return;
    await API.post('/modelli/elimina', {id});
    chiudiModale(); avviso('Modello eliminato'); vaiA('libreria');
  },

  esportaTutti(){
    const tutti = this.tutti();
    const righe = ['# Libreria dei modelli', '',
      'Esportata il ' + U.data(U.oggi()) + ' — ' + tutti.length + ' modelli.',
      'I testi provengono dal Mansionario del Consulente Commerciale.', ''];
    Object.keys(GRUPPI_MODELLI).forEach(g => {
      const gruppo = tutti.filter(m => m.gruppo === g);
      if(!gruppo.length) return;
      righe.push('', '## ' + GRUPPI_MODELLI[g].nome, '');
      gruppo.forEach(m => {
        righe.push('### ' + m.nome + (m.capitolo ? ' _(capitolo ' + m.capitolo + ')_' : ''), '');
        if(m.quando) righe.push('> ' + m.quando, '');
        if(m.oggetto) righe.push('**Oggetto:** ' + m.oggetto, '');
        righe.push('```', m.corpo, '```', '');
        if(m.dopo) righe.push('_Subito dopo:_ ' + m.dopo, '');
      });
    });
    U.scarica('libreria-modelli-' + U.oggi() + '.md', righe.join('\n'),
      'text/markdown;charset=utf-8');
  }
};
