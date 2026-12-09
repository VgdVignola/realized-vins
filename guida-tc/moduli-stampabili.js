/* v3.16.0 — Modelli stampabili: cartelline, schede privacy, materiali per i clienti (PDF pronti da stampare) */
const Stampabili = {
  dati: null, cerca: '',
  url(p, scarica){ return '/api/stampabili/file?p=' + encodeURIComponent(p) + (scarica ? '&scarica=1' : ''); },
  async render(){
    try { this.dati = await (await fetch('/api/stampabili')).json(); } catch(e){ this.dati = {modelli: []}; }
    const q = this.cerca.toLowerCase().trim();
    const el = (this.dati.modelli || []).filter(m => !q || [m.titolo, m.categoria, m.descrizione].some(v => (v || '').toLowerCase().includes(q)));
    const gruppi = {};
    el.forEach(m => (gruppi[m.categoria || 'Altro'] = gruppi[m.categoria || 'Altro'] || []).push(m));
    const ordine = Object.keys(gruppi).sort((a, b) => (a.startsWith('Materiali') ? 1 : 0) - (b.startsWith('Materiali') ? 1 : 0) || a.localeCompare(b));
    return `<h1>🖨️ Modelli stampabili</h1>
      <p class="tenue">Tutti i modelli pronti da stampare: cartelline, schede privacy e materiali per i clienti. Si aggiungono dal catalogo
        <code>Tools/modelli-word/modelli-stampabili.json</code>; i PDF di <code>materiali-clienti/*/uscite</code> compaiono da soli. Le schede si modificano in <b>Word (.docx)</b>; il PDF serve solo per la stampa veloce.</p>
      <div class="st-barra"><button class="b piccolo" onclick="Stampabili.apri('')" title="Apre Tools/modelli-word nel Finder">📁 Apri la cartella dei modelli nel Finder</button> <input placeholder="Cerca un modello…" value="${U.esc(this.cerca)}" oninput="Stampabili.cerca=this.value;clearTimeout(Stampabili._t);Stampabili._t=setTimeout(()=>vaiA('stampabili'),250)"></div>
      ${ordine.map(g => `<h2 class="st-gruppo">${U.esc(g)} <small>${gruppi[g].length}</small></h2>
        <div class="st-griglia">${gruppi[g].map(m => this.card(m)).join('')}</div>`).join('') || '<p class="tenue">Nessun modello.</p>'}`;
  },
  card(m){
    const img = (m.anteprime || [])[0];
    return `<div class="st-card ${m.manca ? 'st-manca' : ''}">
      <a class="st-img" href="${this.url(m.pdf)}" target="_blank">${img ? `<img src="${this.url(img)}" loading="lazy" alt="">` : '<span>📄</span>'}</a>
      <div class="st-corpo"><b>${U.esc(m.titolo)}</b>
        <div class="st-meta">${m.versione ? `<span class="st-ver">${U.esc(m.versione)}</span>` : ''}${m.data ? U.esc(m.data.split('-').reverse().join('/')) : ''}${m.stato === 'bozza' ? ' · <span class="st-bozza">bozza</span>' : ''}</div>
        ${m.descrizione ? `<p>${U.esc(m.descrizione)}</p>` : ''}
        ${m.stampa ? `<p class="st-stampa">🖨️ ${U.esc(m.stampa)}</p>` : ''}
        ${m.manca ? '<p class="rosso">⚠ file non trovato</p>' : `<div class="st-btn">
          ${m.docx ? `<button class="b primario piccolo" onclick="Stampabili.apri('${U.esc(m.docx)}')" title="Apre il .docx in Word sul Mac">📝 Apri in Word</button>
            <a class="b piccolo" href="${this.url(m.docx, true)}">⬇ .docx</a>` : ''}
          ${m.pdf ? `<a class="b ${m.docx ? '' : 'primario'} piccolo" href="${this.url(m.pdf)}" target="_blank">🖨️ PDF</a>` : ''}
          <button class="b piccolo" onclick="Stampabili.apri('${U.esc(m.docx || m.pdf)}', true)" title="Mostra il file nel Finder">📁 Finder</button>
          ${m.log ? `<a class="b piccolo" href="${this.url(m.log)}" target="_blank">Versioni</a>` : ''}
          <button class="b piccolo giallo" onclick='Condividi.apri({stampabile:${U.esc(JSON.stringify(m.pdf || m.docx))}, titolo:${U.esc(JSON.stringify(m.titolo))}})'>📤 Condividi</button></div>`}</div></div>`;
  },
  async apri(p, finder){
    try {
      const r = await (await fetch('/api/stampabili/apri', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({p, finder: !!finder})})).json();
      if(r.errore) alert(r.errore);
    } catch(e){ alert('Non riesco ad aprire il file: ' + e); }
  }
};
