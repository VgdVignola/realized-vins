/* Punti aperti di VinS — v1.114.0. Una sola lista per tutto ciò che resta aperto sulla piattaforma:
   da definire (serve una risposta da RA, RC, azienda o da Vincenzo), da configurare, da fare (sviluppo),
   errori e miglioramenti (anche dalle note vocali «Miglioramento VinS»). Dati in dati/vins-segnalazioni.json,
   copia leggibile in Hermes/Realized S.r.l./Tools/vins/PUNTI-APERTI-VINS.md. */
const PuntiAperti = {
  d:null, filtro:'', stato:'aperti',
  ICONE:{da_definire:'❓', da_configurare:'⚙️', da_fare:'🛠', errore:'🐞', miglioramento:'💡'},
  ST:{aperta:'aperto', in_corso:'in lavorazione', fatta:'chiuso'},

  // accanto alla voce del menu: quanti punti aperti per tipo (❓ risposte, ⚙️ configurare, 🛠 da fare, 🐞 errori, 💡 miglioramenti)
  COLORI:{da_definire:'#b45309', da_configurare:'#1d4ed8', da_fare:'#7c3aed', errore:'#dc2626', miglioramento:'#0e7490'},
  NOMI_BREVI:{da_definire:'risposte da avere', da_configurare:'da configurare', da_fare:'da fare', errore:'errori', miglioramento:'miglioramenti'},
  disegnaBadge(){
    const a = document.querySelector('#menu .cap[data-vista="punti"]');
    if(!a || !this.d) return;
    a.querySelector('.badge-pa')?.remove();
    const aperti = (this.d.segnalazioni || []).filter(x => x.stato !== 'fatta');
    const w = document.createElement('span');
    w.className = 'badge-pa';
    Object.keys(this.ICONE).forEach(k => {
      const n = aperti.filter(x => (x.categoria || 'miglioramento') === k).length;
      const c = document.createElement('span');
      c.className = 'bp' + (n ? '' : ' zero'); c.textContent = n;
      if(n) c.style.background = this.COLORI[k]; else c.style.color = this.COLORI[k];
      c.title = this.ICONE[k] + ' ' + n + ' ' + this.NOMI_BREVI[k];
      w.appendChild(c);
    });
    w.title = Object.keys(this.ICONE).map(k => this.ICONE[k] + ' ' + aperti.filter(x => (x.categoria || 'miglioramento') === k).length + ' ' + this.NOMI_BREVI[k]).join('\n');
    a.appendChild(w);
  },
  async aggiornaBadge(){ try { this.d = await API.get('/vins-segnalazioni'); this.disegnaBadge(); } catch(e){} },

  async render(){
    try { this.d = await API.get('/vins-segnalazioni'); this.disegnaBadge(); } catch(e){ return '<div class="vuoto-msg">Server non raggiungibile.</div>'; }
    const d = this.d, el = d.segnalazioni || [], cat = d.categorie || {};
    const aperti = el.filter(x => x.stato !== 'fatta');
    const conta = k => aperti.filter(x => (x.categoria || 'miglioramento') === k).length;
    const vis = el.filter(x => (!this.filtro || (x.categoria || 'miglioramento') === this.filtro) &&
      (this.stato === 'tutti' || (this.stato === 'aperti' ? x.stato !== 'fatta' : x.stato === 'fatta')));
    const chi = [...new Set(el.map(x => x.chi).filter(Boolean))];
    return `<h1>📌 Punti aperti di VinS</h1>
      <p class="occhiello">Tutto quello che resta da definire, configurare o sviluppare sulla piattaforma, con chi deve rispondere.
        Copia sempre aggiornata in <code>Tools/vins/PUNTI-APERTI-VINS.md</code>: si riparte da lì a ogni sessione di sviluppo.</p>
      <div class="pa-kpi">${Object.entries(cat).map(([k, n]) => `<button class="${this.filtro === k ? 'si' : ''}" onclick="PuntiAperti.filtro=PuntiAperti.filtro==='${k}'?'':'${k}';vaiA('punti')">
          <b>${this.ICONE[k]} ${conta(k)}</b><span>${U.esc(n)}</span></button>`).join('')}</div>
      <div class="pa-nuovo">
        <select id="pa-c">${Object.entries(cat).map(([k, n]) => `<option value="${k}">${this.ICONE[k]} ${U.esc(n)}</option>`).join('')}</select>
        <input id="pa-t" placeholder="Titolo del punto">
        <input id="pa-chi" list="pa-chi-l" placeholder="Chi deve rispondere (RA, RC, azienda, io…)"><datalist id="pa-chi-l">${[...new Set(['RA', 'RC Barbiero', 'Azienda', 'Responsabile operativo', 'Vincenzo', 'Sviluppo VinS', ...chi])].map(c => `<option value="${U.esc(c)}">`).join('')}</datalist>
        <textarea id="pa-d" rows="2" placeholder="Dettaglio: cosa manca, perché serve, dove si usa"></textarea>
        <button class="b primario" onclick="PuntiAperti.aggiungi()">+ Aggiungi</button>
      </div>
      <div class="pa-filtri"><select onchange="PuntiAperti.stato=this.value;vaiA('punti')">
        ${[['aperti', 'Aperti e in lavorazione'], ['chiusi', 'Chiusi'], ['tutti', 'Tutti']].map(([k, n]) => `<option value="${k}" ${this.stato === k ? 'selected' : ''}>${n}</option>`).join('')}</select>
        ${this.filtro ? `<button class="b piccolo" onclick="PuntiAperti.filtro='';vaiA('punti')">× ${U.esc(cat[this.filtro])}</button>` : ''}
        <span class="cl-origine">${vis.length} punti</span></div>
      ${Object.keys(cat).filter(k => !this.filtro || k === this.filtro).map(k => {
        const sub = vis.filter(x => (x.categoria || 'miglioramento') === k);
        return sub.length ? `<h3 class="pa-sez">${this.ICONE[k]} ${U.esc(cat[k])} (${sub.length})</h3>` + sub.map(x => this.riga(x)).join('') : '';
      }).join('') || '<div class="vuoto-msg">Nessun punto con questi filtri.</div>'}`;
  },

  riga(x){
    return `<div class="pa-riga st-${x.stato}">
      <div><b>${U.esc(x.titolo)}</b>${x.chi ? `<span class="pa-chi">${U.esc(x.chi)}</span>` : ''}
        <small>${U.esc(x.dettaglio || '')}</small>
        ${x.risposta ? `<small class="pa-risp">✔ ${U.esc(x.risposta)}</small>` : ''}
        <small class="cl-origine">${U.esc((x.creata || '').slice(0, 10))}${x.notaId ? ' · da nota vocale' : ''}</small></div>
      <div class="pa-az"><select onchange="PuntiAperti.imposta('${x.id}','stato',this.value)">${Object.entries(this.ST).map(([k, v]) => `<option value="${k}" ${x.stato === k ? 'selected' : ''}>${v}</option>`).join('')}</select>
        <button class="b piccolo" onclick="PuntiAperti.modifica('${x.id}')">✎</button></div></div>`;
  },

  async aggiungi(){
    const v = id => document.getElementById(id).value.trim();
    if(!v('pa-t')) return avviso('Scrivi il titolo', 'err');
    const r = await API.post('/vins-segnalazioni', {azione:'aggiungi', categoria:v('pa-c'), titolo:v('pa-t'), chi:v('pa-chi'), dettaglio:v('pa-d')});
    if(r.errore) return avviso(r.errore, 'err');
    vaiA('punti');
  },

  async imposta(id, k, v){
    const r = await API.post('/vins-segnalazioni', k === 'stato' ? {azione:'stato', id, stato:v} : {azione:'modifica', id, [k]:v});
    if(r.errore) return avviso(r.errore, 'err');
    this.d = r; this.disegnaBadge(); if(k === 'stato') avviso(v === 'fatta' ? 'Punto chiuso ✓' : 'Stato aggiornato', 'ok');
  },

  modifica(id){
    const x = this.d.segnalazioni.find(y => y.id === id), cat = this.d.categorie;
    modale(`<h2>Modifica il punto</h2>
      <div class="campo"><label>Titolo</label><input id="pm-t" value="${U.esc(x.titolo)}"></div>
      <div class="griglia g2"><div class="campo"><label>Tipo</label><select id="pm-c">${Object.entries(cat).map(([k, n]) => `<option value="${k}" ${(x.categoria || 'miglioramento') === k ? 'selected' : ''}>${n}</option>`).join('')}</select></div>
        <div class="campo"><label>Chi deve rispondere</label><input id="pm-chi" value="${U.esc(x.chi || '')}"></div></div>
      <div class="campo"><label>Dettaglio</label><textarea id="pm-d" rows="3">${U.esc(x.dettaglio || '')}</textarea></div>
      <div class="campo"><label>Risposta / decisione presa</label><textarea id="pm-r" rows="2" placeholder="Quando arriva la risposta, scrivila qui e chiudi il punto">${U.esc(x.risposta || '')}</textarea></div>
      <div class="azioni"><button class="b primario" onclick="PuntiAperti.salvaModifica('${id}')">Salva</button>
        <button class="b pericolo" onclick="PuntiAperti.elimina('${id}')">Elimina</button>
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },

  async salvaModifica(id){
    const v = k => document.getElementById(k).value;
    const r = await API.post('/vins-segnalazioni', {azione:'modifica', id, titolo:v('pm-t'), categoria:v('pm-c'), chi:v('pm-chi'), dettaglio:v('pm-d'), risposta:v('pm-r')});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); vaiA('punti');
  },

  async elimina(id){
    if(!confirm('Eliminare questo punto? Se è risolto, meglio chiuderlo (resta nello storico).')) return;
    await API.post('/vins-segnalazioni', {azione:'elimina', id});
    chiudiModale(); vaiA('punti');
  }
};
setTimeout(() => { PuntiAperti.aggiornaBadge(); setInterval(() => PuntiAperti.aggiornaBadge(), 5 * 60000); }, 1500);
