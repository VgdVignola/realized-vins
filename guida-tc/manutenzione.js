/* Manutenzione file — ottimizzazione delle foto (sotto 1 MB, 150 dpi) e rinomina di
   foto e documenti secondo lo standard: intestatario_indirizzo_AAAA-MM-GG_HHMM.
   Si lavora su tutto l'archivio o cartella per cartella; gli originali si conservano
   sempre; i file già caricati su gestionale non si rinominano più. */

const Manutenzione = {
  radici:[], radice:'', cartella:'', ricorsivo:true, scheda:'ottimizza',
  analisi:null, nomi:null, livello:'archivio', soglia:1,

  render(){
    setTimeout(() => this.avvio(), 0);
    return `<h1>Manutenzione file</h1>
      <p class="occhiello">Foto più leggere e nomi a norma in tutto l’archivio. Gli originali delle foto si conservano sempre
        (in <code>dati/originali-foto</code>, sul disco locale) e ogni operazione finisce nel registro.</p>
      <div id="mn-box"><p class="cl-origine">Carico…</p></div>`;
  },

  async avvio(){
    const r = await API.get('/manutenzione/radici');
    this.radici = r.radici || [];
    if(!this.radici.some(x => x.id === this.radice)) this.radice = (this.radici[0] || {}).id || '';
    await this.cerca();
  },

  fmt(b){ return b >= 1e9 ? (b / 1e9).toFixed(2) + ' GB' : b >= 1e6 ? (b / 1e6).toFixed(1) + ' MB' : Math.round(b / 1e3) + ' KB'; },

  q(){ return `radice=${encodeURIComponent(this.radice)}&cartella=${encodeURIComponent(this.cartella)}&ricorsivo=${this.ricorsivo ? 1 : 0}`; },

  async cerca(){
    const box = document.getElementById('mn-box');
    if(box) box.innerHTML = '<p class="cl-origine">Cerco nell’archivio…</p>';
    this.analisi = await API.get('/manutenzione/analisi?' + this.q() + '&soglia=' + Math.round(this.soglia * 1e6));
    this.disegna();
  },

  disegna(){
    const box = document.getElementById('mn-box');
    if(!box) return;
    const a = this.analisi || {cartelle:[], grandi:[]};
    if(a.errore){ box.innerHTML = '<div class="vuoto-msg">' + U.esc(a.errore) + '</div>'; return; }
    const tutte = (this.tutteCartelle = this.tutteCartelle && this.cartella ? this.tutteCartelle : a.cartelle.map(c => c.cartella));
    box.innerHTML = `<div class="scheda mn-ambito">
        <label>Dove <select onchange="Manutenzione.radice=this.value; Manutenzione.cartella=''; Manutenzione.tutteCartelle=null; Manutenzione.cerca()">
          ${this.radici.map(r => `<option value="${r.id}" ${r.id === this.radice ? 'selected' : ''}>${U.esc(r.nome)}</option>`).join('')}</select></label>
        <label>Ambito <select onchange="Manutenzione.cartella=this.value; Manutenzione.cerca()">
          <option value="">Tutto l’archivio</option>
          ${tutte.filter(Boolean).map(c => `<option value="${U.esc(c)}" ${c === this.cartella ? 'selected' : ''}>${U.esc(c)}</option>`).join('')}</select></label>
        <label><input type="checkbox" ${this.ricorsivo ? 'checked' : ''} onchange="Manutenzione.ricorsivo=this.checked; Manutenzione.cerca()"> con le sottocartelle</label>
        <div class="tab-bar">
          <button class="b piccolo ${this.scheda === 'ottimizza' ? 'primario' : ''}" onclick="Manutenzione.scheda='ottimizza'; Manutenzione.disegna()">🗜 Ottimizza foto</button>
          <button class="b piccolo ${this.scheda === 'rinomina' ? 'primario' : ''}" onclick="Manutenzione.scheda='rinomina'; Manutenzione.disegna()">🏷 Rinomina file</button></div></div>
      ${this.scheda === 'ottimizza' ? this.corpoOttimizza() : this.corpoRinomina()}`;
  },

  corpoOttimizza(){
    const a = this.analisi;
    const livelli = [['archivio', 'Archivio', 'sotto 1 MB a 150 dpi, risoluzione ridotta solo se serve: si possono ingrandire i dettagli'],
                     ['documento', 'Documento', 'standard 15 × 15 cm a 150 dpi, per preventivi e gestionale (200–300 KB)']];
    return `<div class="mn-riep">
        <div><b>${a.grandi.length}</b><small>foto oltre ${this.soglia} MB</small></div>
        <div><b>${this.fmt(a.totaleGrandi)}</b><small>occupati</small></div>
        <div><b>≈ ${this.fmt(a.risparmioStimato)}</b><small>risparmio stimato</small></div>
        <div><b>${a.cartelle.reduce((s, c) => s + c.foto, 0)}</b><small>foto analizzate</small></div></div>
      <p class="fb-azioni">Soglia <input type="number" min="0.2" max="10" step="0.1" value="${this.soglia}" style="width:70px"
          onchange="Manutenzione.soglia=+this.value||1; Manutenzione.cerca()"> MB ·
        ${livelli.map(([id, n, t]) => `<label title="${t}"><input type="radio" name="mn-liv" ${this.livello === id ? 'checked' : ''}
          onchange="Manutenzione.livello='${id}'"> ${n}</label>`).join(' ')}
        <button class="b primario piccolo" ${a.grandi.length ? '' : 'disabled'} onclick="Manutenzione.ottimizza(this)">🗜 Ottimizza le selezionate</button></p>
      <p class="cl-origine">Archivio: ${livelli[0][2]}. Documento: ${livelli[1][2]}. I dpi da soli non riducono il peso: lo strumento abbassa qualità JPEG e, se serve, i pixel.</p>
      ${a.cartelle.some(c => c.grandi) ? `<div class="tab-scroll"><table class="tabdati"><thead><tr><th>Cartella</th><th class="num">Foto</th><th class="num">Oltre soglia</th><th class="num">Peso</th></tr></thead><tbody>
        ${a.cartelle.filter(c => c.grandi).map(c => `<tr><td><a href="#" onclick="Manutenzione.cartella='${U.esc(c.cartella)}'; Manutenzione.cerca(); return false">${U.esc(c.cartella || '(radice)')}</a></td>
          <td class="num">${c.foto}</td><td class="num">${c.grandi}</td><td class="num">${this.fmt(c.byteGrandi)}</td></tr>`).join('')}</tbody></table></div>` : ''}
      <div class="mn-lista">${a.grandi.map(f => `<label><input type="checkbox" class="mn-f" value="${U.esc(f.rel)}" checked>
        <span>${U.esc(f.rel)}</span><b>${this.fmt(f.byte)}</b></label>`).join('') || '<div class="vuoto-msg">Nessuna foto oltre la soglia qui. 👍</div>'}</div>`;
  },

  async ottimizza(bt){
    const file = [...document.querySelectorAll('.mn-f:checked')].map(x => x.value);
    if(!file.length) return;
    if(!confirm(`Ottimizzo ${file.length} foto (livello ${this.livello})? Gli originali restano in dati/originali-foto.`)) return;
    bt.disabled = true;
    let prima = 0, dopo = 0, err = [];
    for(let i = 0; i < file.length; i += 4){
      bt.textContent = `Ottimizzo ${Math.min(i + 4, file.length)} di ${file.length}…`;
      const r = await API.post('/manutenzione/ottimizza', {radice:this.radice, file:file.slice(i, i + 4), livello:this.livello});
      if(r.errore){ err.push(r.errore); continue; }
      r.fatti.forEach(x => { prima += x.prima; dopo += x.dopo; });
      err = err.concat(r.errori.map(e => e.rel + ': ' + e.errore));
    }
    avviso(`Fatto: ${this.fmt(prima)} → ${this.fmt(dopo)}, liberati ${this.fmt(prima - dopo)}` + (err.length ? ` · ${err.length} errori` : ''), err.length ? 'err' : 'ok');
    if(err.length) console.warn(err);
    this.cerca();
  },

  corpoRinomina(){
    const n = this.nomi && this.nomi.chiave === this.q() ? this.nomi : null;
    const spiega = `<div class="box blu"><div class="tit">Lo standard dei nomi</div>
      <p><code>intestatario_indirizzo-civico_AAAA-MM-GG_HHMM_voce.jpg</code> per le foto ·
         <code>intestatario_indirizzo-civico_AAAA-MM-GG_TIPO_descrizione_v01.pdf</code> per i documenti.<br>
         Intestatario = amministratore, proprietario o committente. La data è quella di scatto (foto) o del documento.
         I file segnati «caricato su gestionale» 🔒 non si rinominano più: rinomina <b>prima</b> del caricamento.</p></div>`;
    if(!n) return spiega + `<p><button class="b primario" onclick="Manutenzione.preparaNomi(this)">🏷 Prepara i nomi</button></p>`;
    const cambi = n.voci.filter(v => !v.invariato && !v.bloccato);
    return spiega + `<div class="mn-riep"><div><b>${n.conformita}%</b><small>file già a norma</small></div>
        <div><b>${n.voci.length}</b><small>file</small></div><div><b>${cambi.length}</b><small>da rinominare</small></div>
        <div><b>${n.voci.filter(v => v.mancanti.length).length}</b><small>con dati mancanti</small></div></div>
      <p class="fb-azioni"><button class="b primario piccolo" onclick="Manutenzione.applicaNomi(this)">Applica ai selezionati</button>
        <button class="b piccolo" onclick="Manutenzione.albert()">🔒 Segna selezionati come caricati su gestionale</button>
        <button class="b piccolo fantasma" onclick="Manutenzione.annulla()">↶ Annulla l’ultima rinomina</button>
        <button class="b piccolo fantasma" onclick="Manutenzione.preparaNomi()">↻ Ricalcola</button>
        ${n.troppi ? '<small>Mostro i primi ' + n.voci.length + ' file: scegli una cartella per gli altri.</small>' : ''}</p>
      <div class="tab-scroll"><table class="tabdati mn-nomi"><thead><tr><th><input type="checkbox" checked onchange="document.querySelectorAll('.mn-n').forEach(x => x.checked = this.checked)"></th>
        <th>Nome attuale</th><th>Nuovo nome</th><th>Da dove</th></tr></thead><tbody>
        ${n.voci.map((v, i) => `<tr class="${v.invariato ? 'mn-ok' : ''}"><td>${v.bloccato ? '🔒' : `<input type="checkbox" class="mn-n" data-i="${i}" ${v.invariato ? '' : 'checked'}>`}</td>
          <td><small>${U.esc(v.cartella)}/</small><br>${U.esc(v.nome)}</td>
          <td>${v.bloccato ? '<small>caricato su gestionale il ' + U.data(v.bloccato) + '</small>' : v.invariato ? '<small>✓ già a norma</small>' :
            `<input class="mn-nuovo" data-i="${i}" value="${U.esc(v.nuovo)}">`}
            ${v.mancanti.length ? `<div class="fb-avv">⚠ manca ${v.mancanti.join(' e ')}</div>` : ''}</td>
          <td><small>${Object.entries(v.fonti).map(([k, f]) => k + ': ' + U.esc(f)).join('<br>')}</small></td></tr>`).join('')}</tbody></table></div>`;
  },

  async preparaNomi(bt){
    if(bt){ bt.disabled = true; bt.textContent = 'Leggo date di scatto, GPS, pratiche e fabbricati…'; }
    const r = await API.get('/manutenzione/nomi?' + this.q());
    if(r.errore) return avviso(r.errore, 'err');
    this.nomi = Object.assign(r, {chiave:this.q()});
    this.disegna();
  },

  scelti(){
    return [...document.querySelectorAll('.mn-n:checked')].map(x => {
      const v = this.nomi.voci[+x.dataset.i], inp = document.querySelector(`.mn-nuovo[data-i="${x.dataset.i}"]`);
      return {rel:v.rel, nuovo:inp ? inp.value.trim() : v.nome};
    });
  },

  async applicaNomi(bt){
    const voci = this.scelti().filter(v => v.nuovo && v.nuovo !== v.rel.split('/').pop());
    if(!voci.length) return avviso('Nessun file da rinominare tra i selezionati', 'err');
    if(!confirm(`Rinomino ${voci.length} file? Potrai annullare con «Annulla l’ultima rinomina».`)) return;
    bt.disabled = true;
    const r = await API.post('/manutenzione/rinomina', {radice:this.radice, voci});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(`${r.rinominati} file rinominati` + (r.errori.length ? ` · ${r.errori.length} non riusciti` : ''), r.errori.length ? 'err' : 'ok');
    this.preparaNomi();
  },

  async albert(){
    const rel = this.scelti().map(v => v.rel);
    if(!rel.length) return;
    if(!confirm(`Segno ${rel.length} file come caricati su gestionale? Da quel momento non verranno più rinominati.`)) return;
    const r = await API.post('/manutenzione/albert', {radice:this.radice, rel});
    if(r.errore) return avviso(r.errore, 'err');
    this.preparaNomi();
  },

  async annulla(){
    if(!confirm('Riporto i file dell’ultima rinomina al nome di prima?')) return;
    const r = await API.post('/manutenzione/annulla', {});
    if(r.errore) return avviso(r.errore, 'err');
    avviso(r.ripristinati + ' nomi ripristinati', 'ok');
    this.preparaNomi();
  }
};

(function(){
  const st = document.createElement('style');
  st.textContent = `
  .mn-ambito{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center}
  .mn-ambito select{max-width:min(420px,80vw)}
  .mn-ambito .tab-bar{display:flex;gap:6px;width:100%}
  .mn-riep{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin:10px 0}
  .mn-riep div{background:var(--carta,#fff);border:1px solid #0001;border-radius:10px;padding:8px 10px}
  .mn-riep b{display:block;font-size:17px}.mn-riep small{color:var(--tenue)}
  .mn-lista{display:flex;flex-direction:column;gap:2px;font-size:13px;max-height:420px;overflow:auto}
  .mn-lista label{display:flex;gap:8px;align-items:center}.mn-lista span{flex:1;word-break:break-all}
  .mn-nomi input.mn-nuovo{width:100%;min-width:260px;font-size:12px}
  .mn-nomi td{vertical-align:top;font-size:12.5px;word-break:break-all}
  .mn-ok{opacity:.6}`;
  document.head.appendChild(st);
})();
