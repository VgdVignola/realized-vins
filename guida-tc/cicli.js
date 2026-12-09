/* v1.159.0 — 🔧 Cicli operativi: la libreria nel companybrain (24_LIBRERIA_TECNICA/Cicli, un .md per ciclo, anche in Obsidian).
   Per ogni ciclo: fasi tipo (accese di base) e varianti, con materiale, consumo e resa per fase; unità, macrocategoria, stato.
   Si modificano, si aggiungono, si duplicano; ogni salvataggio alza la versione e conserva la precedente.
   Il compilatore delle offerte e il preventivo dal sopralluogo leggono da qui. */

const Cicli = {
  d:null, q:'', aperto:null, bozza:null,

  async render(){
    try { this.d = await API.get('/cicli-lib'); } catch(e){ this.d = {cicli:[]}; }
    const q = this.q.toLowerCase();
    const el = this.d.cicli.filter(c => !q || (c.titolo + ' ' + c.macro + ' ' + c.sotto + ' ' + c.fasi.map(f => f.testo).join(' ')).toLowerCase().includes(q));
    const gruppi = {};
    el.forEach(c => (gruppi[c.macro || 'Senza categoria'] = gruppi[c.macro || 'Senza categoria'] || []).push(c));
    return `<h1>🔧 Cicli operativi</h1>
      <p class="occhiello">La libreria dei cicli: fasi, materiali e rese di ogni lavorazione. Sta nel companybrain
        (<code>${U.esc((this.d.cartella || '').split('/companybrain/')[1] || '')}</code>), si apre anche in Obsidian.
        Il compilatore delle offerte e il preventivo dal sopralluogo usano questi cicli.</p>
      <div class="azioni"><input type="search" placeholder="🔍 Cerca un ciclo, una fase, un materiale…" value="${U.esc(this.q)}" style="flex:1;min-width:240px"
          oninput="Cicli.q=this.value;clearTimeout(Cicli._t);Cicli._t=setTimeout(()=>vaiA('cicli'),300)">
        <button class="b giallo" onclick="Cicli.modifica()">+ Nuovo ciclo</button></div>
      <p class="cl-origine">${this.d.cicli.length} cicli · ${this.d.cicli.filter(c => c.stato === 'verificato').length} verificati ·
        ${this.d.cicli.filter(c => c.stato !== 'verificato').length} da verificare</p>
      ${Object.keys(gruppi).sort().map(g => `<h3>${U.esc(g)}</h3><div class="ci-griglia">${gruppi[g].map(c => `<div class="scheda ci-carta" onclick='Cicli.modifica(${JSON.stringify(c.titolo)})'>
          <b>${U.esc(c.titolo.charAt(0) + c.titolo.slice(1).toLowerCase())}</b>
          <small class="cl-origine">${U.esc(c.sotto || '')}${c.unita ? ' · ' + U.esc(c.unita) : ''} · v${c.versione} · ${c.fasi.filter(f => f.tipo).length} fasi tipo${c.fasi.some(f => !f.tipo) ? ' + ' + c.fasi.filter(f => !f.tipo).length + ' varianti' : ''}
            ${c.offerteAlbert ? ' · ' + c.offerteAlbert + ' offerte gestionale' : ''}</small>
          <span class="ci-stato ${c.stato === 'verificato' ? 'ok' : ''}">${U.esc(c.stato)}</span></div>`).join('')}</div>`).join('') || '<div class="vuoto-msg">Nessun ciclo.</div>'}`;
  },

  modifica(titolo, base){
    const c = base || (titolo ? this.d.cicli.find(x => x.titolo === titolo) : null) || {titolo:'', macro:'', sotto:'', unita:'', stato:'da verificare', fasi:[{testo:'', tipo:true}], note:''};
    this.bozza = JSON.parse(JSON.stringify(c)); this.aperto = base ? '' : (titolo || '');
    this.disegna();
  },
  disegna(){
    const c = this.bozza, macro = [...new Set(this.d.cicli.map(x => x.macro).filter(Boolean))];
    modale(`<h3>${this.aperto ? '🔧 ' + U.esc(c.titolo) + ' <small class="cl-origine">v' + c.versione + '</small>' : '+ Nuovo ciclo'}</h3>
      <div class="griglia g2">
        <div class="campo"><label>Titolo (come nell'offerta)</label><input value="${U.esc(c.titolo)}" oninput="Cicli.bozza.titolo=this.value.toUpperCase()"></div>
        <div class="campo"><label>Unità</label><select onchange="Cicli.bozza.unita=this.value">${['', 'mq', 'ml', 'cad', 'a corpo'].map(u => `<option ${c.unita === u ? 'selected' : ''}>${u}</option>`).join('')}</select></div>
        <div class="campo"><label>Macrocategoria</label><input list="ci-macro" value="${U.esc(c.macro)}" oninput="Cicli.bozza.macro=this.value"><datalist id="ci-macro">${macro.map(m => `<option value="${U.esc(m)}">`).join('')}</datalist></div>
        <div class="campo"><label>Sottocategoria</label><input value="${U.esc(c.sotto)}" oninput="Cicli.bozza.sotto=this.value"></div>
        <div class="campo"><label>Stato</label><select onchange="Cicli.bozza.stato=this.value">${['da verificare', 'verificato'].map(s => `<option ${c.stato === s ? 'selected' : ''}>${s}</option>`).join('')}</select></div>
      </div>
      <h4>Fasi <small class="cl-origine">☑ fase tipo (accesa di base) · ☐ variante · materiale, consumo e resa servono al calcolo</small></h4>
      <div id="ci-fasi">${c.fasi.map((f, i) => `<div class="ci-fase">
          <div class="ci-fase-testa"><input type="checkbox" ${f.tipo ? 'checked' : ''} onchange="Cicli.bozza.fasi[${i}].tipo=this.checked" title="Fase tipo">
            <b>${i + 1}</b><span style="flex:1"></span>
            <button class="b fantasma piccolo" onclick="Cicli.sposta(${i},-1)" title="Su">↑</button><button class="b fantasma piccolo" onclick="Cicli.sposta(${i},1)" title="Giù">↓</button>
            <button class="b fantasma piccolo" onclick="Cicli.bozza.fasi.splice(${i},1);Cicli.disegna()">×</button></div>
          <textarea oninput="Cicli.bozza.fasi[${i}].testo=this.value">${U.esc(f.testo)}</textarea>
          <div class="ci-attr">${[['materiale', 'materiale (es. Bioscud BT)'], ['consumo', 'consumo (es. 2 kg/mq)'], ['resa', 'resa (es. 30 ml/giorno)']]
            .map(([k, ph]) => `<input placeholder="${ph}" value="${U.esc(f[k] || '')}" oninput="Cicli.bozza.fasi[${i}]['${k}']=this.value">`).join('')}</div></div>`).join('')}</div>
      <button class="b piccolo" onclick="Cicli.bozza.fasi.push({testo:'',tipo:false});Cicli.disegna()">+ Fase</button>
      <div class="campo" style="margin-top:8px"><label>Note</label><textarea oninput="Cicli.bozza.note=this.value">${U.esc(c.note || '')}</textarea></div>
      <div class="azioni"><button class="b primario" onclick="Cicli.salva()">💾 Salva${this.aperto ? ' (nuova versione)' : ''}</button>
        ${this.aperto ? `<button class="b" onclick="Cicli.duplica()">⧉ Duplica come variante</button><button class="b" onclick="Cicli.versioni()">🕘 Versioni</button>` : ''}
        <button class="b fantasma" onclick="chiudiModale()">Annulla</button></div>`);
  },
  sposta(i, d){ const f = this.bozza.fasi, j = i + d; if(j < 0 || j >= f.length) return; [f[i], f[j]] = [f[j], f[i]]; this.disegna(); },
  duplica(){ const c = JSON.parse(JSON.stringify(this.bozza)); c.titolo = c.titolo + ' – VARIANTE'; c.versione = 0; c.stato = 'da verificare'; this.modifica('', c); },
  async salva(){
    if(!this.bozza.titolo.trim()) return avviso('Serve il titolo', 'err');
    const r = await API.post('/cicli-lib/salva', {ciclo:this.bozza, titoloPrima:this.aperto});
    if(r.errore) return avviso(r.errore, 'err');
    chiudiModale(); avviso('Ciclo salvato · versione ' + r.versione, 'ok'); vaiA('cicli');
  },
  async versioni(){
    const r = await API.get('/cicli-lib?versioni=' + encodeURIComponent(this.aperto));
    const att = this.bozza;
    modale(`<h3>🕘 Versioni · ${U.esc(this.aperto)}</h3><p class="cl-origine">Attuale: v${att.versione}. Le precedenti restano in <code>Cicli/_versioni</code>.</p>
      ${(r.versioni || []).length ? r.versioni.map(v => `<details><summary>v${v.versione} · ${U.esc(v.aggiornato)} · ${v.fasi.length} fasi</summary>
        <ol>${v.fasi.map(f => `<li>${f.tipo ? '' : '<i>(variante)</i> '}${U.esc(f.testo)}</li>`).join('')}</ol>
        <button class="b piccolo" onclick='Cicli.ripristina(${JSON.stringify(v.versione)})'>↩ Usa questa versione</button></details>`).join('')
        : '<p>Nessuna versione precedente.</p>'}
      <div class="azioni"><button class="b" onclick="Cicli.disegna()">← Torna al ciclo</button></div>`);
    this._versioni = r.versioni || [];
  },
  ripristina(n){
    const v = this._versioni.find(x => x.versione === n); if(!v) return;
    this.bozza.fasi = JSON.parse(JSON.stringify(v.fasi)); this.bozza.note = v.note; this.disegna();
    avviso('Fasi della v' + n + ' caricate: salva per renderle attuali', 'ok');
  },
};
